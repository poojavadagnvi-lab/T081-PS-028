import csv

path = "DATA/members.csv"

with open(path, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames
    rows = list(reader)

for row in rows:
    if row["ticket_id"] in ("TKT-0029", "TKT-0030"):
        row["member_id"] = "MBR-029"

with open(path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print("Updated: TKT-0029 and TKT-0030 belong to MBR-029")
