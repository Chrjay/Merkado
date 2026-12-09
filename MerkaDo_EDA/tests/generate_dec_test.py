"""Generate an independent out-of-sample test dataset for Dec 1-7, 2026.

Uses the exact same Sta. Mesa 248-SKU store dynamics as generate_oct_nov_mock.py
(catalog, dayparts, pairings, Dec 1 payday, early-December demand, payment mix)
with a fresh independent RNG seed so it can be compared honestly against the
Oct-Nov model's 7-day forecast (reports/supabase_live/restock_next7.csv).

Usage (from MerkaDo_EDA/):
    python tests/generate_dec_test.py
"""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import generate_oct_nov_mock as gen  # noqa: E402

OUT_PATH = ROOT / 'data' / 'test_dec1_7_2026.csv'
SEED_DEC = 20261201
START_DEC = pd.Timestamp('2026-12-01')
END_DEC = pd.Timestamp('2026-12-07')
DEC_RAINY_DATES = {pd.Timestamp('2026-12-03')}  # 1 brief Dec shower


def generate_dec_week(seed: int = SEED_DEC) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cat = gen.build_catalog(partner_only=False)
    cat['Weight'] = [gen._base_weight(r, partner_only=False) for _, r in cat.iterrows()]

    by_family = cat.groupby('Product_Family').apply(lambda g: g.index.tolist(), include_groups=False).to_dict()
    weights = cat['Weight'].values
    fam_weights = {fam: weights[idxs] / weights[idxs].sum() for fam, idxs in by_family.items()}

    def pick_from_family(fam: str) -> int:
        idxs = by_family[fam]
        return int(rng.choice(idxs, p=fam_weights[fam]))

    pairings = {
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

    daypart_mults = {h: gen._daypart_boost(h, cat) for h in gen.HOURS}
    days = pd.date_range(START_DEC, END_DEC, freq='D')
    rows = []
    tid = 5000

    for d in days:
        is_rainy = 1 if d in DEC_RAINY_DATES else 0
        is_payday = d.day in gen.PAYDAY_DAYS  # Dec 1 is payday window
        holiday_mult = 1.12  # continues late-Nov / early-Dec holiday trend

        lam = 21.0 * gen.DOW_MULT[d.day_of_week] * (1.32 if is_payday else 1.0) * (0.82 if is_rainy else 1.0) * holiday_mult
        n_tx = max(10, int(rng.poisson(lam)))

        day_w = weights.copy()
        boost_mask = cat['Category'].isin(['Sweet Preserves', 'Dairy, Milk & Cheese', 'Tomato & Pasta Sauces']).values
        day_w = np.where(boost_mask, day_w * 1.25, day_w)
        if is_rainy:
            rain_mask = cat['Category'].isin(['Canned Goods', 'Noodles & Staples', 'Frozen & Processed Meats']).values
            day_w = np.where(rain_mask, day_w * 1.25, day_w)

        tx_hours = sorted(int(rng.choice(gen.HOURS, p=gen.HOUR_W)) for _ in range(n_tx))

        for hr in tx_hours:
            tid += 1
            t = f'{hr:02d}:{int(rng.integers(0, 60)):02d}:{int(rng.integers(0, 60)):02d}'
            hw = day_w * daypart_mults[hr]
            hp = hw / hw.sum()

            k_probs = [0.56, 0.29, 0.11, 0.04] if is_payday else [0.66, 0.25, 0.07, 0.02]
            base_k = int(rng.choice([1, 2, 3, 4], p=k_probs))
            picked = list(rng.choice(len(cat), size=base_k, replace=False, p=hp))
            seen_fams = {cat.at[idx, 'Product_Family'] for idx in picked}

            for idx in list(picked):
                fam = cat.at[idx, 'Product_Family']
                for comp_fam, prob in pairings.get(fam, []):
                    if comp_fam in by_family and comp_fam not in seen_fams and rng.random() < prob:
                        picked.append(pick_from_family(comp_fam))
                        seen_fams.add(comp_fam)

            qtys = [gen._qty_for(cat.iloc[idx], rng) for idx in picked]
            basket_peso = sum(cat.at[idx, 'UnitPrice'] * q for idx, q in zip(picked, qtys))

            if is_payday:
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
                    'Date': d.strftime('%Y-%m-%d'),
                    'Time': t,
                    'Trans_ID': trans_id,
                    'Product': r['Product'],
                    'Category': r['Category'],
                    'Unit': r['Unit'],
                    'Qty': q,
                    'UnitPrice': r['UnitPrice'],
                    'PaymentType': payment,
                    'Stockout_Flag': 0,
                    'Is_Rainy': is_rainy,
                    'Store_Open': 1,
                    'Pack_Multiplier': int(r['Pack_Multiplier']),
                })

    df = pd.DataFrame(rows).sort_values(['Date', 'Time', 'Trans_ID'], kind='mergesort').reset_index(drop=True)
    return df


if __name__ == '__main__':
    df = generate_dec_week()
    df.to_csv(OUT_PATH, index=False, encoding='utf-8-sig')
    df['Base_Qty'] = df['Qty'] * df['Pack_Multiplier']
    df['Sales'] = df['Qty'] * df['UnitPrice']
    print(f'Wrote {len(df):,} rows ({df["Trans_ID"].nunique():,} tx, {df["Date"].nunique()} days) -> {OUT_PATH}')
    print(f'Total Dec 1-7 units: {int(df["Base_Qty"].sum()):,} | Total sales: PHP {df["Sales"].sum():,.2f}')

    # Quick comparison against reports/supabase_live/restock_next7.csv
    rs_path = ROOT / 'reports' / 'supabase_live' / 'restock_next7.csv'
    if rs_path.exists():
        rs = pd.read_csv(rs_path)
        by_prod = df.groupby('Product')['Base_Qty'].sum().to_dict()
        tot_act = int(df['Base_Qty'].sum())
        print('\n--- Out-of-Sample Comparison: Forecast vs. Actual (Dec 1-7, 2026) ---')
        in_rng = 0
        covered = 0
        for _, r in rs.iterrows():
            s = str(r['Series'])
            act = tot_act if s.startswith('TOTAL') else int(by_prod.get(s, 0))
            fc = float(r['Forecast next 7 days'])
            lo, hi = [float(x) for x in str(r['80% range']).split(' to ')]
            sug = int(r['Suggested stock (units)'])
            ok_rng = lo <= act <= hi
            ok_cov = act <= sug
            in_rng += int(ok_rng)
            covered += int(ok_cov)
            print(f'  {s:36s} | Fc {fc:5.1f} [{lo:3.0f}-{hi:3.0f}] | Act {act:3d} | Sug {sug:3d} | In80%={ok_rng} Cov={ok_cov}')
        print(f'\n80% Interval Coverage: {in_rng}/{len(rs)} ({in_rng/len(rs)*100:.1f}%) | Stock Adequacy: {covered}/{len(rs)} ({covered/len(rs)*100:.1f}%)')
