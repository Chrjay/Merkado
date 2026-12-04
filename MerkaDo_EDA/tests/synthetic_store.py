"""Synthetic partner-store log with KNOWN planted effects.

The notebook is run on this file and the checker (check_synthetic_recovery.py) tests whether the
analysis recovers what was planted. Everything is seeded, so the same seed gives the same file.

Planted (see PLANTED below): weekday, payday and rain effects, stockouts, double entries,
misspelled names, closed and unlogged days, one bulk purchase, one product pair that is bought
together, and shampoo sold by the banig (12 sachets) with the multiplier given in the CSV.

Usage:  python tests/synthetic_store.py <out_dir> [seed]
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

PAYDAY_DAYS = {1, 14, 15, 16, 29, 30, 31}
DOW_MULT = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.5, 1.3])    # Mon..Sun
PAY_MULT, RAIN_MULT, RAIN_P, LAMBDA0 = 1.4, 0.85, 0.25, 45.0  # LAMBDA0 = transactions on a plain Monday
START, N_DAYS = pd.Timestamp('2026-01-05'), 126              # 18 weeks, starts on a Monday
CLOSED_IDX, UNLOGGED_IDX, BULK_IDX = (20, 61), 40, 70
STOCKOUT_DAYS, STOCK_CAP = {'Pandesal': 10, 'Egg': 10}, 0.4  # on a stockout day only 40% of demand is served
PAIR = ('Kopiko 3-in-1', 'Coffee Mate Sachet')                # P(pair item | Kopiko) = 0.70, else 0.05
MISSPELL = [('Pandesal', 'Pandesall', 20), ('Lucky Me Pancit Canton', 'Lucky Me Pancit Cantoon', 25),
            ('Kopiko 3-in-1', 'kopiko 3in1', 15)]
N_DUPLICATES = 10
BULK_QTY = 90

# name, P(buy), qty min, qty max, price, cost
PRODUCTS = [
    ('Pandesal', .45, 1, 6, 3, 2), ('Rice (kilo)', .10, 1, 2, 55, 50), ('Egg', .12, 1, 3, 10, 8),
    ('Kopiko 3-in-1', .15, 1, 2, 8, 6), ('Lucky Me Pancit Canton', .12, 1, 3, 15, 12),
    ('Coke Mismo', .08, 1, 1, 20, 17), ('Ice Candy', .10, 1, 3, 5, 3),
    ('Shampoo Sachet', .06, 1, 2, 8, 6), ('Cellphone Load 50', .04, 1, 1, 50, 47),
    ('Tide Sachet', .05, 1, 2, 10, 8), ('Sky Flakes', .03, 1, 2, 8, 6), ('Palmolive Soap', .015, 1, 1, 25, 21),
]
PAIR_PRICE, PAIR_COST = 5, 3
BANIG_P, BANIG_MULT, BANIG_PRICE, BANIG_COST = .2, 12, 90, 66
HOUR_W = np.array([3, 4, 3, 2, 2, 2, 3, 2, 2, 2, 2, 3, 3, 2, 1, 1], float)   # hours 6..21, morning-heavy
HOURS = np.arange(6, 22)
PAY_TYPES, PAY_P = ['Cash', 'GCash', 'Utang'], [.6, .25, .15]
COLS = ['Date', 'Time', 'Trans_ID', 'Product', 'Unit', 'Qty', 'UnitPrice', 'UnitCost', 'PaymentType',
        'Stockout_Flag', 'Is_Rainy', 'Store_Open', 'Pack_Multiplier']


def basket(rng):
    while True:
        lines = []
        for name, p, qmin, qmax, price, cost in PRODUCTS:
            if rng.random() < p:
                if name == 'Shampoo Sachet' and rng.random() < BANIG_P:
                    lines.append((name, 'banig', 1, BANIG_MULT, BANIG_PRICE, BANIG_COST))
                else:
                    lines.append((name, 'pc', int(rng.integers(qmin, qmax + 1)), 1, price, cost))
        has_k = any(l[0] == PAIR[0] for l in lines)
        if rng.random() < (0.70 if has_k else 0.05):
            lines.append((PAIR[1], 'pc', 1, 1, PAIR_PRICE, PAIR_COST))
        if lines:
            return lines


def units_per_transaction():
    rng = np.random.default_rng(999)
    return float(np.mean([sum(q * m for _, _, q, m, _, _ in basket(rng)) for _ in range(100_000)]))


def generate(seed=123):
    rng = np.random.default_rng(seed)
    days = pd.date_range(START, periods=N_DAYS, freq='D')
    rain = rng.random(N_DAYS) < RAIN_P
    pay = np.array([d.day in PAYDAY_DAYS for d in days])
    lam = LAMBDA0 * DOW_MULT[days.day_of_week] * np.where(pay, PAY_MULT, 1.0) * np.where(rain, RAIN_MULT, 1.0)
    rows, tid = [], 0
    for i, d in enumerate(days):
        if i in CLOSED_IDX:
            rows.append(dict(Date=d, Time='08:00', Trans_ID='', Product='', Unit='', Qty=0, UnitPrice=np.nan,
                             UnitCost=np.nan, PaymentType='', Stockout_Flag=0, Is_Rainy=0, Store_Open=0,
                             Pack_Multiplier=1, _day=i))
            continue
        n = int(rng.poisson(lam[i]))
        times = sorted(f'{int(rng.choice(HOURS, p=HOUR_W / HOUR_W.sum())):02d}:{int(rng.integers(0, 60)):02d}'
                       for _ in range(n))
        for t in times:
            tid += 1
            pt = rng.choice(PAY_TYPES, p=PAY_P)
            for name, unit, q, m, price, cost in basket(rng):
                rows.append(dict(Date=d, Time=t, Trans_ID=f'T{tid:06d}', Product=name, Unit=unit, Qty=q,
                                 UnitPrice=float(price), UnitCost=float(cost), PaymentType=pt, Stockout_Flag=0,
                                 Is_Rainy=int(rain[i]), Store_Open=1, Pack_Multiplier=m, _day=i))
    df = pd.DataFrame(rows)

    # bulk purchase (fiesta) on one day
    tid += 1
    df = pd.concat([df, pd.DataFrame([dict(Date=days[BULK_IDX], Time='09:00', Trans_ID=f'T{tid:06d}', Product='Pandesal',
                                           Unit='pc', Qty=BULK_QTY, UnitPrice=3.0, UnitCost=2.0, PaymentType='Cash',
                                           Stockout_Flag=0, Is_Rainy=int(rain[BULK_IDX]), Store_Open=1,
                                           Pack_Multiplier=1, _day=BULK_IDX)])], ignore_index=True)
    df = df.sort_values(['_day', 'Time'], kind='mergesort').reset_index(drop=True)

    # stockouts: after 40% of the day's demand for that product, later lines are lost
    eligible = [i for i in range(30, 111) if i not in CLOSED_IDX and i != UNLOGGED_IDX and i != BULK_IDX]
    lost_true, so_days = {}, {}
    for prod, k in STOCKOUT_DAYS.items():
        pick = sorted(int(x) for x in rng.choice(eligible, k, replace=False))
        so_days[prod] = [str(days[i].date()) for i in pick]
        lost = 0
        for i in pick:
            sub = df[(df._day == i) & (df.Product == prod)]
            base = sub.Qty * sub.Pack_Multiplier
            keep = (base.cumsum() - base) < STOCK_CAP * base.sum()
            lost += int(base[~keep].sum())
            df = df.drop(sub.index[~keep])
            df.loc[sub.index[keep], 'Stockout_Flag'] = 1
        lost_true[prod] = lost
    df = df.reset_index(drop=True)

    df = df[df._day != UNLOGGED_IDX].reset_index(drop=True)     # a day the owner forgot to log
    true_units = int((df.Qty * df.Pack_Multiplier).sum())
    true_units_by_product = (df[df.Product != ''].assign(b=df.Qty * df.Pack_Multiplier).groupby('Product').b.sum().astype(int).to_dict())

    # misspellings (the notebook should merge them back)
    for orig, new, k in MISSPELL:
        idx = rng.choice(df.index[df.Product == orig], k, replace=False)
        df.loc[idx, 'Product'] = new

    # exact double entries
    dup = df.loc[rng.choice(df.index[df.Store_Open == 1], N_DUPLICATES, replace=False)]
    df = pd.concat([df, dup], ignore_index=True).sort_values(['_day', 'Time'], kind='mergesort').reset_index(drop=True)

    mu = units_per_transaction()
    exp_units = lam * mu
    open_ = np.array([i not in CLOSED_IDX for i in range(N_DAYS)])
    nxt = pd.date_range(days[-1] + pd.Timedelta(days=1), periods=7, freq='D')
    nxt_exp = [LAMBDA0 * DOW_MULT[d.day_of_week] * (PAY_MULT if d.day in PAYDAY_DAYS else 1.0)
               * (1 - RAIN_P * (1 - RAIN_MULT)) * mu for d in nxt]
    truth = {
        'seed': seed, 'units_per_transaction': mu, 'true_units': true_units, 'true_units_by_product': true_units_by_product,
        'lost_units_true': lost_true, 'stockout_days': so_days,
        'days': [dict(date=str(d.date()), expected=float(e) if o else 0.0, payday=int(p), rainy=int(r),
                      closed=int(not o), unlogged=int(i == UNLOGGED_IDX))
                 for i, (d, e, o, p, r) in enumerate(zip(days, exp_units, open_, pay, rain))],
        'next7_dates': [str(d.date()) for d in nxt], 'next7_expected_total': float(sum(nxt_exp)),
        'bulk_date': str(days[BULK_IDX].date()), 'closed_dates': [str(days[i].date()) for i in CLOSED_IDX],
        'unlogged_date': str(days[UNLOGGED_IDX].date()), 'pair': list(PAIR), 'n_duplicates': N_DUPLICATES,
        'n_products_true': len(PRODUCTS) + 1,
    }
    out = df[COLS].copy()
    out['Date'] = out['Date'].dt.strftime('%Y-%m-%d')
    return out, truth


if __name__ == '__main__':
    out_dir = pathlib.Path(sys.argv[1]); out_dir.mkdir(parents=True, exist_ok=True)
    log, truth = generate(int(sys.argv[2]) if len(sys.argv) > 2 else 123)
    log.to_csv(out_dir / 'synthetic_store.csv', index=False, encoding='utf-8')
    (out_dir / 'truth.json').write_text(json.dumps(truth, indent=1), encoding='utf-8')
    print(f'{len(log)} rows, {log.Date.nunique()} dates ->', out_dir)
