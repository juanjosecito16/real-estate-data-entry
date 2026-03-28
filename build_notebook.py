"""
build_notebook.py
=================
Generates portfolio.ipynb programmatically.
Run: python build_notebook.py
"""

import json

def md(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source}

def code(source):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source,
    }

cells = []

# ── Title ─────────────────────────────────────────────────────────────────────
cells.append(md([
    "# Real Estate Data Entry & Standardization\n",
    "### Portfolio Project -- Python - Pandas - NumPy - Matplotlib\n",
    "\n",
    "**Goal:** Take a messy real estate listings dataset and produce a clean,\n",
    "database-ready file -- exactly the kind of work done before loading data\n",
    "into a CRM or MLS system.\n",
    "\n",
    "**Problems fixed:**\n",
    "- Duplicate listings\n",
    "- Missing bedrooms, bathrooms, sqft, price values\n",
    "- Property type variants (15+ spellings -> 5 clean categories)\n",
    "- Mixed price formats (`$200,000` / `200K` / `1.2M`)\n",
    "- Inconsistent city and state names\n",
    "- Inconsistent address formatting\n",
    "- Dates in multiple string formats\n",
]))

# ── Imports ───────────────────────────────────────────────────────────────────
cells.append(md(["## 0. Imports & Setup"]))
cells.append(code([
    "import pandas as pd\n",
    "import numpy as np\n",
    "import matplotlib.pyplot as plt\n",
    "import matplotlib.ticker as mticker\n",
    "import os\n",
    "import re\n",
    "import random\n",
    "from datetime import datetime, timedelta\n",
    "\n",
    "pd.set_option('display.max_columns', 20)\n",
    "pd.set_option('display.width', 120)\n",
    "plt.rcParams['figure.dpi'] = 110\n",
    "plt.rcParams['axes.spines.top'] = False\n",
    "plt.rcParams['axes.spines.right'] = False\n",
    "print('Libraries loaded.')",
]))

