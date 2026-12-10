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
    active_filters: int = 0
    open_dates: pd.DatetimeIndex | None = None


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

    reports_dir = ROOT / 'reports'
    if reports_dir.exists():
        for d in sorted(reports_dir.iterdir(), reverse=True):
            if d.is_dir() and d.name != 'supabase_live' and (d / 'eda_summary.txt').exists():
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
def _load_sales_log_cached(path: str, mtime: float, map_path: str = '', map_mtime: float = 0.0) -> pd.DataFrame:
    df = pd.read_csv(path, encoding='utf-8-sig')
    df['Date'] = pd.to_datetime(df['Date'])
    if 'Store_Open' not in df.columns:
        df['Store_Open'] = 1
    if 'Pack_Multiplier' not in df.columns:
        df['Pack_Multiplier'] = 1
    qty = pd.to_numeric(df['Qty'], errors='coerce').fillna(0.0)
    pm = pd.to_numeric(df['Pack_Multiplier'], errors='coerce').fillna(1.0)
    df['Base_Qty'] = qty * pm
    if 'UnitPrice' in df.columns:
        up = pd.to_numeric(df['UnitPrice'], errors='coerce').fillna(0.0)
        df['Sales'] = qty * up
    if {'UnitPrice', 'UnitCost'} <= set(df.columns):
        up = pd.to_numeric(df['UnitPrice'], errors='coerce').fillna(0.0)
        uc = pd.to_numeric(df['UnitCost'], errors='coerce').fillna(0.0)
        df['Profit'] = qty * (up - uc)
    if map_path and 'Product' in df.columns:
        nm = pd.read_csv(map_path, encoding='utf-8-sig')
        if {'Raw name', 'Standard name'} <= set(nm.columns):
            lookup = dict(zip(nm['Raw name'].astype(str), nm['Standard name'].astype(str)))
            mask = df['Product'].notna() & (df['Product'].astype(str).str.strip() != '')
            df.loc[mask, 'Product'] = df.loc[mask, 'Product'].astype(str).map(lookup).fillna(df.loc[mask, 'Product'])
    return df


def load_sales_log(path: str | Path, out_dir: str | Path | None = None) -> pd.DataFrame:
    p = Path(path)
    map_path, map_mtime = '', 0.0
    if out_dir is not None:
        mp = Path(out_dir) / 'name_mapping.csv'
        if mp.exists():
            map_path, map_mtime = str(mp), mp.stat().st_mtime
    return _load_sales_log_cached(str(p), p.stat().st_mtime, map_path, map_mtime)


@st.cache_data
def _load_text_cached(path: str, mtime: float) -> str:
    return Path(path).read_text(encoding='utf-8')


def load_text(path: str | Path) -> str:
    p = Path(path)
    return _load_text_cached(str(p), p.stat().st_mtime) if p.exists() else ''


def load_artifacts(out_dir: Path) -> dict:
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
        'summary_txt': load_text(out_dir / 'eda_summary.txt'),
    }
