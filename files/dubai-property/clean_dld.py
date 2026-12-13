"""
Clean the Dubai Land Department sales transactions for 2026.

Input : six CSV exports from dubailand.gov.ae (Open Data > Real Estate Data > Transactions, Sales),
        downloaded in two-month batches because the site can't export a full year at once.
        Files are numbered (1) to (6) in date order.
Output: data/dld_sales_2026_clean.csv  - one row per transaction, typed and labelled
        data/cleaning_log.csv          - every step and the rows it affected
"""
import glob, re
import numpy as np
import pandas as pd

RAW = '../raw/'
log = []
def note(step, rows, detail=''):
    log.append({'step': step, 'rows_after': rows, 'detail': detail})
    print(f'{step:<62} {rows:>8,}  {detail}')

# 1. Load the six batches in order -------------------------------------------------------------
files = sorted(glob.glob(RAW + '*.csv'), key=lambda f: int(re.search(r'\((\d)\)', f).group(1)))
parts = []
for i, f in enumerate(files, 1):
    b = pd.read_csv(f, dtype=str, encoding='utf-8-sig')
    b['batch'] = i
    parts.append(b)
df = pd.concat(parts, ignore_index=True)
note('Loaded 6 batch files', len(df), ', '.join(str(len(p)) for p in parts))

# 2. Types ------------------------------------------------------------------------------------
df['txn_date'] = pd.to_datetime(df['INSTANCE_DATE'], format='%Y-%m-%d %H:%M:%S')
for c in ['TRANS_VALUE', 'ACTUAL_AREA', 'PROCEDURE_AREA', 'PARKING']:
    df[c] = pd.to_numeric(df[c], errors='coerce')

# batches should join end to end with no overlap
bounds = df.groupby('batch').txn_date.agg(['min', 'max'])
overlaps = int((bounds['min'].shift(-1) < bounds['max']).sum())
note('Checked batch date ranges join without overlap', len(df), f'{overlaps} overlaps')

# 3. Duplicates -------------------------------------------------------------------------------
# 26 transaction numbers appear twice; the copies are identical except the "nearest metro/mall"
# columns, so they are the same sale listed twice. Keep the first.
n_dup = int(df.duplicated('TRANSACTION_NUMBER').sum())
df = df.drop_duplicates('TRANSACTION_NUMBER', keep='first')
note('Removed repeated transaction numbers', len(df), f'-{n_dup}')

# 4. Drop columns with no information ------------------------------------------------------------
# USAGE_EN is empty for every row; TOTAL_BUYER / TOTAL_SELLER are 0 for every row;
# MASTER_PROJECT_EN is blank for 99.6% of rows.
df = df.drop(columns=['USAGE_EN', 'TOTAL_BUYER', 'TOTAL_SELLER', 'MASTER_PROJECT_EN', 'GROUP_EN'])
note('Dropped empty columns (usage, buyer/seller counts, master project)', len(df))

# 5. Standardise labels -----------------------------------------------------------------------
# DLD records some areas by community name in capitals (JUMEIRAH VILLAGE CIRCLE) and others by
# their official land-registry name (Madinat Al Mataar). Title-case the capitals so they read the same way.
df['area'] = df['AREA_EN'].str.strip().apply(lambda s: s.title() if s.isupper() else s)
df['area_name_type'] = np.where(df['AREA_EN'].str.isupper(), 'Community name', 'Official land name')

# For the official land names with the most sales, add the name people actually use.
# I matched these from the project names registered in each area (e.g. Azizi Venice -> Dubai South).
known_as = {
    'Madinat Al Mataar': 'Dubai South', 'Al Yelayiss 1': 'DAMAC Islands', 'Al Hebiah Fifth': 'DAMAC Lagoons',
    'Palm Deira': 'Dubai Islands', 'Jabal Ali First': 'Jebel Ali (Sobha Central)', 'Al Khairan First': 'Dubai Creek Harbour',
    'Madinat Hind 4': 'DAMAC Hills 2', 'Hadaeq Sheikh Mohammed Bin Rashid': 'MBR City (District One)',
    'Al Yufrah 1': 'The Valley / Sobha Sanctuary', 'Dubai Investment Park Second': 'DAMAC Riverside / Grand Polo',
    'Wadi Al Safa 5': 'Dubailand (Villanova)', 'Madinat Dubai Almelaheyah': 'Mina Rashid', 'Bukadra': 'Sobha Hartland 2',
    'Al Hebiah First': 'Al Hebiah (Binghatti Skyterraces)', 'Jabal Ali Industrial Second': 'Jebel Ali Industrial 2',
    'Dubai Investment Park First': 'Dubai Investment Park 1', 'Al Satwa': 'Al Satwa / Jumeirah Garden City',
    'Marsa Dubai': 'Dubai Harbour (Marsa Dubai)', 'Al Wasl': 'City Walk (Al Wasl)', 'Al Yelayiss 5': 'The Heights Country Club',
    'Jumeirah First': 'La Mer (Jumeirah 1)', 'Zaabeel Second': 'Zabeel 2 (d3 area)', 'Al Merkadh': 'District One (Al Merkadh)',
    # community names that are better known by another name
    'Burj Khalifa': 'Downtown Dubai', 'Down Town Jabal Ali': 'Downtown Jebel Ali',
}
df['area_known_as'] = df['area'].map(known_as).fillna(df['area'])