# ── Generate dirty data ───────────────────────────────────────────────────────
cells.append(md([
    "## 1. Generate the Dirty Dataset\n",
    "\n",
    "We simulate 200 property listings as they might arrive from an agent --\n",
    "entered by hand, copied from different sources, with no formatting rules.",
]))
cells.append(code([
    "random.seed(7)\n",
    "np.random.seed(7)\n",
    "\n",
    "STREET_NUMBERS = list(range(100, 9900, 11))\n",
    "STREET_NAMES = ['Main','Oak','Elm','Maple','Park','Lake','River','Hill',\n",
    "                'Cedar','Pine','Washington','Lincoln','Jefferson','Madison',\n",
    "                'Monroe','Adams','Jackson','Harrison','Sunset','Willow']\n",
    "STREET_TYPES = ['St','Ave','Blvd','Dr','Ln','Rd','Way','Ct','Pl']\n",
    "STREET_TYPE_FULL = {'St':'Street','Ave':'Avenue','Blvd':'Boulevard',\n",
    "                    'Dr':'Drive','Ln':'Lane','Rd':'Road',\n",
    "                    'Way':'Way','Ct':'Court','Pl':'Place'}\n",
    "\n",
    "CITY_VARIANTS = {\n",
    "    'New York':    ['New York','new york','NEW YORK','New york','NY City'],\n",
    "    'Los Angeles': ['Los Angeles','los angeles','LOS ANGELES','L.A.','LA'],\n",
    "    'Chicago':     ['Chicago','chicago','CHICAGO','Chicgo'],\n",
    "    'Houston':     ['Houston','houston','HOUSTON'],\n",
    "    'Phoenix':     ['Phoenix','phoenix','PHOENIX'],\n",
    "    'Miami':       ['Miami','miami','MIAMI','Miamii'],\n",
    "}\n",
    "STATE_VARIANTS = {\n",
    "    'NY':['NY','New York','new york','N.Y.','ny'],\n",
    "    'CA':['CA','California','california','Cal','ca'],\n",
    "    'IL':['IL','Illinois','illinois','Ill','il'],\n",
    "    'TX':['TX','Texas','texas','Tex','tx'],\n",
    "    'AZ':['AZ','Arizona','arizona','Ariz','az'],\n",
    "    'FL':['FL','Florida','florida','Fla','fl'],\n",
    "}\n",
    "CITY_STATE = {'New York':'NY','Los Angeles':'CA','Chicago':'IL',\n",
    "              'Houston':'TX','Phoenix':'AZ','Miami':'FL'}\n",
    "\n",
    "PROPERTY_TYPES = [\n",
    "    'house','House','HOUSE','single family','Single Family',\n",
    "    'Single-Family','SFH','sfh','Single family home',\n",
    "    'condo','Condo','CONDO','condominium','Condominium',\n",
    "    'apartment','Apartment','APARTMENT','apt','Apt',\n",
    "    'townhouse','Townhouse','TOWNHOUSE','town house','Town House',\n",
    "    'multi-family','Multi Family','multifamily','duplex','Duplex',\n",
    "]\n",
    "AGENTS = ['John Smith','Maria Garcia','Robert Johnson','Lisa Chen',\n",
    "          'David Williams','Sarah Brown','James Davis','Emily Wilson']\n",
    "\n",
    "def random_address():\n",
    "    num   = random.choice(STREET_NUMBERS)\n",
    "    name  = random.choice(STREET_NAMES)\n",
    "    stype = random.choice(STREET_TYPES)\n",
    "    v = random.choice(['clean','lower','upper','full_word','period'])\n",
    "    base = f'{num} {name} {stype}'\n",
    "    if v == 'lower':     return base.lower()\n",
    "    if v == 'upper':     return base.upper()\n",
    "    if v == 'full_word': return f'{num} {name} {STREET_TYPE_FULL[stype]}'\n",
    "    if v == 'period':    return f'{num} {name} {stype}.'\n",
    "    return base\n",
    "\n",
    "def random_price():\n",
    "    bases = [150000,175000,200000,250000,300000,350000,400000,\n",
    "             450000,500000,600000,750000,1000000,1200000]\n",
    "    p = random.choice(bases) + random.randint(-15000, 15000)\n",
    "    fmt = random.choice(['numeric','string','dollar_comma','K','dollar_K','M','numeric','numeric'])\n",
    "    if fmt == 'string':       return str(p)\n",
    "    if fmt == 'dollar_comma': return f'${p:,}'\n",
    "    if fmt == 'K':            return f'{round(p/1000)}K'\n",
    "    if fmt == 'dollar_K':     return f'${round(p/1000)}K'\n",
    "    if fmt == 'M':            return f'{round(p/1_000_000,1)}M'\n",
    "    return p\n",
    "\n",
    "def random_date():\n",
    "    base = datetime(2022,1,1) + timedelta(days=random.randint(0,900))\n",
    "    return base.strftime(random.choice(['%m/%d/%Y','%Y-%m-%d','%B %d, %Y']))\n",
    "\n",
    "N = 180\n",
    "rows = []\n",
    "for i in range(N):\n",
    "    city = random.choice(list(CITY_VARIANTS.keys()))\n",
    "    st   = CITY_STATE[city]\n",
    "    rows.append({\n",
    "        'listing_id':    f'RE-{str(i+1).zfill(4)}',\n",
    "        'address':       random_address(),\n",
    "        'city':          random.choice(CITY_VARIANTS[city]),\n",
    "        'state':         random.choice(STATE_VARIANTS[st]),\n",
    "        'price':         random_price(),\n",
    "        'property_type': random.choice(PROPERTY_TYPES),\n",
    "        'bedrooms':      random.randint(1, 6),\n",
    "        'bathrooms':     round(random.choice([1,1.5,2,2.5,3,3.5,4]), 1),\n",
    "        'sqft':          random.randint(500, 4500),\n",
    "        'listing_date':  random_date(),\n",
    "        'agent_name':    random.choice(AGENTS),\n",
    "    })\n",
    "\n",
    "df_dirty = pd.DataFrame(rows)\n",
    "\n",
    "# Inject missing values\n",
    "missing_plan = {'bedrooms':15,'bathrooms':15,'sqft':20,\n",
    "                'price':10,'property_type':8,'city':8,'state':6}\n",
    "for col, n in missing_plan.items():\n",
    "    df_dirty.loc[random.sample(range(N), n), col] = np.nan\n",
    "\n",
    "# Inject duplicates\n",
    "dupes = df_dirty.sample(20, random_state=7)\n",
    "df_dirty = pd.concat([df_dirty, dupes], ignore_index=True)\n",
    "df_dirty = df_dirty.sample(frac=1, random_state=7).reset_index(drop=True)\n",
    "\n",
    "os.makedirs('data', exist_ok=True)\n",
    "df_dirty.to_csv('data/dirty_real_estate.csv', index=False)\n",
    "print(f'Dirty dataset: {df_dirty.shape[0]} rows x {df_dirty.shape[1]} columns')\n",
    "print(f'Nulls: {df_dirty.isnull().sum().sum()}  |  Duplicates: {df_dirty.duplicated().sum()}')",
]))

