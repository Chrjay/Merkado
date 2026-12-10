"""Tab 4: Demand Forecasting & Interactive Restock Planner."""
from html import escape
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard_ui.analytics import (
    calendar_design,
    compute_filtered_forecast,
    holt_winters_fitted_and_future,
    ridge_calendar_daily,
)
from dashboard_ui.components import (
    AMBER, CLAY, PLOT_CONFIG, SURFACE, TEAL, TEAL_900, TEAL_SOFT,
    card_header, chart_ink, insight_banner, style_fig,
)
from dashboard_ui.data import PAYDAY_DAYS, DashboardContext

MODEL_CANDIDATES = ['Naive (last week)', '7-day MA', 'Holt-Winters', 'Linear regression', 'Croston (SBA)', 'TSB', 'Average']


def _croston_sba_fitted(y: np.ndarray, alpha: float = 0.1) -> np.ndarray:
    n = len(y)
    if n == 0:
        return np.zeros(0, dtype=float)
    fitted = np.zeros(n, dtype=float)
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return fitted
    z = float(y[nz[0]])
    p = float(nz[0] + 1)
    last = int(nz[0])
    rate = (1.0 - alpha / 2.0) * (z / max(p, 1.0))
    for t in range(n):
        fitted[t] = rate
        if t > last and y[t] > 0:
            z = alpha * float(y[t]) + (1.0 - alpha) * z
            p = alpha * float(t - last) + (1.0 - alpha) * p
            last = t
            rate = (1.0 - alpha / 2.0) * (z / max(p, 1.0))
    return np.clip(fitted, 0.0, None)


def _tsb_fitted(y: np.ndarray, alpha: float = 0.1, beta: float = 0.1) -> np.ndarray:
    n = len(y)
    if n == 0:
        return np.zeros(0, dtype=float)
    fitted = np.zeros(n, dtype=float)
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return fitted
    z = float(y[nz[0]])
    prob = float(len(nz) / max(n, 1))
    for t in range(n):
        fitted[t] = prob * z
        if y[t] > 0:
            z = alpha * float(y[t]) + (1.0 - alpha) * z
            prob = beta * 1.0 + (1.0 - beta) * prob
        else:
            prob = (1.0 - beta) * prob
    return np.clip(fitted, 0.0, None)


def _fit_model_daily(s: pd.Series, model_name: str, X_all: np.ndarray) -> pd.Series:
    n = len(s)
    if n == 0:
        return pd.Series(dtype=float)
    y = s.values.astype(float)
    if model_name == '7-day MA':
        return s.shift(1).rolling(7, min_periods=1).mean().bfill().fillna(0.0).clip(lower=0.0)
    if model_name == 'Naive (last week)':
        return s.shift(7).fillna(s.shift(1)).bfill().fillna(0.0).clip(lower=0.0)
    if model_name == 'Linear regression':
        if n >= 7:
            return pd.Series(ridge_calendar_daily(y, X_all, X_all, alpha=5.0), index=s.index)
        if n >= 2:
            idx_x = np.arange(n, dtype=float)
            coef = np.polyfit(idx_x, y, 1)
            return pd.Series(np.clip(np.polyval(coef, idx_x), 0.0, None), index=s.index)
        return s.clip(lower=0.0).copy()
    if model_name == 'Holt-Winters':
        hw_fit, _ = holt_winters_fitted_and_future(y, horizon=7)
        return pd.Series(hw_fit, index=s.index)
    if model_name == 'Croston (SBA)':
        return pd.Series(_croston_sba_fitted(y), index=s.index)
    if model_name == 'TSB':
        return pd.Series(_tsb_fitted(y), index=s.index)
    # Average of all 6 base models
    base_fits = [
        _fit_model_daily(s, m, X_all).values
        for m in ('Naive (last week)', '7-day MA', 'Holt-Winters', 'Linear regression', 'Croston (SBA)', 'TSB')
    ]
    return pd.Series(np.mean(base_fits, axis=0), index=s.index)


