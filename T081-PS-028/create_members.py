import csv
from pathlib import Path

rows = []

groups = [
    ("GRP-001", 1, 21),
    ("GRP-002", 22, 47),
    ("GRP-003", 48, 88)
]

for group, start, end in groups:
    for n in range(start, end):
        rows.append({
            "ticket_id": f"TKT-{n:04d}",
            "group_id": group,
            "member_id": f"MEM-{n:04d}",
            "name": f"Test Member {n}",
            "gender": "NA",
            "mobile": "",
            "kyc_pan": "",
            "role": "MEMBER",
            "joined_month": "",
            "replaces_ticket": ""
        })

columns = [
    "ticket_id", "group_id", "member_id", "name",
    "gender", "mobile", "kyc_pan", "role",
    "joined_month", "replaces_ticket"
]

with open(Path("DATA") / "members.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print(f"SUCCESS! Created {len(rows)} test ticket records.")