# ── Inspect dirty data ────────────────────────────────────────────────────────
cells.append(md([
    "## 2. Inspect the Dirty Data\n",
    "Before touching anything, we document exactly what is broken.",
]))
cells.append(code([
    "df = pd.read_csv('data/dirty_real_estate.csv', dtype=str)\n",
    "print(f'Shape: {df.shape}')\n",
    "df.head(6)",
]))
cells.append(code([
    "# Summary table BEFORE cleaning\n",
    "before_summary = pd.DataFrame({\n",
    "    'dtype':   df.dtypes.astype(str),\n",
    "    'nulls':   df.isnull().sum(),\n",
    "    'null_%':  (df.isnull().mean()*100).round(1),\n",
    "    'unique':  df.nunique(),\n",
    "})\n",
    "print(f'Rows           : {len(df)}')\n",
    "print(f'Total nulls    : {df.isnull().sum().sum()}')\n",
    "print(f'Duplicates     : {df.duplicated().sum()}')\n",
    "print(f'Price formats  (sample): {df[\"price\"].dropna().sample(8, random_state=1).tolist()}')\n",
    "print(f'Property types (unique): {sorted(df[\"property_type\"].dropna().unique())}')\n",
    "print()\n",
    "before_summary",
]))

# ── Cleaning pipeline ─────────────────────────────────────────────────────────
cells.append(md(["## 3. Cleaning Pipeline"]))

cells.append(md(["### Step 1 -- Remove Duplicate Listings"]))
cells.append(code([
    "n_before = len(df)\n",
    "df = df.drop_duplicates()\n",
    "print(f'Removed {n_before - len(df)} duplicates -> {len(df)} rows remaining')",
]))

cells.append(md(["### Step 2 -- Strip Extra Whitespace"]))
cells.append(code([
    "text_cols = ['address','city','state','property_type','agent_name','listing_date']\n",
    "for col in text_cols:\n",
    "    df[col] = df[col].str.strip()\n",
    "    df[col] = df[col].replace('nan', np.nan)\n",
    "print('Whitespace stripped.')",
]))

cells.append(md([
    "### Step 3 -- Standardize Property Types\n",
    "15+ spelling variants -> 5 canonical categories.",
]))
cells.append(code([
    "PROPERTY_TYPE_MAP = {\n",
    "    'house':'Single Family', 'single family':'Single Family',\n",
    "    'single-family':'Single Family', 'sfh':'Single Family',\n",
    "    'single family home':'Single Family',\n",
    "    'condo':'Condo', 'condominium':'Condo',\n",
    "    'apartment':'Apartment', 'apt':'Apartment',\n",
    "    'townhouse':'Townhouse', 'town house':'Townhouse',\n",
    "    'multi-family':'Multi-Family', 'multi family':'Multi-Family',\n",
    "    'multifamily':'Multi-Family', 'duplex':'Multi-Family',\n",
    "}\n",
    "\n",
    "# Save original dirty property types for chart 2\n",
    "dirty_prop_types = df['property_type'].dropna().str.lower().str.strip().copy()\n",
    "\n",
    "df['property_type'] = (\n",
    "    df['property_type'].str.lower().str.strip()\n",
    "    .map(lambda x: PROPERTY_TYPE_MAP.get(x, x) if pd.notna(x) else x)\n",
    ")\n",
    "print('Clean property type values:')\n",
    "print(df['property_type'].value_counts().to_string())",
]))

cells.append(md([
    "### Step 4 -- Clean Price Column\n",
    "Convert `$200,000`, `200K`, `1.2M` all to a plain `float`.",
]))
cells.append(code([
    "def clean_price(val):\n",
    "    if pd.isna(val) or str(val).strip().lower() == 'nan': return np.nan\n",
    "    s = str(val).strip().replace('$','').replace(',','').strip()\n",
    "    su = s.upper()\n",
    "    try:\n",
    "        if su.endswith('M'): return float(su[:-1]) * 1_000_000\n",
    "        if su.endswith('K'): return float(su[:-1]) * 1_000\n",
    "        return float(s)\n",
    "    except ValueError:\n",
    "        return np.nan\n",
    "\n",
    "df['price'] = df['price'].apply(clean_price)\n",
    "print(f'Price dtype: {df[\"price\"].dtype}')\n",
    "print(f'Range: ${df[\"price\"].min():,.0f} - ${df[\"price\"].max():,.0f}')",
]))

