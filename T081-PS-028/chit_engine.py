import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent / "DATA"


class Member:
    def __init__(self, ticket_id, member_id, name, group_id):
        self.ticket_id = ticket_id
        self.member_id = member_id
        self.name = name
        self.group_id = group_id
        self.total_paid = 0.0
        self.outstanding = 0.0
        self.has_won = False
        self.is_defaulter = False


class ChitGroup:
    def __init__(self, group_id, chit_value, member_count,
                 subscription, commission_pct, auction_day,
                 start_month, lot_seed):

        self.group_id = group_id
        self.chit_value = chit_value
        self.member_count = member_count
        self.subscription = subscription
        self.commission_pct = commission_pct
        self.auction_day = auction_day
        self.start_month = start_month
        self.lot_seed = lot_seed
        self.current_month = 1
        self.members = []


class ChitFundEngine:
    def __init__(self):
        self.groups = {}
        self.members = {}
        self.tickets = {}

    def load_groups(self):
        file_path = BASE_DIR / "groups.csv"

        with file_path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                group_id = row["group_id"].strip()

                if not group_id:
                    raise ValueError("Group ID cannot be empty.")

                if group_id in self.groups:
                    raise ValueError(f"Duplicate group ID: {group_id}")

                group = ChitGroup(
                    group_id,
                    float(row["chit_value"]),
                    int(row["members"]),
                    float(row["subscription"]),
                    float(row["foreman_commission_pct"]),
                    int(row["auction_day"]),
                    row["start_month"].strip(),
                    int(row["lot_seed"])
                )

                self.groups[group_id] = group

        print(f"Loaded {len(self.groups)} groups successfully.")

    def load_members(self):
        file_path = BASE_DIR / "members.csv"

        with file_path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                ticket_id = row["ticket_id"].strip()
                member_id = row["member_id"].strip()
                name = row["name"].strip()
                group_id = row["group_id"].strip()

                if not ticket_id or not member_id or not name:
                    raise ValueError("Ticket ID, member ID and name are required.")

                if ticket_id in self.tickets:
                    raise ValueError(f"Duplicate ticket ID: {ticket_id}")

                if group_id not in self.groups:
                    raise ValueError(f"Group {group_id} does not exist.")

                member = Member(ticket_id, member_id, name, group_id)

                self.tickets[ticket_id] = member
                self.members.setdefault(member_id, []).append(member)
                self.groups[group_id].members.append(member)

        print(f"Loaded {len(self.tickets)} tickets successfully.")

    def record_payment(self, member_id, amount):
        if member_id not in self.members:
            print("Member not found.")
            return

        if amount <= 0:
            print("Payment must be greater than zero.")
            return

        member = self.members[member_id][0]
        member.total_paid += amount

        print(f"Payment recorded for {member.name}")
        print(f"Amount paid: Rs. {amount:.2f}")

    def show_report(self):
        print("\nCHIT FUND MANAGEMENT SYSTEM")
        print("Project ID: T081-PS-028")
        print("-" * 45)

        for group in self.groups.values():
            print(f"\nGroup ID: {group.group_id}")
            print(f"Chit Value: Rs. {group.chit_value:.2f}")
            print(f"Number of Tickets: {len(group.members)}")
            print(f"Subscription: Rs. {group.subscription:.2f}")
            print(f"Current Month: {group.current_month}")

            print("\nTicket Details:")

            for member in group.members:
                print(
                    f"{member.ticket_id} | {member.member_id} | "
                    f"{member.name} | Paid: Rs. {member.total_paid:.2f}"
                )

        print("\nProject data loaded successfully!")


def main():
    try:
        engine = ChitFundEngine()
        engine.load_groups()
        engine.load_members()
        engine.show_report()

    except FileNotFoundError as error:
        print("CSV file not found:", error.filename)

    except (ValueError, KeyError) as error:
        print("Invalid input:", error)

    except OSError as error:
        print("File error:", error)


if __name__ == "__main__":
    main()