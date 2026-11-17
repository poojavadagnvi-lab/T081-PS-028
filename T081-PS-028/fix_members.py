import csv

path = "DATA/members.csv"

with open(path, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
    columns = list(rows[0].keys())

replacements = [
    ("TKT-0021", "GRP-001", "MEM-0021", "Test Substitute 21", 20, "TKT-0009"),
    ("TKT-0047", "GRP-002", "MEM-0047", "Test Substitute 47", 13, "TKT-0030"),
    ("TKT-0088", "GRP-003", "MEM-0088", "Test Substitute 88", 38, "TKT-0054")
]

existing = {r["ticket_id"] for r in rows}

for ticket, group, member, name, month, old_ticket in replacements:
    if ticket not in existing:
        rows.append({
            "ticket_id": ticket,
            "group_id": group,
            "member_id": member,
            "name": name,
            "gender": "NA",
            "mobile": "",
            "kyc_pan": "",
            "role": "MEMBER",
            "joined_month": str(month),
            "replaces_ticket": old_ticket
        })

with open(path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print("SUCCESS:", len(rows), "ticket records")
