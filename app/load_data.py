
import pandas as pd
from pathlib import Path

# Find the project's data folder
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Load the three CSV files
drivers = pd.read_csv(DATA_DIR / "drivers.csv")
trucks = pd.read_csv(DATA_DIR / "trucks.csv")
orders = pd.read_csv(DATA_DIR / "orders.csv")

# Display basic information
print("DRIVERS DATA")
print("Rows and columns:", drivers.shape)
print(drivers.head())

print("\nTRUCKS DATA")
print("Rows and columns:", trucks.shape)
print(trucks.head())

print("\nORDERS DATA")
print("Rows and columns:", orders.shape)
print(orders.head())

print("\nDRIVER COLUMNS:")
print(drivers.columns.tolist())

print("\nTRUCK COLUMNS:")
print(trucks.columns.tolist())

print("\nORDER COLUMNS:")
print(orders.columns.tolist())