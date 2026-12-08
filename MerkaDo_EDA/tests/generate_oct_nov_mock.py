"""Generate a realistic Sta. Mesa sari-sari store Oct-Nov 2026 dataset (₱45k–₱55k / 2 months).

Combines the 175 partner-store catalog items (data/store_products.csv) with 73 synthesized
everyday Sta. Mesa sari-sari staples (3-in-1 coffee, softdrinks, instant noodles, eggs, rice,
sardines, seasoning sachets, biscuits/snacks, toiletries/laundry sachets, e-load) into:
  1. data/synthetic_sarisari_catalog.csv           (248 SKUs, tagged by Source)
  2. data/synthetic_partner_store_oct_nov_2026.csv (Oct 1 - Nov 30, 2026 sales log)

Realism features:
  - ~₱45k–₱55k 2-month revenue (~₱800–₱900/day, ~28–38 transactions/day, ~₱25–₱30 avg basket)
  - Daypart demand shifts (morning coffee/pandesal/eggs, midday drinks/ulam, afternoon merienda,
    evening noodles/cooking/laundry)
  - Weekend + kinsenas/katapusan payday surges; wetter Oct (habagat) vs. drier Nov + late-Nov holiday prep
  - 2 closed days (Oct 18 maintenance, Nov 1 Undas) and 1 unlogged day (Nov 11)
  - Natural Filipino sari-sari & kitchen pairings (coffee + pandesal/crackers, pancit canton + egg,
    soy sauce + vinegar, detergent + fabcon, shampoo + soap, softdrinks + chips, hotdog + catsup,
    spaghetti sauce + cheese, sardines + rice, tomato sauce + magic sarap/mushroom)
  - Cash / GCash / Utang mix, 12–22% retail margins, mid-day stockouts, and 2 fiesta bulk orders

NOTE: Synthetic dataset for testing and demonstration only -- never report as real store findings.

Usage (from MerkaDo_EDA/):
    python tests/generate_oct_nov_mock.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PARTNER_CATALOG = ROOT / 'data' / 'store_products.csv'
SYNTH_CATALOG = ROOT / 'data' / 'synthetic_sarisari_catalog.csv'
OUT_PATH = ROOT / 'data' / 'synthetic_partner_store_oct_nov_2026.csv'
OUT_STOCK_PATH = ROOT / 'data' / 'synthetic_partner_stock_nov30_2026.csv'
PARTNER_175_OUT_PATH = ROOT / 'data' / 'synthetic_partner_175_oct_nov_2026.csv'
PARTNER_175_STOCK_PATH = ROOT / 'data' / 'synthetic_partner_175_stock_nov30_2026.csv'

SEED = 202610
START = pd.Timestamp('2026-10-01')
END = pd.Timestamp('2026-11-30')
PAYDAY_DAYS = {1, 14, 15, 16, 29, 30, 31}
PETSA_DE_PELIGRO_DAYS = {10, 11, 12, 13, 25, 26, 27, 28}
CLOSED_DATES = {pd.Timestamp('2026-10-18'), pd.Timestamp('2026-11-01')}
UNLOGGED_DATES = {pd.Timestamp('2026-11-11')}
# Realistic 2-3 day wet-season rainfall clusters (habagat / late-Oct-Nov depressions)
RAINY_STREAK_DATES = {
    pd.Timestamp('2026-10-08'), pd.Timestamp('2026-10-09'), pd.Timestamp('2026-10-10'),
    pd.Timestamp('2026-10-20'), pd.Timestamp('2026-10-21'), pd.Timestamp('2026-10-22'),
    pd.Timestamp('2026-10-27'), pd.Timestamp('2026-10-28'),
    pd.Timestamp('2026-11-06'), pd.Timestamp('2026-11-07'),
    pd.Timestamp('2026-11-18'), pd.Timestamp('2026-11-19'),
}
# Post-payday and post-Sunday stockout cascade dates
STOCKOUT_SURGE_DATES = [
    pd.Timestamp('2026-10-16'), pd.Timestamp('2026-10-17'),
    pd.Timestamp('2026-11-02'), pd.Timestamp('2026-11-16'),
    pd.Timestamp('2026-11-17'), pd.Timestamp('2026-11-23'),
]

# Mon..Sun traffic multipliers (Sat/Sun busier; Fri slightly up)
DOW_MULT = np.array([0.94, 0.92, 0.96, 0.98, 1.10, 1.36, 1.28])
# Hours 6..21 (6 AM to 9 PM): strong morning almusal + midday + afternoon merienda + evening dinner
HOURS = np.arange(6, 22)
HOUR_W = np.array([2.8, 4.2, 4.0, 2.8, 2.0, 2.2, 2.6, 1.8, 1.6, 2.6, 3.4, 3.8, 3.6, 2.6, 1.6, 0.9])
HOUR_W = HOUR_W / HOUR_W.sum()

# 73 everyday Sta. Mesa sari-sari staples missing from the partner store's pantry/frozen list
# (Category, Brand, Product_Family, Product, Unit, Pack_Multiplier, UnitPrice)
EXTRA_SARISARI_ITEMS = [
    # Drinks & Coffee (18)
    ('Drinks & Coffee', 'Kopiko', 'Kopiko Brown 3-in-1', 'Kopiko Brown 3-in-1 Sachet', 'pc', 1, 10.00),
    ('Drinks & Coffee', 'Kopiko', 'Kopiko Black 3-in-1', 'Kopiko Black 3-in-1 Twin', 'pc', 1, 16.00),
    ('Drinks & Coffee', 'Nescafe', 'Nescafe Creamy White', 'Nescafe Creamy White 3-in-1', 'pc', 1, 10.00),
    ('Drinks & Coffee', 'Nescafe', 'Nescafe Original', 'Nescafe Original Twin', 'pc', 1, 16.00),
    ('Drinks & Coffee', 'Great Taste', 'Great Taste White', 'Great Taste White 3-in-1', 'pc', 1, 10.00),
    ('Drinks & Coffee', 'Milo', 'Milo', 'Milo Sachet 24g', 'pc', 1, 11.00),
    ('Drinks & Coffee', 'Bear Brand', 'Bear Brand Swak', 'Bear Brand Swak 33g', 'pc', 1, 14.00),
    ('Drinks & Coffee', 'Energen', 'Energen', 'Energen Cereal Drink', 'pc', 1, 10.00),
    ('Drinks & Coffee', 'Coca-Cola', 'Coke', 'Coke Mismo 295ml', 'pc', 1, 20.00),
    ('Drinks & Coffee', 'Coca-Cola', 'Coke', 'Coke 1.5L', 'pc', 1, 75.00),
    ('Drinks & Coffee', 'Royal', 'Royal', 'Royal Mismo 295ml', 'pc', 1, 20.00),
    ('Drinks & Coffee', 'Sprite', 'Sprite', 'Sprite Mismo 295ml', 'pc', 1, 20.00),
    ('Drinks & Coffee', 'Sting', 'Sting', 'Sting Energy Drink', 'pc', 1, 22.00),
    ('Drinks & Coffee', 'URC', 'C2 Solo', 'C2 Solo 230ml', 'pc', 1, 18.00),
    ('Drinks & Coffee', "Nature's Spring", 'Bottled Water', "Nature's Spring Water 500ml", 'pc', 1, 15.00),
    ('Drinks & Coffee', 'Tang', 'Tang Juice', 'Tang Powdered Juice', 'pc', 1, 22.00),
    ('Drinks & Coffee', 'Generic', 'Ice', 'Ice Bag', 'pc', 1, 5.00),
    ('Drinks & Coffee', 'Generic', 'Ice Candy', 'Ice Candy', 'pc', 1, 5.00),
    # Instant Noodles & Core Staples (17)
    ('Noodles & Staples', 'Lucky Me', 'Lucky Me Pancit Canton', 'Lucky Me Pancit Canton Original', 'pc', 1, 16.00),
    ('Noodles & Staples', 'Lucky Me', 'Lucky Me Pancit Canton', 'Lucky Me Pancit Canton Calamansi', 'pc', 1, 16.00),
    ('Noodles & Staples', 'Lucky Me', 'Lucky Me Pancit Canton', 'Lucky Me Pancit Canton Chilimansi', 'pc', 1, 16.00),
    ('Noodles & Staples', 'Lucky Me', 'Lucky Me Instant Mami', 'Lucky Me Instant Mami Beef', 'pc', 1, 12.00),
    ('Noodles & Staples', 'Lucky Me', 'Lucky Me Instant Mami', 'Lucky Me Instant Mami Chicken', 'pc', 1, 12.00),
    ('Noodles & Staples', 'Nissin', 'Nissin Cup Noodles', 'Nissin Cup Noodles Beef', 'pc', 1, 28.00),
    ('Noodles & Staples', 'Payless', 'Payless Xtra Big', 'Payless Xtra Big Canton', 'pc', 1, 22.00),
    ('Noodles & Staples', 'Generic', 'Egg', 'Egg Medium', 'pc', 1, 9.00),
    ('Noodles & Staples', 'Generic', 'Rice', 'Rice Sinandomeng 1kg', 'pc', 1, 56.00),
    ('Noodles & Staples', 'Generic', 'Rice', 'Rice Regular 1kg', 'pc', 1, 48.00),
    ('Noodles & Staples', 'Generic', 'Cooking Oil', 'Cooking Oil Refill 100ml', 'pc', 1, 14.00),
    ('Noodles & Staples', 'Generic', 'Cooking Oil', 'Cooking Oil Pouch 250ml', 'pc', 1, 28.00),
    ('Noodles & Staples', 'Generic', 'Sugar', 'White Sugar 1/4kg', 'pc', 1, 22.00),
    ('Noodles & Staples', 'Generic', 'Sugar', 'Brown Sugar 1/4kg', 'pc', 1, 20.00),
    ('Noodles & Staples', 'Generic', 'Salt', 'Iodized Salt Pack', 'pc', 1, 10.00),
    ('Noodles & Staples', 'Generic', 'Pandesal', 'Pandesal 1 pc', 'pc', 1, 3.00),
    ('Noodles & Staples', 'Pinoy Tasty', 'Pinoy Tasty Bread', 'Pinoy Tasty Bread', 'pc', 1, 45.00),
    # Budget Canned Goods (8)
    ('Canned Goods', 'Ligo', 'Ligo Sardines', 'Ligo Sardines Green 155g', 'pc', 1, 28.00),
    ('Canned Goods', 'Ligo', 'Ligo Sardines', 'Ligo Sardines Red 155g', 'pc', 1, 29.00),
    ('Canned Goods', '555', '555 Sardines', '555 Sardines Tomato 155g', 'pc', 1, 26.00),
    ('Canned Goods', 'Mega', 'Mega Sardines', 'Mega Sardines Green 155g', 'pc', 1, 28.00),
    ('Canned Goods', '555', '555 Tuna', '555 Tuna Afritada 155g', 'pc', 1, 35.00),
    ('Canned Goods', 'Argentina', 'Argentina Corned Beef', 'Argentina Corned Beef 150g', 'pc', 1, 42.00),
    ('Canned Goods', 'Argentina', 'Argentina Meat Loaf', 'Argentina Meat Loaf 150g', 'pc', 1, 28.00),
    ('Canned Goods', 'CDO', 'CDO Karne Norte', 'CDO Karne Norte 150g', 'pc', 1, 36.00),
    # Seasonings & Mixes (6)
    ('Seasonings & Mixes', 'Maggi', 'Maggi Magic Sarap', 'Maggi Magic Sarap 8g', 'pc', 1, 6.00),
    ('Seasonings & Mixes', 'Knorr', 'Knorr Cubes', 'Knorr Pork Cubes 1 pc', 'pc', 1, 9.00),
    ('Seasonings & Mixes', 'Knorr', 'Knorr Cubes', 'Knorr Chicken Cubes 1 pc', 'pc', 1, 9.00),
    ('Seasonings & Mixes', 'Knorr', 'Knorr Sinigang', 'Knorr Sinigang Sampalok 22g', 'pc', 1, 18.00),
    ('Seasonings & Mixes', 'Ajinomoto', 'Ajinomoto Ginisa Mix', 'Ajinomoto Ginisa Mix', 'pc', 1, 6.00),
    ('Seasonings & Mixes', 'Ajinomoto', 'Ajinomoto Vetsin', 'Ajinomoto Vetsin Small', 'pc', 1, 6.00),
    # Snacks & Biscuits (9)
    ('Snacks & Biscuits', 'SkyFlakes', 'SkyFlakes', 'SkyFlakes Crackers Single', 'pc', 1, 8.00),
    ('Snacks & Biscuits', 'Fita', 'Fita', 'Fita Crackers Single', 'pc', 1, 8.00),
    ('Snacks & Biscuits', 'Rebisco', 'Rebisco Crackers', 'Rebisco Cream Crackers', 'pc', 1, 8.00),
    ('Snacks & Biscuits', 'Rebisco', 'Hansel', 'Hansel Mocha', 'pc', 1, 8.00),
    ('Snacks & Biscuits', 'Jack n Jill', 'Piattos', 'Piattos Cheese Small', 'pc', 1, 18.00),
    ('Snacks & Biscuits', 'Jack n Jill', 'Nova', 'Nova Country Cheddar Small', 'pc', 1, 18.00),
    ('Snacks & Biscuits', 'Jack n Jill', 'Chippy', 'Chippy BBQ Small', 'pc', 1, 15.00),
    ('Snacks & Biscuits', 'Oishi', 'Oishi Prawn Crackers', 'Oishi Prawn Crackers Small', 'pc', 1, 12.00),
    ('Snacks & Biscuits', 'Maxx', 'Maxx Candy', 'Maxx Candy 1 pc', 'pc', 1, 2.00),
    # Toiletries & Laundry Sachets (12)
    ('Toiletries & Laundry', 'Sunsilk', 'Sunsilk Shampoo', 'Sunsilk Shampoo Sachet', 'pc', 1, 8.00),
    ('Toiletries & Laundry', 'Palmolive', 'Palmolive Shampoo', 'Palmolive Shampoo Sachet', 'pc', 1, 8.00),
    ('Toiletries & Laundry', 'Head & Shoulders', 'Head & Shoulders Shampoo', 'Head & Shoulders Sachet', 'pc', 1, 9.00),
    ('Toiletries & Laundry', 'Safeguard', 'Safeguard Soap', 'Safeguard Soap 60g', 'pc', 1, 25.00),
    ('Toiletries & Laundry', 'Silka', 'Silka Soap', 'Silka Papaya Soap 65g', 'pc', 1, 24.00),
    ('Toiletries & Laundry', 'Colgate', 'Colgate Toothpaste', 'Colgate Toothpaste Sachet', 'pc', 1, 10.00),
    ('Toiletries & Laundry', 'Surf', 'Surf Powder', 'Surf Powder Sachet', 'pc', 1, 9.00),
    ('Toiletries & Laundry', 'Tide', 'Tide Powder', 'Tide Powder Sachet', 'pc', 1, 10.00),
    ('Toiletries & Laundry', 'Ariel', 'Ariel Powder', 'Ariel Powder Sachet', 'pc', 1, 15.00),
    ('Toiletries & Laundry', 'Downy', 'Downy Fabcon', 'Downy Fabric Cond Sachet', 'pc', 1, 9.00),
    ('Toiletries & Laundry', 'Joy', 'Joy Dishwashing', 'Joy Dishwashing Sachet', 'pc', 1, 12.00),
    ('Toiletries & Laundry', 'Zonrox', 'Zonrox Bleach', 'Zonrox Bleach 100ml', 'pc', 1, 14.00),
    # E-Load (3)
    ('E-Load', 'Prepaid', 'Cellphone Load 20', 'Cellphone Load 20', 'pc', 1, 23.00),
    ('E-Load', 'Prepaid', 'Cellphone Load 50', 'Cellphone Load 50', 'pc', 1, 53.00),
    ('E-Load', 'Prepaid', 'Cellphone Load 100', 'Cellphone Load 100', 'pc', 1, 105.00),
]


def build_catalog(partner_only: bool = False) -> pd.DataFrame:
    partner = pd.read_csv(PARTNER_CATALOG, encoding='utf-8-sig')
    partner['Source'] = 'partner_catalog'
    if partner_only:
        partner['UnitPrice'] = partner['UnitPrice'].astype(float)
        return partner
    start_order = int(partner['Sort_Order'].max()) + 1
    extra = pd.DataFrame(
        EXTRA_SARISARI_ITEMS,
        columns=['Category', 'Brand', 'Product_Family', 'Product', 'Unit', 'Pack_Multiplier', 'UnitPrice'],
    )
    extra['Sort_Order'] = range(start_order, start_order + len(extra))
    extra['Source'] = 'synthesized_sarisari'
    cat = pd.concat([partner, extra], ignore_index=True)
    cat['UnitPrice'] = cat['UnitPrice'].astype(float)
    assert cat['Product'].nunique() == len(cat), 'Duplicate SKU in combined catalog!'
    cat.to_csv(SYNTH_CATALOG, index=False, encoding='utf-8')
    return cat


def _base_weight(row, partner_only: bool = False) -> float:
    """Realistic Sta. Mesa sari-sari demand weights: everyday tingi leads, big pantry packs trail."""
    p = float(row['UnitPrice'])
    name = row['Product']
    cat = row['Category']
    src = row['Source']

    if src == 'synthesized_sarisari':
        if p <= 12:
            w = 14.0
        elif p <= 22:
            w = 10.0
        elif p <= 45:
            w = 5.5
        elif p <= 75:
            w = 3.2
        else:
            w = 1.6
    elif partner_only:
        if p <= 20:
            w = 8.5
        elif p <= 45:
            w = 4.2
        elif p <= 80:
            w = 1.2
        elif p <= 130:
            w = 0.35
        else:
            w = 0.08
    else:
        # Partner catalog (pantry/frozen/dairy): realistic neighborhood share alongside daily tingi
        if p <= 20:
            w = 4.2
        elif p <= 45:
            w = 1.8
        elif p <= 80:
            w = 0.55
        elif p <= 130:
            w = 0.18
        else:
            w = 0.05

    # Top everyday Sta. Mesa fast movers
    if any(k in name for k in ('Kopiko Brown', 'Nescafe Creamy White', 'Egg Medium', 'Pandesal 1 pc', 'Maggi Magic Sarap')):
        w *= 2.3
    if any(k in name for k in ('Lucky Me Pancit Canton', 'Coke Mismo', 'Ice Bag', 'Ice Candy', 'Surf Powder', 'Sunsilk Shampoo')):
        w *= 1.8
    if any(k in name for k in ('Rice Sinandomeng', 'Rice Regular', 'Ligo Sardines', '555 Sardines', 'Argentina Corned Beef')):
        w *= 1.5
    if any(k in name for k in ('Cellphone Load 20', 'Cellphone Load 50')):
        w *= 1.3
    if any(k in name for k in ('Silver Swan / Datu Puti Soy Sauce', 'Silver Swan / Datu Puti Vinegar')) and '1 Gal' not in name:
        w *= 1.8
    if 'UFC Banana Catsup' in name and '1L' not in name:
        w *= 1.7
    if 'Frabelle Hotdog King Size 1 pc' in name or 'Frabelle Chicken Franks 1 pc' in name:
        w *= 1.9
    if 'Eden Cheese' in name and '430g' not in name:
        w *= 1.5
    if cat == 'Sweet Preserves' or '1 Gal' in name:
        w *= 0.25
    return w


def _daypart_boost(hour: int, cat: pd.DataFrame) -> np.ndarray:
    """Shift item likelihood realistically by time of day."""
    m = np.ones(len(cat), dtype=float)
    names = cat['Product'].values
    cats = cat['Category'].values
    if hour <= 10:  # Morning almusal & ligo
        morning = np.array([
            any(k in n for k in ('Kopiko', 'Nescafe', 'Great Taste', 'Milo', 'Energen', 'Bear Brand', 'Pandesal', 'Egg', 'Hotdog', 'Franks', 'Shampoo', 'Soap', 'Toothpaste'))
            for n in names
        ])
        m = np.where(morning, 2.2, m)
    elif hour <= 14:  # Midday lunch & cold drinks
        midday = np.array([
            c in ('Canned Goods', 'Condiments & Sauces', 'Seasonings & Mixes') or
            any(k in n for k in ('Mismo', 'Water', 'Ice', 'Rice', 'C2', 'Sting'))
            for c, n in zip(cats, names)
        ])
        m = np.where(midday, 1.6, m)
    elif hour <= 17:  # Afternoon merienda
        merienda = np.array([
            c == 'Snacks & Biscuits' or
            any(k in n for k in ('Canton', 'Mismo', 'Ice Candy', 'C2', 'Sting', 'Tang', 'Load'))
            for c, n in zip(cats, names)
        ])
        m = np.where(merienda, 2.0, m)
    else:  # Evening dinner & laundry prep
        evening = np.array([
            c in ('Tomato & Pasta Sauces', 'Toiletries & Laundry', 'Frozen & Processed Meats', 'Canned Goods') or
            any(k in n for k in ('Mami', 'Canton', 'Cup Noodles', 'Egg', 'Rice', 'Cooking Oil', 'Magic Sarap', 'Knorr'))
            for c, n in zip(cats, names)
        ])
        m = np.where(evening, 1.7, m)
    return m


def _margin_rate(row, rng: np.random.Generator) -> float:
    price = float(row['UnitPrice'])
    if row['Category'] == 'E-Load':
        return 0.08  # typical ₱2–₱5 patong on e-load
    base = 0.22 if price <= 15 else (0.18 if price <= 45 else 0.14)
    return float(np.clip(base + rng.normal(0, 0.015), 0.08, 0.28))


def _qty_for(row, rng: np.random.Generator) -> int:
    name = row['Product']
    price = float(row['UnitPrice'])
    if name == 'Pandesal 1 pc':
        return int(rng.choice([3, 4, 5, 6, 8, 10], p=[0.18, 0.22, 0.25, 0.18, 0.10, 0.07]))
    if name == 'Maxx Candy 1 pc':
        return int(rng.choice([2, 3, 5], p=[0.4, 0.35, 0.25]))
    if name == 'Egg Medium':
        return int(rng.choice([1, 2, 3, 4, 6], p=[0.20, 0.35, 0.25, 0.12, 0.08]))
    if name.endswith('1 pc') and 'Hotdog' in name or 'Franks' in name:
        return int(rng.choice([1, 2, 3], p=[0.35, 0.40, 0.25]))
    if price <= 16:
        return int(rng.choice([1, 2, 3], p=[0.68, 0.24, 0.08]))
    if price <= 45:
        return 1 if rng.random() < 0.88 else 2
    return 1


def build_ending_stock(df: pd.DataFrame) -> pd.DataFrame:
    """Generate realistic Nov 30 closing shelf stock with out-of-stock, low, unrecorded, moderate, and sufficient tiers."""
    open_df = df[df['Store_Open'] == 1].copy()
    open_df['Sales'] = open_df['Qty'] * open_df['UnitPrice']
    last_w = open_df[open_df['Date'] >= '2026-11-24'].groupby('Product')['Qty'].sum()
    avg_w = open_df.groupby('Product')['Qty'].sum() / max(open_df['Date'].nunique() / 7.0, 1.0)
    ranked = open_df.groupby('Product')['Sales'].sum().sort_values(ascending=False)

    zero_ranks = {4}
    low_ranks = {0, 1, 5, 8, 11}
    unrecorded_ranks = {3, 10, 14}
    mod_ranks = {2, 6, 9, 12}
    rows = []
    for rank, (prod, _) in enumerate(ranked.items()):
        w7 = float(last_w.get(prod, avg_w.get(prod, 1.0)))
        if w7 <= 0:
            w7 = float(avg_w.get(prod, 1.0))
        if rank in zero_ranks:
            on_hand = 0
        elif rank in unrecorded_ranks or (rank >= 15 and rank % 5 == 0):
            on_hand = None
        elif rank in low_ranks:
            on_hand = max(1, int(round(w7 * 0.45)))
        elif rank in mod_ranks:
            on_hand = max(1, int(round(w7 * 0.85)))
        else:
            on_hand = max(2, int(round(w7 * 1.45)))
        rows.append({'Product': prod, 'Stock_On_Hand': on_hand})
    out = pd.DataFrame(rows)
    out['Stock_On_Hand'] = pd.array(out['Stock_On_Hand'], dtype='Int64')
    return out


def generate(seed: int = SEED, partner_only: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seed + (175 if partner_only else 0))
    cat = build_catalog(partner_only=partner_only)
    cat['UnitCost'] = [round(float(r['UnitPrice']) * (1.0 - _margin_rate(r, rng)), 2) for _, r in cat.iterrows()]
    cat['Weight'] = [_base_weight(r, partner_only=partner_only) for _, r in cat.iterrows()]

    by_family = cat.groupby('Product_Family').apply(lambda g: g.index.tolist(), include_groups=False).to_dict()
    weights = cat['Weight'].values
    fam_weights = {fam: weights[idxs] / weights[idxs].sum() for fam, idxs in by_family.items()}

    def pick_from_family(fam: str) -> int:
        idxs = by_family[fam]
        return int(rng.choice(idxs, p=fam_weights[fam]))

    # Authentic Sta. Mesa sari-sari + Filipino kitchen pairings
    PAIRINGS = {
        'Kopiko Brown 3-in-1': [('Pandesal', 0.44), ('SkyFlakes', 0.18)],
        'Nescafe Creamy White': [('Pandesal', 0.40), ('SkyFlakes', 0.18)],
        'Lucky Me Pancit Canton': [('Egg', 0.48), ('Coke', 0.18)],
        'Lucky Me Instant Mami': [('Egg', 0.38)],
        'Surf Powder': [('Downy Fabcon', 0.56)],
        'Tide Powder': [('Downy Fabcon', 0.52)],
        'Sunsilk Shampoo': [('Safeguard Soap', 0.34)],
        'Palmolive Shampoo': [('Safeguard Soap', 0.30)],
        'Coke': [('Piattos', 0.24), ('Chippy', 0.20)],
        'Silver Swan / Datu Puti Soy Sauce': [('Silver Swan / Datu Puti Vinegar', 0.56)],
        'Marca Piña Soy Sauce': [('Marca Piña Vinegar', 0.46)],
        'Frabelle Hotdog King Size': [('UFC Banana Catsup', 0.48)],
        'Frabelle Chicken Franks': [('UFC Banana Catsup', 0.38)],
        'Del Monte Spaghetti Sauce - Sweet Style': [('Eden Cheese', 0.52), ('Frabelle Hotdog King Size', 0.34)],
        'Del Monte Spaghetti Sauce - Filipino': [('Eden Cheese', 0.46), ('Frabelle Hotdog King Size', 0.30)],
        'Nestle All-Purpose Cream': [('Alaska Condensada', 0.48), ('Nata', 0.28)],
        'Angel All-Purpose Cream': [('Alaska Classic Condensed', 0.42)],
        'Ligo Sardines': [('Rice', 0.36)],
        '555 Sardines': [('Rice', 0.34)],
        'Del Monte Tomato Sauce': [('Maggi Magic Sarap', 0.40), ('Purefoods Corned Beef', 0.28)],
    }

    daypart_mults = {h: _daypart_boost(h, cat) for h in HOURS}
    days = pd.date_range(START, END, freq='D')
    rows = []
    tid = 0

    for d in days:
        if d in CLOSED_DATES:
            rows.append({
                'Date': d, 'Time': '08:00:00', 'Trans_ID': '', 'Product': '', 'Category': '',
                'Unit': '', 'Qty': 0, 'UnitPrice': np.nan, 'UnitCost': np.nan, 'PaymentType': '',
                'Stockout_Flag': 0, 'Is_Rainy': 0, 'Store_Open': 0, 'Pack_Multiplier': 1,
            })
            continue
        if d in UNLOGGED_DATES:
            continue

        # Multi-day weather streaks + occasional isolated shower
        is_rainy = 1 if (d in RAINY_STREAK_DATES or rng.random() < (0.06 if d.month == 10 else 0.04)) else 0
        is_payday = d.day in PAYDAY_DAYS
        is_petsa_peligro = d.day in PETSA_DE_PELIGRO_DAYS

        holiday_mult = 1.0
        is_undas_prep = d in {pd.Timestamp('2026-10-30'), pd.Timestamp('2026-10-31')}
        if is_undas_prep:
            holiday_mult = 1.30
        elif d == pd.Timestamp('2026-11-30'):
            holiday_mult = 1.25  # Bonifacio Day + katapusan payday double surge
        elif d >= pd.Timestamp('2026-11-20'):
            holiday_mult = 1.12

        base_lam = 13.5 if partner_only else 21.0
        lam = base_lam * DOW_MULT[d.day_of_week] * (1.32 if is_payday else 1.0) * (0.82 if is_rainy else 1.0) * holiday_mult
        n_tx = max(8, int(rng.poisson(lam)))

        day_w = weights.copy()
        if is_undas_prep:
            undas_mask = cat['Category'].isin(['Canned Goods', 'Snacks & Biscuits', 'Drinks & Coffee', 'Sweet Preserves']).values
            day_w = np.where(undas_mask, day_w * 1.35, day_w)
        if d.month == 11 and d.day >= 15:
            boost_mask = cat['Category'].isin(['Sweet Preserves', 'Dairy, Milk & Cheese', 'Tomato & Pasta Sauces']).values
            day_w = np.where(boost_mask, day_w * 1.25, day_w)
        if is_rainy:
            rain_mask = cat['Category'].isin(['Canned Goods', 'Noodles & Staples', 'Frozen & Processed Meats']).values
            day_w = np.where(rain_mask, day_w * 1.25, day_w)

        tx_hours = sorted(int(rng.choice(HOURS, p=HOUR_W)) for _ in range(n_tx))

        for hr in tx_hours:
            tid += 1
            t = f'{hr:02d}:{int(rng.integers(0, 60)):02d}:{int(rng.integers(0, 60)):02d}'
            hw = day_w * daypart_mults[hr]
            hp = hw / hw.sum()

            # Paydays have bigger multi-item trips; Petsa de Peligro leans smaller tingi trips
            if is_payday:
                k_probs = [0.56, 0.29, 0.11, 0.04]
            elif is_petsa_peligro:
                k_probs = [0.72, 0.22, 0.05, 0.01]
            else:
                k_probs = [0.66, 0.25, 0.07, 0.02]
            base_k = int(rng.choice([1, 2, 3, 4], p=k_probs))
            picked = list(rng.choice(len(cat), size=base_k, replace=False, p=hp))
            seen_fams = {cat.at[idx, 'Product_Family'] for idx in picked}

            for idx in list(picked):
                fam = cat.at[idx, 'Product_Family']
                for comp_fam, prob in PAIRINGS.get(fam, []):
                    if comp_fam in by_family and comp_fam not in seen_fams and rng.random() < prob:
                        comp_idx = pick_from_family(comp_fam)
                        picked.append(comp_idx)
                        seen_fams.add(comp_fam)

            qtys = [_qty_for(cat.iloc[idx], rng) for idx in picked]
            basket_peso = sum(cat.at[idx, 'UnitPrice'] * q for idx, q in zip(picked, qtys))

            # "Petsa de Peligro" (10-13, 25-28) spikes Utang; Paydays shift strongly to Cash & GCash
            if is_petsa_peligro:
                pay_p = [0.58, 0.14, 0.28]
            elif is_payday:
                pay_p = [0.62, 0.33, 0.05] if basket_peso >= 60 else [0.74, 0.21, 0.05]
            elif basket_peso >= 120:
                pay_p = [0.56, 0.34, 0.10]
            elif basket_peso >= 45:
                pay_p = [0.66, 0.22, 0.12]
            else:
                pay_p = [0.76, 0.10, 0.14]
            payment = str(rng.choice(['Cash', 'GCash', 'Utang'], p=pay_p))
            trans_id = f'S-{d.strftime("%Y%m%d")}-{t.replace(":", "")}-{tid:04d}'

            for idx, q in zip(picked, qtys):
                r = cat.iloc[idx]
                rows.append({
                    'Date': d, 'Time': t, 'Trans_ID': trans_id,
                    'Product': r['Product'], 'Category': r['Category'],
                    'Unit': r['Unit'], 'Qty': q,
                    'UnitPrice': r['UnitPrice'], 'UnitCost': r['UnitCost'],
                    'PaymentType': payment, 'Stockout_Flag': 0,
                    'Is_Rainy': is_rainy, 'Store_Open': 1, 'Pack_Multiplier': int(r['Pack_Multiplier']),
                })

    df = pd.DataFrame(rows)

    # Plant realistic neighborhood fiesta/merienda bulk orders
    if partner_only:
        bulk_specs = [
            (pd.Timestamp('2026-10-24'), '09:15:00', 'Frabelle Hotdog King Size 1 pc', 25, 'Cash'),
            (pd.Timestamp('2026-10-24'), '09:15:00', 'UFC Banana Catsup 320g', 6, 'Cash'),
            (pd.Timestamp('2026-11-28'), '16:10:00', 'Del Monte Spaghetti Sauce - Sweet Style 500g', 6, 'GCash'),
            (pd.Timestamp('2026-11-28'), '16:10:00', 'Eden Cheese 165g', 6, 'GCash'),
        ]
    else:
        bulk_specs = [
            (pd.Timestamp('2026-10-24'), '09:15:00', 'Pandesal 1 pc', 40, 'Cash'),
            (pd.Timestamp('2026-10-24'), '09:15:00', 'Kopiko Brown 3-in-1 Sachet', 12, 'Cash'),
            (pd.Timestamp('2026-11-28'), '16:10:00', 'Lucky Me Pancit Canton Calamansi', 12, 'GCash'),
        ]
    cat_by_prod = cat.set_index('Product')
    for b_idx, (bd, bt, bp, bq, bpay) in enumerate(bulk_specs, 1):
        if bp not in cat_by_prod.index:
            continue
        r = cat_by_prod.loc[bp]
        rain_val = int(df.loc[df['Date'] == bd, 'Is_Rainy'].max())
        df = pd.concat([df, pd.DataFrame([{
            'Date': bd, 'Time': bt, 'Trans_ID': f'S-{bd.strftime("%Y%m%d")}-BULK{b_idx:02d}',
            'Product': bp, 'Category': r['Category'], 'Unit': r['Unit'], 'Qty': bq,
            'UnitPrice': r['UnitPrice'], 'UnitCost': r['UnitCost'], 'PaymentType': bpay,
            'Stockout_Flag': 0, 'Is_Rainy': rain_val, 'Store_Open': 1, 'Pack_Multiplier': 1,
        }])], ignore_index=True)

    df = df.sort_values(['Date', 'Time', 'Trans_ID'], kind='mergesort').reset_index(drop=True)

    # Plant post-payday & post-Sunday stockout cascades on top fast-moving items
    open_only = df[df['Store_Open'] == 1].copy()
    open_only['_sales'] = open_only['Qty'] * open_only['UnitPrice']
    so_targets = open_only.groupby('Product')['_sales'].sum().nlargest(4).index.tolist()
    for p_idx, prod in enumerate(so_targets):
        # Prefer post-surge dates where the item actually had >= 2 transactions, then fill with high-traffic days
        surge_cands = [sd for sd in STOCKOUT_SURGE_DATES if len(df[(df['Date'] == sd) & (df['Product'] == prod)]) >= 2]
        other_cands = [
            d for d, g in df[(df['Store_Open'] == 1) & (df['Product'] == prod)].groupby('Date')
            if len(g) >= 2 and d not in surge_cands and pd.Timestamp('2026-10-10') <= d <= pd.Timestamp('2026-11-26')
        ]
        chosen_dates = surge_cands[:3] + other_cands[p_idx:p_idx + max(0, 4 - len(surge_cands[:3]))]
        for sd in chosen_dates[:4]:
            sub = df[(df['Date'] == sd) & (df['Product'] == prod)]
            if len(sub) < 2:
                continue
            cutoff = max(1, int(np.ceil(len(sub) * 0.45)))
            keep_idx = sub.index[:cutoff]
            drop_idx = sub.index[cutoff:]
            df.loc[keep_idx, 'Stockout_Flag'] = 1
            df = df.drop(index=drop_idx)

    df = df.sort_values(['Date', 'Time', 'Trans_ID'], kind='mergesort').reset_index(drop=True)
    df['Date'] = df['Date'].dt.strftime('%Y-%m-%d')
    return df


if __name__ == '__main__':
    for label, p_only, out_csv, out_stk, total_cat in [
        ('Full 248-SKU Sta. Mesa Benchmark', False, OUT_PATH, OUT_STOCK_PATH, 248),
        ('Partner Store 175-SKU Catalog', True, PARTNER_175_OUT_PATH, PARTNER_175_STOCK_PATH, 175),
    ]:
        df = generate(partner_only=p_only)
        df.to_csv(out_csv, index=False, encoding='utf-8')
        stk = build_ending_stock(df)
        stk.to_csv(out_stk, index=False, encoding='utf-8')
        open_df = df[df['Store_Open'] == 1].copy()
        open_df['Sales'] = open_df['Qty'] * open_df['UnitPrice']
        total_sales = float(open_df['Sales'].sum())
        n_tx = open_df['Trans_ID'].nunique()
        days_n = open_df['Date'].nunique()
        # Verify Petsa de Peligro vs Payday Utang contrast
        d_day = pd.to_datetime(open_df['Date']).dt.day
        utang_pdp = (open_df[d_day.isin(PETSA_DE_PELIGRO_DAYS)]['PaymentType'] == 'Utang').mean() * 100
        utang_pay = (open_df[d_day.isin(PAYDAY_DAYS)]['PaymentType'] == 'Utang').mean() * 100
        print(f'=== {label} ===')
        print(f'  Wrote {len(df):,} rows ({n_tx:,} transactions) -> {out_csv.name}')
        print(f'  Stock snapshot ({len(stk)} SKUs: {int(stk["Stock_On_Hand"].notna().sum())} counted, {int(stk["Stock_On_Hand"].isna().sum())} unrecorded, {int((stk["Stock_On_Hand"] == 0).sum())} out-of-stock) -> {out_stk.name}')
        print(f'  Distinct SKUs sold: {open_df["Product"].nunique()} / {total_cat}')
        print(f'  Total sales: PHP {total_sales:,.2f} (avg PHP {total_sales / days_n:,.2f}/open day, PHP {total_sales / n_tx:,.2f}/basket)')
        print(f'  Utang rate: Petsa de Peligro {utang_pdp:.1f}% vs. Paydays {utang_pay:.1f}%')
        print(f'  Closed rows: {(df["Store_Open"] == 0).sum()} | Stockout-flagged rows: {(open_df["Stockout_Flag"] == 1).sum()}')
