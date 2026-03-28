"""
clean_data.py
=============
Cleans and standardizes the messy real estate listings dataset.

Steps:
  1.  Remove duplicate listings
  2.  Strip extra whitespace from all text columns
  3.  Standardize property type values
  4.  Clean and convert price to float
  5.  Standardize city names
  6.  Standardize state names (always 2-letter abbreviation)
  7.  Standardize address format (Title Case + abbreviations)
  8.  Parse listing_date to datetime
  9.  Handle missing values
  10. Fix column data types
  11. Save as CSV and Excel

Requirements: pandas, numpy, openpyxl
Run: python clean_data.py
"""

import pandas as pd
import numpy as np
import os
import re


# ── STEP 0: Load ──────────────────────────────────────────────────────────────
df = pd.read_csv("data/dirty_real_estate.csv", dtype=str)

original_rows  = len(df)
original_nulls = df.isnull().sum().sum()
original_dupes = df.duplicated().sum()

print("=" * 56)
print("BEFORE CLEANING")
print("=" * 56)
print(f"  Rows            : {original_rows}")
print(f"  Total nulls     : {original_nulls}")
print(f"  Duplicate rows  : {original_dupes}")
print(f"  Property type variants: {df['property_type'].nunique()}")
print()


# ── STEP 1: Remove duplicates ─────────────────────────────────────────────────
# Exact duplicate rows represent the same listing entered twice.
before = len(df)
df = df.drop_duplicates()
print(f"Step 1  - Duplicates removed: {before - len(df)} rows "
      f"({len(df)} remaining)")


# ── STEP 2: Strip whitespace from all text columns ────────────────────────────
# Leading/trailing spaces cause silent mismatches in every comparison.
text_cols = ["address", "city", "state", "property_type",
             "agent_name", "listing_date"]
for col in text_cols:
    df[col] = df[col].str.strip()
    df[col] = df[col].replace("nan", np.nan)
print("Step 2  - Whitespace stripped from text columns")


# ── STEP 3: Standardize property types ────────────────────────────────────────
# Multiple spellings and abbreviations all describe the same 5 property types.
# We map every known variant to a single canonical label.
PROPERTY_TYPE_MAP = {
    # Single Family
    "house":              "Single Family",
    "single family":      "Single Family",
    "single-family":      "Single Family",
    "sfh":                "Single Family",
    "single family home": "Single Family",
    # Condo
    "condo":              "Condo",
    "condominium":        "Condo",
    # Apartment
    "apartment":          "Apartment",
    "apt":                "Apartment",
    # Townhouse
    "townhouse":          "Townhouse",
    "town house":         "Townhouse",
    # Multi-Family
    "multi-family":       "Multi-Family",
    "multi family":       "Multi-Family",
    "multifamily":        "Multi-Family",
    "duplex":             "Multi-Family",
}

before_variants = df["property_type"].nunique()
df["property_type"] = (
    df["property_type"]
    .str.lower()
    .str.strip()
    .map(lambda x: PROPERTY_TYPE_MAP.get(x, x) if pd.notna(x) else x)
)
after_variants = df["property_type"].nunique()
print(f"Step 3  - Property types: {before_variants} variants -> "
      f"{after_variants} canonical values")
print(f"          Values: {sorted(df['property_type'].dropna().unique())}")


# ── STEP 4: Clean price and convert to float ──────────────────────────────────
# Prices arrive as: 200000, "200000", "$200,000", "200K", "$200K", "1.2M"
# We strip symbols, expand K (thousands) and M (millions), then cast to float.
def clean_price(val):
    """Return a float price or NaN if value cannot be parsed."""
    if pd.isna(val) or str(val).strip().lower() == "nan":
        return np.nan
    s = str(val).strip().replace("$", "").replace(",", "").strip()
    s_upper = s.upper()
    try:
        if s_upper.endswith("M"):
            return float(s_upper[:-1]) * 1_000_000
        if s_upper.endswith("K"):
            return float(s_upper[:-1]) * 1_000
        return float(s)
    except ValueError:
        return np.nan

df["price"] = df["price"].apply(clean_price)
print(f"Step 4  - Price converted to float  "
      f"(range: ${df['price'].min():,.0f} - ${df['price'].max():,.0f})")


# ── STEP 5: Standardize city names ────────────────────────────────────────────
# Cities have abbreviations and different capitalizations.
# We map every known variant to the canonical full city name.
CITY_MAP = {
    # New York
    "new york":    "New York",
    "ny city":     "New York",
    # Los Angeles
    "los angeles": "Los Angeles",
    "l.a.":        "Los Angeles",
    "la":          "Los Angeles",
    # Chicago
    "chicago":     "Chicago",
    "chicgo":      "Chicago",   # typo fix
    # Houston
    "houston":     "Houston",
    # Phoenix
    "phoenix":     "Phoenix",
    # Miami
    "miami":       "Miami",
    "miamii":      "Miami",     # typo fix
}

def fix_city(val):
    if pd.isna(val):
        return np.nan
    return CITY_MAP.get(str(val).strip().lower(), str(val).strip().title())

df["city"] = df["city"].apply(fix_city)
print(f"Step 5  - Cities standardized: {sorted(df['city'].dropna().unique())}")