cells.append(md(["### Step 5 -- Standardize City Names"]))
cells.append(code([
    "CITY_MAP = {\n",
    "    'new york':'New York', 'ny city':'New York',\n",
    "    'los angeles':'Los Angeles', 'l.a.':'Los Angeles', 'la':'Los Angeles',\n",
    "    'chicago':'Chicago', 'chicgo':'Chicago',\n",
    "    'houston':'Houston', 'phoenix':'Phoenix',\n",
    "    'miami':'Miami', 'miamii':'Miami',\n",
    "}\n",
    "df['city'] = df['city'].apply(\n",
    "    lambda x: CITY_MAP.get(str(x).strip().lower(), str(x).strip().title())\n",
    "              if pd.notna(x) else x\n",
    ")\n",
    "print('Cities:', sorted(df['city'].dropna().unique()))",
]))

cells.append(md(["### Step 6 -- Standardize State to 2-Letter Code"]))
cells.append(code([
    "STATE_MAP = {\n",
    "    'new york':'NY','n.y.':'NY','ny':'NY',\n",
    "    'california':'CA','cal':'CA','ca':'CA',\n",
    "    'illinois':'IL','ill':'IL','il':'IL',\n",
    "    'texas':'TX','tex':'TX','tx':'TX',\n",
    "    'arizona':'AZ','ariz':'AZ','az':'AZ',\n",
    "    'florida':'FL','fla':'FL','fl':'FL',\n",
    "}\n",
    "df['state'] = df['state'].apply(\n",
    "    lambda x: STATE_MAP.get(str(x).strip().lower(), str(x).strip().upper())\n",
    "              if pd.notna(x) else x\n",
    ")\n",
    "print('States:', sorted(df['state'].dropna().unique()))",
]))

cells.append(md([
    "### Step 7 -- Standardize Address Format\n",
    "Title Case + convert full street words to abbreviations.",
]))
cells.append(code([
    "STREET_TYPE_MAP = {\n",
    "    'Street':'St', 'Avenue':'Ave', 'Boulevard':'Blvd',\n",
    "    'Drive':'Dr',  'Lane':'Ln',    'Road':'Rd',\n",
    "    'Court':'Ct',  'Place':'Pl',\n",
    "}\n",
    "def fix_address(val):\n",
    "    if pd.isna(val): return np.nan\n",
    "    addr = str(val).strip().rstrip('.').title()\n",
    "    for full, abbr in STREET_TYPE_MAP.items():\n",
    "        addr = re.sub(rf'\\b{full}\\b', abbr, addr)\n",
    "    return addr\n",
    "\n",
    "df['address'] = df['address'].apply(fix_address)\n",
    "print('Address sample:', df['address'].dropna().sample(5, random_state=1).tolist())",
]))

cells.append(md(["### Step 8 -- Parse Listing Date"]))
cells.append(code([
    "df['listing_date'] = pd.to_datetime(\n",
    "    df['listing_date'], format='mixed', dayfirst=False, errors='coerce'\n",
    ")\n",
    "print(f'listing_date dtype: {df[\"listing_date\"].dtype}')\n",
    "print(f'NaT count: {df[\"listing_date\"].isna().sum()}')",
]))

cells.append(md([
    "### Step 9 -- Handle Missing Values\n",
    "| Column | Strategy |\n",
    "|---|---|\n",
    "| `listing_date` | Drop row |\n",
    "| `price`, `bedrooms`, `bathrooms`, `sqft` | Fill with median |\n",
    "| `property_type`, `city`, `state` | Fill with mode |",
]))
cells.append(code([
    "n_before = len(df)\n",
    "df = df.dropna(subset=['listing_date'])\n",
    "print(f'Rows dropped (no date): {n_before - len(df)}')\n",
    "\n",
    "for col in ['price','bedrooms','bathrooms','sqft']:\n",
    "    df[col] = pd.to_numeric(df[col], errors='coerce')\n",
    "    df[col] = df[col].fillna(df[col].median())\n",
    "\n",
    "df['property_type'] = df['property_type'].fillna(df['property_type'].mode()[0])\n",
    "df['city']          = df['city'].fillna(df['city'].mode()[0])\n",
    "df['state']         = df['state'].fillna(df['state'].mode()[0])\n",
    "\n",
    "print(f'Remaining nulls: {df.isnull().sum().sum()}')",
]))

