"""MerkaDo Store Analytics Dashboard (Streamlit).

Interactive analytics dashboard for MerkaDo_EDA outputs:
  - Sales Overview & Time Patterns
  - ABC / Pareto & Syntetos-Boylan Demand Types
  - Market Basket Analysis (Apriori + Fisher's Exact Test)
  - 7-Model Demand Forecasting & Interactive Restock Planner
  - Printable 1-Page Weekly Owner Report (English / Tagalog)

Run from MerkaDo_EDA/:
    streamlit run dashboard.py
"""
from html import escape
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

ROOT = Path(__file__).resolve().parent
PAYDAY_DAYS = {1, 14, 15, 16, 29, 30, 31}

# MerkaDo warm-sand + deep-teal palette (tinted neutrals, no pure black/white)
TEAL_900 = '#115e59'
TEAL = '#0f766e'
TEAL_MID = '#2a9d8f'
TEAL_SOFT = '#99d5cf'
CLAY = '#c2410c'
AMBER = '#d97706'
BLUE = '#2563eb'
INK = '#1c1915'
MUTED = '#686259'
SURFACE = '#fdfcfa'
INSET = '#f4f0e6'
BORDER = '#e6e0d4'
GRID = '#efeae0'

PLOT_CONFIG = {'displayModeBar': False, 'responsive': True}

st.set_page_config(
    page_title='MerkaDo Analytics',
    page_icon='M',
    layout='wide',
    initial_sidebar_state='expanded',
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

      html, body, [class*="css"] {
        font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
        color: #1c1915;
      }

      /* Hide default Streamlit chrome clutter */
      #MainMenu { visibility: hidden; }
      footer { visibility: hidden; }
      header[data-testid="stHeader"] {
        background: rgba(246, 243, 236, 0.88);
        backdrop-filter: blur(8px);
      }
      div[data-testid="stToolbar"] { visibility: hidden; }

      .block-container {
        max-width: 1280px;
        padding-top: 1.35rem;
        padding-bottom: 3.25rem;
        padding-left: 2rem;
        padding-right: 2rem;
      }

      /* Sidebar surfaces */
      section[data-testid="stSidebar"] {
        background: #fdfcfa;
        border-right: 1px solid #e6e0d4;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem;
        padding-left: 1.25rem;
        padding-right: 1.25rem;
      }
      .sb-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-bottom: 14px;
        margin-bottom: 12px;
        border-bottom: 1px solid #ece6da;
      }
      .sb-logo {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: #0f766e;
        color: #fdfcfa;
        display: grid;
        place-items: center;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: 1rem;
        letter-spacing: -0.02em;
        flex: none;
        box-shadow: 0 2px 6px rgba(15, 118, 110, 0.22);
      }
      .sb-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 700;
        font-size: 1.06rem;
        color: #1c1915;
        line-height: 1.15;
      }
      .sb-sub {
        font-size: 0.77rem;
        color: #686259;
      }
      .sb-label {
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #777066;
        margin: 14px 0 6px 0;
      }
      .sb-snapshot {
        background: #f4f0e6;
        border: 1px solid #e6e0d4;
        border-radius: 12px;
        padding: 11px 13px;
        margin-top: 12px;
        font-size: 0.78rem;
        color: #5c564e;
        line-height: 1.5;
        font-variant-numeric: tabular-nums;
      }
      .sb-snapshot-title {
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #0f766e;
        margin-bottom: 4px;
      }
      .sb-mono {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #1c1915;
      }

      /* Page header */
      .page-head {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-end;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 1.1rem;
      }
      .page-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.85rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: #1c1915;
        margin: 0;
        line-height: 1.12;
      }
      .page-sub {
        font-size: 0.89rem;
        color: #686259;
        margin: 4px 0 0 0;
      }
      .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 13px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        white-space: nowrap;
      }
      .status-pill.mock {
        background: #fef3c7;
        color: #92400e;
        border: 1px solid #f5d882;
      }
      .status-pill.live {
        background: #d9f7f0;
        color: #115e59;
        border: 1px solid #99e2d2;
      }
      .pill-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: currentColor;
      }

      /* Primary page navigation: segmented pill bar */
      [data-testid="stMain"] div[data-testid="stTabs"] > div:first-child div[data-baseweb="tab-list"] {
        background: #eee9dd !important;
        padding: 4px !important;
        border-radius: 12px !important;
        gap: 4px !important;
        border-bottom: none !important;
        margin-bottom: 1.15rem !important;
      }
      [data-testid="stMain"] div[data-testid="stTabs"] > div:first-child button[data-baseweb="tab"] {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 8px 16px !important;
        border-radius: 9px !important;
        color: #686259 !important;
        border: none !important;
      }
      [data-testid="stMain"] div[data-testid="stTabs"] > div:first-child button[data-baseweb="tab"][aria-selected="true"] {
        background: #fdfcfa !important;
        color: #0f766e !important;
        box-shadow: 0 1px 2px rgba(28, 25, 21, 0.08), 0 1px 4px rgba(28, 25, 21, 0.04) !important;
      }
      div[data-baseweb="tab-highlight"],
      div[data-baseweb="tab-border"] {
        display: none !important;
      }

      /* Nested sub-tabs inside cards revert to lightweight underline tabs */
      [data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stTabs"] > div:first-child div[data-baseweb="tab-list"] {
        background: transparent !important;
        padding: 0 !important;
        border-radius: 0 !important;
        border-bottom: 1px solid #e6e0d4 !important;
        margin-bottom: 0.8rem !important;
        gap: 2px !important;
      }
      [data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stTabs"] > div:first-child button[data-baseweb="tab"] {
        font-family: 'Inter', sans-serif !important;
        font-size: 0.82rem !important;
        padding: 6px 12px !important;
        border-radius: 6px 6px 0 0 !important;
        background: transparent !important;
        box-shadow: none !important;
      }
      [data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stTabs"] > div:first-child button[data-baseweb="tab"][aria-selected="true"] {
        color: #0f766e !important;
        border-bottom: 2px solid #0f766e !important;
      }

      /* Executive takeaway banner at top of tabs */
      .insight-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        background: #f2efe7;
        border: 1px solid #e3dccb;
        border-radius: 12px;
        padding: 11px 16px;
        margin-bottom: 1.05rem;
      }
      .insight-left {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        min-width: 0;
      }
      .insight-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        background: #0f766e;
        color: #fdfcfa;
        padding: 3px 9px;
        border-radius: 999px;
        white-space: nowrap;
      }
      .insight-text {
        font-size: 0.88rem;
        font-weight: 500;
        color: #1c1915;
        max-width: 72ch;
        line-height: 1.4;
      }
      .insight-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }

      /* Unified 5-cell KPI ledger strip */
      .kpi-ledger {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        background: #fdfcfa;
        border: 1px solid #e6e0d4;
        border-radius: 16px;
        overflow: hidden;
        margin-bottom: 1.15rem;
        box-shadow: 0 1px 2px rgba(28, 25, 21, 0.04), 0 4px 12px rgba(28, 25, 21, 0.025);
      }
      @media (max-width: 1024px) {
        .kpi-ledger { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .kpi-cell {
        padding: 16px 18px 15px 18px;
        border-right: 1px solid #ece6da;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 108px;
      }
      .kpi-cell:last-child {
        border-right: none;
      }
      .kpi-cell.primary {
        background: #f8fbfa;
        box-shadow: inset 0 3px 0 #0f766e;
      }
      .kpi-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
      }
      .kpi-label {
        font-size: 0.71rem;
        font-weight: 700;
        letter-spacing: 0.055em;
        text-transform: uppercase;
        color: #777066;
      }
      .kpi-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        font-weight: 600;
        background: #d9f7f0;
        color: #115e59;
        padding: 2px 7px;
        border-radius: 999px;
      }
      .kpi-value {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        font-variant-numeric: tabular-nums;
        color: #1c1915;
        margin: 6px 0 4px 0;
        line-height: 1.1;
      }
      .kpi-cell.primary .kpi-value {
        color: #0f766e;
      }
      .kpi-sub {
        font-size: 0.79rem;
        color: #686259;
        font-variant-numeric: tabular-nums;
      }

      /* Bordered Streamlit containers styled as elevated warm-ivory cards */
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #fdfcfa;
        border: 1px solid #e6e0d4 !important;
        border-radius: 16px !important;
        padding: 18px 20px 14px 20px !important;
        box-shadow: 0 1px 2px rgba(28, 25, 21, 0.04), 0 4px 12px rgba(28, 25, 21, 0.025);
        margin-bottom: 14px;
      }

      .card-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.02rem;
        font-weight: 700;
        letter-spacing: -0.01em;
        color: #1c1915;
        margin: 0;
      }
      .card-sub {
        font-size: 0.81rem;
        color: #686259;
        margin: 2px 0 10px 0;
        max-width: 72ch;
      }

      /* Hairline-divided 3-cell Stat Strip (used for Period Drivers & ABC Tiers) */
      .stat-strip {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        background: #f9f7f2;
        border: 1px solid #e6e0d4;
        border-radius: 12px;
        overflow: hidden;
        margin-top: 8px;
      }
      @media (max-width: 900px) {
        .stat-strip { grid-template-columns: 1fr; }
      }
      .stat-cell {
        padding: 11px 14px;
        border-right: 1px solid #eae4d8;
      }
      .stat-cell:last-child {
        border-right: none;
      }
      .stat-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
      }
      .stat-label {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #1c1915;
      }
      .stat-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        flex: none;
      }
      .stat-val {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.12rem;
        font-weight: 800;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.02em;
      }
      .stat-meta {
        font-size: 0.76rem;
        color: #686259;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
        line-height: 1.42;
      }
      .stat-bar {
        height: 4px;
        background: #e9e3d7;
        border-radius: 999px;
        overflow: hidden;
        margin-top: 8px;
      }
      .stat-bar > span {
        display: block;
        height: 100%;
        border-radius: 999px;
      }

      /* Bundle / shelf action cards (clean full borders + rank badges, no left stripe) */
      .bundle-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin: 6px 0 8px 0;
      }
      @media (max-width: 900px) {
        .bundle-grid { grid-template-columns: 1fr; }
      }
      .bundle-card {
        background: #f9f7f2;
        border: 1px solid #e5dfd3;
        border-radius: 12px;
        padding: 13px 15px;
      }
      @media (hover: hover) and (prefers-reduced-motion: no-preference) {
        .bundle-card {
          transition: border-color 150ms cubic-bezier(0.2, 0, 0, 1), background-color 150ms cubic-bezier(0.2, 0, 0, 1);
        }
        .bundle-card:hover {
          border-color: #99d5cf;
          background: #fdfcfa;
        }
      }
      .bundle-top {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        margin-bottom: 9px;
      }
      .bundle-rank {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
        background: #0f766e;
        color: #fdfcfa;
        border-radius: 8px;
        padding: 3px 7px;
        flex: none;
        margin-top: 1px;
      }
      .bundle-pair {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 700;
        font-size: 0.94rem;
        color: #1c1915;
        line-height: 1.3;
      }
      .bundle-plus {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #0f766e;
        background: #e6f6f3;
        padding: 0 6px;
        border-radius: 6px;
        margin: 0 4px;
      }
      .bundle-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        font-size: 0.78rem;
        color: #686259;
        font-variant-numeric: tabular-nums;
      }
      .chip-tag {
        background: #fdfcfa;
        border: 1px solid #e5dfd3;
        border-radius: 999px;
        padding: 2px 9px;
        font-weight: 600;
        color: #1c1915;
      }
      .chip-tag.teal {
        background: #eefaf7;
        border-color: #99e2d2;
        color: #115e59;
      }
      .chip-tag.mono {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
      }

      /* Owner report printable action sheet */
      .report-sheet {
        background: #fdfcfa;
        border: 1px solid #e6e0d4;
        border-radius: 16px;
        padding: 26px 28px;
        box-shadow: 0 1px 2px rgba(28, 25, 21, 0.04), 0 6px 18px rgba(28, 25, 21, 0.035);
      }
      .report-header {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: flex-end;
        gap: 12px;
        border-bottom: 1px solid #e6e0d4;
        padding-bottom: 14px;
        margin-bottom: 18px;
      }
      .report-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 16px;
      }
      @media (max-width: 1024px) {
        .report-grid { grid-template-columns: 1fr; }
      }
      .report-col {
        background: #f9f7f2;
        border: 1px solid #eae4d8;
        border-radius: 12px;
        padding: 14px 16px;
      }
      .report-col-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.84rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #0f766e;
        margin: 0 0 10px 0;
        padding-bottom: 8px;
        border-bottom: 1px solid #e6e0d4;
      }
      .report-items {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .report-item {
        background: #fdfcfa;
        border: 1px solid #eae4d8;
        border-radius: 9px;
        padding: 9px 11px;
        font-size: 0.84rem;
        color: #1c1915;
        line-height: 1.45;
      }
      .report-item-sub {
        font-size: 0.75rem;
        color: #686259;
        margin-top: 2px;
        font-variant-numeric: tabular-nums;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def style_fig(fig: go.Figure, height: int = 330, top: int = 24, bottom: int = 16, right: int = 14) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=right, t=top, b=bottom),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, system-ui, sans-serif', color=INK, size=12),
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color=SURFACE, size=12)),
        xaxis=dict(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED, size=11), title_font=dict(color=MUTED, size=11)),
        yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED, size=11), title_font=dict(color=MUTED, size=11)),
    )
    return fig