df['offplan'] = df['IS_OFFPLAN_EN'].map({'Off-Plan': 'Off-plan', 'Ready': 'Ready'})
df['freehold'] = df['IS_FREE_HOLD_EN']
df['rooms'] = (df['ROOMS_EN'].fillna('Not recorded').str.replace(' B/R', ' bed', regex=False)
               .replace({'PENTHOUSE': 'Penthouse'}))
df['project'] = df['PROJECT_EN'].str.strip()

# Property segment used in the analysis
seg = np.select(
    [df.PROP_SB_TYPE_EN.eq('Flat'), df.PROP_SB_TYPE_EN.eq('Villa'),
     df.PROP_SB_TYPE_EN.isin(['Hotel Apartment', 'Hotel Rooms']), df.PROP_SB_TYPE_EN.isin(['Office', 'Shop', 'Show Rooms', 'Workshop', 'Warehouse', 'Gymnasium']),
     df.PROP_TYPE_EN.eq('Land')],
    ['Apartment', 'Villa / townhouse', 'Hotel apartment / room', 'Office / retail', 'Land'], 'Other building')
df['segment'] = seg
note('Standardised area, rooms, off-plan and property segment labels', len(df))

# 6. Price per square metre / foot ---------------------------------------------------------------
df = df.rename(columns={'TRANSACTION_NUMBER': 'txn_id', 'TRANS_VALUE': 'value_aed', 'ACTUAL_AREA': 'size_sqm',
                        'PROCEDURE_EN': 'procedure', 'PROP_TYPE_EN': 'prop_type', 'PROP_SB_TYPE_EN': 'sub_type', 'PARKING': 'parking'})
df['price_per_sqm'] = df['value_aed'] / df['size_sqm']
df['price_per_sqft'] = df['price_per_sqm'] / 10.7639

# 7. Flag rows that shouldn't be used for price statistics -----------------------------------------
# Kept in the market totals (they are real registrations), but excluded from price comparisons.
df['price_sample'] = df['segment'].isin(['Apartment', 'Villa / townhouse'])
reason = pd.Series('', index=df.index)
reason[df.price_sample & (df.value_aed < 100_000)] = 'Value under AED 100k (likely a share or fee, not a full unit)'
reason[df.price_sample & (reason == '') & (df.size_sqm < 20)] = 'Size under 20 sqm'
reason[df.price_sample & (reason == '') & ((df.price_per_sqm < 2_500) | (df.price_per_sqm > 100_000))] = 'Price per sqm outside AED 2,500-100,000'
df['excluded_reason'] = reason
df.loc[reason != '', 'price_sample'] = False
for r, n in reason[reason != ''].value_counts().items():
    note(f'Flagged for price stats: {r}', len(df), f'{n:,} rows')
note('Rows usable for price statistics (apartments and villas)', int(df.price_sample.sum()))

df['month'] = df['txn_date'].dt.to_period('M').astype(str)
df['full_month'] = df['month'] < '2026-12'     # December is partial (data to 11 Dec)

cols = ['txn_id', 'txn_date', 'month', 'full_month', 'procedure', 'offplan', 'freehold', 'segment', 'prop_type', 'sub_type',
        'rooms', 'area', 'area_known_as', 'area_name_type', 'project', 'value_aed', 'size_sqm', 'price_per_sqm', 'price_per_sqft',
        'parking', 'NEAREST_METRO_EN', 'NEAREST_MALL_EN', 'NEAREST_LANDMARK_EN', 'price_sample', 'excluded_reason', 'batch']
out = df[cols].rename(columns={'NEAREST_METRO_EN': 'nearest_metro', 'NEAREST_MALL_EN': 'nearest_mall', 'NEAREST_LANDMARK_EN': 'nearest_landmark'})
out.to_csv('data/dld_sales_2026_clean.csv', index=False, float_format='%.2f')
pd.DataFrame(log).to_csv('data/cleaning_log.csv', index=False)
print('saved', out.shape)