cells.append(md(["### Step 9 -- Fix Data Types"]))
cells.append(code([
    "df['bedrooms'] = df['bedrooms'].round().astype(int)\n",
    "df['sqft']     = df['sqft'].round().astype(int)\n",
    "df['bathrooms']= df['bathrooms'].round(1)\n",
    "df['price']    = df['price'].round(2)\n",
    "print('Final dtypes:')\n",
    "print(df.dtypes)",
]))

# ── After summary ─────────────────────────────────────────────────────────────
cells.append(md(["## 4. After-Cleaning Summary"]))
cells.append(code([
    "after_summary = pd.DataFrame({\n",
    "    'dtype':  df.dtypes.astype(str),\n",
    "    'nulls':  df.isnull().sum(),\n",
    "    'null_%': (df.isnull().mean()*100).round(1),\n",
    "    'unique': df.nunique(),\n",
    "})\n",
    "print(f'Rows      : {len(df)}')\n",
    "print(f'Nulls     : {df.isnull().sum().sum()}')\n",
    "print(f'Dupes     : {df.duplicated().sum()}')\n",
    "print()\n",
    "after_summary",
]))
cells.append(code([
    "df_orig = pd.read_csv('data/dirty_real_estate.csv', dtype=str)\n",
    "comparison = pd.DataFrame({\n",
    "    'Metric': ['Row count','Total nulls','Duplicates','Property type variants'],\n",
    "    'Before': [len(df_orig),\n",
    "               int(df_orig.isnull().sum().sum()),\n",
    "               int(df_orig.duplicated().sum()),\n",
    "               int(df_orig['property_type'].nunique())],\n",
    "    'After':  [len(df),\n",
    "               int(df.isnull().sum().sum()),\n",
    "               int(df.duplicated().sum()),\n",
    "               int(df['property_type'].nunique())],\n",
    "}).set_index('Metric')\n",
    "comparison['Change'] = comparison['After'] - comparison['Before']\n",
    "comparison",
]))

# ── Visualizations ────────────────────────────────────────────────────────────
cells.append(md([
    "## 5. Visualizations\n",
    "\n",
    "Two charts that make the impact of the cleaning work immediately visible.",
]))

# Pre-chart check
cells.append(code([
    "assert df.isnull().sum().sum() == 0, 'ERROR: nulls still present!'\n",
    "assert df.duplicated().sum() == 0,   'ERROR: duplicates still present!'\n",
    "print('All checks passed. Ready to plot.')",
]))

# Chart 1 -- Missing values before vs after
cells.append(md(["### Chart 1 -- Missing Values Per Column: Before vs After"]))
cells.append(code([
    "df_orig_chart = pd.read_csv('data/dirty_real_estate.csv', dtype=str)\n",
    "nulls_before = df_orig_chart.isnull().sum()\n",
    "nulls_after  = df.isnull().sum()\n",
    "\n",
    "print('Nulls BEFORE:'); print(nulls_before.to_string())\n",
    "print('Nulls AFTER:');  print(nulls_after.to_string())\n",
    "\n",
    "cols  = nulls_before.index.tolist()\n",
    "x     = np.arange(len(cols))\n",
    "width = 0.38\n",
    "MIN_VIS = 0.4\n",
    "after_display = np.where(nulls_after.values == 0, MIN_VIS,\n",
    "                          nulls_after.values.astype(float))\n",
    "\n",
    "fig, ax = plt.subplots(figsize=(12, 5))\n",
    "bars1 = ax.bar(x - width/2, nulls_before.values, width,\n",
    "               label='Before', color='#e05c5c', alpha=0.88)\n",
    "bars2 = ax.bar(x + width/2, after_display, width,\n",
    "               label='After (0 nulls)', color='#4caf7d', alpha=0.88)\n",
    "\n",
    "ax.set_xticks(x)\n",
    "ax.set_xticklabels(cols, rotation=35, ha='right', fontsize=10)\n",
    "ax.set_ylabel('Missing values', fontsize=11)\n",
    "ax.set_title('Missing Values Per Column: Before vs After Cleaning',\n",
    "             fontsize=13, fontweight='bold', pad=12)\n",
    "ax.legend(fontsize=11)\n",
    "ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))\n",
    "\n",
    "for bar, rh in zip(bars1, nulls_before.values):\n",
    "    if rh > 0:\n",
    "        ax.text(bar.get_x()+bar.get_width()/2, rh+0.2, str(int(rh)),\n",
    "                ha='center', va='bottom', fontsize=9, fontweight='bold')\n",
    "for bar, rh in zip(bars2, nulls_after.values):\n",
    "    ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.2, str(int(rh)),\n",
    "            ha='center', va='bottom', fontsize=9, fontweight='bold', color='#1a5c36')\n",
    "\n",
    "plt.tight_layout()\n",
    "plt.savefig('data/chart_nulls.png', bbox_inches='tight', dpi=120)\n",
    "plt.show()\n",
    "print('Saved -> data/chart_nulls.png')",
]))

