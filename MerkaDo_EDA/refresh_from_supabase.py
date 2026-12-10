"""Supabase sync pipeline for the MerkaDo Streamlit dashboard.

Modes:
  - Quick sync (~3s): pulls latest reporting views from Supabase and updates
    data/store_log.csv + outputs/backup/<today>/ + last_synced.txt.
    Immediately updates Tab 1 KPIs, Daily Sales, Monthly Stats & Calendar.
  - Full recompute (~2m): also executes merkado_eda.ipynb headlessly into
    reports/supabase_live/ to refresh ABC, Apriori bundles, 7-model forecasts,
    and Restock suggestions.

Usage (from MerkaDo_EDA/):
    python refresh_from_supabase.py --quick
    python refresh_from_supabase.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
OUTPUTS_DIR = ROOT / 'outputs'
REPORT_DIR = ROOT / 'reports' / 'supabase_live'
STORE_LOG_PATH = DATA_DIR / 'store_log.csv'
NOTEBOOK_PATH = ROOT / 'merkado_eda.ipynb'

REQUIRED_REPORT_FILES = (
    'eda_summary.txt',
    'abc_analysis.csv',
    'demand_types.csv',
    'forecast_7day_mae.csv',
    'restock_next7.csv',
)

_CRED_RE = re.compile(r'(://)([^/@\s]+@)')


def _sanitize_error(msg: str) -> str:
    """Redact any embedded user:password credentials from URLs in error messages."""
    return _CRED_RE.sub(r'\1***@', str(msg))


def _manila_tz() -> dt.tzinfo:
    try:
        return ZoneInfo('Asia/Manila')
    except (ZoneInfoNotFoundError, KeyError):
        return dt.timezone(dt.timedelta(hours=8))


def _format_sync_timestamp(now: dt.datetime | None = None) -> str:
    ts = now.astimezone(_manila_tz()) if now is not None else dt.datetime.now(_manila_tz())
    return ts.strftime('%b %d, %Y · %I:%M %p PHT')


def _atomic_write_text(path: Path, content: str, encoding: str = 'utf-8') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding=encoding,
            dir=path.parent,
            prefix=f'.{path.name}.',
            suffix='.tmp',
            delete=False,
            newline='',
        ) as fh:
            tmp_path = fh.name
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def _atomic_write_csv(df: pd.DataFrame, path: Path, encoding: str = 'utf-8-sig') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding=encoding,
            dir=path.parent,
            prefix=f'.{path.name}.',
            suffix='.tmp',
            delete=False,
            newline='',
        ) as fh:
            tmp_path = fh.name
            df.to_csv(fh, index=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def _load_category_map() -> dict[str, str]:
    """Build a best-effort Product -> Category map from local catalog files."""
    cat_map: dict[str, str] = {}
    for fname in ('synthetic_sarisari_catalog.csv', 'store_products.csv'):
        p = DATA_DIR / fname
        if p.exists():
            df = pd.read_csv(p, encoding='utf-8-sig')
            if {'Product', 'Category'} <= set(df.columns):
                valid = df.dropna(subset=['Product', 'Category'])
                for prod, cat in zip(valid['Product'], valid['Category']):
                    p_str = str(prod).strip()
                    c_str = str(cat).strip()
                    if p_str and c_str:
                        cat_map.setdefault(p_str, c_str)
    return cat_map


def _validate_db_url(url: str) -> None:
    if not url:
        raise RuntimeError('MERKADO_DB_URL is not set. Configure the read-only Supabase pooler URL first.')
    if not url.startswith(('postgres://', 'postgresql://', 'postgresql+')):
        raise RuntimeError(
            'MERKADO_DB_URL must be a valid PostgreSQL connection URI (starting with postgresql:// or postgres://).'
        )


def pull_from_supabase(db_url: str | None = None) -> tuple[pd.DataFrame, dict, str]:
    url = (db_url if db_url is not None else os.environ.get('MERKADO_DB_URL', '')).strip()
    _validate_db_url(url)

    root_str = str(ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    from merkado_db import from_db  # noqa: E402

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    try:
        raw, stock = from_db(url, out=OUTPUTS_DIR, backup=True)
    except Exception as exc:
        raise RuntimeError(f'Failed to pull data from Supabase: {_sanitize_error(exc)}') from exc

    if raw is None or raw.empty:
        raise RuntimeError('Supabase returned 0 rows from reporting.v_sales_log.')
    if 'Store_Open' in raw.columns and int(raw['Store_Open'].ne(0).sum()) == 0:
        raise RuntimeError('Supabase returned 0 open-day sales rows from reporting.v_sales_log.')

    stock = stock or {}
    raw = raw.copy()
    cat_map = _load_category_map()
    if cat_map and 'Category' not in raw.columns and 'Product' in raw.columns:
        mapped = raw['Product'].astype(str).map(cat_map)
        if mapped.notna().any():
            raw['Category'] = mapped.fillna('Other')

    _atomic_write_csv(raw, STORE_LOG_PATH, encoding='utf-8-sig')
    return raw, stock, url


def _reports_complete(report_dir: Path) -> bool:
    return all((report_dir / fname).exists() for fname in REQUIRED_REPORT_FILES)


def refresh(
    db_url: str | None = None,
    label: str = 'Live Store (Supabase)',
    quick: bool = False,
    timeout: int = 600,
) -> dict:
    t0 = time.perf_counter()
    raw, stock, url = pull_from_supabase(db_url)

    # If core reports/supabase_live artifacts are missing, force full recompute so Tabs 2-5 exist
    needs_full = (not quick) or not _reports_complete(REPORT_DIR)
    if needs_full:
        if not NOTEBOOK_PATH.exists():
            raise FileNotFoundError(f'EDA notebook not found: {NOTEBOOK_PATH}')

        import nbformat
        from nbclient import NotebookClient

        env_keys = ('MERKADO_DB_URL', 'MERKADO_DATA', 'MERKADO_OUT', 'MERKADO_LABEL', 'MPLBACKEND')
        env_prev = {k: os.environ.get(k) for k in env_keys}
        os.environ['MERKADO_DB_URL'] = url
        os.environ['MERKADO_DATA'] = str(STORE_LOG_PATH)
        os.environ['MERKADO_OUT'] = str(REPORT_DIR)
        os.environ['MERKADO_LABEL'] = label
        os.environ['MPLBACKEND'] = 'Agg'

        try:
            nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
            client = NotebookClient(
                nb,
                timeout=timeout,
                kernel_name='python3',
                resources={'metadata': {'path': str(ROOT)}},
            )
            client.execute()
        except Exception as exc:
            raise RuntimeError(f'Notebook recompute failed: {_sanitize_error(exc)}') from exc
        finally:
            for k, v in env_prev.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        nested_backup = REPORT_DIR / 'backup'
        if nested_backup.exists():
            shutil.rmtree(nested_backup, ignore_errors=True)

    synced_at = _format_sync_timestamp()
    _atomic_write_text(REPORT_DIR / 'last_synced.txt', synced_at, encoding='utf-8')

    elapsed = time.perf_counter() - t0
    return {
        'mode': 'full' if needs_full else 'quick',
        'rows': len(raw),
        'stock_skus': len(stock),
        'synced_at': synced_at,
        'elapsed_s': round(elapsed, 1),
        'report_dir': str(REPORT_DIR),
        'store_log': str(STORE_LOG_PATH),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Refresh MerkaDo dashboard data from Supabase.')
    parser.add_argument('--quick', action='store_true', help='Pull live sales & stock only (~3s); skip notebook recompute.')
    parser.add_argument('--timeout', type=int, default=600, help='Notebook execution timeout in seconds (default: 600).')
    args = parser.parse_args()
    try:
        info = refresh(quick=args.quick, timeout=args.timeout)
    except Exception as exc:
        print(f'ERROR: {_sanitize_error(exc)}', file=sys.stderr)
        return 1
    tag = 'Quick-synced' if info['mode'] == 'quick' else 'Full recompute complete:'
    print(f"{tag} {info['rows']:,} rows & {info['stock_skus']} stock counts in {info['elapsed_s']}s")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
