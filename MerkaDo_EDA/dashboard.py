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
from dashboard_ui.data import ROOT, DashboardContext, discover_runs, load_artifacts, load_sales_log, load_text
from dashboard_ui.tabs import abc_demand, basket, forecast, report, sales

st.set_page_config(
    page_title='MerkaDo Analytics',
    page_icon='M',
    layout='wide',
    initial_sidebar_state='expanded',
)

runs = discover_runs()
if not runs:
    st.error('No notebook outputs found. Run `merkado_eda.ipynb` first to generate `outputs/`.')
    st.stop()

if 'dark_mode' not in st.session_state:
    st.session_state['dark_mode'] = False
if 'tl' not in st.session_state:
    st.session_state['tl'] = False
if 'active_tab' not in st.session_state:
    st.session_state['active_tab'] = 0


def _toggle_theme() -> None:
    st.session_state['dark_mode'] = not st.session_state.get('dark_mode', False)


def _toggle_lang() -> None:
    st.session_state['tl'] = not st.session_state.get('tl', False)


def _get_db_url() -> str:
    url = os.environ.get('MERKADO_DB_URL', '').strip()
    if url:
        return url
    try:
        return str(st.secrets.get('MERKADO_DB_URL', '')).strip()
    except Exception:
        return ''


dark_mode: bool = bool(st.session_state['dark_mode'])
tl: bool = bool(st.session_state['tl'])
inject_styles(dark=dark_mode)

