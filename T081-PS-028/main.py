import pandas as pd
import os

# Project data folder
DATA_FOLDER = "data"

# Read group details
groups = pd.read_csv(os.path.join(DATA_FOLDER, "groups.csv"))

# Read member details
members = pd.read_csv(os.path.join(DATA_FOLDER, "members.csv"))

print("CHIT FUND AUCTION ENGINE")
print("------------------------")

print("\nGroup Details:")
print(groups)

print("\nMember Details:")
print(members.head())

print("\nTotal Groups:", len(groups))
print("Total Members:", len(members))