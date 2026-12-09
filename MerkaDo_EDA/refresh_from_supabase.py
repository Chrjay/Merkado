"""One-command pipeline: pull latest data from Supabase, run merkado_eda.ipynb,
and update reports/supabase_live/ + data/store_log.csv for the Streamlit dashboard.

Usage (from MerkaDo_EDA/):
    python refresh_from_supabase.py
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import time
from pathlib import Path

import nbformat
import pandas as pd
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
OUTPUTS_DIR = ROOT / 'outputs'
REPORT_DIR = ROOT / 'reports' / 'supabase_live'
STORE_LOG_PATH = DATA_DIR / 'store_log.csv'
NOTEBOOK_PATH = ROOT / 'merkado_eda.ipynb'


def _load_category_map() -> dict[str, str]:
    """Build a best-effort Product -> Category map from local catalog files."""
    cat_map: dict[str, str] = {}
    for fname in ('synthetic_sarisari_catalog.csv', 'store_products.csv'):
        p = DATA_DIR / fname
        if p.exists():
            df = pd.read_csv(p, encoding='utf-8-sig')
            if {'Product', 'Category'} <= set(df.columns):
                for prod, cat in zip(df['Product'].dropna(), df['Category'].dropna()):
                    cat_map.setdefault(str(prod), str(cat))
    return cat_map


def refresh(db_url: str | None = None, label: str = 'Live Store (Supabase)') -> dict:
    t0 = time.perf_counter()
    url = (db_url or os.environ.get('MERKADO_DB_URL', '')).strip()
    if not url:
        raise RuntimeError('MERKADO_DB_URL is not set. Configure the read-only Supabase pooler URL first.')

    sys.path.insert(0, str(ROOT))
    from merkado_db import from_db  # noqa: E402

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Pull latest reporting views from Supabase and save backup under outputs/backup/
    raw, stock = from_db(url, out=OUTPUTS_DIR, backup=True)
    if raw is None or raw.empty:
        raise RuntimeError('Supabase returned 0 rows from reporting.v_sales_log.')

    # Enrich Category from local catalog if present (never fabricates rows/prices)
    cat_map = _load_category_map()
    if cat_map and 'Category' not in raw.columns:
        mapped = raw['Product'].astype(str).map(cat_map)
        if mapped.notna().any():
            raw['Category'] = mapped.fillna('Other')

    raw.to_csv(STORE_LOG_PATH, index=False, encoding='utf-8-sig')

    # 2. Execute merkado_eda.ipynb into reports/supabase_live/ using the same Supabase DB
    env_prev = {k: os.environ.get(k) for k in ('MERKADO_DB_URL', 'MERKADO_OUT', 'MERKADO_LABEL', 'MPLBACKEND')}
    os.environ['MERKADO_DB_URL'] = url
    os.environ['MERKADO_OUT'] = str(REPORT_DIR)
    os.environ['MERKADO_LABEL'] = label
    os.environ['MPLBACKEND'] = 'Agg'

    try:
        nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
        client = NotebookClient(
            nb,
            timeout=600,
            kernel_name='python3',
            resources={'metadata': {'path': str(ROOT)}},
        )
        client.execute()
    finally:
        for k, v in env_prev.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    # Keep backup exclusively in outputs/backup/ (gitignored) instead of reports/supabase_live/backup/
    nested_backup = REPORT_DIR / 'backup'
    if nested_backup.exists():
        shutil.rmtree(nested_backup, ignore_errors=True)

    synced_at = dt.datetime.now().strftime('%b %d, %Y · %I:%M %p')
    (REPORT_DIR / 'last_synced.txt').write_text(synced_at, encoding='utf-8')

    elapsed = time.perf_counter() - t0
    return {
        'rows': len(raw),
        'stock_skus': len(stock),
        'synced_at': synced_at,
        'elapsed_s': round(elapsed, 1),
        'report_dir': str(REPORT_DIR),
        'store_log': str(STORE_LOG_PATH),
    }


def main() -> int:
    try:
        info = refresh()
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    print(
        f"Synced {info['rows']:,} rows & {info['stock_skus']} stock counts from Supabase "
        f"in {info['elapsed_s']}s -> {info['report_dir']}"
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
