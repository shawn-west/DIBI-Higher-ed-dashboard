'''
Inspection file for the type of data being used to create the embeddings 
Author: Shawn T West
Date: 12/15/2026

'''

import pandas as pd

df = pd.read_json("../Backend/researchers.json")

print(df.shape) 
print(df.columns.tolist())
print(df.dtypes)
print(df.isna().sum()) # Checking missing values

# Inspecting multi-value feilds
columns = [
    "Expertise_categories",
    "Other_tags",
    "Dibi_Pillar"
]

for column in columns:
    print(f"\n{column}")
    print(df[column].map(type).value_counts())
    print(df[column].dropna().head(10))

# Inspecting geographic consistency 
for column in ["City", "State_", "Country"]:
    print(f"\n{column}")
    print(df[column].value_counts().head(20))

# Checking for potential duplicates
print(df.duplicated(
    subset=["Name", "University"]
).sum())

# Check for duplicate researchers 
print("=============Duplicates=============\n")
print(df.duplicated(subset=["Name", "University"]).sum())
print(df.duplicated().sum())

# Identify Unique Expertise Categories
import csv

categories = set()

for value in df["Expertise_categories"].dropna():
    categories.update(
        item.strip()
        for item in next(csv.reader([value]))
        if item.strip()
    )
print("=============Expertise Catergories=============\n")
print(len(categories))
print(sorted(categories))

duplicates = df[df.duplicated(
    subset=["Name", "University"],
    keep=False
)]
print("=============Duplicates=============\n")
print(
    duplicates[["Name", "University", "Email", "Title"]]
    .sort_values(["Name", "University"])
    .to_string(index=False)
)
# Droping duplicate entries
df = df.drop_duplicates(
    subset=["Name", "University"],
    keep="last"
).reset_index(drop=True)

# Assign perment ids
df.insert(0, "Researcher_ID", range(1, len(df) + 1))

# Printing the shape of the dataframe
print(df.shape)
print(df["Researcher_ID"].is_unique)
print(df.duplicated(subset=["Name", "University"]).sum())

# Save database
df.to_json(
    "../Backend/researchers_cleaned.json",
    orient="records",
    indent=4
)

