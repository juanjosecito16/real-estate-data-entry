"""
generate_dirty_data.py
======================
Creates a messy real estate listings dataset (200 rows).
Run this script once before clean_data.py or the notebook.

Problems baked in:
  - Inconsistent address formats (lowercase, uppercase, full street words)
  - Mixed price formats ($200,000 / 200000 / "200K" / "1.2M")
  - Property type variants (house/House/HOUSE/single family/SFH)
  - Missing bedrooms, bathrooms, sqft, price, city, state values
  - Duplicate listings
  - Inconsistent city names (new york / NEW YORK / NY City)
  - Inconsistent state names (NY / New York / N.Y. / ny)
"""

import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

random.seed(7)
np.random.seed(7)

# ── Data pools ─────────────────────────────────────────────────────────────────

STREET_NUMBERS = list(range(100, 9900, 11))

STREET_NAMES = [
    "Main", "Oak", "Elm", "Maple", "Park", "Lake", "River", "Hill",
    "Cedar", "Pine", "Washington", "Lincoln", "Jefferson", "Madison",
    "Monroe", "Adams", "Jackson", "Harrison", "Sunset", "Willow",
]

STREET_TYPES = ["St", "Ave", "Blvd", "Dr", "Ln", "Rd", "Way", "Ct", "Pl"]

STREET_TYPE_FULL = {
    "St": "Street", "Ave": "Avenue", "Blvd": "Boulevard",
    "Dr": "Drive",  "Ln": "Lane",   "Rd": "Road",
    "Way": "Way",   "Ct": "Court",  "Pl": "Place",
}

# Each city has several messy variants
CITY_VARIANTS = {
    "New York":    ["New York", "new york", "NEW YORK", "New york", "NY City"],
    "Los Angeles": ["Los Angeles", "los angeles", "LOS ANGELES", "L.A.", "LA"],
    "Chicago":     ["Chicago", "chicago", "CHICAGO", "Chicgo"],
    "Houston":     ["Houston", "houston", "HOUSTON"],
    "Phoenix":     ["Phoenix", "phoenix", "PHOENIX"],
    "Miami":       ["Miami", "miami", "MIAMI", "Miamii"],
}

# Each state has several messy variants
STATE_VARIANTS = {
    "NY": ["NY", "New York", "new york", "N.Y.", "ny"],
    "CA": ["CA", "California", "california", "Cal", "ca"],
    "IL": ["IL", "Illinois", "illinois", "Ill", "il"],
    "TX": ["TX", "Texas", "texas", "Tex", "tx"],
    "AZ": ["AZ", "Arizona", "arizona", "Ariz", "az"],
    "FL": ["FL", "Florida", "florida", "Fla", "fl"],
}

# Which state belongs to which city
CITY_STATE = {
    "New York": "NY", "Los Angeles": "CA", "Chicago": "IL",
    "Houston": "TX",  "Phoenix": "AZ",    "Miami": "FL",
}

# Property type messy variants
PROPERTY_TYPES = [
    # Single Family
    "house", "House", "HOUSE", "single family", "Single Family",
    "Single-Family", "SFH", "sfh", "Single family home",
    # Condo
    "condo", "Condo", "CONDO", "condominium", "Condominium",
    # Apartment
    "apartment", "Apartment", "APARTMENT", "apt", "Apt",
    # Townhouse
    "townhouse", "Townhouse", "TOWNHOUSE", "town house", "Town House",
    # Multi-Family
    "multi-family", "Multi Family", "multifamily", "duplex", "Duplex",
]

AGENT_NAMES = [
    "John Smith", "Maria Garcia", "Robert Johnson", "Lisa Chen",
    "David Williams", "Sarah Brown", "James Davis", "Emily Wilson",
    "Michael Martinez", "Jessica Taylor",
]


def random_address():
    """Return an address in one of five messy formats."""
    num  = random.choice(STREET_NUMBERS)
    name = random.choice(STREET_NAMES)
    stype = random.choice(STREET_TYPES)
    variant = random.choice(["clean", "lower", "upper", "full_word", "period"])
    base = f"{num} {name} {stype}"
    if variant == "lower":
        return base.lower()
    if variant == "upper":
        return base.upper()
    if variant == "full_word":
        return f"{num} {name} {STREET_TYPE_FULL[stype]}"
    if variant == "period":
        return f"{num} {name} {stype}."
    return base   # clean


def random_price():
    """Return a price in one of several messy formats."""
    bases = [
        150000, 175000, 200000, 225000, 250000, 275000, 300000, 325000,
        350000, 400000, 450000, 500000, 600000, 750000, 1000000, 1200000,
    ]
    price = random.choice(bases) + random.randint(-15000, 15000)
    fmt = random.choice(["numeric", "string", "dollar_comma", "K", "dollar_K",
                          "M", "numeric", "numeric"])  # numeric weighted heavier
    if fmt == "string":
        return str(price)
    if fmt == "dollar_comma":
        return f"${price:,}"
    if fmt == "K":
        return f"{round(price / 1000)}K"
    if fmt == "dollar_K":
        return f"${round(price / 1000)}K"
    if fmt == "M":
        return f"{round(price / 1_000_000, 1)}M"
    return price   # plain numeric


def random_date():
    """Return a listing date string in one of three formats."""
    base = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 900))
    fmt = random.choice(["%m/%d/%Y", "%Y-%m-%d", "%B %d, %Y"])
    return base.strftime(fmt)


# ── Build base rows ────────────────────────────────────────────────────────────

N = 180
rows = []
for i in range(N):
    city = random.choice(list(CITY_VARIANTS.keys()))
    state_key = CITY_STATE[city]
    rows.append({
        "listing_id":    f"RE-{str(i + 1).zfill(4)}",
        "address":       random_address(),
        "city":          random.choice(CITY_VARIANTS[city]),
        "state":         random.choice(STATE_VARIANTS[state_key]),
        "price":         random_price(),
        "property_type": random.choice(PROPERTY_TYPES),
        "bedrooms":      random.randint(1, 6),
        "bathrooms":     round(random.choice([1, 1.5, 2, 2.5, 3, 3.5, 4]), 1),
        "sqft":          random.randint(500, 4500),
        "listing_date":  random_date(),
        "agent_name":    random.choice(AGENT_NAMES),
    })

df = pd.DataFrame(rows)

# ── Inject missing values ──────────────────────────────────────────────────────
missing_plan = {
    "bedrooms":      15,
    "bathrooms":     15,
    "sqft":          20,
    "price":         10,
    "property_type":  8,
    "city":           8,
    "state":          6,
}
for col, n in missing_plan.items():
    idxs = random.sample(range(N), n)
    df.loc[idxs, col] = np.nan

# ── Inject duplicates (20 rows) ────────────────────────────────────────────────
dupes = df.sample(20, random_state=7)
df = pd.concat([df, dupes], ignore_index=True)
df = df.sample(frac=1, random_state=7).reset_index(drop=True)

# ── Save ──────────────────────────────────────────────────────────────────────
os.makedirs("data", exist_ok=True)
df.to_csv("data/dirty_real_estate.csv", index=False)

print("=" * 52)
print("Dirty dataset saved -> data/dirty_real_estate.csv")
print(f"  Rows       : {len(df)}")
print(f"  Columns    : {df.shape[1]}")
print(f"  Nulls      : {df.isnull().sum().sum()}")
print(f"  Duplicates : {df.duplicated().sum()}")
print("=" * 52)
