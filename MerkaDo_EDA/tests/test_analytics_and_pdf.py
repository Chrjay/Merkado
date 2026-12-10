"""Regression tests for dashboard_ui.analytics and dashboard_ui.pdf_report."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dashboard_ui.analytics import (
    SERVICE_Z,
    compute_abc_and_demand,
    compute_filtered_forecast,
    compute_market_basket,
)
from dashboard_ui.pdf_report import build_owner_report_pdf

ROOT = Path(__file__).resolve().parents[1]
STORE_LOG = ROOT / 'data' / 'store_log.csv'
LIVE_REPORTS = ROOT / 'reports' / 'supabase_live'

ALL_7_MODELS = [
    'Naive (last week)',
    '7-day MA',
    'Holt-Winters',
    'Linear regression',
    'Croston (SBA)',
    'TSB',
    'Average',
]


@pytest.fixture(scope='module')
def store_open_df() -> pd.DataFrame:
    df = pd.read_csv(STORE_LOG, encoding='utf-8-sig')
    df['Date'] = pd.to_datetime(df['Date'])
    df['Base_Qty'] = df['Qty'] * df['Pack_Multiplier']
    df['Sales'] = df['Qty'] * df['UnitPrice']
    return df[df['Store_Open'] != 0].copy()


@pytest.fixture(scope='module')
def base_restock_df() -> pd.DataFrame:
    return pd.read_csv(LIVE_REPORTS / 'restock_next7.csv', encoding='utf-8-sig')


# ---------------------------------------------------------------------------
# compute_filtered_forecast
# ---------------------------------------------------------------------------


def test_forecast_all_7_models_and_ridge_beats_naive_oct_nov(
    store_open_df: pd.DataFrame,
    base_restock_df: pd.DataFrame,
) -> None:
    oct_nov = store_open_df[
        (store_open_df['Date'] >= '2026-10-01') & (store_open_df['Date'] <= '2026-11-30')
    ].copy()
    fc7_df, fc7_sd_df, restock_df, sens_df = compute_filtered_forecast(
        oct_nov, base_restock=base_restock_df, top_n=15
    )

    assert len(fc7_df) == 16  # TOTAL + top 15 SKUs
    assert len(fc7_sd_df) == 16
    assert len(restock_df) == 16
    assert len(sens_df) == 16 * len(SERVICE_Z)

    for model in ALL_7_MODELS:
        assert model in fc7_df.columns, f'Missing model {model} in fc7_df'
        assert model in fc7_sd_df.columns, f'Missing model {model} in fc7_sd_df'
        assert fc7_df[model].notna().all()
        assert (fc7_df[model] >= 0).all()

    # Holt-Winters must be actively computed and finite
    assert 'Holt-Winters' in fc7_df.columns
    assert np.isfinite(fc7_df['Holt-Winters']).all()
    assert fc7_df['Holt-Winters'].sum() > 0

    # Calendar Ridge ('Linear regression') must beat Naive (last week) on Oct 1 - Nov 30
    tot = fc7_df[fc7_df['Series'] == 'TOTAL (all products)'].iloc[0]
    assert tot['Backtest_weeks'] > 0
    assert tot['Linear regression'] < tot['Naive (last week)']
    assert tot['MASE'] < 1.0
    assert fc7_df['Linear regression'].mean() < fc7_df['Naive (last week)'].mean()

    # Restock & sensitivity consistency
    for _, row in restock_df.iterrows():
        lo_s, hi_s = [int(x.strip()) for x in str(row['80% range']).split('to')]
        assert 0 <= lo_s <= hi_s
        assert int(row['Suggested stock (units)']) == hi_s
        assert row['Forecast next 7 days'] >= 0
        if pd.notna(row['Stock on hand']):
            expected_order = max(0, int(row['Suggested stock (units)']) - int(round(row['Stock on hand'])))
            assert int(row['To order (units)']) == expected_order

    tier_order = [lbl for lbl, _ in SERVICE_Z]
    for _, grp in sens_df.groupby('Series'):
        ordered = grp.set_index('Service_Level').loc[tier_order]
        assert ordered['Suggested_Stock'].is_monotonic_increasing


@pytest.mark.parametrize(
    'start_date,end_date,expected_days',
    [
        ('2026-12-01', '2026-12-07', 7),
        ('2026-12-07', '2026-12-07', 1),
    ],
)
def test_forecast_short_slices_no_crash_and_no_fake_zero_mae(
    store_open_df: pd.DataFrame,
    base_restock_df: pd.DataFrame,
    start_date: str,
    end_date: str,
    expected_days: int,
) -> None:
    sliced = store_open_df[
        (store_open_df['Date'] >= start_date) & (store_open_df['Date'] <= end_date)
    ].copy()
    assert sliced['Date'].nunique() == expected_days

    fc7_df, fc7_sd_df, restock_df, sens_df = compute_filtered_forecast(
        sliced, base_restock=base_restock_df, top_n=10
    )

    assert not fc7_df.empty
    assert not fc7_sd_df.empty
    assert not restock_df.empty
    assert not sens_df.empty
    assert (fc7_df['Backtest_weeks'] == 0).all()
    assert fc7_df['MASE'].isna().all()
    assert fc7_df['Bias'].isna().all()
    assert fc7_df['Why'].str.contains('short range', case=False).all()

    # On TOTAL, short slices store positive next-7d predictions, never fake 0.0 MAE
    tot = fc7_df[fc7_df['Series'] == 'TOTAL (all products)'].iloc[0]
    for model in ALL_7_MODELS:
        assert np.isfinite(tot[model])
        assert tot[model] > 0.0, f'{model} emitted fake 0.0 on {expected_days}-day slice'


@pytest.mark.parametrize('empty_input', [pd.DataFrame(), None])
def test_forecast_empty_slice_returns_empty_frames(empty_input: pd.DataFrame | None) -> None:
    fc7_df, fc7_sd_df, restock_df, sens_df = compute_filtered_forecast(empty_input)
    assert fc7_df.empty
    assert fc7_sd_df.empty
    assert restock_df.empty
    assert sens_df.empty


# ---------------------------------------------------------------------------
# compute_abc_and_demand
# ---------------------------------------------------------------------------


def test_abc_and_demand_full_slice(store_open_df: pd.DataFrame) -> None:
    abc_df, demand_df = compute_abc_and_demand(store_open_df)

    assert len(abc_df) == store_open_df['Product'].nunique() == 187
    assert len(demand_df) == 187
    assert int(abc_df['Units'].sum()) == 4283
    assert float(abc_df['Sales'].sum()) == pytest.approx(57881.0, abs=1e-6)
    assert abc_df['Sales'].is_monotonic_decreasing
    assert float(abc_df['Share_%'].sum()) == pytest.approx(100.0, abs=1e-6)
    assert float(abc_df['Cum_%'].iloc[-1]) == pytest.approx(100.0, abs=1e-6)
    assert set(abc_df['ABC'].unique()) <= {'A', 'B', 'C'}
    assert set(demand_df['Demand_type'].unique()) <= {'smooth', 'erratic', 'intermittent', 'lumpy'}
    assert (demand_df['ADI'] >= 1.0).all()
    assert (demand_df['CV2'] >= 0.0).all()
    assert ((demand_df['Zero_sale_days_%'] >= 0.0) & (demand_df['Zero_sale_days_%'] <= 100.0)).all()


def test_abc_and_demand_filtered_and_single_row(store_open_df: pd.DataFrame) -> None:
    filtered = store_open_df[
        (store_open_df['Category'] == 'Drinks & Coffee') & (store_open_df['PaymentType'] == 'GCash')
    ].copy()
    abc_df, demand_df = compute_abc_and_demand(filtered)

    assert len(abc_df) == filtered['Product'].nunique()
    assert len(demand_df) == len(abc_df)
    assert int(abc_df['Units'].sum()) == int(filtered['Base_Qty'].sum())
    assert float(abc_df['Sales'].sum()) == pytest.approx(float(filtered['Sales'].sum()), abs=1e-6)

    # Single-row edge case (n_open=1, n_nz=1 -> ADI=1.0, CV2=0.0 -> smooth)
    one_row = filtered.iloc[[0]].copy()
    abc1, dem1 = compute_abc_and_demand(one_row)
    assert len(abc1) == 1 and len(dem1) == 1
    assert dem1.iloc[0]['ADI'] == 1.0
    assert dem1.iloc[0]['CV2'] == 0.0
    assert dem1.iloc[0]['Demand_type'] == 'smooth'
    assert dem1.iloc[0]['Zero_sale_days_%'] == 0.0


@pytest.mark.parametrize('empty_input', [pd.DataFrame(), None])
def test_abc_and_demand_empty(empty_input: pd.DataFrame | None) -> None:
    abc_df, demand_df = compute_abc_and_demand(empty_input)
    assert abc_df.empty
    assert demand_df.empty


# ---------------------------------------------------------------------------
# compute_market_basket
# ---------------------------------------------------------------------------


def test_market_basket_full_slice(store_open_df: pd.DataFrame) -> None:
    pairs_df, rules_df = compute_market_basket(store_open_df)

    assert not pairs_df.empty
    assert not rules_df.empty
    assert len(rules_df) == 2 * len(pairs_df)
    assert (pairs_df['lift'] >= 1.0).all()
    assert (rules_df['lift'] >= 1.0).all()
    assert ((pairs_df['support'] > 0) & (pairs_df['support'] <= 1)).all()
    assert ((pairs_df['confidence'] > 0) & (pairs_df['confidence'] <= 1)).all()
    assert ((pairs_df['fisher_p'] >= 0) & (pairs_df['fisher_p'] <= 1)).all()
    assert (pairs_df['significant'] == (pairs_df['fisher_p'] < 0.05)).all()
    assert (rules_df['significant'] == (rules_df['fisher_p'] < 0.05)).all()


def test_market_basket_filtered_slice(store_open_df: pd.DataFrame) -> None:
    filtered = store_open_df[
        (store_open_df['Date'] >= '2026-10-01')
        & (store_open_df['Date'] <= '2026-11-15')
        & (store_open_df['PaymentType'] == 'Cash')
    ].copy()
    pairs_df, rules_df = compute_market_basket(filtered)

    assert not pairs_df.empty
    assert len(rules_df) == 2 * len(pairs_df)
    assert (pairs_df['baskets'] >= 2).all()
    assert (pairs_df['lift'] >= 1.0).all()


def test_market_basket_empty_and_edge_cases(store_open_df: pd.DataFrame) -> None:
    for empty_in in (pd.DataFrame(), None):
        p, r = compute_market_basket(empty_in)
        assert p.empty and r.empty

    # Missing Trans_ID column
    no_tx = store_open_df.drop(columns=['Trans_ID']).head(20).copy()
    p, r = compute_market_basket(no_tx)
    assert p.empty and r.empty

    # Single basket (< 2 baskets)
    first_tx = store_open_df['Trans_ID'].iloc[0]
    one_tx = store_open_df[store_open_df['Trans_ID'] == first_tx].copy()
    p, r = compute_market_basket(one_tx)
    assert p.empty and r.empty


# ---------------------------------------------------------------------------
# build_owner_report_pdf
# ---------------------------------------------------------------------------


def _build_sections_from_frames(
    restock_df: pd.DataFrame,
    pairs_df: pd.DataFrame,
    abc_df: pd.DataFrame,
    demand_df: pd.DataFrame,
) -> list[tuple[str, list[tuple[str, str, str]]]]:
    rs_items: list[tuple[str, str, str]] = []
    for _, r in restock_df[~restock_df['Series'].str.startswith('TOTAL')].head(6).iterrows():
        sug = int(r['Suggested stock (units)'])
        fc = float(r['Forecast next 7 days'])
        name = str(r['Series'])
        if pd.isna(r.get('Stock on hand')):
            rs_items.append((f'Check shelf: {name} · CHECK SHELF', f'Target: {sug} · Forecast: {fc:.1f}', 'check'))
        else:
            ord_u = int(r['To order (units)'])
            on_h = int(r['Stock on hand'])
            kind = 'urgent' if (on_h == 0 or bool(r.get('Restock soon'))) else ''
            rs_items.append((f'Order +{ord_u} {name}', f'Target: {sug} · On hand: {on_h} · Forecast: {fc:.1f}', kind))

    bundle_items: list[tuple[str, str, str]] = []
    if pairs_df is not None and not pairs_df.empty:
        for _, r in pairs_df.head(4).iterrows():
            bundle_items.append((
                f'Bundle: {r["antecedents"]} + {r["consequents"]}',
                f'{int(r["baskets"])} baskets · {r["lift"]:.2f}× lift · conf {r["confidence"]*100:.0f}%',
                '',
            ))

    slow_items: list[tuple[str, str, str]] = []
    if not abc_df.empty and not demand_df.empty:
        merged = abc_df.merge(demand_df[['Product', 'Demand_type', 'Zero_sale_days_%']], on='Product', how='left')
        slow = merged[(merged['ABC'] == 'C') & (merged['Demand_type'].isin(['intermittent', 'lumpy']))].head(6)
        for _, r in slow.iterrows():
            slow_items.append((
                str(r['Product']),
                f'Class C · {r["Demand_type"]} · {int(r["Zero_sale_days_%"])}% zero-sale days',
                '',
            ))

    return [
        ('01 · Restock Soon', rs_items),
        ('02 · Bundle & Shelve Together', bundle_items),
        ('03 · Slow-Moving Watchlist', slow_items),
    ]


def test_build_owner_report_pdf_unfiltered() -> None:
    abc_df = pd.read_csv(LIVE_REPORTS / 'abc_analysis.csv', encoding='utf-8-sig')
    demand_df = pd.read_csv(LIVE_REPORTS / 'demand_types.csv', encoding='utf-8-sig')
    pairs_df = pd.read_csv(LIVE_REPORTS / 'apriori_pairs.csv', encoding='utf-8-sig')
    restock_df = pd.read_csv(LIVE_REPORTS / 'restock_next7.csv', encoding='utf-8-sig')
    sections = _build_sections_from_frames(restock_df, pairs_df, abc_df, demand_df)

    pdf_bytes = build_owner_report_pdf(
        title='Weekly Store Owner Report',
        dataset_label='Live Store (Supabase) · Oct 01 – Dec 07, 2026',
        sections=sections,
        stats_line='₱57,881 total (65 open days · ₱890/day)',
        tl=False,
    )

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b'%PDF-')
    assert b'%%EOF' in pdf_bytes[-64:]
    assert len(pdf_bytes) > 5_000


def test_build_owner_report_pdf_filtered_and_tagalog(
    store_open_df: pd.DataFrame,
    base_restock_df: pd.DataFrame,
) -> None:
    filtered = store_open_df[
        (store_open_df['Date'] >= '2026-10-01')
        & (store_open_df['Date'] <= '2026-11-30')
        & (store_open_df['PaymentType'] == 'Cash')
    ].copy()
    abc_df, demand_df = compute_abc_and_demand(filtered)
    pairs_df, _ = compute_market_basket(filtered)
    _, _, restock_df, _ = compute_filtered_forecast(filtered, base_restock=base_restock_df)
    sections = _build_sections_from_frames(restock_df, pairs_df, abc_df, demand_df)

    pdf_en = build_owner_report_pdf(
        title='Weekly Store Owner Report',
        dataset_label='Live Store (Supabase) · Oct 01 – Nov 30, 2026 (Filtered)',
        sections=sections,
        stats_line=f'₱{filtered["Sales"].sum():,.0f} total',
        tl=False,
    )
    pdf_tl = build_owner_report_pdf(
        title='Lingguhang Ulat sa May-ari',
        dataset_label='Live Store (Supabase) · Oct 01 – Nov 30, 2026 (Filtered)',
        sections=sections,
        stats_line=f'₱{filtered["Sales"].sum():,.0f} total',
        tl=True,
    )

    for blob in (pdf_en, pdf_tl):
        assert isinstance(blob, bytes)
        assert blob.startswith(b'%PDF-')
        assert b'%%EOF' in blob[-64:]
        assert len(blob) > 5_000


def test_build_owner_report_pdf_empty_sections_and_long_text() -> None:
    empty_pdf = build_owner_report_pdf(
        title='Weekly Store Owner Report',
        dataset_label='Empty Slice (Filtered)',
        sections=[
            ('01 · Restock Soon', []),
            ('02 · Bundle & Shelve Together', []),
            ('03 · Slow-Moving Watchlist', []),
        ],
        stats_line='',
        tl=False,
    )
    assert empty_pdf.startswith(b'%PDF-')
    assert b'%%EOF' in empty_pdf[-64:]

    long_pdf = build_owner_report_pdf(
        title='Weekly Store Owner Report',
        dataset_label='Long Labels Test',
        sections=[
            (
                '01 · Restock Soon',
                [('Order +99 ' + 'Very Long Sari-Sari Product Name ' * 5, 'Sub ' * 30, 'urgent')],
            ),
            ('02 · Bundle & Shelve Together', []),
            ('03 · Slow-Moving Watchlist', []),
        ],
        stats_line='₱1,000 total',
        tl=True,
    )
    assert long_pdf.startswith(b'%PDF-')
    assert b'%%EOF' in long_pdf[-64:]