with st.sidebar:
    db_url = _get_db_url()
    has_db_url = bool(db_url)
    conn_cls = 'ok' if has_db_url else 'off'
    lang_code = 'TL' if tl else 'EN'
    st.markdown(
        f'<div class="sb-brand">'
        f'<div class="sb-brand-left">'
        f'<div class="sb-logo">M</div>'
        f'<div><div class="sb-title">MerkaDo</div><div class="sb-sub">Sari-Sari Analytics</div></div>'
        f'</div>'
        f'<span class="sb-conn {conn_cls}" title="{"Supabase connected" if has_db_url else "Local mode"}">'
        f'<span class="sb-conn-dot"></span>{lang_code}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Compact 4-icon quick toolbar: Theme | Language | Quick Sync | Full Recompute
    sync_mode: str | None = None
    c_theme, c_lang, c_quick, c_full = st.columns(4, gap='small')
    with c_theme:
        st.button(
            '',
            icon=':material/light_mode:' if dark_mode else ':material/dark_mode:',
            key='btn_theme',
            on_click=_toggle_theme,
            use_container_width=True,
            help='Switch to Light mode' if dark_mode else 'Switch to Dark mode',
        )
    with c_lang:
        st.button(
            '',
            icon=':material/translate:',
            key='btn_lang',
            on_click=_toggle_lang,
            use_container_width=True,
            help='Switch language to English (active: Tagalog)' if tl else 'Switch language to Tagalog (active: English)',
        )
    with c_quick:
        if st.button(
            '',
            icon=':material/bolt:',
            key='btn_quick_sync',
            type='primary',
            disabled=not has_db_url,
            use_container_width=True,
            help='Quick Sync from Supabase (~3s · Tab 1 & Calendar)' if not tl else 'Mabilis na Sync mula sa Supabase (~3s)',
        ):
            sync_mode = 'quick'
    with c_full:
        if st.button(
            '',
            icon=':material/autorenew:',
            key='btn_full_recompute',
            disabled=not has_db_url,
            use_container_width=True,
            help='Full Recompute from Supabase (~2m · Forecasts & Bundles)' if not tl else 'Buong Recompute mula sa Supabase (~2m)',
        ):
            sync_mode = 'full'

    synced_ts = load_text(ROOT / 'reports' / 'supabase_live' / 'last_synced.txt').strip()
    if synced_ts:
        st.markdown(f'<div class="sb-sync-meta">{"Synced" if not tl else "Huling sync"} · {escape(synced_ts)}</div>', unsafe_allow_html=True)

    if sync_mode:
        cmd = [sys.executable, str(ROOT / 'refresh_from_supabase.py')]
        if sync_mode == 'quick':
            cmd.append('--quick')
        spin_txt = (
            ('Kinukuha ang latest sales...' if tl else 'Pulling latest sales...')
            if sync_mode == 'quick'
            else ('Nire-recompute ang forecast (~2m)...' if tl else 'Recomputing forecasts (~2m)...')
        )
        sub_env = {**os.environ, 'MERKADO_DB_URL': db_url}
        with st.spinner(spin_txt):
            proc = subprocess.run(cmd, cwd=str(ROOT), env=sub_env, capture_output=True, text=True, timeout=600)
        if proc.returncode == 0:
            st.cache_data.clear()
            st.session_state['sync_flash'] = ('ok', proc.stdout.strip() or 'Synced from Supabase.')
            st.rerun()
        else:
            err_msg = (proc.stderr or proc.stdout or 'Sync failed.').strip().splitlines()[-1]
            st.session_state['sync_flash'] = ('err', err_msg)

    if not has_db_url:
        st.caption('Set `MERKADO_DB_URL` to enable Supabase sync.')
    elif 'sync_flash' in st.session_state:
        kind, msg = st.session_state.pop('sync_flash')
        if kind == 'ok':
            st.success(msg)
        else:
            st.error(msg)

    st.markdown('<div class="sb-divider"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sb-label">{"Dataset / Ulat" if tl else "Dataset"}</div>', unsafe_allow_html=True)
    selected_run = st.selectbox('Dataset', list(runs.keys()), label_visibility='collapsed')
    run_info = runs[selected_run]
    out_dir: Path = run_info['out']
    csv_path: Path | None = run_info['csv']

    raw_df = load_sales_log(csv_path, out_dir=out_dir) if csv_path else None
    base_open_df = raw_df[raw_df['Store_Open'] != 0].copy() if raw_df is not None else None
    open_df = base_open_df.copy() if base_open_df is not None else None

    active_filters = 0
    d_start: pd.Timestamp | None = None
    d_end: pd.Timestamp | None = None
    open_dates: pd.DatetimeIndex | None = None
    if base_open_df is not None and len(base_open_df):
        st.markdown('<div class="sb-divider"></div>', unsafe_allow_html=True)
        filter_badge_slot = st.empty()
        dmin = raw_df['Date'].min().date() if (raw_df is not None and len(raw_df)) else base_open_df['Date'].min().date()
        dmax = raw_df['Date'].max().date() if (raw_df is not None and len(raw_df)) else base_open_df['Date'].max().date()
        date_range = st.date_input(
            'Petsa' if tl else 'Date range',
            value=(dmin, dmax),
            min_value=dmin,
            max_value=dmax,
            key=f'sb_date_{selected_run}',
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            d0, d1 = date_range[0], date_range[1]
            if d0 > d1:
                d0, d1 = d1, d0
            if (d0, d1) != (dmin, dmax):
                active_filters += 1
            d_start, d_end = pd.Timestamp(d0), pd.Timestamp(d1)
            open_df = open_df[(open_df['Date'] >= d_start) & (open_df['Date'] <= d_end)]
        else:
            d_start, d_end = pd.Timestamp(dmin), pd.Timestamp(dmax)

        open_dates = pd.DatetimeIndex(
            sorted(base_open_df.loc[(base_open_df['Date'] >= d_start) & (base_open_df['Date'] <= d_end), 'Date'].unique())
        )

        if 'Category' in base_open_df.columns:
            all_cats = sorted(base_open_df['Category'].dropna().unique().tolist())
            sel_cats = st.multiselect(
                'Kategorya' if tl else 'Categories',
                all_cats,
                default=[],
                placeholder='Lahat ng kategorya' if tl else 'All categories',
                key=f'sb_cats_{selected_run}',
            )
            if sel_cats:
                active_filters += 1
                open_df = open_df[open_df['Category'].isin(sel_cats)]

        if 'PaymentType' in base_open_df.columns:
            all_pay = sorted(base_open_df['PaymentType'].dropna().unique().tolist())
            sel_pay = st.multiselect(
                'Paraan ng bayad' if tl else 'Payment method',
                all_pay,
                default=[],
                placeholder='Lahat ng bayad' if tl else 'All payment methods',
                key=f'sb_pay_{selected_run}',
            )
            if sel_pay:
                active_filters += 1
                open_df = open_df[open_df['PaymentType'].isin(sel_pay)]

        badge_html = f'<span class="sb-pill-mini">{active_filters} active</span>' if active_filters else ''
        filter_badge_slot.markdown(
            f'<div class="sb-section-head">'
            f'<span class="sb-label">{"Mga Filter" if tl else "Filters"}</span>'
            f'{badge_html}'
            f'</div>',
            unsafe_allow_html=True,
        )

    artifacts = load_artifacts(out_dir)
    snap_open = int(open_df['Date'].nunique()) if (open_df is not None and len(open_df)) else 0
    if open_df is not None:
        valid_prods = open_df['Product'].dropna()
        snap_skus = int(valid_prods[valid_prods.astype(str).str.strip() != ''].nunique())
    elif artifacts.get('demand_df') is not None and len(artifacts['demand_df']):
        snap_skus = int(len(artifacts['demand_df']))
    elif artifacts.get('abc_df') is not None and len(artifacts['abc_df']):
        snap_skus = int(len(artifacts['abc_df']))
    else:
        snap_skus = 0
    date_span = f'{d_start.strftime("%b %d")} – {d_end.strftime("%b %d, %Y")}' if (d_start is not None and d_end is not None) else ''
    st.markdown(
        f'<div class="sb-snapshot">'
        f'<div class="sb-snapshot-head">'
        f'<span class="sb-snapshot-title">{"Buod" if tl else "Snapshot"}</span>'
        f'<span class="sb-snap-date">{escape(date_span)}</span>'
        f'</div>'
        f'<div class="sb-snap-grid">'
        f'<div class="sb-snap-stat"><div class="sb-snap-num">{snap_open}</div><div class="sb-snap-lbl">{"Bukas na araw" if tl else "Open days"}</div></div>'
        f'<div class="sb-snap-stat"><div class="sb-snap-num">{snap_skus}</div><div class="sb-snap-lbl">{"Aktibong SKU" if tl else "Active SKUs"}</div></div>'
        f'</div>'
        f'<div class="sb-mono">{escape(str(out_dir.relative_to(ROOT)))}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

ctx = DashboardContext(
    tl=tl,
    selected_run=selected_run,
    run_info=run_info,
    raw_df=raw_df,
    open_df=open_df,
    d_start=d_start,
    d_end=d_end,
    active_filters=active_filters,
    open_dates=open_dates,
    **artifacts,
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
tab_renderers = [sales.render, abc_demand.render, basket.render, forecast.render, report.render]
active_idx = st.segmented_control(
    'Navigation',
    options=list(range(len(tab_labels))),
    format_func=lambda i: tab_labels[i],
    key='active_tab',
    label_visibility='collapsed',
    width='stretch',
)
if active_idx is None:
    active_idx = 0
tab_renderers[active_idx](ctx)
