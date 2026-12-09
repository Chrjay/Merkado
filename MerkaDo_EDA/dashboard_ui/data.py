"""Dataset discovery, cached CSV loading, and shared dashboard context."""
from dataclasses import dataclass
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PAYDAY_DAYS = {1, 14, 15, 16, 29, 30, 31}


@dataclass
class DashboardContext:
    tl: bool
    selected_run: str
    run_info: dict
    raw_df: pd.DataFrame | None
    open_df: pd.DataFrame | None
    d_start: pd.Timestamp | None
    d_end: pd.Timestamp | None
    abc_df: pd.DataFrame | None
    demand_df: pd.DataFrame | None
    pairs_df: pd.DataFrame | None
    rules_df: pd.DataFrame | None
    fc7_df: pd.DataFrame | None
    fc7_sd_df: pd.DataFrame | None
    restock_df: pd.DataFrame | None
    tune_df: pd.DataFrame | None
    sens_df: pd.DataFrame | None
    summary_txt: str


def discover_runs() -> dict[str, dict]:
    runs: dict[str, dict] = {}
    live_dir = ROOT / 'reports' / 'supabase_live'
    live_csv = ROOT / 'data' / 'store_log.csv'
    if live_dir.exists() and (live_dir / 'eda_summary.txt').exists():
        synced_file = live_dir / 'last_synced.txt'
        synced_note = f' · Last synced {synced_file.read_text(encoding="utf-8").strip()}' if synced_file.exists() else ''
        runs['Live Store (Supabase)'] = {
            'out': live_dir,
            'csv': live_csv if live_csv.exists() else None,
            'is_mock': False,
            'subtitle': f'Live Supabase database{synced_note}',
        }

    oct_nov_dir = ROOT / 'reports' / 'oct_nov_synthetic'
    oct_nov_csv = ROOT / 'data' / 'synthetic_partner_store_oct_nov_2026.csv'
    if oct_nov_dir.exists() and oct_nov_csv.exists():
        runs['Oct–Nov 2026 Sari-Sari Store (248 SKUs)'] = {
            'out': oct_nov_dir,
            'csv': oct_nov_csv,
            'is_mock': False,
            'subtitle': 'Sta. Mesa Store Dataset · 248-SKU catalog · Oct 1 – Nov 30, 2026',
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
            if d.is_dir() and d.name not in {'supabase_live', 'oct_nov_synthetic', 'oct_nov_partner_175'} and (d / 'eda_summary.txt').exists():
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


def load_csv(path: str | Path) -> pd.DataFrame | None:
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


def load_sales_log(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    return _load_sales_log_cached(str(p), p.stat().st_mtime)


def load_artifacts(out_dir: Path) -> dict:
    summary_path = out_dir / 'eda_summary.txt'
    return {
        'abc_df': load_csv(out_dir / 'abc_analysis.csv'),
        'demand_df': load_csv(out_dir / 'demand_types.csv'),
        'pairs_df': load_csv(out_dir / 'apriori_pairs.csv'),
        'rules_df': load_csv(out_dir / 'apriori_rules.csv'),
        'fc7_df': load_csv(out_dir / 'forecast_7day_mae.csv'),
        'fc7_sd_df': load_csv(out_dir / 'forecast_7day_sd.csv'),
        'restock_df': load_csv(out_dir / 'restock_next7.csv'),
        'tune_df': load_csv(out_dir / 'hyperparam_tuning.csv'),
        'sens_df': load_csv(out_dir / 'sensitivity_analysis.csv'),
        'summary_txt': summary_path.read_text(encoding='utf-8') if summary_path.exists() else '',
    }