def _build_series_timeline(
    raw_open: pd.DataFrame,
    restock_df: pd.DataFrame,
    series_name: str,
    chosen_model: str,
    open_dates: pd.DatetimeIndex | None = None,
):
    if open_dates is not None and len(open_dates):
        all_dates = pd.DatetimeIndex(sorted(pd.to_datetime(open_dates).unique()))
    elif raw_open is not None and len(raw_open):
        all_dates = pd.DatetimeIndex(sorted(raw_open['Date'].unique()))
    else:
        empty_idx = pd.DatetimeIndex([])
        empty_s = pd.Series(dtype=float, index=empty_idx)
        return empty_idx, empty_s, empty_s, empty_idx, np.zeros(0), np.zeros(0), np.zeros(0), 0.0, 0.0, 0.0, 'Units', False

    is_php = series_name == 'TOTAL (PHP)'
    unit_lbl = 'PHP (₱)' if is_php else 'Units'
    if is_php and 'Sales' in raw_open.columns:
        day_s = raw_open.groupby('Date')['Sales'].sum().reindex(all_dates, fill_value=0.0)
    elif series_name.startswith('TOTAL'):
        day_s = raw_open.groupby('Date')['Base_Qty'].sum().reindex(all_dates, fill_value=0.0)
    else:
        sub_raw = raw_open[raw_open['Product'] == series_name]
        day_s = sub_raw.groupby('Date')['Base_Qty'].sum().reindex(all_dates, fill_value=0.0)
    s = day_s.astype(float)
    X_all = calendar_design(all_dates)
    fitted = _fit_model_daily(s, chosen_model, X_all)

    rs_match = restock_df[restock_df['Series'] == series_name]
    if len(rs_match):
        r_row = rs_match.iloc[0]
        fc_7 = float(r_row['Forecast next 7 days'])
        rng_parts = str(r_row['80% range']).split(' to ')
        lo_7 = float(rng_parts[0]) if len(rng_parts) == 2 else max(0.0, fc_7 * 0.75)
        hi_7 = float(rng_parts[1]) if len(rng_parts) == 2 else fc_7 * 1.25
    else:
        fc_7 = float(fitted.tail(7).sum())
        lo_7, hi_7 = max(0.0, fc_7 * 0.75), fc_7 * 1.25

    fut_dates = pd.date_range(all_dates.max() + pd.Timedelta(days=1), periods=7, freq='D')
    X_fut = calendar_design(fut_dates)
    raw_w = np.ones(7, dtype=float)
    if chosen_model == 'Linear regression' and len(s) >= 7:
        cand = ridge_calendar_daily(s.values, X_all, X_fut, alpha=5.0)
        if float(cand.sum()) > 1e-6:
            raw_w = np.maximum(cand, 0.01)
    elif chosen_model == 'Holt-Winters' and len(s) >= 14:
        _, cand = holt_winters_fitted_and_future(s.values, horizon=7)
        if float(cand.sum()) > 1e-6:
            raw_w = np.maximum(cand, 0.01)
    elif chosen_model == 'Naive (last week)' and float(s.mean()) > 0:
        dow_means = s.groupby(s.index.dayofweek).mean()
        raw_w = np.array([max(float(dow_means.get(d.dayofweek, s.mean())), 0.01) for d in fut_dates])
    elif chosen_model == 'Average' and len(s) >= 7:
        cand_lin = ridge_calendar_daily(s.values, X_all, X_fut, alpha=5.0)
        _, cand_hw = holt_winters_fitted_and_future(s.values, horizon=7)
        cand = 0.5 * cand_lin + 0.5 * cand_hw
        if float(cand.sum()) > 1e-6:
            raw_w = np.maximum(cand, 0.01)
    weights = raw_w / max(float(raw_w.mean()), 1e-9)

    fc_daily = (fc_7 / 7.0) * weights
    lo_daily = np.clip((lo_7 / 7.0) * weights, 0.0, None)
    hi_daily = np.clip((hi_7 / 7.0) * weights, 0.0, None)
    return all_dates, s, fitted, fut_dates, fc_daily, lo_daily, hi_daily, fc_7, lo_7, hi_7, unit_lbl, is_php


def _shelf_status(s_val, fc_val, sug_val, tl: bool) -> str:
    if pd.isna(s_val):
        return 'Di naitala · Bilangin' if tl else 'Unrecorded · Check shelf'
    if int(round(float(s_val))) == 0:
        return 'Ubos na (0) · Urgent' if tl else 'Out of stock (0) · Urgent'
    if float(fc_val) > float(s_val):
        return 'Kulang sa forecast · Urgent' if tl else 'Below 7d forecast · Urgent'
    if int(sug_val) > int(round(float(s_val))):
        return 'Dagdagan (buffer)' if tl else 'Top-up safety buffer'
    return 'Sapat ang stock' if tl else 'Sufficient stock'