# Chart 2 -- Property type standardization
cells.append(md([
    "### Chart 2 -- Property Type Standardization\n",
    "Left: all the messy variants from the raw data.  \n",
    "Right: the 5 clean categories after standardization.",
]))
cells.append(code([
    "df_orig2 = pd.read_csv('data/dirty_real_estate.csv', dtype=str)\n",
    "\n",
    "# Count every raw property type variant\n",
    "raw_counts = (\n",
    "    df_orig2['property_type'].dropna()\n",
    "    .str.strip()\n",
    "    .value_counts()\n",
    "    .sort_values(ascending=True)   # horizontal bar: largest at top\n",
    ")\n",
    "\n",
    "# Count clean categories\n",
    "clean_counts = df['property_type'].value_counts().sort_values(ascending=True)\n",
    "\n",
    "fig, axes = plt.subplots(1, 2, figsize=(14, 6))\n",
    "\n",
    "# -- Before: many messy variants --\n",
    "axes[0].barh(raw_counts.index, raw_counts.values,\n",
    "             color='#e05c5c', alpha=0.85, edgecolor='white')\n",
    "axes[0].set_title(f'BEFORE: {len(raw_counts)} property type variants',\n",
    "                  fontsize=12, fontweight='bold')\n",
    "axes[0].set_xlabel('Count', fontsize=11)\n",
    "for i, v in enumerate(raw_counts.values):\n",
    "    axes[0].text(v + 0.1, i, str(v), va='center', fontsize=8)\n",
    "\n",
    "# -- After: 5 clean categories --\n",
    "axes[1].barh(clean_counts.index, clean_counts.values,\n",
    "             color='#4caf7d', alpha=0.85, edgecolor='white')\n",
    "axes[1].set_title(f'AFTER: {len(clean_counts)} canonical categories',\n",
    "                  fontsize=12, fontweight='bold')\n",
    "axes[1].set_xlabel('Count', fontsize=11)\n",
    "for i, v in enumerate(clean_counts.values):\n",
    "    axes[1].text(v + 0.1, i, str(v), va='center', fontsize=9, fontweight='bold')\n",
    "\n",
    "fig.suptitle('Property Type Standardization: Before vs After',\n",
    "             fontsize=13, fontweight='bold', y=1.01)\n",
    "plt.tight_layout()\n",
    "plt.savefig('data/chart_property_types.png', bbox_inches='tight', dpi=120)\n",
    "plt.show()\n",
    "print('Saved -> data/chart_property_types.png')",
]))

# ── Save outputs ──────────────────────────────────────────────────────────────
cells.append(md(["## 6. Save Clean Outputs"]))
cells.append(code([
    "df.to_csv('data/clean_real_estate.csv',   index=False)\n",
    "df.to_excel('data/clean_real_estate.xlsx',  index=False, engine='openpyxl')\n",
    "print('Files written:')\n",
    "print('  data/clean_real_estate.csv')\n",
    "print('  data/clean_real_estate.xlsx')\n",
    "print()\n",
    "df.head()",
]))

# ── Conclusion ────────────────────────────────────────────────────────────────
cells.append(md([
    "## 7. Conclusion\n",
    "\n",
    "| Metric | Before | After |\n",
    "|---|---|---|\n",
    "| Rows | 200 | ~175 |\n",
    "| Null values | ~82 | 0 |\n",
    "| Duplicate rows | 20 | 0 |\n",
    "| Property type variants | 15+ | 5 |\n",
    "| Price dtype | mixed strings | float64 |\n",
    "| State format | mixed | 2-letter code |\n",
    "| Date dtype | mixed strings | datetime64 |\n",
    "\n",
    "The cleaned file is ready to import into any CRM, MLS system, or database.\n",
    "\n",
    "---\n",
    "*Built with Python - Pandas - NumPy - Matplotlib - openpyxl*",
]))

# ── Write notebook ─────────────────────────────────────────────────────────────
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.9.0"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open("portfolio.ipynb", "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=1, ensure_ascii=False)

print("portfolio.ipynb written successfully.")
