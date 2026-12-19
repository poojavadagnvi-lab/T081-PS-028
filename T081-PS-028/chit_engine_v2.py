import csv
from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_DOWN
from collections import defaultdict

# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "DATA"
OUTPUT = ROOT / "OUTPUT"

OUTPUT.mkdir(exist_ok=True)

D = Decimal
ZERO = D("0.00")
CENT = D("0.01")


def money(value):
    return D(str(value)).quantize(CENT)


def rupees(value):
    return value.quantize(D("1"), rounding=ROUND_DOWN)


def read_csv(filename):
    with open(DATA / filename, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(filename, headers, rows):
    with open(OUTPUT / filename, "w", encoding="utf-8-sig",
              newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# DATA MODELS
# ============================================================

class Ticket:

    def __init__(self, row):

        self.id = row["ticket_id"].strip()
        self.group = row["group_id"].strip()
        self.member_id = row["member_id"].strip()
        self.name = row["name"].strip()
        self.role = row.get("role", "").strip().upper()

        joined = row.get("joined_month", "").strip()
        self.joined_month = int(joined) if joined else 1

        self.replaces = row.get("replaces_ticket", "").strip()

        self.won = False
        self.removed = False
        self.defaulter = False

        self.total_paid = ZERO
        self.total_penalty = ZERO
        self.dividends = ZERO

        self.missed_months = set()
        self.payment_history = defaultdict(list)
        self.ledger = {}


class Group:

    def __init__(self, row):

        self.id = row["group_id"].strip()

        self.value = money(row["chit_value"])
        self.count = int(row["members"])
        self.subscription = money(row["subscription"])

        self.commission_pct = D(row["foreman_commission_pct"])
        self.auction_day = int(row["auction_day"])

        self.start_month = row["start_month"].strip()
        self.seed = int(row["lot_seed"])

        self.tickets = {}

        self.winners = set()

        self.total_subscriptions = ZERO
        self.total_prizes = ZERO
        self.total_commission = ZERO
        self.penalties_collected = ZERO
        self.refunds = ZERO
        self.sureties_pursued = ZERO

        self.monthly = {}


# ============================================================
# MAIN ENGINE
# ============================================================

class ChitFundEngine:

    def __init__(self):

        self.groups = {}
        self.tickets = {}

        self.members = defaultdict(list)

        self.commands = []

        self.rejections = []

        self.monthly_statements = []
        self.member_ledger = []

        self.sureties = {}
        self.bank_guarantees = {}

        self.pending_prizes = {}

        self.current_month = {}

    def refresh_pending_prize(self, key):
        threshold = self.pending_prizes.get(key)
        if threshold is None:
            return

        surety = self.sureties.get(key)
        bank = self.bank_guarantees.get(key)

        bank_amount = bank["amount"] if bank else ZERO

        if (
            (
                surety
                and surety["income1"] >= threshold
                and surety["income2"] >= threshold
            )
            or bank_amount >= threshold
        ):
            self.pending_prizes.pop(key, None)

            for statement in reversed(self.monthly_statements):
                if (
                    statement["group_id"] == key[1]
                    and statement["month_no"] == key[2]
                    and statement["winner_ticket_id"] == key[0]
                ):
                    statement["prize_status"] = "PAID"
                    break

    # --------------------------------------------------------
    # LOAD GROUPS
    # --------------------------------------------------------

    def load_groups(self):

        for row in read_csv("groups.csv"):

            group = Group(row)

            if group.id in self.groups:
                raise ValueError("Duplicate group: " + group.id)

            if group.value != group.subscription * group.count:
                raise ValueError(
                    "Chit value mismatch in " + group.id
                )

            self.groups[group.id] = group

            self.current_month[group.id] = 1

        print("Groups loaded:", len(self.groups))

    # --------------------------------------------------------
    # LOAD MEMBERS
    # --------------------------------------------------------

    def load_members(self):

        for row in read_csv("members.csv"):

            ticket = Ticket(row)

            if ticket.id in self.tickets:
                raise ValueError("Duplicate ticket: " + ticket.id)

            if ticket.group not in self.groups:
                raise ValueError("Unknown group: " + ticket.group)

            self.tickets[ticket.id] = ticket

            self.members[ticket.member_id].append(ticket)

            self.groups[ticket.group].tickets[ticket.id] = ticket

        print("Tickets loaded:", len(self.tickets))

    # --------------------------------------------------------
    # LOAD COMMANDS
    # --------------------------------------------------------

    def load_commands(self):

        path = DATA / "commands"

        with open(path, "r", encoding="utf-8-sig") as f:

            for line_no, line in enumerate(f, 1):

                line = line.strip()

                if not line or line.startswith("#"):
                    continue

                parts = line.split("|")

                self.commands.append({
                    "line": line_no,
                    "type": parts[0],
                    "parts": parts
                })

        print("Commands loaded:", len(self.commands))

    # --------------------------------------------------------
    # MONTH UTILITIES
    # --------------------------------------------------------

    def month_date(self, group, month):

        start = datetime.strptime(group.start_month, "%Y-%m")

        total = start.year * 12 + start.month - 1 + month - 1

        year = total // 12
        mon = total % 12 + 1

        return datetime(year, mon, group.auction_day, 11, 0)

    def active_tickets(self, group, month):

        result = []

        for ticket in group.tickets.values():

            if ticket.joined_month > month:
                continue

            if ticket.removed:
                continue

            result.append(ticket)

        return result

    # --------------------------------------------------------
    # REJECTION HANDLING
    # --------------------------------------------------------

    def reject(self, command, group_id="", ticket_id="", reason=""):

        self.rejections.append({
            "line_no": command["line"],
            "command": command["type"],
            "group_id": group_id,
            "ticket_id": ticket_id,
            "reason_code": reason
        })

    # --------------------------------------------------------
    # SUBSCRIPTION
    # --------------------------------------------------------


    def subscription(self, command):

        p = command["parts"]

        ticket_id = p[1]
        group_id = p[2]
        month = int(p[3])
        timestamp = datetime.strptime(p[4], "%Y-%m-%d %H:%M:%S")
        amount = money(p[5])

        if ticket_id not in self.tickets:
            self.reject(command, group_id, ticket_id, "UNKNOWN_TICKET")
            return

        if group_id not in self.groups:
            self.reject(command, group_id, ticket_id, "UNKNOWN_GROUP")
            return

        ticket = self.tickets[ticket_id]
        group = self.groups[group_id]

        if ticket.group != group_id:
            self.reject(command, group_id, ticket_id, "WRONG_GROUP")
            return

        if amount <= ZERO:
            self.reject(command, group_id, ticket_id, "INVALID_AMOUNT")
            return

        if month < 1 or month > group.count:
            self.reject(command, group_id, ticket_id, "INVALID_MONTH")
            return

        if ticket.joined_month > month or ticket.removed:
            self.reject(command, group_id, ticket_id, "INACTIVE_TICKET")
            return

        history = ticket.payment_history[month]

        # A repeated timestamp is excess credit, not a second subscription.
        if any(t == timestamp for t, a in history):
            ticket.total_paid += amount
            return

        already_paid = sum((a for t, a in history), ZERO)

        previous_dividend = ZERO
        if month > 1:
            previous_dividend = ticket.ledger.get(
                month - 1, {}
            ).get("dividend_received", ZERO)

        due = max(ZERO, group.subscription - previous_dividend)
        remaining = max(ZERO, due - already_paid)
        accepted = min(amount, remaining)

        if accepted <= ZERO:
            ticket.total_paid += amount
            return

        # Subscription is due by the 10th of the month.
        start = datetime.strptime(group.start_month, "%Y-%m")
        total = start.year * 12 + start.month - 1 + month - 1
        year = total // 12
        mon = total % 12 + 1
        deadline = datetime(year, mon, 10, 23, 59, 59)

        # Calculate late days from the 11th to the payment date.
        late_days = max(0, (timestamp.date() - deadline.date()).days)

        # 1% monthly penalty, prorated daily on unpaid balance.
        # Apply penalty to the amount outstanding before this payment.
        penalty = ZERO
        if late_days > 0 and remaining > ZERO:
            daily_rate = D("0.01") / D("30")
            penalty = money(remaining * daily_rate * D(late_days))

        self.record_payment(
            ticket, group, month, accepted, timestamp,
            late_days, penalty, due
        )

        # Excess payment is a credit, not another subscription.
        if amount > accepted:
            ticket.total_paid += amount - accepted

    def record_payment(
        self, ticket, group, month, amount, timestamp,
        late_days=0, penalty=ZERO, amount_due=ZERO
    ):

        ticket.total_paid += amount
        group.total_subscriptions += amount

        ticket.payment_history[month].append((timestamp, amount))

        ledger = ticket.ledger.setdefault(month, {
            "amount_due": ZERO,
            "amount_paid": ZERO,
            "paid_on": "",
            "days_late": 0,
            "penalty": ZERO,
            "dividend_received": ZERO,
            "status": "ACTIVE"
        })

        ledger["amount_paid"] += amount
        ledger["amount_due"] = amount_due
        ledger["paid_on"] = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        ledger["days_late"] = max(ledger["days_late"], late_days)
        ledger["penalty"] += penalty

        ticket.total_penalty += penalty
        group.penalties_collected += penalty


    # --------------------------------------------------------
    # BIDS
    # --------------------------------------------------------

    def bid(self, command):

        p = command["parts"]

        group_id = p[1]
        month = int(p[2])
        ticket_id = p[3]

        discount = money(p[5])

        group = self.groups[group_id]

        if ticket_id not in self.tickets:

            self.reject(command, group_id, ticket_id, "UNKNOWN_TICKET")
            return

        ticket = self.tickets[ticket_id]

        if ticket.group != group_id:

            self.reject(command, group_id, ticket_id, "WRONG_GROUP")
            return

        if ticket.won:

            self.reject(command, group_id, ticket_id, "ALREADY_WON")
            return

        if ticket.removed or ticket.defaulter:

            self.reject(command, group_id, ticket_id, "INELIGIBLE")
            return

        if discount < group.value * D("0.05"):

            self.reject(command, group_id, ticket_id, "BELOW_MINIMUM_BID")
            return

        if discount % D("500") != ZERO:

            self.reject(command, group_id, ticket_id, "INVALID_BID_STEP")
            return

        if discount < ZERO:

            self.reject(command, group_id, ticket_id, "INVALID_DISCOUNT")
            return

        if month not in group.monthly:
            group.monthly[month] = {"bids": []}

        group.monthly[month]["bids"].append({
            "ticket": ticket,
            "discount": discount,
            "line": command["line"]
        })

    # --------------------------------------------------------
    # SURETY
    # --------------------------------------------------------

    def surety(self, command):

        p = command["parts"]

        ticket_id = p[1]
        group_id = p[2]
        month = int(p[3])

        if ticket_id not in self.tickets:

            self.reject(command, group_id, ticket_id, "UNKNOWN_TICKET")
            return

        key = (ticket_id, group_id, month)

        self.sureties[key] = {
            "date": p[4],
            "surety1": p[5],
            "income1": money(p[6]),
            "surety2": p[7],
            "income2": money(p[8])
        }

        self.refresh_pending_prize(key)

    # --------------------------------------------------------
    # BANK GUARANTEE
    # --------------------------------------------------------

    def bank_guarantee(self, command):

        p = command["parts"]

        ticket_id = p[1]
        group_id = p[2]
        month = int(p[3])

        if ticket_id not in self.tickets:

            self.reject(command, group_id, ticket_id, "UNKNOWN_TICKET")
            return

        self.bank_guarantees[(ticket_id, group_id, month)] = {
            "date": p[4],
            "bank": p[5],
            "reference": p[6],
            "amount": money(p[7])
        }

        key = (ticket_id, group_id, month)
        self.refresh_pending_prize(key)
        # --------------------------------------------------------
    # DEFAULT DETECTION
    # --------------------------------------------------------

    def review_defaults(self, group, month):

        current_defaulters = []

        for ticket in group.tickets.values():
            if ticket.joined_month > month:
                continue

            if ticket.removed:
                continue

            previous_dividend = ZERO

            if month > 1:
                previous_dividend = ticket.ledger.get(
                    month - 1, {}
                ).get("dividend_received", ZERO)

            due = max(
                ZERO,
                group.subscription - previous_dividend
            )

            paid = sum(
                (amount for timestamp, amount
                 in ticket.payment_history.get(month, [])),
                ZERO
            )

            ledger = ticket.ledger.setdefault(month, {
                "amount_due": due,
                "amount_paid": ZERO,
                "paid_on": "",
                "days_late": 0,
                "penalty": ZERO,
                "dividend_received": ZERO,
                "status": "ACTIVE"
            })

            ledger["amount_due"] = due
            ledger["amount_paid"] = paid

            if paid < due:
                ticket.missed_months.add(month)
            else:
                ticket.missed_months.discard(month)

            consecutive = 0

            for m in range(month, ticket.joined_month - 1, -1):

                if m in ticket.missed_months:
                    consecutive += 1
                else:
                    break

            if consecutive >= 2:
                ticket.defaulter = True

            if consecutive >= 5 and not ticket.won:
                ticket.removed = True
                ledger["status"] = "REMOVED"

            elif ticket.defaulter and month in ticket.missed_months:
                ledger["status"] = "DEFAULTER"

            if ticket.defaulter and month in ticket.missed_months:
                current_defaulters.append(ticket.id)

        return current_defaulters
    # --------------------------------------------------------
    # AUCTION
    # --------------------------------------------------------

    def auction(self, command):

        p = command["parts"]

        group_id = p[1]
        month = int(p[2])

        group = self.groups[group_id]

        if month == 1:
            return
        current_defaulters = (
            self.review_defaults(group, month - 1)
            if month > 1 else []
        )

        bids = group.monthly.get(month, {}).get("bids", [])

        eligible = []

        for ticket in self.active_tickets(group, month):

            if ticket.won or ticket.defaulter:
                continue

            ledger = ticket.ledger.get(month, {})

            if ledger.get("amount_paid", ZERO) < ledger.get(
                "amount_due", group.subscription
            ):
                continue

            eligible.append(ticket)

        valid_bids = []

        for b in bids:

            ticket = b["ticket"]

            if ticket not in eligible:
                self.reject(
                    command, group_id, ticket.id, "INELIGIBLE_BIDDER"
                )
                continue

            valid_bids.append(b)

        # Cap discount at 40%.
        cap = group.value * D("0.40")

        for b in valid_bids:
            b["effective"] = min(b["discount"], cap)

        commission = money(
            group.value * group.commission_pct / D("100")
        )

        if valid_bids:

            best = max(b["effective"] for b in valid_bids)

            tied = sorted(
                [
                    b["ticket"].id
                    for b in valid_bids
                    if b["effective"] == best
                ]
            )

            index = (group.seed * month) % len(tied)

            winner_id = tied[index]

            winner = self.tickets[winner_id]

            discount = best

        else:

            candidates = sorted(t.id for t in eligible)

            if not candidates:
                winner = None
                winner_id = ""
                discount = commission

            else:

                index = (group.seed * month) % len(candidates)

                winner_id = candidates[index]
                winner = self.tickets[winner_id]

                discount = commission

        if winner:

            winner.won = True

            group.winners.add(winner.id)

            prize = group.value - discount

            group.total_prizes += prize

            distributable = max(
                ZERO,
                discount - commission
            )

            dividend = rupees(
                distributable / D(group.count)
            )

            remainder = distributable - (
                dividend * group.count
            )

            for ticket in self.active_tickets(group, month):

                ticket.dividends += dividend

                ledger = ticket.ledger.setdefault(month, {
                    "amount_due": ZERO,
                    "amount_paid": ZERO,
                    "paid_on": "",
                    "days_late": 0,
                    "penalty": ZERO,
                    "dividend_received": ZERO,
                    "status": "ACTIVE"
                })

                ledger["dividend_received"] += dividend

            group.monthly[month] = {
                "bids": bids,
                "winner": winner_id,
                "discount": discount,
                "prize": prize,
                "commission": commission,
                "dividend": dividend,
                "remainder": remainder
            }

            group.total_commission += commission

            remaining = group.count - month

            threshold = (
                D("2") * group.subscription * remaining / D("12")
            )

            key = (winner_id, group_id, month)

            if threshold > ZERO:
                self.pending_prizes[key] = threshold
                self.refresh_pending_prize(key)

            status = (
                "HELD"
                if key in self.pending_prizes
                else "PAID"
            )

        else:

            prize = ZERO
            dividend = ZERO
            remainder = ZERO
            status = "HELD"

            group.monthly[month] = {
                "bids": bids,
                "winner": "",
                "discount": discount,
                "prize": prize,
                "commission": commission,
                "dividend": dividend,
                "remainder": remainder
            }

            group.total_commission += commission

        self.monthly_statements.append({
            "group_id": group_id,
            "month_no": month,
            "month": self.month_date(group, month).strftime("%Y-%m"),
            "winner_ticket_id": winner_id,
            "winner_member_id": winner.member_id if winner else "",
            "discount": discount,
            "prize": prize,
            "foreman_commission": commission,
            "dividend_per_member": dividend,
            "foreman_remainder": remainder,
            "next_month_subscription": group.subscription - dividend,
            "eligible_bidders": len(eligible),
            "defaulters": ";".join(current_defaulters),            
            "penalties_accrued_this_month": ZERO,
            "prize_status": status
        })

    # --------------------------------------------------------
    # SUBSTITUTE
    # --------------------------------------------------------

    
    def substitute(self, command):

        p = command["parts"]

        group_id = p[1]
        month = int(p[2])
        old_id = p[3]
        new_id = p[4]
        timestamp = datetime.strptime(
            p[5], "%Y-%m-%d %H:%M:%S"
        )
        amount_paid = money(p[6])

        if group_id not in self.groups:
            self.reject(command, group_id, new_id, "UNKNOWN_GROUP")
            return

        if old_id not in self.tickets or new_id not in self.tickets:
            self.reject(command, group_id, new_id, "UNKNOWN_TICKET")
            return

        group = self.groups[group_id]
        old = self.tickets[old_id]
        new = self.tickets[new_id]

        if old.group != group_id or new.group != group_id:
            self.reject(command, group_id, new_id, "WRONG_GROUP")
            return

        if new.joined_month != month or new.replaces != old_id:
            self.reject(command, group_id, new_id, "INVALID_SUBSTITUTE")
            return

        if month < 1 or month > group.count:
            self.reject(command, group_id, new_id, "INVALID_MONTH")
            return

        if amount_paid <= ZERO:
            self.reject(command, group_id, new_id, "INVALID_AMOUNT")
            return

        required = ZERO
        allocations = []

        for m in range(1, month + 1):

            previous_dividend = ZERO

            if m > 1:
                previous_statement = next(
                    (
                        s for s in self.monthly_statements
                        if s["group_id"] == group_id
                        and s["month_no"] == m - 1
                    ),
                    None
                )

                if previous_statement:
                    previous_dividend = previous_statement[
                        "dividend_per_member"
                    ]

            due = max(
                ZERO,
                group.subscription - previous_dividend
            )

            required += due
            allocations.append((m, due))

        if amount_paid != required:
            self.reject(command, group_id, new_id, "SUBSTITUTE_PAYMENT_MISMATCH")
            return

        # Record the replacement's historical net subscriptions.
        for m, due in allocations:

            ledger = new.ledger.setdefault(m, {
                "amount_due": ZERO,
                "amount_paid": ZERO,
                "paid_on": "",
                "days_late": 0,
                "penalty": ZERO,
                "dividend_received": ZERO,
                "status": "SUBSTITUTE"
            })

            ledger["amount_due"] = due
            ledger["amount_paid"] = due
            ledger["paid_on"] = timestamp.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            ledger["status"] = "SUBSTITUTE"
            current_statement = next(
                (
                    s for s in self.monthly_statements
                    if s["group_id"] == group_id
                    and s["month_no"] == m
                ),
                None
            )

            if current_statement:
                ledger["dividend_received"] = current_statement[
                    "dividend_per_member"
                ]

            new.payment_history[m].append((timestamp, due))

        new.total_paid += amount_paid
        group.total_subscriptions += amount_paid

        old.removed = True

        removal_month = month - 1
        if removal_month in old.ledger:
            old.ledger[removal_month]["status"] = "REMOVED"

        new.joined_month = month
        new.removed = False
        new.defaulter = False
        new.replaces = old_id


    # --------------------------------------------------------
    # TERMINATION
    # --------------------------------------------------------

    def terminate(self, command):

        group_id = command["parts"][1]
        group = self.groups[group_id]
        month = group.count

        # Review the previous month before the final month.
        if month > 1:
            self.review_defaults(group, month - 1)

        current_defaulters = self.review_defaults(group, month)
        # Calculate unpaid subscriptions pursued through security
        group.sureties_pursued = ZERO

        for ticket in group.tickets.values():

            if not ticket.won or not ticket.defaulter:
                continue

            winning_month = next(
                (
                    m for m, result in group.monthly.items()
                    if result.get("winner") == ticket.id
                ),
                None
            )

            if winning_month is None:
                continue

            security_key = (ticket.id, group.id, winning_month)

            if (
                security_key not in self.sureties
                and security_key not in self.bank_guarantees
            ):
                continue

            for missed_month in ticket.missed_months:
                ledger = ticket.ledger.get(missed_month, {})

                due = ledger.get("amount_due", ZERO)
                paid = ledger.get("amount_paid", ZERO)

                group.sureties_pursued += max(ZERO, due - paid)
        commission = money(
            group.value * group.commission_pct / D("100")
        )

        # Find the remaining active, unpaid-prize ticket.
        candidates = []

        for ticket in group.tickets.values():
            if ticket.joined_month > month:
                continue

            if ticket.removed or ticket.won or ticket.defaulter:
                continue

            ledger = ticket.ledger.get(month, {})

            amount_due = ledger.get("amount_due", ZERO)
            amount_paid = ledger.get("amount_paid", ZERO)

            if amount_paid < amount_due:
                continue

            candidates.append(ticket)

        # Do not guess if the remaining ticket is ambiguous.
        if len(candidates) != 1:
            print(
                "Termination error:",
                group_id,
                "expected exactly one eligible ticket, found",
                len(candidates)
            )
            return

        winner = candidates[0]
        winner_id = winner.id

        prize = group.value - commission

        winner.won = True
        group.winners.add(winner_id)

        group.total_prizes += prize
        group.total_commission += commission

        group.monthly[month] = {
            "bids": [],
            "winner": winner_id,
            "discount": commission,
            "prize": prize,
            "commission": commission,
            "dividend": ZERO,
            "remainder": ZERO
        }

        self.monthly_statements.append({
            "group_id": group_id,
            "month_no": month,
            "month": self.month_date(group, month).strftime("%Y-%m"),
            "winner_ticket_id": winner_id,
            "winner_member_id": winner.member_id,
            "discount": commission,
            "prize": prize,
            "foreman_commission": commission,
            "dividend_per_member": ZERO,
            "foreman_remainder": ZERO,
            "next_month_subscription": ZERO,
            "eligible_bidders": 1,
            "defaulters": ";".join(current_defaulters),
            "penalties_accrued_this_month": ZERO,
            "prize_status": "PAID"
        })

        # Settle refunds for removed tickets that never won.
        for ticket in group.tickets.values():

            if ticket.removed and not ticket.won:

                refund = max(
                    ZERO,
                    ticket.total_paid
                    - ticket.total_penalty
                    - group.value * D("0.05")
                )

                group.refunds += refund

        print(
            "Group terminated:",
            group_id,
            "| Final ticket:",
            winner_id,
            "| Prize:",
            prize
        )

    # --------------------------------------------------------
    # COMMAND PROCESSING
    # --------------------------------------------------------

    def process_commands(self):

        handlers = {
            "SUBSCRIPTION": self.subscription,
            "BID": self.bid,
            "AUCTION": self.auction,
            "SURETY": self.surety,
            "BANK_GUARANTEE": self.bank_guarantee,
            "SUBSTITUTE": self.substitute,
            "TERMINATE": self.terminate
        }

        for command in self.commands:

            command_type = command["type"]

            if command_type in handlers:

                try:
                    handlers[command_type](command)

                except (ValueError, KeyError, IndexError) as error:

                    print(
                        "Command error at line",
                        command["line"],
                        ":",
                        error
                    )

    # --------------------------------------------------------
    # MEMBER LEDGER
    # --------------------------------------------------------

    def generate_member_ledger(self):

        for group in self.groups.values():

            for ticket in group.tickets.values():

                for month in range(1, group.count + 1):

                    ledger = ticket.ledger.get(month, {})
                    winner_month = next(
                        (
                            m for m, result in group.monthly.items()
                            if result.get("winner") == ticket.id
                        ),
                        None
                    )

                    self.member_ledger.append({

                        "group_id": group.id,

                        "ticket_id": ticket.id,

                        "month_no": month,

                        "amount_due": ledger.get(
                            "amount_due", group.subscription
                        ),

                        "amount_paid": ledger.get(
                            "amount_paid", ZERO
                        ),

                        "paid_on": ledger.get("paid_on", ""),

                        "days_late": ledger.get("days_late", 0),

                        "penalty": ledger.get("penalty", ZERO),

                        "dividend_received": ledger.get(
                            "dividend_received", ZERO
                        ),

                        "status": (
                            ledger.get("status")
                            if ledger.get("status") in ("DEFAULTER", "REMOVED", "SUBSTITUTE")
                            else "WON"
                            if winner_month is not None and month >= winner_month
                            else "ACTIVE"
                        )
                    })

    # --------------------------------------------------------
    # TERMINATION REPORT
    # --------------------------------------------------------

    def generate_termination(self):

        rows = []

        for group in self.groups.values():

            rows.append({

                "group_id": group.id,

                "total_subscriptions_collected":
                    group.total_subscriptions,

                "total_prizes_paid":
                    group.total_prizes,

                "total_commission":
                    group.total_commission,

                "penalties_collected":
                    group.penalties_collected,

                "removed_member_refunds":
                    group.refunds,

                "sureties_pursued_amount":
                    group.sureties_pursued,

                "foreman_net":
                    group.total_subscriptions
                    - group.total_prizes
                    - group.total_commission
                    + group.penalties_collected
                    - group.refunds
            })

        write_csv(
            "termination_account.csv",
            [
                "group_id",
                "total_subscriptions_collected",
                "total_prizes_paid",
                "total_commission",
                "penalties_collected",
                "removed_member_refunds",
                "sureties_pursued_amount",
                "foreman_net"
            ],
            rows
        )

    # --------------------------------------------------------
    # OUTPUT FILES
    # --------------------------------------------------------

    def generate_reports(self):

        # Calculate penalties for each group and month
        for statement in self.monthly_statements:
            group = self.groups[statement["group_id"]]
            month = statement["month_no"]

            monthly_penalties = sum(
                (
                    ticket.ledger.get(month, {}).get("penalty", ZERO)
                    for ticket in group.tickets.values()
                ),
                ZERO
            )

            statement["penalties_accrued_this_month"] = monthly_penalties

        self.generate_member_ledger()

        write_csv(
            "monthly_statements.csv",
            [
                "group_id",
                "month_no",
                "month",
                "winner_ticket_id",
                "winner_member_id",
                "discount",
                "prize",
                "foreman_commission",
                "dividend_per_member",
                "foreman_remainder",
                "next_month_subscription",
                "eligible_bidders",
                "defaulters",
                "penalties_accrued_this_month",
                "prize_status"
            ],
            self.monthly_statements
        )

        write_csv(
            "member_ledger.csv",
            [
                "group_id",
                "ticket_id",
                "month_no",
                "amount_due",
                "amount_paid",
                "paid_on",
                "days_late",
                "penalty",
                "dividend_received",
                "status"
            ],
            self.member_ledger
        )

        write_csv(
            "rejections.csv",
            [
                "line_no",
                "command",
                "group_id",
                "ticket_id",
                "reason_code"
            ],
            self.rejections
        )

        self.generate_termination()

        print("\n====================================")
        print("CHIT FUND ENGINE EXECUTION COMPLETE")
        print("====================================")

        print("Monthly statements:", len(self.monthly_statements))
        print("Member ledger rows:", len(self.member_ledger))
        print("Rejected commands:", len(self.rejections))

        print("\nGenerated files:")

        for filename in [
            "monthly_statements.csv",
            "member_ledger.csv",
            "termination_account.csv",
            "rejections.csv"
        ]:

            print(OUTPUT / filename)

    # --------------------------------------------------------
    # RUN
    # --------------------------------------------------------
    def create_month_one_foreman_prizes(self):

        for group_id, group in self.groups.items():

            foremen = [
                ticket
                for ticket in group.tickets.values()
                if ticket.role == "FOREMAN"
            ]

            if not foremen:
                raise ValueError(
                    f"No foreman found for group {group_id}"
                )

            foreman = foremen[0]

            commission = money(
                group.value * group.commission_pct / D("100")
            )

            prize = group.value - commission

            foreman.won = True
            group.winners.add(foreman.id)

            group.total_prizes += prize
            group.total_commission += commission

            statement = {
                "group_id": group_id,
                "month_no": 1,
                "month": self.month_date(group, 1).strftime("%Y-%m"),
                "winner_ticket_id": foreman.id,
                "winner_member_id": foreman.member_id,
                "discount": commission,
                "prize": prize,
                "foreman_commission": commission,
                "dividend_per_member": ZERO,
                "foreman_remainder": ZERO,
                "next_month_subscription": group.subscription,
                "eligible_bidders": 0,
                "defaulters": "",
                "penalties_accrued_this_month": ZERO,
                "prize_status": "PAID"
            }

            self.monthly_statements.append(statement)
            group.monthly[1] = statement

    def run(self):

        self.load_groups()

        self.load_members()

        self.create_month_one_foreman_prizes()

        self.load_commands()

        self.process_commands()

        self.generate_reports()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        engine = ChitFundEngine()

        engine.run()

    except FileNotFoundError as error:

        print("File not found:", error.filename)

    except Exception as error:

        print("Engine error:", error)

        raise