def render(ctx: DashboardContext) -> None:
    tl = ctx.tl
    is_filtered = ctx.active_filters > 0 and ctx.open_df is not None
    if is_filtered:
        fc7_df, fc7_sd_df, restock_df, sens_df = compute_filtered_forecast(
            ctx.open_df, base_restock=ctx.restock_df, open_dates=ctx.open_dates
        )
        tune_df = None
        hist_src = ctx.open_df
        tl_open_dates = ctx.open_dates
    else:
        fc7_df, fc7_sd_df, restock_df = ctx.fc7_df, ctx.fc7_sd_df, ctx.restock_df
        tune_df, sens_df = ctx.tune_df, ctx.sens_df
        hist_src = ctx.raw_df
        tl_open_dates = None

    if fc7_df is None or fc7_df.empty or restock_df is None or restock_df.empty:
        st.info('Walang sapat na data para sa napiling filter.' if (is_filtered and tl) else 'Forecast outputs not found for the active selection.')
        return

    fc7 = fc7_df.rename(columns={fc7_df.columns[0]: 'Series'}).copy()
    model_cols = [c for c in MODEL_CANDIDATES if c in fc7.columns]
    has_backtest = not ('Backtest_weeks' in fc7.columns and (fc7['Backtest_weeks'] == 0).all())
    mase_ok = int((fc7['MASE'] < 1.0).sum()) if (has_backtest and 'MASE' in fc7.columns) else 0
    tot_row = fc7[fc7['Series'].str.startswith('TOTAL')]
    tot_sug = int(restock_df[~restock_df['Series'].str.startswith('TOTAL')]['Suggested stock (units)'].sum())
    fc_pills = [f'{len(fc7)} tracked series', f'{tot_sug:,} suggested units']
    if is_filtered:
        fc_pills.insert(0, 'Base sa filter' if tl else 'Live filtered view')
    if has_backtest:
        if len(tot_row):
            tot_mase = tot_row.iloc[0]['MASE']
            mase_str = f' (MASE {tot_mase:.2f})' if pd.notna(tot_mase) else ''
            tot_summary = f'Store-wide winner: <b>{escape(str(tot_row.iloc[0]["Chosen"]))}</b>{mase_str}; '
        else:
            tot_summary = ''
        fc_headline = (
            f'{tot_summary}<b>{mase_ok} of {len(fc7)}</b> series achieve <b>MASE &lt; 1.0</b> across rolling backtests, '
            f'with <b>{tot_sug:,} units</b> recommended across top SKUs next week.'
        )
    else:
        n_sel_days = len(tl_open_dates) if (tl_open_dates is not None and len(tl_open_dates)) else (
            int(hist_src['Date'].nunique()) if (hist_src is not None and len(hist_src)) else 0
        )
        fc_headline = (
            f'Short filter window (<b>{n_sel_days} open days</b> — needs ≥14 days for rolling MAE backtest); '
            f'showing <b>7-day rate projections</b> with <b>{tot_sug:,} units</b> suggested across top SKUs.'
        )
    insight_banner('KEY TAKEAWAY', fc_headline, fc_pills)

    c_sel, c_chart = st.columns([1.0, 1.35])
    with c_sel:
        with st.container(border=True):
            if has_backtest:
                card_header('Model Backtest Comparison', 'Rolling-origin 7-day MAE ± SD across test windows (lower is better)')
            else:
                card_header(
                    'Next-7-Day Prediction by Model',
                    'Selected range has <14 open days (too short for MAE backtesting) — showing each model\'s 7-day forecast',
                )
            chosen_series = st.selectbox('Series', fc7['Series'].tolist(), label_visibility='collapsed')
            row = fc7[fc7['Series'] == chosen_series].iloc[0]

            if has_backtest:
                sd_lookup = {}
                if fc7_sd_df is not None:
                    sd_clean = fc7_sd_df.rename(columns={fc7_sd_df.columns[0]: 'Series'})
                    sd_match = sd_clean[sd_clean['Series'] == chosen_series]
                    if len(sd_match):
                        sd_row = sd_match.iloc[0]
                        sd_lookup = {m: float(sd_row[m]) for m in model_cols if m in sd_match.columns}

                win_mae = float(row[row['Chosen']]) if (row['Chosen'] in fc7.columns and pd.notna(row[row['Chosen']])) else 0.0
                raw_sd = row['MAE_SD'] if 'MAE_SD' in fc7.columns else sd_lookup.get(str(row['Chosen']), 0.0)
                win_sd = float(raw_sd) if pd.notna(raw_sd) else 0.0
                mae_chip = f'<span class="chip-tag">MAE {win_mae:.1f} ± {win_sd:.1f}</span>' if win_sd > 0 else f'<span class="chip-tag">MAE {win_mae:.1f}</span>'
                mase_chip = f'<span class="chip-tag">MASE {float(row["MASE"]):.2f}</span>' if ('MASE' in fc7.columns and pd.notna(row['MASE'])) else ''
                bias_chip = f'<span class="chip-tag">Bias {float(row["Bias"]):+.1f}</span>' if ('Bias' in fc7.columns and pd.notna(row['Bias'])) else ''

                st.markdown(
                    f'<div class="bundle-meta" style="margin: 6px 0 12px 0;">'
                    f'<span class="chip-tag teal">Winner: {escape(str(row["Chosen"]))}</span>'
                    f'{mae_chip}'
                    f'{mase_chip}'
                    f'{bias_chip}'
                    f'<span class="chip-tag">{escape(str(row["Demand type"]))}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                m_df = pd.DataFrame({
                    'Model': model_cols,
                    'MAE': [float(row[m]) for m in model_cols],
                    'SD': [sd_lookup.get(m, 0.0) for m in model_cols],
                }).sort_values('MAE')
                bar_kwargs = dict(
                    x=m_df['MAE'], y=m_df['Model'], orientation='h',
                    marker=dict(color=[TEAL if m == row['Chosen'] else '#cbd5e1' for m in m_df['Model']], cornerradius=5),
                    customdata=m_df['SD'],
                    hovertemplate='%{y}: %{x:.1f} ± %{customdata:.1f} MAE<extra></extra>',
                )
                if m_df['SD'].max() > 0:
                    bar_kwargs['error_x'] = dict(type='data', array=m_df['SD'], color='#64748b', thickness=1.4, width=3)
                fig_m = go.Figure(go.Bar(**bar_kwargs))
                fig_m.add_trace(go.Scatter(
                    x=m_df['MAE'] + m_df['SD'], y=m_df['Model'], mode='text',
                    text=[f'  {mae:.1f} ± {sd:.1f}' if sd > 0 else f'  {mae:.1f}' for mae, sd in zip(m_df['MAE'], m_df['SD'])],
                    textposition='middle right', textfont=dict(color=chart_ink(), size=10, family='Inter'),
                    cliponaxis=False, showlegend=False, hoverinfo='skip',
                ))
                max_m = float((m_df['MAE'] + m_df['SD']).max()) if len(m_df) else 10.0
                style_fig(fig_m, height=308, top=8, right=92)
                fig_m.update_layout(
                    showlegend=False,
                    xaxis=dict(title='7-Day MAE ± SD (units/week)', range=[0, max(5.0, max_m) * 1.28]),
                    yaxis=dict(autorange='reversed', showgrid=False),
                )
                st.plotly_chart(fig_m, width='stretch', config=PLOT_CONFIG)
                st.caption(f'Selection note: {row["Why"]}')
            else:
                st.markdown(
                    f'<div class="bundle-meta" style="margin: 6px 0 12px 0;">'
                    f'<span class="chip-tag teal">Active: {escape(str(row["Chosen"]))}</span>'
                    f'<span class="chip-tag warn">Backtest needs ≥14 days</span>'
                    f'<span class="chip-tag">{escape(str(row["Demand type"]))}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                m_df = pd.DataFrame({
                    'Model': model_cols,
                    'Forecast': [float(row[m]) for m in model_cols],
                }).sort_values('Forecast', ascending=False)
                fig_m = go.Figure(go.Bar(
                    x=m_df['Forecast'], y=m_df['Model'], orientation='h',
                    marker=dict(color=[TEAL if m == row['Chosen'] else TEAL_SOFT for m in m_df['Model']], cornerradius=5),
                    text=[f'  {v:.1f}' for v in m_df['Forecast']],
                    textposition='outside', cliponaxis=False,
                    textfont=dict(color=chart_ink(), size=10, family='Inter'),
                    hovertemplate='%{y}: %{x:.1f} units (next 7d)<extra></extra>',
                ))
                max_m = float(m_df['Forecast'].max()) if len(m_df) else 10.0
                style_fig(fig_m, height=308, top=8, right=64)
                fig_m.update_layout(
                    showlegend=False,
                    xaxis=dict(title='Predicted Next-7-Day Demand (units)', range=[0, max(5.0, max_m) * 1.24]),
                    yaxis=dict(autorange='reversed', showgrid=False),
                )
                st.plotly_chart(fig_m, width='stretch', config=PLOT_CONFIG)
                st.caption('Expand the sidebar Date range to ≥14 open days to score rolling-origin MAE across models.')

    with c_chart:
        with st.container(border=True):
            card_header(
                'Next-7-Day Forecast & 80% Range',
                'Bar = point forecast · Dot = 80% low (slow week) · Diamond = suggested stock (low–high range)',
            )
            skus_rs = restock_df[~restock_df['Series'].str.startswith('TOTAL')].copy()
            if skus_rs.empty:
                st.info('No individual SKU forecasts available for the active filters.')
            else:
                lo_vals, hi_vals = [], []
                for rng_str, fc_v in zip(skus_rs['80% range'], skus_rs['Forecast next 7 days']):
                    parts = str(rng_str).split(' to ')
                    if len(parts) == 2:
                        lo_vals.append(float(parts[0]))
                        hi_vals.append(float(parts[1]))
                    else:
                        lo_vals.append(max(0.0, float(fc_v) * 0.75))
                        hi_vals.append(float(fc_v) * 1.25)
                skus_rs['lo'], skus_rs['hi'] = lo_vals, hi_vals
                skus_rs = skus_rs.sort_values('Suggested stock (units)')

                fig_rs = go.Figure()
                fig_rs.add_trace(go.Bar(
                    y=skus_rs['Series'], x=skus_rs['Forecast next 7 days'],
                    orientation='h', name='Point Forecast',
                    marker=dict(color=TEAL_SOFT, cornerradius=5),
                    error_x=dict(
                        type='data', symmetric=False,
                        array=(skus_rs['hi'] - skus_rs['Forecast next 7 days']).clip(lower=0),
                        arrayminus=(skus_rs['Forecast next 7 days'] - skus_rs['lo']).clip(lower=0),
                        color=TEAL_900, thickness=2, width=4,
                    ),
                    hovertemplate='%{y}<br>Forecast: %{x:.1f} units<extra></extra>',
                ))
                fig_rs.add_trace(go.Scatter(
                    y=skus_rs['Series'], x=skus_rs['lo'],
                    mode='markers', name='80% Low (Slow Week)',
                    marker=dict(color=TEAL_900, size=7, symbol='circle', line=dict(color=SURFACE, width=1.2)),
                    hovertemplate='%{y}<br>80% low (slow week): %{x:.0f} units<extra></extra>',
                ))
                fig_rs.add_trace(go.Scatter(
                    y=skus_rs['Series'], x=skus_rs['Suggested stock (units)'],
                    mode='markers+text', name='Suggested Stock',
                    marker=dict(color=CLAY, size=9, symbol='diamond'),
                    text=[f'  {int(sug)}  ({lo:.0f}–{hi:.0f})' for sug, lo, hi in zip(skus_rs['Suggested stock (units)'], skus_rs['lo'], skus_rs['hi'])],
                    textposition='middle right', cliponaxis=False,
                    textfont=dict(color=chart_ink(), size=11, family='Inter'),
                    customdata=np.column_stack([skus_rs['lo'], skus_rs['hi']]),
                    hovertemplate='%{y}<br>Suggested stock: %{x} units<br>80% range: %{customdata[0]:.0f} to %{customdata[1]:.0f} units<extra></extra>',
                ))
                max_sug = float(skus_rs['Suggested stock (units)'].max()) if len(skus_rs) else 10.0
                style_fig(fig_rs, height=max(395, len(skus_rs) * 26 + 90), top=36, right=84)
                fig_rs.update_layout(
                    xaxis=dict(title='Units (next 7 days)', range=[0, max(10.0, max_sug) * 1.28]),
                    yaxis=dict(showgrid=False),
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, font=dict(size=11)),
                )
                st.plotly_chart(fig_rs, width='stretch', config=PLOT_CONFIG)

    if hist_src is not None and len(hist_src):
        raw_open = hist_src[hist_src['Store_Open'] != 0].copy() if 'Store_Open' in hist_src.columns else hist_src.copy()
        if len(raw_open):
            chosen_model = str(row['Chosen'])
            all_d, act_s, fit_s, fut_d, fc_d, lo_d, hi_d, fc_7, lo_7, hi_7, unit_lbl, is_php = _build_series_timeline(
                raw_open, restock_df, chosen_series, chosen_model, open_dates=tl_open_dates
            )

            if len(act_s):
                with st.container(border=True):
                    n_days_hist = len(act_s)
                    card_header(
                        f'Aktwal na Benta vs. {chosen_model} at 7-Day Forecast · {chosen_series}'
                        if tl
                        else f'Actual History vs. {chosen_model} & Next-7-Day Forecast · {chosen_series}',
                        f'Tracks daily demand across {n_days_hist} open days and highlights peak spike days',
                    )
                    hist_total = float(act_s.sum())
                    active_days = int((act_s > 0).sum())
                    resid = act_s - fit_s
                    spikes = resid[resid > 0].nlargest(3)
                    peak_idx = act_s.idxmax()
                    peak_val = float(act_s.loc[peak_idx])
                    peak_tag = ' (Payday)' if peak_idx.day in PAYDAY_DAYS else ''
                    val_fmt = (lambda v: f'₱{v:,.0f}') if is_php else (lambda v: f'{v:,.0f} units')

                    st.markdown(
                        f'<div class="bundle-meta" style="margin: 2px 0 10px 0;">'
                        f'<span class="chip-tag teal">History Total: {val_fmt(hist_total)}</span>'
                        f'<span class="chip-tag">Active Sale Days: {active_days} / {n_days_hist}d</span>'
                        f'<span class="chip-tag">Next 7d: {fc_7:,.1f} ({lo_7:,.0f}–{hi_7:,.0f} 80% range)</span>'
                        f'<span class="chip-tag">Peak Day: {peak_idx.strftime("%b %d")} · {val_fmt(peak_val)}{peak_tag}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    fig_tl = go.Figure()
                    fig_tl.add_trace(go.Scatter(
                        x=act_s.index, y=act_s.values, mode='lines+markers', name='Actual Daily',
                        line=dict(color='#94a3b8', width=1.6), marker=dict(size=4.5, color='#64748b'),
                        hovertemplate='%{x|%b %d (%a)}<br>Actual: %{y:,.1f}<extra></extra>',
                    ))
                    fig_tl.add_trace(go.Scatter(
                        x=fit_s.index, y=fit_s.values, mode='lines', name=f'{chosen_model} Fit',
                        line=dict(color=TEAL, width=2.4),
                        hovertemplate='%{x|%b %d}<br>Model fit: %{y:,.1f}<extra></extra>',
                    ))
                    if len(spikes):
                        sp_tags = ['Payday window' if d.day in PAYDAY_DAYS else 'Demand surge' for d in spikes.index]
                        fig_tl.add_trace(go.Scatter(
                            x=spikes.index, y=act_s.loc[spikes.index].values, mode='markers', name='Peak / Spike Error',
                            marker=dict(color=CLAY, size=9, symbol='diamond', line=dict(color=SURFACE, width=1.2)),
                            customdata=np.column_stack([spikes.values, sp_tags]),
                            hovertemplate='%{x|%b %d (%a)} · %{customdata[1]}<br>Actual: %{y:,.1f} (+%{customdata[0]:,.1f} above fit)<extra></extra>',
                        ))
                    fig_tl.add_trace(go.Scatter(x=fut_d, y=hi_d, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip'))
                    fig_tl.add_trace(go.Scatter(
                        x=fut_d, y=lo_d, mode='lines', line=dict(width=0),
                        fill='tonexty', fillcolor='rgba(217, 119, 6, 0.18)', name='80% Interval',
                        customdata=np.column_stack([lo_d, hi_d]),
                        hovertemplate='%{x|%b %d (%a)}<br>80% range: %{customdata[0]:.1f} – %{customdata[1]:.1f} / day<extra></extra>',
                    ))
                    fig_tl.add_trace(go.Scatter(
                        x=fut_d, y=fc_d, mode='lines+markers', name='Next 7d Forecast',
                        line=dict(color=AMBER, width=2.6, dash='dash'), marker=dict(size=6, color=AMBER),
                        hovertemplate=f'%{{x|%b %d (%a)}}<br>Forecast: %{{y:,.1f}} / day (7d total: {fc_7:,.1f})<extra></extra>',
                    ))
                    cut_x = all_d.max().strftime('%Y-%m-%d')
                    fig_tl.add_shape(type='line', x0=cut_x, x1=cut_x, y0=0, y1=1, yref='paper', line=dict(color='#a8a29e', width=1.3, dash='dot'))
                    style_fig(fig_tl, height=310, top=36, bottom=18)
                    fig_tl.update_layout(
                        yaxis_title=f'{unit_lbl} / day',
                        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, font=dict(size=11)),
                    )
                    st.plotly_chart(fig_tl, width='stretch', config=PLOT_CONFIG)

    with st.container(border=True):
        card_header(
            'Interactive Restock Planner',
            'Piliin ang safety buffer at ilagay ang kasalukuyang stock sa "Stock on hand" para makita ang eksaktong bibilhin.'
            if tl
            else 'Choose a safety buffer level or edit "Stock on hand" to recalculate weekly purchasing quantities live.',
        )
        plan_df = restock_df[['Series', 'Model', 'Forecast next 7 days', '80% range', 'Suggested stock (units)']].copy()
        plan_df['Stock on hand'] = pd.to_numeric(restock_df['Stock on hand'], errors='coerce').astype(float) if 'Stock on hand' in restock_df.columns else np.nan

        active_tier = '80% (Standard)'
        if sens_df is not None and not sens_df.empty:
            tier_opts = ['70% (Lean)', '80% (Standard)', '90% (High)', '95% (Max Buffer)']
            avail_tiers = [t for t in tier_opts if t in sens_df['Service_Level'].values]
            if avail_tiers:
                default_tier = '80% (Standard)' if '80% (Standard)' in avail_tiers else avail_tiers[0]
                active_tier = st.segmented_control(
                    'Service-Level Buffer', avail_tiers,
                    default=default_tier,
                    key=f'fc_tier_{ctx.selected_run}',
                ) or default_tier
                t_sub = sens_df[sens_df['Service_Level'] == active_tier].set_index('Series')
                plan_df['Suggested stock (units)'] = [
                    int(t_sub.loc[s, 'Suggested_Stock']) if s in t_sub.index else int(orig)
                    for s, orig in zip(plan_df['Series'], plan_df['Suggested stock (units)'])
                ]
                plan_df['80% range'] = [
                    f'{t_sub.loc[s, "Low_Unit"]:.0f} to {t_sub.loc[s, "High_Unit"]:.0f}' if s in t_sub.index else str(orig)
                    for s, orig in zip(plan_df['Series'], plan_df['80% range'])
                ]

        plan_df['Shelf Status'] = [
            _shelf_status(s_v, fc_v, sug_v, tl)
            for s_v, fc_v, sug_v in zip(plan_df['Stock on hand'], plan_df['Forecast next 7 days'], plan_df['Suggested stock (units)'])
        ]

        plan_cfg = {
            'Forecast next 7 days': st.column_config.NumberColumn('Forecast (7d)', format='%.1f'),
            '80% range': st.column_config.TextColumn(f'{active_tier.split()[0]} Range'),
            'Suggested stock (units)': st.column_config.NumberColumn('Suggested Stock', format='%d units'),
            'Stock on hand': st.column_config.NumberColumn(
                'Stock on hand', min_value=0, step=1, format='%d',
                help='Leave blank if unrecorded, or enter actual shelf count to calculate To Order.',
            ),
        }
        edited = st.data_editor(
            plan_df,
            disabled=['Series', 'Model', 'Forecast next 7 days', '80% range', 'Suggested stock (units)', 'Shelf Status'],
            hide_index=True, width='stretch', column_config=plan_cfg,
            key=f'restock_editor_{ctx.selected_run}_{active_tier}_{ctx.d_start}_{ctx.d_end}_{ctx.active_filters}',
        )
        rec_mask = edited['Stock on hand'].notna()
        edited['To order (units)'] = np.where(rec_mask, np.maximum(0, edited['Suggested stock (units)'] - edited['Stock on hand'].fillna(0)), np.nan)
        edited['Restock soon'] = np.where(rec_mask, edited['Forecast next 7 days'] > edited['Stock on hand'].fillna(0), False)
        sku_mask = ~edited['Series'].str.startswith('TOTAL')
        order_view = edited[sku_mask & rec_mask & (edited['To order (units)'] > 0)].sort_values(['Restock soon', 'To order (units)'], ascending=[False, False]).copy()
        unrec_view = edited[sku_mask & ~rec_mask].sort_values('Suggested stock (units)', ascending=False).copy()

        if len(order_view):
            order_view['Stock on hand'] = order_view['Stock on hand'].round().astype(int)
            order_view['To order (units)'] = order_view['To order (units)'].round().astype(int)
            order_view['Shelf Status'] = [
                _shelf_status(s_v, fc_v, sug_v, tl)
                for s_v, fc_v, sug_v in zip(order_view['Stock on hand'], order_view['Forecast next 7 days'], order_view['Suggested stock (units)'])
            ]
            tot_order_units, n_urgent = int(order_view['To order (units)'].sum()), int(order_view['Restock soon'].sum())
            st.markdown(f'**Shopping List — Counted SKUs ({len(order_view)} SKUs to restock · {tot_order_units:,} total units · {n_urgent} urgent)**')
            order_cfg = {
                'Suggested stock (units)': st.column_config.NumberColumn('Suggested Stock', format='%d units'),
                'Stock on hand': st.column_config.NumberColumn('Stock on hand', format='%d units'),
                'To order (units)': st.column_config.NumberColumn('To Order', format='%d units'),
            }
            st.dataframe(
                order_view[['Series', 'Suggested stock (units)', 'Stock on hand', 'To order (units)', 'Shelf Status', 'Restock soon']],
                width='stretch', hide_index=True, column_config=order_cfg,
            )
        elif len(rec_mask[sku_mask & rec_mask]):
            st.success('All counted SKUs currently have sufficient shelf stock for the selected service level.')

        if len(unrec_view):
            tot_unrec_sug = int(unrec_view['Suggested stock (units)'].sum())
            st.markdown(
                f'**Walang Naitalang Stock — Bilangin Muna sa Shelf ({len(unrec_view)} SKUs · {tot_unrec_sug:,} target units)**'
                if tl
                else f'**Unrecorded Stock — Check Shelf First ({len(unrec_view)} SKUs · {tot_unrec_sug:,} target units needed)**'
            )
            st.caption(
                'Walang naitalang ending count para sa mga item na ito. Bilangin muna ang natitira sa shelf o i-type ito sa "Stock on hand" sa itaas.'
                if tl
                else 'No ending stock was logged for these SKUs. Check the shelf before buying, or type the count into "Stock on hand" above to compute To Order.'
            )
            unrec_view['Shelf Status'] = 'Di naitala · Bilangin muna' if tl else 'Unrecorded · Check shelf first'
            unrec_cfg = {
                'Forecast next 7 days': st.column_config.NumberColumn('Forecast (7d)', format='%.1f'),
                'Suggested stock (units)': st.column_config.NumberColumn('Target Shelf Stock', format='%d units'),
            }
            st.dataframe(unrec_view[['Series', 'Forecast next 7 days', 'Suggested stock (units)', 'Shelf Status']], width='stretch', hide_index=True, column_config=unrec_cfg)

    if (tune_df is not None and not tune_df.empty) or (sens_df is not None and not sens_df.empty):
        with st.container(border=True):
            card_header(
                'Validation: Hyperparameter Tuning & Service-Level Sensitivity',
                'Grid-search cross-validation across rolling origins and capital vs. stockout trade-off by buffer tier',
            )
            val_tabs = []
            if tune_df is not None and not tune_df.empty:
                val_tabs.append('Hyperparameter Grid Search')
            if sens_df is not None and not sens_df.empty:
                val_tabs.append('Service-Level Buffer Curve')
            v_tabs = st.tabs(val_tabs)
            v_idx = 0
            if tune_df is not None and not tune_df.empty:
                with v_tabs[v_idx]:
                    tune_cfg = {
                        'Default_Mean_MAE': st.column_config.NumberColumn('Default MAE', format='%.2f'),
                        'Tuned_Mean_MAE': st.column_config.NumberColumn('Best Grid MAE', format='%.2f'),
                        'Improvement_%': st.column_config.NumberColumn('Change (%)', format='%+.1f%%'),
                    }
                    st.dataframe(tune_df, width='stretch', hide_index=True, column_config=tune_cfg)
                v_idx += 1
            if sens_df is not None and not sens_df.empty:
                with v_tabs[v_idx]:
                    sk_sens = sens_df[~sens_df['Series'].str.startswith('TOTAL')].copy()
                    if sk_sens.empty:
                        st.info('No individual SKU sensitivity rows available for the active filters.')
                    else:
                        tier_agg = (
                            sk_sens.groupby('Service_Level', sort=False)
                            .agg(Total_Suggested=('Suggested_Stock', 'sum'), Total_To_Order=('To_Order', 'sum'))
                            .reset_index()
                        )
                        fig_sens = go.Figure()
                        fig_sens.add_trace(go.Bar(
                            x=tier_agg['Service_Level'], y=tier_agg['Total_Suggested'], name='Target Shelf Stock (units)',
                            marker=dict(color=TEAL_SOFT, cornerradius=6),
                            text=[f'{int(v):,}' for v in tier_agg['Total_Suggested']], textposition='outside', cliponaxis=False,
                        ))
                        fig_sens.add_trace(go.Bar(
                            x=tier_agg['Service_Level'], y=tier_agg['Total_To_Order'], name='Net Purchase Order (units)',
                            marker=dict(color=TEAL, cornerradius=6),
                            text=[f'{int(v):,}' for v in tier_agg['Total_To_Order']], textposition='outside', cliponaxis=False,
                        ))
                        max_bar = float(tier_agg['Total_Suggested'].max()) if len(tier_agg) else 100.0
                        style_fig(fig_sens, height=270, top=36, bottom=16)
                        fig_sens.update_layout(
                            barmode='group',
                            yaxis=dict(title='Total Units Across Tracked SKUs', range=[0, max(20.0, max_bar) * 1.2]),
                            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                        )
                        st.plotly_chart(fig_sens, width='stretch', config=PLOT_CONFIG)
