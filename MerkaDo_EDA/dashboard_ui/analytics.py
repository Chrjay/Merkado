"""Fast (~20-80ms) live analytics computations for filtered dashboard views.

Used by Tabs 2-5 whenever sidebar filters (Date range, Categories, Payment)
are active so every tab reacts immediately without re-running the full notebook.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations
import math
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

SUGGESTED_MODEL_MAP = {
    'smooth': 'Holt-Winters / Linear reg',
    'erratic': '7-day MA',
    'intermittent': 'Croston (SBA) / TSB',
    'lumpy': 'Croston (SBA) + buffer',
}

SERVICE_TIERS = [
    ('70% (Lean)', 1.0364, 0.15, 0.85),
    ('80% (Standard)', 1.2816, 0.10, 0.90),
    ('90% (High)', 1.6449, 0.05, 0.95),
    ('95% (Max Buffer)', 1.9600, 0.025, 0.975),
]
SERVICE_Z = [(lbl, z) for lbl, z, _, _ in SERVICE_TIERS]


def compute_abc_and_demand(
    open_df: pd.DataFrame,
    open_dates: pd.DatetimeIndex | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute ABC/Pareto classification and Syntetos-Boylan demand types from filtered open_df."""
    if open_df is None or open_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    valid = open_df[open_df['Product'].notna() & (open_df['Product'].astype(str).str.strip() != '')]
    if valid.empty:
        return pd.DataFrame(), pd.DataFrame()

    if open_dates is not None and len(open_dates):
        all_dates = pd.DatetimeIndex(sorted(pd.to_datetime(open_dates).unique()))
    else:
        all_dates = pd.DatetimeIndex(sorted(valid['Date'].unique()))
    n_open = max(1, len(all_dates))
    has_sales = 'Sales' in valid.columns
    agg_spec = {'Units': ('Base_Qty', 'sum')}
    if has_sales:
        agg_spec['Sales'] = ('Sales', 'sum')
    key_col = 'Sales' if has_sales else 'Units'

    abc = (
        valid.groupby('Product')
        .agg(**agg_spec)
        .sort_values(key_col, ascending=False)
        .reset_index()
    )
    tot_val = float(abc[key_col].sum()) or 1.0
    abc['Share_%'] = abc[key_col] / tot_val * 100.0
    abc['Cum_%'] = abc['Share_%'].cumsum()
    prev_cum = abc['Cum_%'] - abc['Share_%']
    abc['ABC'] = np.where(prev_cum < 80.0, 'A', np.where(prev_cum < 95.0, 'B', 'C'))

    daily_mat = (
        valid.assign(_qty_f=valid['Base_Qty'].astype(float))
        .pivot_table(index='Date', columns='Product', values='_qty_f', aggfunc='sum', fill_value=0.0)
        .reindex(all_dates, fill_value=0.0)
    )

    demand_rows = []
    for prod, abc_cls in zip(abc['Product'], abc['ABC']):
        vals = daily_mat[prod].values.astype(float)
        nz = vals[vals > 0]
        n_nz = len(nz)
        zero_pct = (1.0 - n_nz / n_open) * 100.0
        adi = n_open / max(n_nz, 1)
        cv2 = float((nz.std(ddof=0) / max(nz.mean(), 1e-9)) ** 2) if n_nz >= 2 else 0.0
        if adi < 1.32 and cv2 < 0.49:
            dtype = 'smooth'
        elif adi < 1.32:
            dtype = 'erratic'
        elif cv2 < 0.49:
            dtype = 'intermittent'
        else:
            dtype = 'lumpy'
        demand_rows.append({
            'Product': prod,
            'ABC': abc_cls,
            'ADI': round(adi, 2),
            'CV2': round(cv2, 2),
            'Demand_type': dtype,
            'Zero_sale_days_%': round(zero_pct, 1),
            'Suggested_model': SUGGESTED_MODEL_MAP[dtype],
        })

    return abc, pd.DataFrame(demand_rows)


