"""MerkaDo Store Analytics Dashboard (Streamlit).

Run from MerkaDo_EDA/:
    streamlit run dashboard.py
"""
from html import escape
import os
from pathlib import Path
import subprocess
import sys
import pandas as pd
import streamlit as st

from dashboard_ui.components import inject_styles
from dashboard_ui.data import ROOT, DashboardContext, discover_runs, load_artifacts, load_sales_log
from dashboard_ui.tabs import abc_demand, basket, forecast, report, sales

st.set_page_config(
    page_title='MerkaDo Analytics',
    page_icon='M',
    layout='wide',
    initial_sidebar_state='expanded',
)
inject_styles()

runs = discover_runs()
if not runs:
    st.error('No notebook outputs found. Run `merkado_eda.ipynb` first to generate `outputs/`.')
    st.stop()

with st.sidebar:
    st.markdown(
        '<div class="sb-brand">'
        '<div class="sb-logo">M</div>'
        '<div><div class="sb-title">MerkaDo</div><div class="sb-sub">Sari-Sari Analytics</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sb-label">Language / Wika</div>', unsafe_allow_html=True)
    lang = st.segmented_control('Language', ['English', 'Tagalog'], default='English', label_visibility='collapsed')
    tl = lang == 'Tagalog'

    st.markdown(f'<div class="sb-label">{"Dataset / Ulat" if tl else "Dataset"}</div>', unsafe_allow_html=True)
    selected_run = st.selectbox('Dataset', list(runs.keys()), label_visibility='collapsed')
    run_info = runs[selected_run]
    out_dir: Path = run_info['out']
    csv_path: Path | None = run_info['csv']

    st.markdown(f'<div class="sb-label">{"Supabase Live Sync" if not tl else "Sync mula sa Supabase"}</div>', unsafe_allow_html=True)
    has_db_url = bool(os.environ.get('MERKADO_DB_URL', '').strip())
    if st.button(
        'I-refresh mula sa Supabase' if tl else 'Refresh from Supabase',
        disabled=not has_db_url,
        use_container_width=True,
        type='primary',
    ):
        with st.spinner('Kinukuha ang data at nire-recompute ang forecast...' if tl else 'Pulling Supabase data & recomputing forecasts...'):
            proc = subprocess.run(
                [sys.executable, str(ROOT / 'refresh_from_supabase.py')],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=600,
            )
        if proc.returncode == 0:
            st.cache_data.clear()
            st.session_state['sync_flash'] = ('ok', proc.stdout.strip() or 'Synced from Supabase.')
            st.rerun()
        else:
            err_msg = (proc.stderr or proc.stdout or 'Sync failed.').strip().splitlines()[-1]
            st.session_state['sync_flash'] = ('err', err_msg)

    if not has_db_url:
        st.caption('Set `MERKADO_DB_URL` to enable 1-click Supabase sync.')
    elif 'sync_flash' in st.session_state:
        kind, msg = st.session_state.pop('sync_flash')
        if kind == 'ok':
            st.success(msg)
        else:
            st.error(msg)

    raw_df = load_sales_log(csv_path) if csv_path else None
    open_df = raw_df[raw_df['Store_Open'] != 0].copy() if raw_df is not None else None

    active_filters = 0
    d_start: pd.Timestamp | None = None
    d_end: pd.Timestamp | None = None
    if open_df is not None and len(open_df):
        st.markdown(f'<div class="sb-label">{"Mga Filter" if tl else "Filters"}</div>', unsafe_allow_html=True)
        dmin, dmax = open_df['Date'].min().date(), open_df['Date'].max().date()
        date_range = st.date_input('Petsa' if tl else 'Date range', value=(dmin, dmax), min_value=dmin, max_value=dmax)
        if isinstance(date_range, tuple) and len(date_range) == 2:
            if date_range != (dmin, dmax):
                active_filters += 1
            d_start, d_end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
            open_df = open_df[(open_df['Date'] >= d_start) & (open_df['Date'] <= d_end)]
        else:
            d_start, d_end = pd.Timestamp(dmin), pd.Timestamp(dmax)

        if 'Category' in open_df.columns:
            all_cats = sorted(open_df['Category'].dropna().unique().tolist())
            sel_cats = st.multiselect('Kategorya' if tl else 'Categories', all_cats, default=[], placeholder='Lahat ng kategorya' if tl else 'All categories')
            if sel_cats:
                active_filters += 1
                open_df = open_df[open_df['Category'].isin(sel_cats)]

        if 'PaymentType' in open_df.columns:
            all_pay = sorted(open_df['PaymentType'].dropna().unique().tolist())
            sel_pay = st.multiselect('Paraan ng bayad' if tl else 'Payment method', all_pay, default=[], placeholder='Lahat ng bayad' if tl else 'All payment methods')
            if sel_pay:
                active_filters += 1
                open_df = open_df[open_df['PaymentType'].isin(sel_pay)]

    snap_lines = [f'<div class="sb-snapshot-title">{"Buod ng Dataset" if tl else "Dataset Snapshot"}</div>']
    if raw_df is not None and len(raw_df) and d_start is not None and d_end is not None:
        snap_open = int(open_df['Date'].nunique()) if open_df is not None else 0
        snap_skus = int(open_df['Product'].nunique()) if open_df is not None else 0
        snap_lines.append(
            f'<div>{d_start.strftime("%b %d")} – {d_end.strftime("%b %d, %Y")}</div>'
            f'<div><strong>{snap_open}</strong> open days · <strong>{snap_skus}</strong> active SKUs</div>'
        )
    snap_lines.append(f'<div class="sb-mono">{escape(str(out_dir.relative_to(ROOT)))}</div>')
    if active_filters:
        snap_lines.append(f'<div style="color:#0f766e;font-weight:600;margin-top:3px;">{active_filters} active filter(s)</div>')
    st.markdown(f'<div class="sb-snapshot">{"".join(snap_lines)}</div>', unsafe_allow_html=True)

ctx = DashboardContext(
    tl=tl,
    selected_run=selected_run,
    run_info=run_info,
    raw_df=raw_df,
    open_df=open_df,
    d_start=d_start,
    d_end=d_end,
    **load_artifacts(out_dir),
)

pill_cls = 'mock' if run_info['is_mock'] else 'live'
pill_text = (
    ('Demo Dataset' if not tl else 'Demo · Sample Data')
    if run_info['is_mock']
    else ('Live Partner Store' if not tl else 'Totoong Tindahan')
)
heading = 'Tindahan Analytics' if tl else 'Store Analytics'
st.markdown(
    f'<div class="page-head">'
    f'<div><h1 class="page-title">{escape(heading)}</h1>'
    f'<p class="page-sub">{escape(run_info["subtitle"])}</p></div>'
    f'<span class="status-pill {pill_cls}"><span class="pill-dot"></span>{escape(pill_text)}</span>'
    f'</div>',
    unsafe_allow_html=True,
)

tab_labels = (
    ['Buod ng Benta', 'ABC at Demand', 'Market Basket', 'Forecast at Restock', 'Ulat sa May-ari']
    if tl
    else ['Sales Overview', 'ABC & Demand', 'Market Basket', 'Forecast & Restock', 'Owner Report']
)
t1, t2, t3, t4, t5 = st.tabs(tab_labels)
with t1:
    sales.render(ctx)
with t2:
    abc_demand.render(ctx)
with t3:
    basket.render(ctx)
with t4:
    forecast.render(ctx)
with t5:
    report.render(ctx)