def card_header(title: str, subtitle: str = '') -> None:
    st.markdown(f'<p class="card-title">{escape(title)}</p>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<p class="card-sub">{escape(subtitle)}</p>', unsafe_allow_html=True)


def insight_banner(kicker: str, headline: str, pills: list[str] | None = None) -> None:
    pills_html = ''.join(f'<span class="chip-tag mono">{escape(p)}</span>' for p in (pills or []))
    st.markdown(
        f'<div class="insight-bar">'
        f'<div class="insight-left">'
        f'<span class="insight-kicker">{escape(kicker)}</span>'
        f'<span class="insight-text">{headline}</span>'
        f'</div>'
        f'<div class="insight-pills">{pills_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def kpi_row(items: list[tuple[str, str, str, bool]]) -> None:
    cells = []
    for label, val, sub, is_primary in items:
        cls = 'kpi-cell primary' if is_primary else 'kpi-cell'
        badge = '<span class="kpi-badge">LIVE KPI</span>' if is_primary else ''
        cells.append(
            f'<div class="{cls}">'
            f'<div class="kpi-top"><span class="kpi-label">{escape(label)}</span>{badge}</div>'
            f'<div class="kpi-value">{escape(val)}</div>'
            f'<div class="kpi-sub">{escape(sub)}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-ledger">{"".join(cells)}</div>', unsafe_allow_html=True)


def discover_runs() -> dict[str, dict]:
    runs: dict[str, dict] = {}
    oct_nov_dir = ROOT / 'reports' / 'oct_nov_synthetic'
    oct_nov_csv = ROOT / 'data' / 'synthetic_partner_store_oct_nov_2026.csv'
    if oct_nov_dir.exists() and oct_nov_csv.exists():
        runs['Oct–Nov 2026 Sari-Sari Store (248 SKUs)'] = {
            'out': oct_nov_dir,
            'csv': oct_nov_csv,
            'is_mock': True,
            'subtitle': 'Sta. Mesa synthetic benchmark · 248-SKU catalog · Oct 1 – Nov 30, 2026',
        }

    p175_dir = ROOT / 'reports' / 'oct_nov_partner_175'
    p175_csv = ROOT / 'data' / 'synthetic_partner_175_oct_nov_2026.csv'
    if p175_dir.exists() and p175_csv.exists():
        runs['Partner Store 175-SKU Catalog (Oct–Nov 2026)'] = {
            'out': p175_dir,
            'csv': p175_csv,
            'is_mock': True,
            'subtitle': 'Strict 175-SKU partner store price list · Oct 1 – Nov 30, 2026',
        }

    reports_dir = ROOT / 'reports'
    if reports_dir.exists():
        for d in sorted(reports_dir.iterdir(), reverse=True):
            if d.is_dir() and d.name not in {'oct_nov_synthetic', 'oct_nov_partner_175'} and (d / 'eda_summary.txt').exists():
                csv_guess = ROOT / 'data' / 'store_log.csv'
                runs[f'Weekly Report: {d.name}'] = {
                    'out': d,
                    'csv': csv_guess if csv_guess.exists() else None,
                    'is_mock': False,
                    'subtitle': f'Partner store weekly snapshot · {d.name}',
                }

    out_dir = ROOT / 'outputs'
    proxy_csv = ROOT / 'data' / 'aling-nena-sales-q1-2026.csv'
    if out_dir.exists() and (out_dir / 'eda_summary.txt').exists():
        runs['Aling Nena Q1 2026 (Proxy)'] = {
            'out': out_dir,
            'csv': proxy_csv if proxy_csv.exists() else None,
            'is_mock': True,
            'subtitle': 'Online PH proxy dataset · 22 SKUs · Jan 1 – Mar 31, 2026',
        }
    return runs


@st.cache_data
def _load_csv_cached(path: str, mtime: float) -> pd.DataFrame | None:
    return pd.read_csv(path, encoding='utf-8-sig')


def load_csv(path: str) -> pd.DataFrame | None:
    p = Path(path)
    return _load_csv_cached(str(p), p.stat().st_mtime) if p.exists() else None


@st.cache_data
def _load_sales_log_cached(path: str, mtime: float) -> pd.DataFrame:
    df = pd.read_csv(path, encoding='utf-8-sig')
    df['Date'] = pd.to_datetime(df['Date'])
    if 'Store_Open' not in df.columns:
        df['Store_Open'] = 1
    if 'Pack_Multiplier' not in df.columns:
        df['Pack_Multiplier'] = 1
    df['Base_Qty'] = df['Qty'] * df['Pack_Multiplier']
    if 'UnitPrice' in df.columns:
        df['Sales'] = df['Qty'] * df['UnitPrice']
    if {'UnitPrice', 'UnitCost'} <= set(df.columns):
        df['Profit'] = df['Qty'] * (df['UnitPrice'] - df['UnitCost'])
    return df


def load_sales_log(path: str) -> pd.DataFrame:
    p = Path(path)
    return _load_sales_log_cached(str(p), p.stat().st_mtime)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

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

    raw_df = load_sales_log(str(csv_path)) if csv_path else None
    open_df = raw_df[raw_df['Store_Open'] != 0].copy() if raw_df is not None else None

    active_filters = 0
    if open_df is not None and len(open_df):
        st.markdown(f'<div class="sb-label">{"Mga Filter" if tl else "Filters"}</div>', unsafe_allow_html=True)
        dmin, dmax = open_df['Date'].min().date(), open_df['Date'].max().date()
        date_range = st.date_input(
            'Petsa' if tl else 'Date range',
            value=(dmin, dmax),
            min_value=dmin,
            max_value=dmax,
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            if date_range != (dmin, dmax):
                active_filters += 1
            d_start, d_end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
            open_df = open_df[(open_df['Date'] >= d_start) & (open_df['Date'] <= d_end)]
        else:
            d_start, d_end = pd.Timestamp(dmin), pd.Timestamp(dmax)

        if 'Category' in open_df.columns:
            all_cats = sorted(open_df['Category'].dropna().unique().tolist())
            sel_cats = st.multiselect(
                'Kategorya' if tl else 'Categories',
                all_cats,
                default=[],
                placeholder='Lahat ng kategorya' if tl else 'All categories',
            )
            if sel_cats:
                active_filters += 1
                open_df = open_df[open_df['Category'].isin(sel_cats)]

        if 'PaymentType' in open_df.columns:
            all_pay = sorted(open_df['PaymentType'].dropna().unique().tolist())
            sel_pay = st.multiselect(
                'Paraan ng bayad' if tl else 'Payment method',
                all_pay,
                default=[],
                placeholder='Lahat ng bayad' if tl else 'All payment methods',
            )
            if sel_pay:
                active_filters += 1
                open_df = open_df[open_df['PaymentType'].isin(sel_pay)]

    snap_lines = [f'<div class="sb-snapshot-title">{"Buod ng Dataset" if tl else "Dataset Snapshot"}</div>']
    if raw_df is not None and len(raw_df):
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


# Load artifacts
abc_df = load_csv(str(out_dir / 'abc_analysis.csv'))
demand_df = load_csv(str(out_dir / 'demand_types.csv'))
pairs_df = load_csv(str(out_dir / 'apriori_pairs.csv'))
rules_df = load_csv(str(out_dir / 'apriori_rules.csv'))
fc7_df = load_csv(str(out_dir / 'forecast_7day_mae.csv'))
fc7_sd_df = load_csv(str(out_dir / 'forecast_7day_sd.csv'))
restock_df = load_csv(str(out_dir / 'restock_next7.csv'))
tune_df = load_csv(str(out_dir / 'hyperparam_tuning.csv'))
sens_df = load_csv(str(out_dir / 'sensitivity_analysis.csv'))
summary_txt = (out_dir / 'eda_summary.txt').read_text(encoding='utf-8') if (out_dir / 'eda_summary.txt').exists() else ''

# Top header
pill_cls = 'mock' if run_info['is_mock'] else 'live'
pill_text = (
    ('Synthetic / Testing Only' if not tl else 'Mock Data · Testing Lang')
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


# ---------------------------------------------------------------------------
# TAB 1: Sales Overview
# ---------------------------------------------------------------------------
with t1:
    if open_df is None or open_df.empty:
        st.info('Walang sales rows para sa napiling filter.' if tl else 'No sales rows match the active filters.')
    else:
        n_open = int(open_df['Date'].nunique())
        total_sales = float(open_df['Sales'].sum()) if 'Sales' in open_df else 0.0
        total_units = int(open_df['Base_Qty'].sum())
        has_tx = 'Trans_ID' in open_df.columns and open_df['Trans_ID'].notna().any()
        n_tx = int(open_df['Trans_ID'].nunique()) if has_tx else len(open_df)
        has_profit = 'Profit' in open_df.columns
        total_profit = float(open_df['Profit'].sum()) if has_profit else 0.0
        margin_pct = (total_profit / total_sales * 100) if (has_profit and total_sales > 0) else 0.0
        n_skus = int(open_df['Product'].nunique())

        daily = (
            open_df.groupby('Date')
            .agg(
                Sales=('Sales', 'sum') if 'Sales' in open_df else ('Base_Qty', 'sum'),
                Units=('Base_Qty', 'sum'),
                Rainy=('Is_Rainy', 'max') if 'Is_Rainy' in open_df else ('Store_Open', lambda _: 0),
            )
            .reset_index()
            .sort_values('Date')
        )
        daily['MA7'] = daily['Sales'].rolling(7, min_periods=1).mean()
        daily['Payday'] = daily['Date'].dt.day.isin(PAYDAY_DAYS)

        daily['_ym'] = daily['Date'].dt.to_period('M')
        m_agg = daily.groupby('_ym').agg(Sum=('Sales', 'sum'), Days=('Date', 'count'), Avg=('Sales', 'mean'))
        if len(m_agg) >= 2:
            m1_idx, m2_idx = m_agg.index[-2], m_agg.index[-1]
            m1_name, m2_name = m1_idx.strftime('%b'), m2_idx.strftime('%b')
            m1_sum, m1_days, m1_avg = float(m_agg.loc[m1_idx, 'Sum']), int(m_agg.loc[m1_idx, 'Days']), float(m_agg.loc[m1_idx, 'Avg'])
            m2_sum, m2_days, m2_avg = float(m_agg.loc[m2_idx, 'Sum']), int(m_agg.loc[m2_idx, 'Days']), float(m_agg.loc[m2_idx, 'Avg'])
            mom_pct = (m2_avg - m1_avg) / max(m1_avg, 1) * 100
            mom_title = f'{m1_name} vs. {m2_name}'
            mom_head = f'{mom_pct:+.1f}% / day'
            mom_meta = f'{m1_name}: ₱{m1_sum:,.0f} ({m1_days}d · ₱{m1_avg:,.0f}/d)<br>{m2_name}: ₱{m2_sum:,.0f} ({m2_days}d · ₱{m2_avg:,.0f}/d)'
            mom_bar = min(100.0, max(12.0, m2_avg / max(m1_avg, m2_avg, 1) * 100))
        else:
            mid = max(1, len(daily) // 2)
            h1, h2 = daily.iloc[:mid], daily.iloc[mid:]
            h1_avg = float(h1['Sales'].mean()) if len(h1) else 0.0
            h2_avg = float(h2['Sales'].mean()) if len(h2) else h1_avg
            mom_pct = (h2_avg - h1_avg) / max(h1_avg, 1) * 100
            mom_title = 'Unang Hati vs. Ikalawang Hati' if tl else 'First Half vs. Second Half'
            mom_head = f'{mom_pct:+.1f}% / day'
            mom_meta = f'First {len(h1)}d: ₱{float(h1["Sales"].sum()):,.0f} (₱{h1_avg:,.0f}/d)<br>Next {len(h2)}d: ₱{float(h2["Sales"].sum()):,.0f} (₱{h2_avg:,.0f}/d)'
            mom_bar = min(100.0, max(12.0, h2_avg / max(h1_avg, h2_avg, 1) * 100))

        has_pay = daily['Payday'].any()
        has_reg = (~daily['Payday']).any()
        pay_days_n = int(daily['Payday'].sum())
        reg_days_n = int((~daily['Payday']).sum())
        pay_avg = float(daily.loc[daily['Payday'], 'Sales'].mean()) if has_pay else 0.0
        reg_avg = float(daily.loc[~daily['Payday'], 'Sales'].mean()) if has_reg else 0.0
        pay_lift = (pay_avg - reg_avg) / max(reg_avg, 1) * 100 if (has_pay and has_reg) else 0.0
        pay_title = 'Payday Lift (15th / 30th)' if not tl else 'Dagdag-Benta tuwing Payday'
        pay_head = f'{pay_lift:+.1f}%' if (has_pay and has_reg) else f'₱{pay_avg:,.0f}/d'
        pay_meta = f'Paydays ({pay_days_n}d): ₱{pay_avg:,.0f} / day<br>Regular days ({reg_days_n}d): ₱{reg_avg:,.0f} / day'
        pay_bar = min(100.0, max(15.0, pay_avg / max(pay_avg, reg_avg, 1) * 100))

        n_rain = int((daily['Rainy'] == 1).sum())
        n_closed = 0
        if raw_df is not None:
            closed_mask = (raw_df['Store_Open'] == 0) & (raw_df['Date'] >= d_start) & (raw_df['Date'] <= d_end)
            n_closed = int(raw_df.loc[closed_mask, 'Date'].nunique())
        rain_title = 'Epekto ng Ulan & Sarado' if tl else 'Weather & Store Calendar'
        if n_rain > 0 and (daily['Rainy'] == 0).any():
            rain_avg = float(daily.loc[daily['Rainy'] == 1, 'Sales'].mean())
            dry_avg = float(daily.loc[daily['Rainy'] == 0, 'Sales'].mean())
            rain_diff = (rain_avg - dry_avg) / max(dry_avg, 1) * 100
            rain_head = f'{rain_diff:+.1f}% on rain'
            rain_meta = f'Rainy ({n_rain}d): ₱{rain_avg:,.0f}/d vs Dry: ₱{dry_avg:,.0f}/d<br>Closed store days logged: {n_closed}'
            rain_bar = min(100.0, max(15.0, rain_avg / max(dry_avg, rain_avg, 1) * 100))
        else:
            rain_head = f'{n_closed} closed d'
            rain_meta = f'Rainy open days: {n_rain}<br>Open operating days: {len(daily)}'
            rain_bar = min(100.0, len(daily) / max(len(daily) + n_closed, 1) * 100)

        top_cat_txt = ''
        if 'Category' in open_df.columns and open_df['Category'].notna().any():
            top_cat = open_df.groupby('Category')['Sales'].sum().idxmax()
            top_cat_txt = f' Top category: {escape(str(top_cat))}.'
        insight_banner(
            'KEY TAKEAWAY',
            f'Daily revenue averaged <b>₱{total_sales / max(n_open, 1):,.0f}/day</b> ({escape(mom_title)}: <b>{escape(mom_head)}</b>), '
            f'with <b>{escape(pay_head)}</b> surges on 15th/30th paydays.{top_cat_txt}',
            [f'{n_open} open days', f'{n_tx:,} trips'],
        )

        kpi_row([
            (
                'Kabuuang Benta' if tl else 'Total Sales',
                f'₱{total_sales:,.0f}',
                f'₱{total_sales / max(n_open, 1):,.0f} / open day',
                True,
            ),
            (
                'Gross Profit' if not tl else 'Tubò (Gross Profit)',
                f'₱{total_profit:,.0f}' if has_profit else f'{n_skus:,} SKUs',
                f'{margin_pct:.1f}% retail margin' if has_profit else 'Active items sold',
                False,
            ),
            (
                'Transactions' if not tl else 'Mga Transaksyon',
                f'{n_tx:,}',
                f'{n_tx / max(n_open, 1):.1f} trips / day',
                False,
            ),
            (
                'Avg Basket',
                f'₱{total_sales / max(n_tx, 1):,.2f}',
                f'{total_units / max(n_tx, 1):.1f} units / trip',
                False,
            ),
            (
                'Total Units' if not tl else 'Kabuuang Piraso',
                f'{total_units:,}',
                f'{n_open} open days · {n_skus} SKUs',
                False,
            ),
        ])

        # Daily Sales & 7-day average card
        with st.container(border=True):
            card_header(
                'Araw-araw na Benta at 7-Day Average' if tl else 'Daily Sales & 7-Day Trend',
                'Payday window (diamonds) and rainy days (blue rings) highlighted' if not tl else 'Naka-highlight ang mga payday at maulang araw',
            )
            fig_ts = go.Figure()
            fig_ts.add_trace(go.Bar(
                x=daily['Date'], y=daily['Sales'],
                name='Daily Sales', marker=dict(color=TEAL_SOFT, cornerradius=4),
                hovertemplate='%{x|%b %d (%a)}<br>Sales: ₱%{y:,.0f}<extra></extra>',
            ))
            fig_ts.add_trace(go.Scatter(
                x=daily['Date'], y=daily['MA7'],
                name='7-Day Avg', line=dict(color=TEAL_900, width=2.8),
                hovertemplate='%{x|%b %d}<br>7-day avg: ₱%{y:,.0f}<extra></extra>',
            ))
            pay_pts = daily[daily['Payday']]
            fig_ts.add_trace(go.Scatter(
                x=pay_pts['Date'], y=pay_pts['Sales'],
                mode='markers', name='Payday',
                marker=dict(color=CLAY, size=8, symbol='diamond', line=dict(color=SURFACE, width=1.2)),
                hovertemplate='%{x|%b %d} · Payday<br>Sales: ₱%{y:,.0f}<extra></extra>',
            ))
            rain_pts = daily[daily['Rainy'] == 1]
            if len(rain_pts):
                fig_ts.add_trace(go.Scatter(
                    x=rain_pts['Date'], y=rain_pts['Sales'],
                    mode='markers', name='Rainy Day',
                    marker=dict(color=SURFACE, size=8, line=dict(color=BLUE, width=2.2)),
                    hovertemplate='%{x|%b %d} · Rainy<br>Sales: ₱%{y:,.0f}<extra></extra>',
                ))
            style_fig(fig_ts, height=330, top=38)
            fig_ts.update_layout(
                yaxis_title='PHP (₱)',
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, font=dict(size=11)),
            )
            st.plotly_chart(fig_ts, width='stretch', config=PLOT_CONFIG)

            st.markdown(
                f'<div class="stat-strip">'
                f'<div class="stat-cell">'
                f'<div class="stat-head"><span class="stat-label"><span class="stat-dot" style="background:{TEAL};"></span>{escape(mom_title)}</span><span class="stat-val" style="color:{TEAL};">{escape(mom_head)}</span></div>'
                f'<div class="stat-meta">{mom_meta}</div>'
                f'<div class="stat-bar"><span style="width:{mom_bar:.0f}%;background:{TEAL};"></span></div>'
                f'</div>'
                f'<div class="stat-cell">'
                f'<div class="stat-head"><span class="stat-label"><span class="stat-dot" style="background:{AMBER};"></span>{escape(pay_title)}</span><span class="stat-val" style="color:{CLAY};">{escape(pay_head)}</span></div>'
                f'<div class="stat-meta">{pay_meta}</div>'
                f'<div class="stat-bar"><span style="width:{pay_bar:.0f}%;background:{AMBER};"></span></div>'
                f'</div>'
                f'<div class="stat-cell">'
                f'<div class="stat-head"><span class="stat-label"><span class="stat-dot" style="background:{BLUE};"></span>{escape(rain_title)}</span><span class="stat-val" style="color:{MUTED};">{escape(rain_head)}</span></div>'
                f'<div class="stat-meta">{rain_meta}</div>'
                f'<div class="stat-bar"><span style="width:{rain_bar:.0f}%;background:{BLUE};"></span></div>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # Row of 3 supporting cards
        col_l, col_m, col_r = st.columns([1.15, 0.95, 1.15])

        with col_l:
            with st.container(border=True):
                card_header('Benta bawat Araw' if tl else 'Sales by Weekday', 'Average PHP per open day')
                dow_order = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
                daily['Day'] = daily['Date'].dt.strftime('%a')
                dow = daily.groupby('Day')['Sales'].mean().reindex(dow_order).fillna(0).reset_index()
                fig_dow = go.Figure(go.Bar(
                    x=dow['Day'], y=dow['Sales'],
                    marker=dict(color=[TEAL if d in ('Sat', 'Sun') else '#7cc4bc' for d in dow['Day']], cornerradius=6),
                    text=[f'₱{v:,.0f}' for v in dow['Sales']],
                    textposition='outside',
                    cliponaxis=False,
                    textfont=dict(color=INK, size=10, family='Inter'),
                    hovertemplate='%{x}: ₱%{y:,.0f} avg<extra></extra>',
                ))
                style_fig(fig_dow, height=268, top=20)
                fig_dow.update_layout(yaxis=dict(title='PHP (₱)', range=[0, float(dow['Sales'].max()) * 1.18]))
                st.plotly_chart(fig_dow, width='stretch', config=PLOT_CONFIG)

        with col_m:
            with st.container(border=True):
                card_header('Paraan ng Bayad' if tl else 'Payment Mix', 'Share of total revenue')
                if 'PaymentType' in open_df.columns:
                    pay = open_df.groupby('PaymentType')['Sales'].sum().reset_index()
                    color_map = {'Cash': TEAL, 'GCash': '#0284c7', 'Utang': CLAY}
                    fig_pay = px.pie(
                        pay, names='PaymentType', values='Sales', hole=0.58,
                        color='PaymentType', color_discrete_map=color_map,
                    )
                    fig_pay.update_traces(
                        textposition='inside', textinfo='percent',
                        textfont=dict(color=SURFACE, size=12, family='Inter'),
                        hovertemplate='%{label}: ₱%{value:,.0f} (%{percent})<extra></extra>',
                    )
                    fig_pay.update_layout(
                        height=268, margin=dict(l=4, r=4, t=10, b=36),
                        paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(family='Inter, system-ui, sans-serif', size=11),
                        legend=dict(orientation='h', yanchor='top', y=-0.04, xanchor='center', x=0.5),
                        annotations=[dict(text=f'<b>₱{total_sales/1000:.1f}k</b>', x=0.5, y=0.5, font_size=15, showarrow=False, font_color=INK)],
                    )
                    st.plotly_chart(fig_pay, width='stretch', config=PLOT_CONFIG)
                    pdp_days = {10, 11, 12, 13, 25, 26, 27, 28}
                    day_num = open_df['Date'].dt.day
                    pdp_df = open_df[day_num.isin(pdp_days)]
                    pay_df = open_df[day_num.isin(PAYDAY_DAYS)]
                    if len(pdp_df) and len(pay_df):
                        u_pdp = (pdp_df['PaymentType'] == 'Utang').mean() * 100
                        u_pay = (pay_df['PaymentType'] == 'Utang').mean() * 100
                        st.markdown(
                            f'<div class="bundle-meta" style="margin-top:4px;">'
                            f'<span class="chip-tag">Petsa de Peligro Utang: <b>{u_pdp:.0f}%</b></span>'
                            f'<span class="chip-tag teal">Payday Utang: <b>{u_pay:.0f}%</b></span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.caption('No PaymentType column.')

        with col_r:
            with st.container(border=True):
                if 'Time' in open_df.columns and open_df['Time'].notna().any():
                    card_header('Benta ayon sa Oras' if tl else 'Sales by Time of Day', 'Morning, midday, afternoon & evening')
                    hr = pd.to_datetime(open_df['Time'].astype(str), format='mixed', errors='coerce').dt.hour
                    dp_labels = ['Morning', 'Midday', 'Afternoon', 'Evening']
                    dp = pd.cut(hr, [-1, 10, 14, 17, 24], labels=dp_labels)
                    td = open_df.groupby(dp, observed=False)['Sales'].sum().reset_index()
                    td.columns = ['Daypart', 'Sales']
                    fig_dp = go.Figure(go.Bar(
                        x=td['Daypart'], y=td['Sales'],
                        marker=dict(color=[TEAL, '#7cc4bc', TEAL_MID, '#5ea8a0'], cornerradius=6),
                        text=[f'₱{v/1000:.1f}k' if v >= 1000 else f'₱{v:,.0f}' for v in td['Sales']],
                        textposition='outside',
                        cliponaxis=False,
                        textfont=dict(color=INK, size=10, family='Inter'),
                        hovertemplate='%{x}: ₱%{y:,.0f}<extra></extra>',
                    ))
                    style_fig(fig_dp, height=268, top=20)
                    fig_dp.update_layout(yaxis=dict(title='PHP (₱)', range=[0, max(10.0, float(td['Sales'].max())) * 1.18]))
                    st.plotly_chart(fig_dp, width='stretch', config=PLOT_CONFIG)
                else:
                    card_header('Top Products', 'By total revenue')
                    top_p = open_df.groupby('Product')['Sales'].sum().nlargest(6).sort_values().reset_index()
                    fig_tp = go.Figure(go.Bar(x=top_p['Sales'], y=top_p['Product'], orientation='h', marker=dict(color=TEAL, cornerradius=5)))
                    style_fig(fig_tp, height=260, top=10)
                    st.plotly_chart(fig_tp, width='stretch', config=PLOT_CONFIG)

        if 'Category' in open_df.columns:
            with st.container(border=True):
                card_header('Benta ayon sa Kategorya' if tl else 'Revenue by Category', 'Ranked from highest to lowest total sales')
                cat_s = open_df.groupby('Category').agg(Sales=('Sales', 'sum'), Units=('Base_Qty', 'sum')).sort_values('Sales').reset_index()
                fig_cat = go.Figure(go.Bar(
                    x=cat_s['Sales'], y=cat_s['Category'], orientation='h',
                    marker=dict(color=TEAL, cornerradius=5),
                    customdata=cat_s['Units'],
                    hovertemplate='%{y}<br>Sales: ₱%{x:,.0f} · %{customdata:,} units<extra></extra>',
                ))
                style_fig(fig_cat, height=max(260, len(cat_s) * 28 + 50), top=8)
                fig_cat.update_layout(xaxis_title='PHP (₱)', yaxis=dict(showgrid=False))
                st.plotly_chart(fig_cat, width='stretch', config=PLOT_CONFIG)


# ---------------------------------------------------------------------------
# TAB 2: ABC & Demand Types
# ---------------------------------------------------------------------------
with t2:
    if abc_df is not None and demand_df is not None and len(abc_df):
        _kcol = 'Sales' if 'Sales' in abc_df.columns else 'Units'
        _tot = float(abc_df[_kcol].sum())
        _ca = abc_df[abc_df['ABC'] == 'A']
        _cc = abc_df[abc_df['ABC'] == 'C']
        _ca_pct = float(_ca[_kcol].sum()) / max(_tot, 1) * 100
        _ca_avg = float(_ca[_kcol].sum()) / max(len(_ca), 1)
        _cc_avg = float(_cc[_kcol].sum()) / max(len(_cc), 1)
        _n_dt = len(demand_df)
        _n_nonsteady = int(demand_df['Demand_type'].isin(['intermittent', 'lumpy']).sum())
        _nonsteady_pct = _n_nonsteady / max(_n_dt, 1) * 100
        _fmt = (lambda v: f'₱{v:,.0f}') if _kcol == 'Sales' else (lambda v: f'{v:,.0f}')
        insight_banner(
            'KEY TAKEAWAY',
            f'<b>Class A ({len(_ca)} SKUs)</b> drives <b>{_ca_pct:.1f}%</b> of store value (<b>{_fmt(_ca_avg)}/SKU</b> vs. '
            f'<b>{_fmt(_cc_avg)}/SKU</b> in Class C), while <b>{_nonsteady_pct:.0f}%</b> of items show intermittent/lumpy demand.',
            [f'{len(abc_df)} ranked SKUs', f'{_n_nonsteady}/{_n_dt} intermittent or lumpy'],
        )
    c_left, c_right = st.columns([1.3, 1.0])

    with c_left:
        with st.container(border=True):
            card_header(
                'ABC / Pareto Analysis' if not tl else 'ABC / Pareto ng Produkto',
                'Dark teal = Class A (top 80%) · Light teal = Class B (next 15%) · Gray = Class C (bottom 5%)',
            )
            if abc_df is not None and len(abc_df):
                key_col = 'Sales' if 'Sales' in abc_df.columns else 'Units'
                is_peso = (key_col == 'Sales')
                abc_sorted = abc_df.sort_values([key_col, 'Cum_%'], ascending=[False, True]).reset_index(drop=True)
                abc_sorted['Rank'] = abc_sorted.index + 1
                total_val = float(abc_sorted[key_col].sum())
                total_n = len(abc_sorted)

                tier_colors = {'A': TEAL, 'B': '#14b8a6', 'C': '#94a3b8'}
                tier_labels = {
                    'A': 'Class A (Priority · 80%)',
                    'B': 'Class B (Steady · 15%)',
                    'C': 'Class C (Slow · 5%)',
                }

                def _fmt_val(v: float) -> str:
                    return f'₱{v:,.0f}' if is_peso else f'{v:,.0f}'

                def _render_tier_pareto(code: str):
                    sub = abc_sorted[abc_sorted['ABC'] == code].copy()
                    if sub.empty:
                        st.info(f'No Class {code} products in this dataset.')
                        return
                    sub_val = float(sub[key_col].sum())
                    sub_n = len(sub)
                    sub_share = sub_val / max(total_val, 1) * 100
                    avg_sku = sub_val / max(sub_n, 1)
                    cmin, cmax = float(sub['Cum_%'].min()), float(sub['Cum_%'].max())

                    st.markdown(
                        f'<div class="bundle-meta" style="margin-bottom:8px;">'
                        f'<span class="chip-tag teal">{sub_n} SKUs ({sub_n/max(total_n,1)*100:.0f}% of catalog)</span>'
                        f'<span class="chip-tag">{_fmt_val(sub_val)} ({sub_share:.1f}% of store)</span>'
                        f'<span class="chip-tag">Avg {_fmt_val(avg_sku)} / SKU</span>'
                        f'<span class="chip-tag">Cum. band: {cmin:.0f}% → {min(cmax, 100.0):.0f}%</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    use_ranks = False
                    sub = sub.sort_values([key_col, 'Rank'], ascending=[False, True]).reset_index(drop=True)
                    plot_df = sub
                    if sub_n > 20:
                        all_opt = f'All {sub_n} (ranked)'
                        opts = ['Top 20', 'Slowest 20', all_opt] if code == 'C' else ['Top 20', all_opt]
                        scope = st.segmented_control(
                            f'Scope {code}',
                            opts,
                            default='Top 20',
                            label_visibility='collapsed',
                            key=f'abc_scope_{code}',
                        )
                        if scope == all_opt:
                            plot_df = sub
                            use_ranks = True
                        elif scope == 'Slowest 20':
                            plot_df = sub.tail(20).reset_index(drop=True)
                        else:
                            plot_df = sub.head(20).reset_index(drop=True)

                    def _short_label(s: str) -> str:
                        s = str(s)
                        return s if len(s) <= 26 else f'{s[:13].rstrip()}…{s[-11:].lstrip()}'

                    x_labels = [_short_label(s) for s in plot_df['Product']]
                    x_pos = list(range(len(plot_df)))
                    x_vals = plot_df['Rank'] if use_ranks else x_pos
                    hover_unit = '₱%{y:,.0f}' if is_peso else '%{y:,.0f}'
                    fig_t = make_subplots(specs=[[{'secondary_y': True}]])
                    fig_t.add_trace(
                        go.Bar(
                            x=x_vals,
                            y=plot_df[key_col],
                            name=f'Class {code} {key_col}',
                            marker=dict(color=tier_colors[code], cornerradius=4 if not use_ranks else 0),
                            customdata=plot_df[['Product', 'Rank', 'Share_%', 'Cum_%']].values,
                            hovertemplate=(
                                '<b>%{customdata[0]}</b> (Rank #%{customdata[1]})<br>'
                                + f'{key_col}: {hover_unit} (%{{customdata[2]:.1f}}% of store)<br>'
                                + 'Store cumulative: %{customdata[3]:.1f}%<extra></extra>'
                            ),
                        ),
                        secondary_y=False,
                    )
                    fig_t.add_trace(
                        go.Scatter(
                            x=x_vals,
                            y=plot_df['Cum_%'],
                            name='Cumulative %',
                            line=dict(color=AMBER, width=2.4),
                            mode='lines+markers' if not use_ranks else 'lines',
                            marker=dict(size=5),
                            hovertemplate='Store cumulative: %{y:.1f}%<extra></extra>',
                        ),
                        secondary_y=True,
                    )
                    if code == 'A':
                        fig_t.add_hline(y=80, line_dash='dash', line_color='#a8a29e', secondary_y=True)
                    elif code == 'B':
                        fig_t.add_hline(y=80, line_dash='dot', line_color='#a8a29e', secondary_y=True)
                        fig_t.add_hline(y=95, line_dash='dash', line_color='#a8a29e', secondary_y=True)
                    else:
                        fig_t.add_hline(y=95, line_dash='dot', line_color='#a8a29e', secondary_y=True)

                    style_fig(fig_t, height=365, top=36, bottom=112 if not use_ranks else 42)
                    fig_t.update_layout(
                        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                    )
                    if use_ranks:
                        fig_t.update_xaxes(title_text='Product rank (hover bar for product name)', tickprefix='#', showgrid=False)
                    else:
                        fig_t.update_xaxes(
                            tickmode='array',
                            tickvals=x_pos,
                            ticktext=x_labels,
                            tickangle=-38,
                            tickfont=dict(size=10),
                            automargin=True,
                            range=[-0.6, len(plot_df) - 0.4],
                            showgrid=False,
                        )
                    fig_t.update_yaxes(title_text='Sales (₱)' if is_peso else key_col, secondary_y=False)
                    fig_t.update_yaxes(
                        title_text='Cum. %',
                        range=[0, 105],
                        tickvals=[0, 20, 40, 60, 80, 95, 100],
                        ticktext=['0%', '20%', '40%', '60%', '80%', '95%', '100%'],
                        secondary_y=True,
                        showgrid=False,
                    )
                    st.plotly_chart(fig_t, width='stretch', config=PLOT_CONFIG)

                sub_all, sub_a, sub_b, sub_c = st.tabs([
                    'Overall (A vs B vs C)',
                    f"Class A ({(abc_sorted['ABC']=='A').sum()})",
                    f"Class B ({(abc_sorted['ABC']=='B').sum()})",
                    f"Class C ({(abc_sorted['ABC']=='C').sum()})",
                ])

                with sub_all:
                    use_rank_all = total_n > 25
                    x_all = abc_sorted['Rank'] if use_rank_all else abc_sorted['Product']
                    hover_unit = '₱%{y:,.0f}' if is_peso else '%{y:,.0f}'
                    fig_all = make_subplots(specs=[[{'secondary_y': True}]])
                    for code in ['A', 'B', 'C']:
                        part = abc_sorted[abc_sorted['ABC'] == code]
                        if part.empty:
                            continue
                        fig_all.add_trace(
                            go.Bar(
                                x=part['Rank'] if use_rank_all else part['Product'],
                                y=part[key_col],
                                name=f'Class {code}',
                                marker=dict(color=tier_colors[code], line=dict(width=0)),
                                customdata=part[['Product', 'Rank', 'Share_%', 'Cum_%']].values,
                                hovertemplate=(
                                    '<b>%{customdata[0]}</b> · Class ' + code + ' (#%{customdata[1]})<br>'
                                    + f'{key_col}: {hover_unit} (%{{customdata[2]:.1f}}% of store)<br>'
                                    + 'Cumulative: %{customdata[3]:.1f}%<extra></extra>'
                                ),
                            ),
                            secondary_y=False,
                        )
                    fig_all.add_trace(
                        go.Scatter(
                            x=x_all,
                            y=abc_sorted['Cum_%'],
                            name='Cumulative %',
                            line=dict(color=AMBER, width=2.5),
                            mode='lines' if use_rank_all else 'lines+markers',
                            marker=dict(size=4),
                            hovertemplate='Cumulative: %{y:.1f}%<extra></extra>',
                        ),
                        secondary_y=True,
                    )
                    fig_all.add_hline(y=80, line_dash='dash', line_color='#a8a29e', secondary_y=True)
                    fig_all.add_hline(y=95, line_dash='dot', line_color='#a8a29e', secondary_y=True)
                    if use_rank_all:
                        a_end = int(abc_sorted.loc[abc_sorted['ABC'] == 'A', 'Rank'].max()) if (abc_sorted['ABC'] == 'A').any() else None
                        b_end = int(abc_sorted.loc[abc_sorted['ABC'] == 'B', 'Rank'].max()) if (abc_sorted['ABC'] == 'B').any() else None
                        if a_end:
                            fig_all.add_vline(x=a_end + 0.5, line_dash='dash', line_color='#cbd5e1')
                        if b_end:
                            fig_all.add_vline(x=b_end + 0.5, line_dash='dash', line_color='#cbd5e1')

                    style_fig(fig_all, height=320, top=36, bottom=40 if use_rank_all else 105)
                    fig_all.update_layout(
                        barmode='overlay',
                        bargap=0.12 if use_rank_all else 0.22,
                        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                    )
                    if use_rank_all:
                        fig_all.update_xaxes(
                            title_text=f'All {total_n} products ranked highest → lowest (hover any bar for name)',
                            tickprefix='#',
                            showgrid=False,
                        )
                    else:
                        fig_all.update_xaxes(tickangle=-38, tickfont=dict(size=10), showgrid=False)
                    fig_all.update_yaxes(title_text='Sales (₱)' if is_peso else key_col, secondary_y=False)
                    fig_all.update_yaxes(
                        title_text='Cum. %',
                        range=[0, 106],
                        tickvals=[0, 20, 40, 60, 80, 95, 100],
                        ticktext=['0%', '20%', '40%', '60%', '80%', '95%', '100%'],
                        secondary_y=True,
                        showgrid=False,
                    )
                    st.plotly_chart(fig_all, width='stretch', config=PLOT_CONFIG)

                    # Overall A vs B vs C head-to-head comparison strip
                    tier_cells = []
                    for code, dot_col, short_lbl, tag_lbl in [('A', TEAL, 'Class A', 'Priority'), ('B', '#14b8a6', 'Class B', 'Steady'), ('C', '#94a3b8', 'Class C', 'Slow')]:
                        part = abc_sorted[abc_sorted['ABC'] == code]
                        n_i = len(part)
                        v_i = float(part[key_col].sum())
                        pct_sales = v_i / max(total_val, 1) * 100
                        pct_items = n_i / max(total_n, 1) * 100
                        avg_i = v_i / max(n_i, 1)
                        tier_cells.append(
                            f'<div class="stat-cell">'
                            f'<div class="stat-head"><span class="stat-label"><span class="stat-dot" style="background:{dot_col};"></span>{short_lbl}</span><span class="stat-val" style="color:{dot_col};">{pct_sales:.1f}%</span></div>'
                            f'<div class="stat-meta">{tag_lbl} · {_fmt_val(v_i)} · {n_i} SKUs ({pct_items:.0f}%)<br>Avg {_fmt_val(avg_i)} / SKU</div>'
                            f'<div class="stat-bar"><span style="width:{min(100.0, max(3.0, pct_sales)):.1f}%;background:{dot_col};"></span></div>'
                            f'</div>'
                        )
                    st.markdown('<div class="stat-strip">' + ''.join(tier_cells) + '</div>', unsafe_allow_html=True)

                with sub_a:
                    _render_tier_pareto('A')
                with sub_b:
                    _render_tier_pareto('B')
                with sub_c:
                    _render_tier_pareto('C')
            else:
                st.info('`abc_analysis.csv` not found.')

    with c_right:
        with st.container(border=True):
            card_header('Demand Pattern Classification', 'Syntetos–Boylan ADI vs. CV²: dictates the best forecasting model')
            if demand_df is not None:
                dt_counts = demand_df['Demand_type'].value_counts().to_dict()
                st.markdown(
                    f'<div class="bundle-meta" style="margin: 2px 0 6px 0;">'
                    f'<span class="chip-tag teal">Smooth: {dt_counts.get("smooth", 0)}</span>'
                    f'<span class="chip-tag">Erratic: {dt_counts.get("erratic", 0)}</span>'
                    f'<span class="chip-tag">Intermittent: {dt_counts.get("intermittent", 0)}</span>'
                    f'<span class="chip-tag">Lumpy: {dt_counts.get("lumpy", 0)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                pal = {'smooth': '#15803d', 'erratic': BLUE, 'intermittent': AMBER, 'lumpy': '#dc2626'}
                dt_bar = pd.DataFrame([
                    {'Type': 'Intermittent', 'Count': dt_counts.get('intermittent', 0), 'Key': 'intermittent', 'Note': 'Many 0-sale days · Croston / TSB'},
                    {'Type': 'Lumpy', 'Count': dt_counts.get('lumpy', 0), 'Key': 'lumpy', 'Note': 'Rare & spiky · Croston + buffer'},
                    {'Type': 'Smooth', 'Count': dt_counts.get('smooth', 0), 'Key': 'smooth', 'Note': 'Steady daily sales · Holt-Winters'},
                    {'Type': 'Erratic', 'Count': dt_counts.get('erratic', 0), 'Key': 'erratic', 'Note': 'Frequent but bumpy · 7-day MA'},
                ]).sort_values('Count')

                dt_tab_map, dt_tab_cnt = st.tabs(['ADI vs. CV² Map', 'Pattern Counts'])
                with dt_tab_map:
                    sc_df = demand_df.dropna(subset=['ADI', 'CV2'])
                    fig_dt = px.scatter(
                        sc_df,
                        x='ADI', y='CV2', color='Demand_type', color_discrete_map=pal,
                        hover_name='Product',
                        hover_data={'ABC': True, 'Zero_sale_days_%': True, 'Suggested_model': True},
                    )
                    fig_dt.update_traces(marker=dict(size=9, opacity=0.85, line=dict(width=1, color=SURFACE)))
                    fig_dt.add_vline(x=1.32, line_dash='dash', line_color='#a8a29e')
                    fig_dt.add_hline(y=0.49, line_dash='dash', line_color='#a8a29e')
                    if len(sc_df):
                        max_x = max(float(sc_df['ADI'].max()), 2.0)
                        max_y = max(float(sc_df['CV2'].max()), 0.7)
                        fig_dt.add_annotation(x=max_x * 0.96, y=0.05, text='Intermittent', showarrow=False,
                                              xanchor='right', font=dict(size=10, color=AMBER))
                        fig_dt.add_annotation(x=max_x * 0.96, y=max_y * 0.95, text='Lumpy', showarrow=False,
                                              xanchor='right', font=dict(size=10, color='#dc2626'))
                    style_fig(fig_dt, height=368, top=36)
                    fig_dt.update_layout(
                        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, title=''),
                    )
                    st.plotly_chart(fig_dt, width='stretch', config=PLOT_CONFIG)

                with dt_tab_cnt:
                    fig_cnt = go.Figure(go.Bar(
                        x=dt_bar['Count'],
                        y=dt_bar['Type'],
                        orientation='h',
                        marker=dict(color=[pal[k] for k in dt_bar['Key']], cornerradius=6),
                        text=[f'{c} SKUs' for c in dt_bar['Count']],
                        textposition='outside',
                        cliponaxis=False,
                        textfont=dict(color=INK, size=12, family='Inter'),
                        customdata=dt_bar['Note'],
                        hovertemplate='<b>%{y}</b>: %{x} products<br>%{customdata}<extra></extra>',
                    ))
                    style_fig(fig_cnt, height=368, top=18, bottom=14, right=84)
                    fig_cnt.update_layout(
                        xaxis=dict(title='Number of Products (SKUs)', range=[0, max(10, int(dt_bar['Count'].max()) * 1.32)]),
                        yaxis=dict(showgrid=False),
                    )
                    st.plotly_chart(fig_cnt, width='stretch', config=PLOT_CONFIG)
            else:
                st.info('`demand_types.csv` not found.')

    if abc_df is not None and demand_df is not None:
        with st.container(border=True):
            card_header('Inventory Classification Table', 'Filter by ABC tier to spot Class C slow-movers')
            merged = abc_df.merge(demand_df[['Product', 'ADI', 'CV2', 'Demand_type', 'Zero_sale_days_%']], on='Product', how='left')
            tier = st.segmented_control('ABC tier', ['All', 'Class A', 'Class B', 'Class C (Slow-Moving)'], default='All', label_visibility='collapsed')
            if tier == 'Class A':
                view = merged[merged['ABC'] == 'A']
            elif tier == 'Class B':
                view = merged[merged['ABC'] == 'B']
            elif tier == 'Class C (Slow-Moving)':
                view = merged[(merged['ABC'] == 'C') & (merged['Demand_type'].isin(['intermittent', 'lumpy']))]
            else:
                view = merged
            inv_cfg = {
                'Units': st.column_config.NumberColumn('Units Sold', format='%d'),
                'Share_%': st.column_config.ProgressColumn('Store Share', format='%.1f%%', min_value=0, max_value=float(max(10.0, merged['Share_%'].max()))),
                'Cum_%': st.column_config.NumberColumn('Cum. Share', format='%.1f%%'),
                'Zero_sale_days_%': st.column_config.ProgressColumn('Zero-Sale Days', format='%.0f%%', min_value=0, max_value=100),
                'ADI': st.column_config.NumberColumn('ADI', format='%.2f'),
                'CV2': st.column_config.NumberColumn('CV²', format='%.2f'),
            }
            if 'Sales' in view.columns:
                inv_cfg['Sales'] = st.column_config.NumberColumn('Sales (₱)', format='₱%,.0f')
            st.dataframe(view, width='stretch', hide_index=True, height=360, column_config=inv_cfg)


# ---------------------------------------------------------------------------
# TAB 3: Market Basket Analysis
# ---------------------------------------------------------------------------
with t3:
    mb_src = pairs_df if pairs_df is not None else rules_df
    if mb_src is None or mb_src.empty:
        st.info('No Apriori rules found in this output folder.')
    else:
        _sig_src = mb_src[mb_src['significant'] == True]  # noqa: E712
        if len(_sig_src):
            _best_mb = _sig_src.iloc[0]
            _mb_headline = (
                f'<b>{len(_sig_src)} statistically validated bundles</b> (Fisher p &lt; 0.05); '
                f'strongest pull: <b>{escape(str(_best_mb["antecedents"]))} + {escape(str(_best_mb["consequents"]))}</b> '
                f'at <b>{_best_mb["lift"]:.2f}× lift</b> ({int(_best_mb["baskets"])} trips).'
            )
        else:
            _mb_headline = f'Found <b>{len(mb_src)} candidate co-occurring pairs</b> across multi-item trips.'
        _mb_pills = [f'{len(mb_src)} total rules']
        if open_df is not None and 'Trans_ID' in open_df.columns and open_df['Trans_ID'].notna().any():
            _avg_items = len(open_df) / max(int(open_df['Trans_ID'].nunique()), 1)
            _mb_pills.append(f'{_avg_items:.1f} lines / trip')
        insight_banner('KEY TAKEAWAY', _mb_headline, _mb_pills)

        with st.container(border=True):
            card_header('Market Basket Controls', 'Filter Apriori rules by Fisher significance, lift, and basket count')
            f1, f2, f3, f4 = st.columns([1.2, 0.9, 1.1, 1.1])
            view_mode = f1.segmented_control(
                'View',
                ['Unique Pairs', 'All Directions'] if (pairs_df is not None and rules_df is not None) else ['Rules'],
                default='Unique Pairs' if (pairs_df is not None and rules_df is not None) else 'Rules',
            )
            base_rules = (pairs_df if view_mode == 'Unique Pairs' else rules_df).copy()
            sig_only = f2.toggle('Fisher p < 0.05 only', value=True)
            min_lift = f3.slider('Min Lift', 1.0, float(max(2.0, round(base_rules['lift'].max(), 1))), 1.0, 0.2)
            min_bask = f4.slider('Min Baskets', 1, int(max(5, base_rules['baskets'].max())), 5, 1)

        filt = base_rules[(base_rules['lift'] >= min_lift) & (base_rules['baskets'] >= min_bask)]
        if sig_only:
            filt = filt[filt['significant'] == True]  # noqa: E712

        if filt.empty:
            st.warning('No rules match these thresholds. Try lowering Min Lift or Min Baskets.')
        else:
            filt = filt.copy()
            filt['Pair'] = filt['antecedents'] + '  ↔  ' + filt['consequents']

            # Top actionable bundle cards
            with st.container(border=True):
                card_header(
                    'Mungkahing Bundle / Magkatabi' if tl else 'Top Bundle & Shelf Pairings',
                    f'Showing top recommendations from {len(filt)} matching pairs',
                )
                cards_html = []
                for rank_idx, (_, r) in enumerate(filt.head(4).iterrows(), start=1):
                    cards_html.append(
                        f'<div class="bundle-card">'
                        f'<div class="bundle-top">'
                        f'<span class="bundle-rank">{rank_idx:02d}</span>'
                        f'<div class="bundle-pair">{escape(str(r["antecedents"]))}<span class="bundle-plus">+</span>{escape(str(r["consequents"]))}</div>'
                        f'</div>'
                        f'<div class="bundle-meta">'
                        f'<span class="chip-tag teal">{r["lift"]:.2f}× lift</span>'
                        f'<span class="chip-tag">{int(r["baskets"])} baskets</span>'
                        f'<span class="chip-tag">conf {r["confidence"]*100:.0f}%</span>'
                        f'<span class="chip-tag mono">p = {r["fisher_p"]:.3f}</span>'
                        f'</div></div>'
                    )
                st.markdown(f'<div class="bundle-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

            with st.container(border=True):
                card_header('Baskets vs. Lift', 'Bubble size reflects rule confidence; dashed line = chance (lift 1.0)')
                fig_mb = px.scatter(
                    filt, x='baskets', y='lift', size='confidence',
                    color='significant', color_discrete_map={True: TEAL, False: '#94a3b8'},
                    hover_name='Pair',
                    hover_data={'support': ':.3f', 'confidence': ':.2f', 'lift': ':.2f', 'fisher_p': ':.4f', 'baskets': True},
                )
                fig_mb.add_hline(y=1.0, line_dash='dash', line_color='#a8a29e')
                style_fig(fig_mb, height=340, top=28)
                fig_mb.update_layout(
                    xaxis_title='Co-occurring Baskets', yaxis_title='Lift (× chance)',
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, title='Significant'),
                )
                st.plotly_chart(fig_mb, width='stretch', config=PLOT_CONFIG)

            with st.container(border=True):
                card_header('All Matching Rules', 'Sorted by statistical significance and lift')
                mb_cfg = {
                    'baskets': st.column_config.NumberColumn('Baskets', format='%d'),
                    'support': st.column_config.NumberColumn('Support', format='%.3f'),
                    'confidence': st.column_config.ProgressColumn('Confidence', format='%.2f', min_value=0, max_value=1.0),
                    'lift': st.column_config.NumberColumn('Lift', format='%.2f×'),
                    'fisher_p': st.column_config.NumberColumn('Fisher p', format='%.4f'),
                }
                st.dataframe(
                    filt[['antecedents', 'consequents', 'baskets', 'support', 'confidence', 'lift', 'fisher_p', 'significant']],
                    width='stretch', hide_index=True, column_config=mb_cfg,
                )

            with st.container(border=True):
                card_header(
                    'Threshold Sensitivity Analysis',
                    'How surviving rule count varies across Min Baskets (Fisher p < 0.05 filter vs. unfiltered lift)',
                )
                max_b_sweep = max(12, min(40, int(base_rules['baskets'].max()) + 2))
                b_grid = list(range(3, max_b_sweep + 1))
                sens_mb = pd.DataFrame({
                    'Min_Baskets': b_grid,
                    'All_Lift': [int(((base_rules['baskets'] >= b) & (base_rules['lift'] >= min_lift)).sum()) for b in b_grid],
                    'Fisher_Sig': [int(((base_rules['baskets'] >= b) & (base_rules['lift'] >= min_lift) & (base_rules['significant'] == True)).sum()) for b in b_grid],  # noqa: E712
                })
                fig_sens_mb = go.Figure()
                fig_sens_mb.add_trace(go.Scatter(
                    x=sens_mb['Min_Baskets'], y=sens_mb['All_Lift'],
                    mode='lines+markers', name=f'All pairs (Lift ≥ {min_lift:.1f})',
                    line=dict(color='#94a3b8', width=2, dash='dash'), marker=dict(size=5),
                    hovertemplate='Min Baskets ≥ %{x}: %{y} rules<extra></extra>',
                ))
                fig_sens_mb.add_trace(go.Scatter(
                    x=sens_mb['Min_Baskets'], y=sens_mb['Fisher_Sig'],
                    mode='lines+markers', name='Fisher validated (p < 0.05)',
                    line=dict(color=TEAL, width=2.8), marker=dict(size=6),
                    hovertemplate='Min Baskets ≥ %{x}: %{y} validated rules<extra></extra>',
                ))
                fig_sens_mb.add_vline(x=min_bask, line_dash='dot', line_color=CLAY, annotation_text=f'Active ({min_bask})', annotation_position='top right')
                style_fig(fig_sens_mb, height=250, top=32, bottom=16)
                fig_sens_mb.update_layout(
                    xaxis_title='Min Co-occurring Baskets Threshold',
                    yaxis_title='Surviving Rules',
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                )
                st.plotly_chart(fig_sens_mb, width='stretch', config=PLOT_CONFIG)


# ---------------------------------------------------------------------------
# TAB 4: Demand Forecasting & Interactive Restock Planner
# ---------------------------------------------------------------------------
with t4:
    if fc7_df is None or restock_df is None:
        st.info('Forecast outputs not found (needs ≥24 days of store logs).')
    else:
        fc7 = fc7_df.rename(columns={fc7_df.columns[0]: 'Series'}).copy()
        model_cols = [
            c for c in ['Naive (last week)', '7-day MA', 'Holt-Winters', 'Linear regression', 'Croston (SBA)', 'TSB', 'Average']
            if c in fc7.columns
        ]
        _mase_ok = int((fc7['MASE'] < 1.0).sum()) if 'MASE' in fc7.columns else 0
        _tot_row = fc7[fc7['Series'].str.startswith('TOTAL')]
        _tot_summary = (
            f'Store-wide winner: <b>{escape(str(_tot_row.iloc[0]["Chosen"]))}</b> (MASE {_tot_row.iloc[0]["MASE"]}); '
            if len(_tot_row)
            else ''
        )
        _tot_sug = int(restock_df[~restock_df['Series'].str.startswith('TOTAL')]['Suggested stock (units)'].sum())
        insight_banner(
            'KEY TAKEAWAY',
            f'{_tot_summary}<b>{_mase_ok} of {len(fc7)}</b> series achieve <b>MASE &lt; 1.0</b> across rolling backtests, '
            f'with <b>{_tot_sug:,} units</b> recommended across top SKUs next week.',
            [f'{len(fc7)} tracked series', f'{_tot_sug:,} suggested units'],
        )

        c_sel, c_chart = st.columns([1.0, 1.35])
        with c_sel:
            with st.container(border=True):
                card_header('Model Backtest Comparison', 'Rolling-origin 7-day MAE ± SD across test windows (lower is better)')
                chosen_series = st.selectbox('Series', fc7['Series'].tolist(), label_visibility='collapsed')
                row = fc7[fc7['Series'] == chosen_series].iloc[0]

                sd_lookup = {}
                if fc7_sd_df is not None:
                    sd_clean = fc7_sd_df.rename(columns={fc7_sd_df.columns[0]: 'Series'})
                    sd_match = sd_clean[sd_clean['Series'] == chosen_series]
                    if len(sd_match):
                        sd_row = sd_match.iloc[0]
                        sd_lookup = {m: float(sd_row[m]) for m in model_cols if m in sd_match.columns}

                win_mae = float(row[row['Chosen']]) if row['Chosen'] in fc7.columns else 0.0
                win_sd = float(row['MAE_SD']) if 'MAE_SD' in fc7.columns else sd_lookup.get(str(row['Chosen']), 0.0)
                mae_chip = f'<span class="chip-tag">MAE {win_mae:.1f} ± {win_sd:.1f}</span>' if win_sd > 0 else f'<span class="chip-tag">MAE {win_mae:.1f}</span>'

                st.markdown(
                    f'<div class="bundle-meta" style="margin: 6px 0 12px 0;">'
                    f'<span class="chip-tag teal">Winner: {escape(str(row["Chosen"]))}</span>'
                    f'{mae_chip}'
                    f'<span class="chip-tag">MASE {row["MASE"]}</span>'
                    f'<span class="chip-tag">Bias {row["Bias"]:+.1f}</span>'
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
                    x=m_df['MAE'] + m_df['SD'],
                    y=m_df['Model'],
                    mode='text',
                    text=[f'  {mae:.1f} ± {sd:.1f}' if sd > 0 else f'  {mae:.1f}' for mae, sd in zip(m_df['MAE'], m_df['SD'])],
                    textposition='middle right',
                    textfont=dict(color=INK, size=10, family='Inter'),
                    cliponaxis=False,
                    showlegend=False,
                    hoverinfo='skip',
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

        with c_chart:
            with st.container(border=True):
                card_header(
                    'Next-7-Day Forecast & 80% Range',
                    'Bar = point forecast · Dot = 80% low (slow week) · Diamond = suggested stock (low–high range)',
                )
                skus_rs = restock_df[~restock_df['Series'].str.startswith('TOTAL')].copy()
                lo_vals, hi_vals = [], []
                for rng_str in skus_rs['80% range']:
                    parts = str(rng_str).split(' to ')
                    lo_vals.append(float(parts[0]))
                    hi_vals.append(float(parts[1]))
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
                    text=[
                        f'  {int(sug)}  ({lo:.0f}–{hi:.0f})'
                        for sug, lo, hi in zip(skus_rs['Suggested stock (units)'], skus_rs['lo'], skus_rs['hi'])
                    ],
                    textposition='middle right',
                    cliponaxis=False,
                    textfont=dict(color=INK, size=11, family='Inter'),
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

        if raw_df is not None and len(raw_df):
            raw_open = raw_df[raw_df['Store_Open'] != 0].copy()

            def _build_series_timeline(series_name: str, chosen_model: str):
                all_dates = pd.Series(sorted(raw_open['Date'].unique()))
                is_php = (series_name == 'TOTAL (PHP)')
                unit_lbl = 'PHP (₱)' if is_php else 'Units'
                if is_php and 'Sales' in raw_open.columns:
                    day_s = raw_open.groupby('Date')['Sales'].sum().reindex(all_dates, fill_value=0.0)
                elif series_name.startswith('TOTAL'):
                    day_s = raw_open.groupby('Date')['Base_Qty'].sum().reindex(all_dates, fill_value=0.0)
                else:
                    sub_raw = raw_open[raw_open['Product'] == series_name]
                    day_s = sub_raw.groupby('Date')['Base_Qty'].sum().reindex(all_dates, fill_value=0.0)
                s = day_s.astype(float)

                # In-sample 1-step rolling fit matching winning model
                if chosen_model == '7-day MA':
                    fitted = s.shift(1).rolling(7, min_periods=1).mean().bfill().fillna(0.0)
                elif chosen_model == 'Naive (last week)':
                    fitted = s.shift(7).fillna(s.shift(1)).bfill().fillna(0.0)
                elif chosen_model == 'Linear regression' and len(s) >= 2:
                    idx_x = np.arange(len(s), dtype=float)
                    coef = np.polyfit(idx_x, s.values, 1)
                    fitted = pd.Series(np.clip(np.polyval(coef, idx_x), 0.0, None), index=s.index)
                elif chosen_model in ('Croston (SBA)', 'TSB'):
                    scale = 0.95 if 'SBA' in chosen_model else 1.0
                    fitted = (s.shift(1).ewm(alpha=0.2, adjust=False).mean().bfill().fillna(0.0) * scale)
                elif chosen_model == 'Holt-Winters':
                    base_ewm = s.shift(1).ewm(alpha=0.3, adjust=False).mean().bfill().fillna(0.0)
                    dow_s = s.groupby(s.index.dayofweek).transform('mean')
                    mean_s = float(s.mean()) if float(s.mean()) > 0 else 1.0
                    fitted = np.clip(base_ewm * (dow_s / mean_s), 0.0, None)
                else:
                    fitted = s.shift(1).expanding(min_periods=1).mean().bfill().fillna(0.0)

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
                if chosen_model in ('Holt-Winters', 'Naive (last week)') and float(s.mean()) > 0:
                    dow_means = s.groupby(s.index.dayofweek).mean()
                    raw_w = np.array([max(float(dow_means.get(d.dayofweek, s.mean())), 0.01) for d in fut_dates])
                    weights = raw_w / raw_w.mean()
                else:
                    weights = np.ones(7, dtype=float)

                fc_daily = (fc_7 / 7.0) * weights
                lo_daily = np.clip((lo_7 / 7.0) * weights, 0.0, None)
                hi_daily = np.clip((hi_7 / 7.0) * weights, 0.0, None)
                return all_dates, s, fitted, fut_dates, fc_daily, lo_daily, hi_daily, fc_7, lo_7, hi_7, unit_lbl, is_php

            chosen_model = str(row['Chosen'])
            all_d, act_s, fit_s, fut_d, fc_d, lo_d, hi_d, fc_7, lo_7, hi_7, unit_lbl, is_php = _build_series_timeline(chosen_series, chosen_model)

            with st.container(border=True):
                card_header(
                    f'Actual History vs. {chosen_model} & Next-7-Day Forecast · {chosen_series}'
                    if not tl
                    else f'Aktwal na Benta vs. {chosen_model} at 7-Day Forecast · {chosen_series}',
                    'Shows how well the winning model tracks daily demand over 2 months and highlights peak spike days',
                )
                hist_total = float(act_s.sum())
                active_days = int((act_s > 0).sum())
                n_days_hist = len(act_s)
                resid = (act_s - fit_s)
                spikes = resid[resid > 0].nlargest(3)
                peak_idx = act_s.idxmax()
                peak_val = float(act_s.loc[peak_idx]) if len(act_s) else 0.0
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
                    x=act_s.index, y=act_s.values,
                    mode='lines+markers', name='Actual Daily',
                    line=dict(color='#94a3b8', width=1.6),
                    marker=dict(size=4.5, color='#64748b'),
                    hovertemplate='%{x|%b %d (%a)}<br>Actual: %{y:,.1f}<extra></extra>',
                ))
                fig_tl.add_trace(go.Scatter(
                    x=fit_s.index, y=fit_s.values,
                    mode='lines', name=f'{chosen_model} Fit',
                    line=dict(color=TEAL, width=2.4),
                    hovertemplate='%{x|%b %d}<br>Model fit: %{y:,.1f}<extra></extra>',
                ))
                if len(spikes):
                    sp_tags = ['Payday window' if d.day in PAYDAY_DAYS else 'Demand surge' for d in spikes.index]
                    fig_tl.add_trace(go.Scatter(
                        x=spikes.index, y=act_s.loc[spikes.index].values,
                        mode='markers', name='Peak / Spike Error',
                        marker=dict(color=CLAY, size=9, symbol='diamond', line=dict(color=SURFACE, width=1.2)),
                        customdata=np.column_stack([spikes.values, sp_tags]),
                        hovertemplate='%{x|%b %d (%a)} · %{customdata[1]}<br>Actual: %{y:,.1f} (+%{customdata[0]:,.1f} above fit)<extra></extra>',
                    ))

                # Connect forecast start cleanly from last historical point / fitted point
                fig_tl.add_trace(go.Scatter(
                    x=fut_d, y=hi_d,
                    mode='lines', line=dict(width=0),
                    showlegend=False, hoverinfo='skip',
                ))
                fig_tl.add_trace(go.Scatter(
                    x=fut_d, y=lo_d,
                    mode='lines', line=dict(width=0),
                    fill='tonexty', fillcolor='rgba(217, 119, 6, 0.18)',
                    name='80% Interval',
                    customdata=np.column_stack([lo_d, hi_d]),
                    hovertemplate='%{x|%b %d (%a)}<br>80% range: %{customdata[0]:.1f} – %{customdata[1]:.1f} / day<extra></extra>',
                ))
                fig_tl.add_trace(go.Scatter(
                    x=fut_d, y=fc_d,
                    mode='lines+markers', name='Next 7d Forecast',
                    line=dict(color=AMBER, width=2.6, dash='dash'),
                    marker=dict(size=6, color=AMBER),
                    hovertemplate=f'%{{x|%b %d (%a)}}<br>Forecast: %{{y:,.1f}} / day (7d total: {fc_7:,.1f})<extra></extra>',
                ))

                cut_x = all_d.max().strftime('%Y-%m-%d')
                fig_tl.add_shape(
                    type='line', x0=cut_x, x1=cut_x, y0=0, y1=1, yref='paper',
                    line=dict(color='#a8a29e', width=1.3, dash='dot'),
                )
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
            if 'Stock on hand' in restock_df.columns:
                plan_df['Stock on hand'] = pd.to_numeric(restock_df['Stock on hand'], errors='coerce').astype(float)
            else:
                plan_df['Stock on hand'] = np.nan

            active_tier = '80% (Standard)'
            if sens_df is not None and not sens_df.empty:
                tier_opts = ['70% (Lean)', '80% (Standard)', '90% (High)', '95% (Max Buffer)']
                avail_tiers = [t for t in tier_opts if t in sens_df['Service_Level'].values]
                if avail_tiers:
                    active_tier = st.segmented_control(
                        'Service-Level Buffer',
                        avail_tiers,
                        default='80% (Standard)' if '80% (Standard)' in avail_tiers else avail_tiers[0],
                    )
                    t_sub = sens_df[sens_df['Service_Level'] == active_tier].set_index('Series')
                    plan_df['Suggested stock (units)'] = [
                        int(t_sub.loc[s, 'Suggested_Stock']) if s in t_sub.index else int(orig)
                        for s, orig in zip(plan_df['Series'], plan_df['Suggested stock (units)'])
                    ]
                    plan_df['80% range'] = [
                        f'{t_sub.loc[s, "Low_Unit"]:.0f} to {t_sub.loc[s, "High_Unit"]:.0f}' if s in t_sub.index else str(orig)
                        for s, orig in zip(plan_df['Series'], plan_df['80% range'])
                    ]

            def _shelf_status(s_val, fc_val, sug_val):
                if pd.isna(s_val):
                    return 'Di naitala · Bilangin' if tl else 'Unrecorded · Check shelf'
                if int(round(float(s_val))) == 0:
                    return 'Ubos na (0) · Urgent' if tl else 'Out of stock (0) · Urgent'
                if float(fc_val) > float(s_val):
                    return 'Kulang sa forecast · Urgent' if tl else 'Below 7d forecast · Urgent'
                if int(sug_val) > int(round(float(s_val))):
                    return 'Dagdagan (buffer)' if tl else 'Top-up safety buffer'
                return 'Sapat ang stock' if tl else 'Sufficient stock'

            plan_df['Shelf Status'] = [
                _shelf_status(s_v, fc_v, sug_v)
                for s_v, fc_v, sug_v in zip(
                    plan_df['Stock on hand'], plan_df['Forecast next 7 days'], plan_df['Suggested stock (units)']
                )
            ]

            range_hdr = f'{active_tier.split()[0]} Range'
            plan_cfg = {
                'Forecast next 7 days': st.column_config.NumberColumn('Forecast (7d)', format='%.1f'),
                '80% range': st.column_config.TextColumn(range_hdr),
                'Suggested stock (units)': st.column_config.NumberColumn('Suggested Stock', format='%d units'),
                'Stock on hand': st.column_config.NumberColumn(
                    'Stock on hand', min_value=0, step=1, format='%d',
                    help='Leave blank if unrecorded, or enter actual shelf count to calculate To Order.',
                ),
            }
            edited = st.data_editor(
                plan_df,
                disabled=['Series', 'Model', 'Forecast next 7 days', '80% range', 'Suggested stock (units)', 'Shelf Status'],
                hide_index=True,
                width='stretch',
                column_config=plan_cfg,
                key=f'restock_editor_{selected_run}_{active_tier}',
            )
            rec_mask = edited['Stock on hand'].notna()
            edited['To order (units)'] = np.where(
                rec_mask,
                np.maximum(0, edited['Suggested stock (units)'] - edited['Stock on hand'].fillna(0)),
                np.nan,
            )
            edited['Restock soon'] = np.where(
                rec_mask,
                edited['Forecast next 7 days'] > edited['Stock on hand'].fillna(0),
                False,
            )
            sku_mask = ~edited['Series'].str.startswith('TOTAL')
            order_view = edited[sku_mask & rec_mask & (edited['To order (units)'] > 0)].sort_values(
                ['Restock soon', 'To order (units)'], ascending=[False, False]
            ).copy()
            unrec_view = edited[sku_mask & ~rec_mask].sort_values(
                'Suggested stock (units)', ascending=False
            ).copy()

            if len(order_view):
                order_view['Stock on hand'] = order_view['Stock on hand'].round().astype(int)
                order_view['To order (units)'] = order_view['To order (units)'].round().astype(int)
                order_view['Shelf Status'] = [
                    _shelf_status(s_v, fc_v, sug_v)
                    for s_v, fc_v, sug_v in zip(
                        order_view['Stock on hand'], order_view['Forecast next 7 days'], order_view['Suggested stock (units)']
                    )
                ]
                tot_order_units = int(order_view['To order (units)'].sum())
                n_urgent = int(order_view['Restock soon'].sum())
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
                unrec_title = (
                    f'**Walang Naitalang Stock — Bilangin Muna sa Shelf ({len(unrec_view)} SKUs · {tot_unrec_sug:,} target units)**'
                    if tl
                    else f'**Unrecorded Stock — Check Shelf First ({len(unrec_view)} SKUs · {tot_unrec_sug:,} target units needed)**'
                )
                st.markdown(unrec_title)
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
                st.dataframe(
                    unrec_view[['Series', 'Forecast next 7 days', 'Suggested stock (units)', 'Shelf Status']],
                    width='stretch', hide_index=True, column_config=unrec_cfg,
                )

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
                        tier_agg = (
                            sk_sens.groupby('Service_Level', sort=False)
                            .agg(Total_Suggested=('Suggested_Stock', 'sum'), Total_To_Order=('To_Order', 'sum'))
                            .reset_index()
                        )
                        fig_sens = go.Figure()
                        fig_sens.add_trace(go.Bar(
                            x=tier_agg['Service_Level'], y=tier_agg['Total_Suggested'],
                            name='Target Shelf Stock (units)',
                            marker=dict(color=TEAL_SOFT, cornerradius=6),
                            text=[f'{int(v):,}' for v in tier_agg['Total_Suggested']],
                            textposition='outside', cliponaxis=False,
                        ))
                        fig_sens.add_trace(go.Bar(
                            x=tier_agg['Service_Level'], y=tier_agg['Total_To_Order'],
                            name='Net Purchase Order (units)',
                            marker=dict(color=TEAL, cornerradius=6),
                            text=[f'{int(v):,}' for v in tier_agg['Total_To_Order']],
                            textposition='outside', cliponaxis=False,
                        ))
                        max_bar = float(tier_agg['Total_Suggested'].max()) if len(tier_agg) else 100.0
                        style_fig(fig_sens, height=270, top=36, bottom=16)
                        fig_sens.update_layout(
                            barmode='group',
                            yaxis=dict(title='Total Units Across Tracked SKUs', range=[0, max(20.0, max_bar) * 1.2]),
                            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                        )
                        st.plotly_chart(fig_sens, width='stretch', config=PLOT_CONFIG)


# ---------------------------------------------------------------------------
# TAB 5: Printable 1-Page Owner Report
# ---------------------------------------------------------------------------
with t5:
    restock_items, bundle_items, slow_items = [], [], []
    restock_md, bundle_md, slow_md = [], [], []

    if restock_df is not None:
        rs_tab = restock_df[~restock_df['Series'].str.startswith('TOTAL')].copy()
        if 'Stock on hand' in rs_tab.columns:
            rs_tab['_sort_urgent'] = rs_tab['Restock soon'].fillna(False).astype(int)
            rs_counted = rs_tab[rs_tab['Stock on hand'].notna() & (rs_tab['To order (units)'].fillna(0) > 0)].sort_values(
                ['_sort_urgent', 'To order (units)'], ascending=[False, False]
            )
            rs_unrec = rs_tab[rs_tab['Stock on hand'].isna()].sort_values('Suggested stock (units)', ascending=False)
            n_unrec_take = min(2, len(rs_unrec))
            rs_pick = pd.concat([rs_counted.head(6 - n_unrec_take), rs_unrec.head(n_unrec_take)])
            if len(rs_pick) < 6 and len(rs_unrec) > n_unrec_take:
                rs_pick = pd.concat([rs_pick, rs_unrec.iloc[n_unrec_take:6 - len(rs_pick) + n_unrec_take]])
        else:
            rs_pick = rs_tab.head(6)

        for _, r in rs_pick.iterrows():
            sug = int(r['Suggested stock (units)'])
            s_name = str(r['Series'])
            if 'Stock on hand' in rs_pick.columns and pd.isna(r.get('Stock on hand')):
                if tl:
                    restock_items.append(
                        f'<div class="report-item"><div>Bilangin muna: <strong>{escape(s_name)}</strong> · CHECK SHELF</div>'
                        f'<div class="report-item-sub">Target: {sug} · Natira: Di naitala · Forecast: {r["Forecast next 7 days"]:.1f}</div></div>'
                    )
                    restock_md.append(f'- Bilangin muna: **{s_name}** (Target: {sug}, stock on hand unrecorded, forecast: {r["Forecast next 7 days"]:.1f}).')
                else:
                    restock_items.append(
                        f'<div class="report-item"><div>Check shelf: <strong>{escape(s_name)}</strong> · CHECK SHELF</div>'
                        f'<div class="report-item-sub">Target: {sug} units needed · Stock on hand: Unrecorded · Forecast: {r["Forecast next 7 days"]:.1f}</div></div>'
                    )
                    restock_md.append(f'- Check shelf: **{s_name}** · CHECK SHELF (Target: {sug} units needed, stock on hand unrecorded, forecast: {r["Forecast next 7 days"]:.1f}).')
            elif 'To order (units)' in rs_pick.columns and pd.notna(r.get('To order (units)')):
                ord_u = int(r['To order (units)'])
                on_h = int(r['Stock on hand'])
                urgent_txt = (' · UBOS NA (0)' if tl else ' · OUT OF STOCK (0)') if on_h == 0 else (' · URGENT' if bool(r.get('Restock soon')) else '')
                if tl:
                    restock_items.append(
                        f'<div class="report-item"><div>Bumili ng <strong>+{ord_u} {escape(s_name)}</strong>{escape(urgent_txt)}</div>'
                        f'<div class="report-item-sub">Target: {sug} · Natira: {on_h} · Forecast: {r["Forecast next 7 days"]:.1f}</div></div>'
                    )
                    restock_md.append(f'- Bumili ng **+{ord_u} {s_name}**{urgent_txt} (Target: {sug}, natira sa shelf: {on_h}, forecast: {r["Forecast next 7 days"]:.1f}).')
                else:
                    restock_items.append(
                        f'<div class="report-item"><div>Order <strong>+{ord_u} {escape(s_name)}</strong>{escape(urgent_txt)}</div>'
                        f'<div class="report-item-sub">Target: {sug} · On hand: {on_h} · Forecast: {r["Forecast next 7 days"]:.1f}</div></div>'
                    )
                    restock_md.append(f'- Order **+{ord_u} {s_name}**{urgent_txt} (Target: {sug}, on hand: {on_h}, forecast: {r["Forecast next 7 days"]:.1f}).')
            else:
                if tl:
                    restock_items.append(
                        f'<div class="report-item"><div>Mag-stock ng <strong>~{sug} {escape(s_name)}</strong></div>'
                        f'<div class="report-item-sub">Forecast: {r["Forecast next 7 days"]:.1f} · Range: {escape(str(r["80% range"]))}</div></div>'
                    )
                    restock_md.append(f'- Mag-stock ng **~{sug} {s_name}** ngayong linggo (forecast: {r["Forecast next 7 days"]:.1f}, range: {r["80% range"]}).')
                else:
                    restock_items.append(
                        f'<div class="report-item"><div>Stock up to <strong>~{sug} {escape(s_name)}</strong></div>'
                        f'<div class="report-item-sub">Forecast: {r["Forecast next 7 days"]:.1f} · Range: {escape(str(r["80% range"]))}</div></div>'
                    )
                    restock_md.append(f'- Stock up to **~{sug} {s_name}** this week (forecast: {r["Forecast next 7 days"]:.1f}, range: {r["80% range"]}).')

    mb_best = pairs_df if pairs_df is not None else rules_df
    if mb_best is not None and len(mb_best):
        for _, r in mb_best[(mb_best['significant'] == True) & (mb_best['baskets'] >= 5)].head(4).iterrows():  # noqa: E712
            a, c = str(r['antecedents']), str(r['consequents'])
            if tl:
                bundle_items.append(
                    f'<div class="report-item"><div>Itabi: <strong>{escape(a)}</strong> + <strong>{escape(c)}</strong></div>'
                    f'<div class="report-item-sub">{int(r["baskets"])} baskets · {r["lift"]:.2f}× lift · conf {r["confidence"]*100:.0f}%</div></div>'
                )
                bundle_md.append(f'- Pagsamahin o itabi ang **{a}** at **{c}** ({int(r["baskets"])} baskets, {r["lift"]:.2f}× lift).')
            else:
                bundle_items.append(
                    f'<div class="report-item"><div>Bundle <strong>{escape(a)}</strong> + <strong>{escape(c)}</strong></div>'
                    f'<div class="report-item-sub">{int(r["baskets"])} baskets · {r["lift"]:.2f}× lift · conf {r["confidence"]*100:.0f}%</div></div>'
                )
                bundle_md.append(f'- Shelve or bundle **{a}** with **{c}** ({int(r["baskets"])} baskets, {r["lift"]:.2f}× lift).')

    if abc_df is not None and demand_df is not None:
        m_slow = abc_df.merge(demand_df[['Product', 'Demand_type', 'Zero_sale_days_%']], on='Product', how='left')
        for _, r in m_slow[(m_slow['ABC'] == 'C') & (m_slow['Demand_type'].isin(['intermittent', 'lumpy']))].head(6).iterrows():
            p_name = str(r['Product'])
            if tl:
                slow_items.append(
                    f'<div class="report-item"><div><strong>{escape(p_name)}</strong></div>'
                    f'<div class="report-item-sub">Class C · {escape(str(r["Demand_type"]))} · {int(r["Zero_sale_days_%"])}% araw walang benta</div></div>'
                )
                slow_md.append(f'- **{p_name}**: mabagal ang benta (Class C, {r["Demand_type"]}, {int(r["Zero_sale_days_%"])}% araw walang benta).')
            else:
                slow_items.append(
                    f'<div class="report-item"><div><strong>{escape(p_name)}</strong></div>'
                    f'<div class="report-item-sub">Class C · {escape(str(r["Demand_type"]))} · {int(r["Zero_sale_days_%"])}% zero-sale days</div></div>'
                )
                slow_md.append(f'- **{p_name}**: slow-moving (Class C, {r["Demand_type"]}, {int(r["Zero_sale_days_%"])}% zero-sale days).')

    h1 = 'Lingguhang Ulat sa May-ari' if tl else 'Weekly Store Owner Report'
    s1 = '01 · Mag-restock Agad' if tl else '01 · Restock Soon'
    s2 = '02 · Pagsamahin / Itabi' if tl else '02 · Bundle & Shelve Together'
    s3 = '03 · Mabagal Mabenta' if tl else '03 · Slow-Moving Watchlist'

    insight_banner(
        'WEEKLY BRIEF',
        f'Ready-to-act checklist: <b>{len(restock_items)} priority restocks</b>, <b>{len(bundle_items)} validated shelf bundles</b>, '
        f'and <b>{len(slow_items)} slow-moving SKUs</b> to avoid overstocking.',
        ['Tagalog / English ready', 'Exportable .md'],
    )

    sheet_html = (
        f'<div class="report-sheet">'
        f'<div class="report-header">'
        f'<div><h2 style="margin:0;color:#1c1915;font-family:\'Plus Jakarta Sans\',sans-serif;">{escape(h1)}</h2>'
        f'<div style="color:#686259;font-size:0.86rem;margin-top:3px;">{escape(selected_run)}</div></div>'
        f'<span class="chip-tag teal">MerkaDo Action Sheet</span>'
        f'</div>'
        f'<div class="report-grid">'
        f'<div class="report-col"><div class="report-col-title">{escape(s1)}</div><div class="report-items">{"".join(restock_items) or "<div class=report-item>None</div>"}</div></div>'
        f'<div class="report-col"><div class="report-col-title">{escape(s2)}</div><div class="report-items">{"".join(bundle_items) or "<div class=report-item>None</div>"}</div></div>'
        f'<div class="report-col"><div class="report-col-title">{escape(s3)}</div><div class="report-items">{"".join(slow_items) or "<div class=report-item>None</div>"}</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(sheet_html, unsafe_allow_html=True)

    report_md = '\n'.join([f'# {h1} · {selected_run}', '', f'## {s1}', *restock_md, '', f'## {s2}', *bundle_md, '', f'## {s3}', *slow_md])
    st.write('')
    st.download_button(
        'I-download ang Ulat (.md)' if tl else 'Download Owner Report (.md)',
        data=report_md.encode('utf-8'),
        file_name='merkado_owner_report.md',
        mime='text/markdown',
    )

    if summary_txt:
        with st.expander('Raw eda_summary.txt'):
            st.code(summary_txt, language='text')