def compute_market_basket(open_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute unique co-occurring pairs and directed rules with exact Fisher p-values.

    Groups by Trans_ID when available, falling back to Date (day-level baskets)
    for datasets without transaction IDs (such as the Aling Nena proxy log).
    """
    if open_df is None or open_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    valid = open_df[open_df['Product'].notna() & (open_df['Product'].astype(str).str.strip() != '')]
    if valid.empty:
        return pd.DataFrame(), pd.DataFrame()

    has_tx = 'Trans_ID' in valid.columns and valid['Trans_ID'].notna().any()
    group_col = 'Trans_ID' if has_tx else 'Date'
    raw_baskets = valid.groupby(group_col)['Product'].apply(lambda s: sorted(set(s.dropna().astype(str))))
    # Match merkado_eda.ipynb: compute Apriori & Fisher's exact test strictly over multi-item
    # baskets (>= 2 distinct items) so single-item visits do not artificially inflate lift or
    # Fisher's "neither" cell when sidebar filters are active.
    baskets = [items for items in raw_baskets if len(items) >= 2]
    n_baskets = len(baskets)
    if n_baskets < 2:
        return pd.DataFrame(), pd.DataFrame()

    item_counts: Counter[str] = Counter()
    pair_counts: Counter[tuple[str, str]] = Counter()
    for items in baskets:
        for it in items:
            item_counts[it] += 1
        for a, b in combinations(items, 2):
            pair_counts[(a, b)] += 1

    # Match notebook min_support=0.01 of multi-item baskets (floor 2 for small filtered slices)
    min_pair = max(2, math.ceil(0.01 * n_baskets))
    pairs_rows, rules_rows = [], []

    for (a, b), ab in pair_counts.items():
        if ab < min_pair:
            continue
        ca, cb = item_counts[a], item_counts[b]
        sup = ab / n_baskets
        lift = (ab * n_baskets) / max(ca * cb, 1)
        if lift < 1.0:
            continue
        table = [[ab, ca - ab], [cb - ab, max(0, n_baskets - ca - cb + ab)]]
        _, p_val = fisher_exact(table, alternative='greater')
        sig = bool(p_val < 0.05)

        conf_ab = ab / ca
        conf_ba = ab / cb
        best_a, best_b, best_conf = (a, b, conf_ab) if conf_ab >= conf_ba else (b, a, conf_ba)
        pairs_rows.append({
            'antecedents': best_a,
            'consequents': best_b,
            'baskets': int(ab),
            'support': sup,
            'confidence': best_conf,
            'lift': lift,
            'fisher_p': float(p_val),
            'significant': sig,
        })
        rules_rows.append({
            'antecedents': a, 'consequents': b, 'baskets': int(ab),
            'support': sup, 'confidence': conf_ab, 'lift': lift, 'fisher_p': float(p_val), 'significant': sig,
        })
        rules_rows.append({
            'antecedents': b, 'consequents': a, 'baskets': int(ab),
            'support': sup, 'confidence': conf_ba, 'lift': lift, 'fisher_p': float(p_val), 'significant': sig,
        })

    pairs_df = pd.DataFrame(pairs_rows)
    rules_df = pd.DataFrame(rules_rows)
    if not pairs_df.empty:
        pairs_df = pairs_df.sort_values(['significant', 'lift', 'baskets'], ascending=[False, False, False]).reset_index(drop=True)
    if not rules_df.empty:
        rules_df = rules_df.sort_values(['significant', 'lift', 'baskets'], ascending=[False, False, False]).reset_index(drop=True)
    return pairs_df, rules_df


PAYDAY_DAYS = {1, 14, 15, 16, 29, 30, 31}


def _croston_sba_7d(y: np.ndarray, alpha: float = 0.1) -> float:
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return 0.0
    z = float(y[nz[0]])
    p = float(nz[0] + 1)
    last = nz[0]
    for idx in nz[1:]:
        z = alpha * float(y[idx]) + (1.0 - alpha) * z
        p = alpha * float(idx - last) + (1.0 - alpha) * p
        last = idx
    return 7.0 * (1.0 - alpha / 2.0) * (z / max(p, 1.0))


def _tsb_7d(y: np.ndarray, alpha: float = 0.1, beta: float = 0.1) -> float:
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return 0.0
    z = float(y[nz[0]])
    prob = float(len(nz) / max(len(y), 1))
    for v in y:
        if v > 0:
            z = alpha * float(v) + (1.0 - alpha) * z
            prob = beta * 1.0 + (1.0 - beta) * prob
        else:
            prob = (1.0 - beta) * prob
    return 7.0 * prob * z


def holt_winters_fitted_and_future(
    y: np.ndarray,
    horizon: int = 7,
    alpha: float = 0.2,
    gamma: float = 0.2,
) -> tuple[np.ndarray, np.ndarray]:
    """Additive seasonal exponential smoothing (trend=None, period=7), matching notebook HW."""
    n = len(y)
    if n == 0:
        return np.zeros(0, dtype=float), np.zeros(horizon, dtype=float)
    if n < 14:
        fitted = np.empty(n, dtype=float)
        lvl = float(y[0])
        fitted[0] = max(0.0, lvl)
        for t in range(1, n):
            fitted[t] = max(0.0, lvl)
            lvl = alpha * float(y[t]) + (1.0 - alpha) * lvl
        return fitted, np.full(horizon, max(0.0, lvl), dtype=float)
    s = 7
    lvl = float(np.mean(y[:s]))
    season = [float(y[i] - lvl) for i in range(s)]
    fitted = np.empty(n, dtype=float)
    for i in range(s):
        fitted[i] = max(0.0, lvl + season[i])
    for t in range(s, n):
        si = t % s
        fitted[t] = max(0.0, lvl + season[si])
        lvl = alpha * (float(y[t]) - season[si]) + (1.0 - alpha) * lvl
        season[si] = gamma * (float(y[t]) - lvl) + (1.0 - gamma) * season[si]
    fut = np.array([max(0.0, lvl + season[(n + h) % s]) for h in range(horizon)], dtype=float)
    return fitted, fut


def _holt_winters_7d(y: np.ndarray, alpha: float = 0.2, gamma: float = 0.2) -> float:
    _, fut = holt_winters_fitted_and_future(y, horizon=7, alpha=alpha, gamma=gamma)
    return float(fut.sum())


def calendar_design(dates: pd.DatetimeIndex) -> np.ndarray:
    n = len(dates)
    X = np.zeros((n, 9), dtype=float)
    X[:, 0] = 1.0  # intercept
    dow = dates.day_of_week.to_numpy()
    X[np.arange(n), 1 + dow] = 1.0
    X[:, 8] = np.asarray(dates.day.isin(PAYDAY_DAYS), dtype=float)
    return X


_calendar_design = calendar_design


def ridge_calendar_daily(
    hist: np.ndarray,
    X_hist: np.ndarray,
    X_pred: np.ndarray,
    alpha: float = 5.0,
) -> np.ndarray:
    """Fit Calendar Ridge (intercept + weekday dummies + payday) and predict daily values."""
    if len(hist) == 0:
        return np.zeros(len(X_pred), dtype=float)
    if len(hist) < 7:
        return np.full(len(X_pred), max(0.0, float(hist.mean())), dtype=float)
    reg = np.eye(X_hist.shape[1], dtype=float) * alpha
    reg[0, 0] = 0.0  # never penalize intercept
    a_mat = X_hist.T @ X_hist + reg
    b_vec = X_hist.T @ hist
    try:
        w = np.linalg.solve(a_mat, b_vec)
    except np.linalg.LinAlgError:
        w, *_ = np.linalg.lstsq(a_mat, b_vec, rcond=None)
    return np.clip(X_pred @ w, 0.0, None)


def _ridge_calendar_7d(hist: np.ndarray, X_hist: np.ndarray, X_fut: np.ndarray, alpha: float = 5.0) -> float:
    return float(ridge_calendar_daily(hist, X_hist, X_fut, alpha=alpha).sum())


def _predict_models_7d(
    hist: np.ndarray,
    X_hist: np.ndarray | None = None,
    X_fut: np.ndarray | None = None,
) -> dict[str, float]:
    n = len(hist)
    naive = float(hist[-7:].sum()) if n >= 7 else float(hist.mean() * 7.0)
    ma7 = float(hist[-7:].mean() * 7.0) if n >= 1 else 0.0
    hw = _holt_winters_7d(hist)
    if X_hist is not None and X_fut is not None and n >= 7:
        lin = _ridge_calendar_7d(hist, X_hist, X_fut, alpha=5.0)
    elif n >= 3:
        x = np.arange(n, dtype=float)
        slope, intercept = np.polyfit(x, hist, 1)
        fut_x = np.arange(n, n + 7, dtype=float)
        lin = float(np.clip(slope * fut_x + intercept, 0.0, None).sum())
    else:
        lin = ma7
    crost = _croston_sba_7d(hist)
    tsb = _tsb_7d(hist)
    avg = float(np.mean([naive, ma7, hw, lin, crost, tsb]))
    return {
        'Naive (last week)': max(0.0, naive),
        '7-day MA': max(0.0, ma7),
        'Holt-Winters': max(0.0, hw),
        'Linear regression': max(0.0, lin),
        'Croston (SBA)': max(0.0, crost),
        'TSB': max(0.0, tsb),
        'Average': max(0.0, avg),
    }


def compute_filtered_forecast(
    open_df: pd.DataFrame,
    base_restock: pd.DataFrame | None = None,
    top_n: int = 15,
    open_dates: pd.DatetimeIndex | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Full 7-model rolling-origin 7-day backtest & restock planner on filtered open_df.

    Runs all 7 notebook models (Naive, 7-day MA, Holt-Winters, Calendar Ridge,
    Croston SBA, TSB, Average) in pure NumPy (~50-120ms).
    Returns (fc7_df, fc7_sd_df, restock_df, sens_df).
    """
    if open_df is None or open_df.empty:
        empty = pd.DataFrame()
        return empty, empty, empty, empty

    valid = open_df[open_df['Product'].notna() & (open_df['Product'].astype(str).str.strip() != '')]
    if valid.empty:
        empty = pd.DataFrame()
        return empty, empty, empty, empty

    abc_df, demand_df = compute_abc_and_demand(valid, open_dates=open_dates)
    dtype_map = dict(zip(demand_df['Product'], demand_df['Demand_type'])) if not demand_df.empty else {}

    stock_lookup: dict[str, float] = {}
    if base_restock is not None and 'Stock on hand' in base_restock.columns:
        for _, r in base_restock.iterrows():
            if pd.notna(r['Stock on hand']):
                stock_lookup[str(r['Series'])] = float(r['Stock on hand'])

    if open_dates is not None and len(open_dates):
        all_dates = pd.DatetimeIndex(sorted(pd.to_datetime(open_dates).unique()))
    else:
        all_dates = pd.DatetimeIndex(sorted(valid['Date'].unique()))
    n_days = len(all_dates)
    fut_dates = pd.date_range(all_dates.max() + pd.Timedelta(days=1), periods=7, freq='D')
    X_all = calendar_design(all_dates)
    X_next = calendar_design(fut_dates)

    daily_mat = (
        valid.assign(_qty_f=valid['Base_Qty'].astype(float))
        .pivot_table(index='Date', columns='Product', values='_qty_f', aggfunc='sum', fill_value=0.0)
        .reindex(all_dates, fill_value=0.0)
    )
    tot_series = valid.groupby('Date')['Base_Qty'].sum().reindex(all_dates, fill_value=0.0).values.astype(float)

    series_items: list[tuple[str, np.ndarray, str]] = [('TOTAL (all products)', tot_series, 'aggregate')]
    for prod in abc_df.head(top_n)['Product'].tolist():
        if prod in daily_mat.columns:
            series_items.append((str(prod), daily_mat[prod].values.astype(float), dtype_map.get(prod, 'intermittent')))

    model_names = ['Naive (last week)', '7-day MA', 'Holt-Winters', 'Linear regression', 'Croston (SBA)', 'TSB', 'Average']
    can_backtest = n_days >= 14
    min_train = 14 if n_days >= 21 else 7
    # Match merkado_eda.ipynb HOLDOUT_DAYS=28 rolling window when history is long enough (22 windows)
    start_origin = max(min_train, n_days - 28) if n_days >= 35 else min_train
    origins = list(range(start_origin, n_days - 6)) if can_backtest else []

    fc7_rows, sd_rows, rs_rows, sens_rows = [], [], [], []

    for name, y, dtype in series_items:
        preds_next = _predict_models_7d(y, X_all, X_next)
        chosen_errs: np.ndarray | None = None

        if can_backtest and origins:
            errs = {m: [] for m in model_names}
            signed = {m: [] for m in model_names}
            for o in origins:
                hist = y[:o]
                actual_7 = float(y[o:o + 7].sum())
                p_o = _predict_models_7d(hist, X_all[:o], X_all[o:o + 7])
                for m in model_names:
                    errs[m].append(abs(actual_7 - p_o[m]))
                    signed[m].append(p_o[m] - actual_7)
            maes = {m: float(np.mean(errs[m])) for m in model_names}
            sds = {m: float(np.std(errs[m], ddof=1)) if len(errs[m]) > 1 else 0.0 for m in model_names}
            chosen = min(model_names, key=lambda m: maes[m])
            naive_mae = maes['Naive (last week)']
            if maes[chosen] < 1e-9:
                mase = 0.0
            elif naive_mae < 1e-9:
                mase = float('nan')
            else:
                mase = round(maes[chosen] / naive_mae, 2)
            chosen_errs = np.asarray(signed[chosen], dtype=float)
            bias = round(float(np.mean(chosen_errs)), 1)
            res_sd = float(np.std(chosen_errs, ddof=1)) if len(chosen_errs) > 1 else max(maes[chosen], 1.0)
            why = f'lowest full 7-model backtest MAE ({len(origins)} windows)'
        else:
            # Short slice (<14 days): no rolling backtest possible; store each model's next-7d prediction instead of fake 0.0 MAE
            maes = {m: round(preds_next[m], 1) for m in model_names}
            sds = {m: 0.0 for m in model_names}
            chosen = '7-day MA'
            mase = float('nan')
            bias = float('nan')
            sd_d = float(y.std(ddof=1)) if n_days > 1 else math.sqrt(max(float(y.mean()), 0.25))
            res_sd = max(sd_d, math.sqrt(max(float(y.mean()), 0.25))) * math.sqrt(7.0)
            why = f'short range ({n_days}d < 14d backtest min): showing next-7-day predictions instead of MAE'

        fc_next = round(preds_next[chosen], 1)

        def _tier_bounds(z_val: float, q_lo: float, q_hi: float) -> tuple[int, int, int]:
            if chosen_errs is not None and len(chosen_errs) >= 2:
                # Exact merkado_eda.ipynb asymmetric empirical residual quantile formula
                lo_f = max(0.0, fc_next - float(np.quantile(chosen_errs, q_hi)))
                hi_f = max(0.0, fc_next - float(np.quantile(chosen_errs, q_lo)))
                if hi_f < fc_next or lo_f > fc_next:
                    lo_f, hi_f = min(lo_f, fc_next), max(hi_f, fc_next)
                hi_i = int(math.ceil(hi_f))
                return int(round(lo_f)), hi_i, hi_i
            half_t = z_val * max(res_sd, math.sqrt(max(fc_next, 1.0)))
            lo_i = max(0, int(math.floor(fc_next - half_t)))
            hi_i = max(int(math.ceil(fc_next)), int(math.ceil(fc_next + half_t)))
            return lo_i, hi_i, hi_i

        lo_80, hi_80, sug = _tier_bounds(1.2816, 0.10, 0.90)
        on_hand = stock_lookup.get(name, np.nan)
        to_order = max(0, int(sug - round(on_hand))) if pd.notna(on_hand) else np.nan
        urgent = bool(fc_next > on_hand) if pd.notna(on_hand) else False

        fc_row = {'Series': name, **{m: round(maes[m], 2) for m in model_names},
                  'Chosen': chosen, 'MAE_SD': round(sds[chosen], 2), 'MASE': mase, 'Bias': bias,
                  'Backtest_weeks': len(origins),
                  'Demand type': dtype, 'Why': why}
        fc7_rows.append(fc_row)
        sd_rows.append({'Series': name, **{m: round(sds[m], 2) for m in model_names}})
        rs_rows.append({
            'Series': name,
            'Model': chosen,
            'Forecast next 7 days': fc_next,
            'Past bias': bias,
            '80% range': f'{lo_80} to {hi_80}',
            'Suggested stock (units)': sug,
            'Backtest weeks': len(origins),
            'Why this model': why,
            'Stock on hand': on_hand,
            'To order (units)': to_order,
            'Restock soon': urgent,
        })

        for tier_lbl, z, q_lo, q_hi in SERVICE_TIERS:
            lo_t, hi_t, sug_t = _tier_bounds(z, q_lo, q_hi)
            ord_t = max(0, int(sug_t - round(on_hand))) if pd.notna(on_hand) else sug_t
            sens_rows.append({
                'Series': name,
                'Service_Level': tier_lbl,
                'Low_Unit': lo_t,
                'High_Unit': hi_t,
                'Suggested_Stock': sug_t,
                'To_Order': ord_t,
            })

    return pd.DataFrame(fc7_rows), pd.DataFrame(sd_rows), pd.DataFrame(rs_rows), pd.DataFrame(sens_rows)
