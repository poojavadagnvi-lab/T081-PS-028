import csv

members = []

# Generated placeholder data for testing.
# Ticket IDs are mapped to the three project groups.

groups = [
    ("GRP-001", 1, 20),
    ("GRP-002", 22, 47),
    ("GRP-003", 48, 87)
]

for group_id, start, end in groups:
    for number in range(start, end + 1):
        ticket_id = f"TKT-{number:04d}"

        members.append({
            "ticket_id": ticket_id,
            "group_id": group_id,
            "member_id": f"MEM-{number:04d}",
            "name": f"Test Member {number}",
            "gender": "NA",
            "mobile": "",
            "kyc_pan": "",
            "role": "MEMBER",
            "joined_month": "",
            "replaces_ticket": ""
        })

with open("DATA/members.csv", "w", newline="", encoding="utf-8") as file:
    columns = [
        "ticket_id", "group_id", "member_id", "name",
        "gender", "mobile", "kyc_pan", "role",
        "joined_month", "replaces_ticket"
    ]

    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(members)

print(f"Created members.csv with {len(members)} test tickets!")