# ── STEP 6: Standardize state to 2-letter abbreviation ────────────────────────
# States arrive as full names, abbreviations, or lowercase variants.
# The standard for real estate databases is the 2-letter USPS code.
STATE_MAP = {
    "new york":    "NY", "n.y.":      "NY", "ny": "NY",
    "california":  "CA", "cal":        "CA", "ca": "CA",
    "illinois":    "IL", "ill":        "IL", "il": "IL",
    "texas":       "TX", "tex":        "TX", "tx": "TX",
    "arizona":     "AZ", "ariz":       "AZ", "az": "AZ",
    "florida":     "FL", "fla":        "FL", "fl": "FL",
}

def fix_state(val):
    if pd.isna(val):
        return np.nan
    lowered = str(val).strip().lower()
    return STATE_MAP.get(lowered, str(val).strip().upper())

df["state"] = df["state"].apply(fix_state)
print(f"Step 6  - States standardized: {sorted(df['state'].dropna().unique())}")


# ── STEP 7: Standardize address format ────────────────────────────────────────
# Addresses arrive in lowercase, uppercase, with full street words, and with
# trailing periods. We convert to Title Case and standardize street type words.
STREET_TYPE_MAP = {
    "street": "St",  "avenue":    "Ave", "boulevard": "Blvd",
    "drive":  "Dr",  "lane":      "Ln",  "road":      "Rd",
    "court":  "Ct",  "place":     "Pl",
}

def fix_address(val):
    if pd.isna(val):
        return np.nan
    # Title Case and strip trailing periods
    addr = str(val).strip().rstrip(".").title()
    # Replace full street type words with abbreviations
    for full, abbr in STREET_TYPE_MAP.items():
        # Match whole word only (not inside other words)
        addr = re.sub(rf"\b{full.title()}\b", abbr, addr)
    return addr

df["address"] = df["address"].apply(fix_address)
print("Step 7  - Addresses standardized to Title Case + abbreviations")


# ── STEP 8: Parse listing_date to datetime ────────────────────────────────────
# Dates arrive in three different formats; format='mixed' handles all of them.
df["listing_date"] = pd.to_datetime(
    df["listing_date"], format="mixed", dayfirst=False, errors="coerce"
)
n_nat = df["listing_date"].isna().sum()
print(f"Step 8  - Dates parsed  ({n_nat} unparseable -> NaT)")


# ── STEP 9: Handle missing values ─────────────────────────────────────────────
# Strategy by column:
#   listing_date -> drop the row (can't invent a date)
#   price        -> median (robust to high-end listings)
#   bedrooms     -> median rounded to int
#   bathrooms    -> median
#   sqft         -> median rounded to int
#   property_type -> mode (most common type)
#   city, state  -> mode

before = len(df)
df = df.dropna(subset=["listing_date"])
print(f"Step 9a - Dropped {before - len(df)} rows with missing listing_date")

# Convert numeric columns (they came in as str via dtype=str)
for col in ["price", "bedrooms", "bathrooms", "sqft"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["price"]         = df["price"].fillna(df["price"].median())
df["bedrooms"]      = df["bedrooms"].fillna(df["bedrooms"].median())
df["bathrooms"]     = df["bathrooms"].fillna(df["bathrooms"].median())
df["sqft"]          = df["sqft"].fillna(df["sqft"].median())
df["property_type"] = df["property_type"].fillna(df["property_type"].mode()[0])
df["city"]          = df["city"].fillna(df["city"].mode()[0])
df["state"]         = df["state"].fillna(df["state"].mode()[0])

print(f"Step 9b - Remaining nulls after imputation: {df.isnull().sum().sum()}")


# ── STEP 10: Fix column data types ────────────────────────────────────────────
# bedrooms and sqft should be integers; price rounded to 2 decimals.
df["bedrooms"]  = df["bedrooms"].round().astype(int)
df["sqft"]      = df["sqft"].round().astype(int)
df["bathrooms"] = df["bathrooms"].round(1)
df["price"]     = df["price"].round(2)

print(f"Step 10 - Final dtypes:")
for col, dtype in df.dtypes.items():
    print(f"          {col:<18} {dtype}")


# ── STEP 11: Save outputs ─────────────────────────────────────────────────────
os.makedirs("data", exist_ok=True)
df.to_csv("data/clean_real_estate.csv",   index=False)
df.to_excel("data/clean_real_estate.xlsx", index=False, engine="openpyxl")
print("\nFiles saved:")
print("  [OK] data/clean_real_estate.csv")
print("  [OK] data/clean_real_estate.xlsx")


# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 56)
print("CLEANING SUMMARY")
print("=" * 56)
print(f"  {'Metric':<32} {'Before':>7}  {'After':>7}")
print(f"  {'-'*32} {'-'*7}  {'-'*7}")
print(f"  {'Row count':<32} {original_rows:>7}  {len(df):>7}")
print(f"  {'Total null values':<32} {original_nulls:>7}  {df.isnull().sum().sum():>7}")
print(f"  {'Duplicate rows':<32} {original_dupes:>7}  {df.duplicated().sum():>7}")
print(f"  {'Property type variants':<32} {before_variants:>7}  {df['property_type'].nunique():>7}")
print("=" * 56)
