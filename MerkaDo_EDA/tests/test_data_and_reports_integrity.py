"""Data integrity and saved report mathematical consistency regression tests."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / 'data'
LIVE_DIR = ROOT / 'reports' / 'supabase_live'

MODELS = [
    'Naive (last week)',
    '7-day MA',
    'Holt-Winters',
    'Linear regression',
    'Croston (SBA)',
    'TSB',
    'Average',
]


def test_store_log_csv_integrity() -> None:
    df = pd.read_csv(DATA_DIR / 'store_log.csv', encoding='utf-8-sig')
    assert len(df) == 2697

    dates = pd.to_datetime(df['Date'], errors='raise')
    assert dates.min() == pd.Timestamp('2026-10-01')
    assert dates.max() == pd.Timestamp('2026-12-07')
    assert (dates.max() - dates.min()).days + 1 == 68

    closed = df[df['Store_Open'] == 0]
    open_df = df[df['Store_Open'] != 0].copy()
    assert len(closed) == 2
    assert len(open_df) == 2695
    assert sorted(closed['Date'].unique().tolist()) == ['2026-10-18', '2026-11-01']

    all_cal = set(pd.date_range('2026-10-01', '2026-12-07', freq='D'))
    unlogged = sorted(d.strftime('%Y-%m-%d') for d in (all_cal - set(dates.dt.normalize())))
    assert unlogged == ['2026-11-11']
    assert pd.to_datetime(open_df['Date']).nunique() == 65

    # No NaNs, negatives, or malformed timestamps on open rows
    required_open_cols = ['Date', 'Time', 'Trans_ID', 'Product', 'Unit', 'Qty', 'UnitPrice', 'PaymentType', 'Pack_Multiplier']
    assert int(open_df[required_open_cols].isna().sum().sum()) == 0
    assert (open_df['Qty'] > 0).all()
    assert (open_df['UnitPrice'] > 0).all()
    assert (open_df['Pack_Multiplier'] >= 1).all()
    parsed_time = pd.to_datetime(open_df['Time'].astype(str), format='%H:%M:%S', errors='coerce')
    assert parsed_time.isna().sum() == 0

    open_df['Base_Qty'] = open_df['Qty'] * open_df['Pack_Multiplier']
    open_df['Sales'] = open_df['Qty'] * open_df['UnitPrice']
    assert open_df['Trans_ID'].nunique() == 1606
    assert int(open_df['Base_Qty'].sum()) == 4283
    assert float(open_df['Sales'].sum()) == pytest.approx(57881.00, abs=1e-6)

    pay_mix = (open_df.groupby('PaymentType')['Sales'].sum() / open_df['Sales'].sum() * 100).round(1).to_dict()
    assert pay_mix == {'Cash': 66.8, 'GCash': 18.2, 'Utang': 15.0}


def test_proxy_aling_nena_csv_integrity() -> None:
    df = pd.read_csv(DATA_DIR / 'aling-nena-sales-q1-2026.csv', encoding='utf-8-sig')
    assert len(df) == 494
    assert int(df.isna().sum().sum()) == 0
    dates = pd.to_datetime(df['Date'], errors='raise')
    assert dates.min() == pd.Timestamp('2026-01-01')
    assert dates.max() == pd.Timestamp('2026-03-31')
    assert dates.nunique() == 90
    assert df['Product'].nunique() == 22
    assert (df['Qty'] > 0).all()
    assert (df['UnitPrice'] > 0).all()
    assert (df['UnitCost'] > 0).all()
    assert (df['UnitPrice'] > df['UnitCost']).all()


def test_supabase_live_reports_internal_consistency() -> None:
    nm = pd.read_csv(LIVE_DIR / 'name_mapping.csv', encoding='utf-8-sig')
    abc = pd.read_csv(LIVE_DIR / 'abc_analysis.csv', encoding='utf-8-sig')
    dem = pd.read_csv(LIVE_DIR / 'demand_types.csv', encoding='utf-8-sig')
    pairs = pd.read_csv(LIVE_DIR / 'apriori_pairs.csv', encoding='utf-8-sig')
    rules = pd.read_csv(LIVE_DIR / 'apriori_rules.csv', encoding='utf-8-sig')
    fc7 = pd.read_csv(LIVE_DIR / 'forecast_7day_mae.csv', encoding='utf-8-sig')
    fc7_sd = pd.read_csv(LIVE_DIR / 'forecast_7day_sd.csv', encoding='utf-8-sig')
    rs = pd.read_csv(LIVE_DIR / 'restock_next7.csv', encoding='utf-8-sig')
    sens = pd.read_csv(LIVE_DIR / 'sensitivity_analysis.csv', encoding='utf-8-sig')
    tune = pd.read_csv(LIVE_DIR / 'hyperparam_tuning.csv', encoding='utf-8-sig')
    wk = pd.read_csv(LIVE_DIR / 'weekly_summary.csv', encoding='utf-8-sig')
    summary = (LIVE_DIR / 'eda_summary.txt').read_text(encoding='utf-8')

    # Name mapping + ABC + Demand types alignment
    assert len(nm) == 187
    assert int(nm['Rows'].sum()) == 2695
    assert nm['Standard name'].nunique() == 179
    assert len(abc) == len(dem) == 179
    assert int(abc['Units'].sum()) == 4283
    assert float(abc['Sales'].sum()) == pytest.approx(57881.0, abs=1e-6)
    assert set(abc['Product']) == set(dem['Product'])
    merged_abc = abc[['Product', 'ABC']].merge(dem[['Product', 'ABC']], on='Product', suffixes=('_a', '_d'))
    assert (merged_abc['ABC_a'] == merged_abc['ABC_d']).all()

    # Apriori consistency
    assert len(rules) == 2 * len(pairs) == 36
    assert int(rules['significant'].sum()) == 32
    assert int(pairs['significant'].sum()) == 16
    assert (rules['lift'] >= 1.0).all()

    # Forecast 7-day MAE, SD, Restock, Sensitivity cross-check
    s_col = fc7.columns[0]
    sd_col = fc7_sd.columns[0]
    assert list(fc7[s_col]) == list(fc7_sd[sd_col]) == list(rs['Series'])
    assert len(sens) == len(rs) * 4

    for idx, row in fc7.iterrows():
        s_name = row[s_col]
        best_model = min(MODELS, key=lambda m: row[m])
        assert row['Best'] == best_model
        assert row['Chosen'] == rs.iloc[idx]['Model']
        assert row['MAE_SD'] == pytest.approx(fc7_sd.iloc[idx][row['Chosen']], abs=1e-6)
        assert row['Bias'] == pytest.approx(rs.iloc[idx]['Past bias'], abs=1e-6)

        rs_row = rs.iloc[idx]
        if pd.notna(rs_row['Stock on hand']):
            exp_ord = max(0, int(rs_row['Suggested stock (units)']) - int(rs_row['Stock on hand']))
            assert int(rs_row['To order (units)']) == exp_ord
            assert bool(rs_row['Restock soon']) == (rs_row['Forecast next 7 days'] > rs_row['Stock on hand'])

        s80 = sens[(sens['Series'] == s_name) & (sens['Service_Level'] == '80% (Standard)')].iloc[0]
        assert float(s80['Forecast_next_7d']) == pytest.approx(float(rs_row['Forecast next 7 days']), abs=1e-6)
        assert int(s80['Suggested_Stock']) == int(rs_row['Suggested stock (units)'])

    # Hyperparam tuning improvement math & weekly totals
    for _, row in tune.iterrows():
        calc_imp = round((row['Default_Mean_MAE'] - row['Tuned_Mean_MAE']) / row['Default_Mean_MAE'] * 100, 1)
        assert float(row['Improvement_%']) == pytest.approx(calc_imp, abs=0.15)

    assert int(wk['Lines'].sum()) == 2695
    assert int(wk['Units'].sum()) == 4283
    assert float(wk['Sales'].sum()) == pytest.approx(57881.0, abs=1e-6)
    assert int(wk['Days'].sum()) == 65
    assert int(wk['Transactions'].sum()) == 1606

    # eda_summary.txt key numbers match CSVs
    assert '2695 rows, 68 days, 179 products' in summary
    assert '2 closed and 1 unlogged days' in summary
    assert '36 rules kept, 32 significant' in summary
    assert 'TOTAL (all products): Linear regression (MASE 0.44)' in summary
