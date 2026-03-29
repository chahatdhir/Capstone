import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "GIindex.db")


# Load verified GI dataset
df = pd.read_excel("VerifiedGI1500(4).xlsx", engine="openpyxl")

# Rename columns
df = df.rename(columns={
    "Food Name": "food_name",
    "Protein": "protein",
    "Fat (g)": "fat",
    "Fiber": "fiber",
    "Net Carbs": "carbs",
    "GI": "glycemic_index",
    "GL": "glycemic_load",
    "Category": "category",
    "Allowed_Meal_Combinations": "allowed_meal_combinations"
})

# Normalize
df.columns = df.columns.str.strip().str.lower()

# Add ID
df.insert(0, "id", range(1, len(df) + 1))

# Write to NEW database
conn = sqlite3.connect(DB_PATH)
df.to_sql("GIindex", conn, if_exists="replace", index=False)
conn.close()

print("✅ NEW database created:", DB_PATH)
print("Rows:", len(df))
print("Columns:", list(df.columns))
