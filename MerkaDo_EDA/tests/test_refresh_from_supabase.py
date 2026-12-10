"""Regression tests for refresh_from_supabase.py ETL & edge cases."""
from __future__ import annotations

import datetime as dt
import os
import sys
import types
from pathlib import Path

import pandas as pd
import pytest

import refresh_from_supabase as rfs


def _sample_sales_df(store_open: int = 1) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                'Date': '2026-11-02',
                'Time': '08:00:00',
                'Trans_ID': 'T00001' if store_open else None,
                'Product': 'Egg Medium' if store_open else '',
                'Unit': 'pc' if store_open else None,
                'Qty': 2 if store_open else 0,
                'UnitPrice': 9.0 if store_open else float('nan'),
                'PaymentType': 'Cash' if store_open else None,
                'Pack_Multiplier': 1,
                'Store_Open': store_open,
            }
        ]
    )


def _patch_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    data_dir = tmp_path / 'data'
    outputs_dir = tmp_path / 'outputs'
    report_dir = tmp_path / 'reports' / 'supabase_live'
    store_log = data_dir / 'store_log.csv'
    monkeypatch.setattr(rfs, 'DATA_DIR', data_dir)
    monkeypatch.setattr(rfs, 'OUTPUTS_DIR', outputs_dir)
    monkeypatch.setattr(rfs, 'REPORT_DIR', report_dir)
    monkeypatch.setattr(rfs, 'STORE_LOG_PATH', store_log)
    return data_dir, outputs_dir, report_dir, store_log


def _install_fake_from_db(monkeypatch: pytest.MonkeyPatch, fn) -> None:
    fake_mod = types.ModuleType('merkado_db')
    fake_mod.from_db = fn  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'merkado_db', fake_mod)


def test_missing_and_invalid_db_url_errors(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _patch_paths(monkeypatch, tmp_path)
    monkeypatch.delenv('MERKADO_DB_URL', raising=False)

    with pytest.raises(RuntimeError, match='MERKADO_DB_URL is not set'):
        rfs.pull_from_supabase()

    with pytest.raises(RuntimeError, match='MERKADO_DB_URL is not set'):
        rfs.pull_from_supabase('   ')

    with pytest.raises(RuntimeError, match='valid PostgreSQL connection URI'):
        rfs.pull_from_supabase('http://user:supersecret@example.com/db')


def test_sanitize_error_redacts_credentials() -> None:
    raw = 'OperationalError: postgresql://merkado_reader:My$ecretPass123@aws-0-ap.pooler.supabase.com:6543/postgres'
    cleaned = rfs._sanitize_error(raw)
    assert 'My$ecretPass123' not in cleaned
    assert 'merkado_reader' not in cleaned
    assert 'postgresql://***@aws-0-ap.pooler.supabase.com:6543/postgres' in cleaned


def test_load_category_map_does_not_misalign_on_nulls(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data_dir, _, _, _ = _patch_paths(monkeypatch, tmp_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            'Product': ['ItemA', 'ItemB', None, 'ItemC'],
            'Category': [None, 'Snacks', 'Drinks', 'Canned'],
        }
    ).to_csv(data_dir / 'store_products.csv', index=False)

    cat_map = rfs._load_category_map()
    assert 'ItemA' not in cat_map
    assert cat_map['ItemB'] == 'Snacks'
    assert cat_map['ItemC'] == 'Canned'


def test_empty_and_all_closed_query_do_not_clobber_store_log(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    data_dir, _, _, store_log = _patch_paths(monkeypatch, tmp_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    store_log.write_text('existing-sentinel', encoding='utf-8')

    _install_fake_from_db(monkeypatch, lambda url, out, backup: (pd.DataFrame(), {}))
    with pytest.raises(RuntimeError, match='0 rows'):
        rfs.pull_from_supabase('postgresql://u:p@localhost:5432/postgres')
    assert store_log.read_text(encoding='utf-8') == 'existing-sentinel'

    _install_fake_from_db(monkeypatch, lambda url, out, backup: (_sample_sales_df(store_open=0), {}))
    with pytest.raises(RuntimeError, match='0 open-day sales rows'):
        rfs.pull_from_supabase('postgresql://u:p@localhost:5432/postgres')
    assert store_log.read_text(encoding='utf-8') == 'existing-sentinel'


def test_pull_from_supabase_atomic_write_and_category_mapping(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    data_dir, _, _, store_log = _patch_paths(monkeypatch, tmp_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({'Product': ['Egg Medium'], 'Category': ['Noodles & Staples']}).to_csv(
        data_dir / 'store_products.csv', index=False
    )

    _install_fake_from_db(monkeypatch, lambda url, out, backup: (_sample_sales_df(store_open=1), {'Egg Medium': 15}))
    raw, stock, url = rfs.pull_from_supabase('postgresql://u:p@localhost:5432/postgres')

    assert len(raw) == 1
    assert raw.iloc[0]['Category'] == 'Noodles & Staples'
    assert stock == {'Egg Medium': 15}
    assert url.startswith('postgresql://')
    assert store_log.exists()
    # No lingering .tmp files
    assert not list(data_dir.glob('*.tmp'))

    # Verify atomic write preserves existing target if os.replace fails
    def _boom(src, dst):
        raise OSError('simulated replace failure')

    original_bytes = store_log.read_bytes()
    monkeypatch.setattr(os, 'replace', _boom)
    with pytest.raises(OSError, match='simulated replace failure'):
        rfs._atomic_write_text(store_log, 'corrupt-content')
    assert store_log.read_bytes() == original_bytes
    assert not list(data_dir.glob('*.tmp'))


def test_format_sync_timestamp_uses_manila_timezone() -> None:
    utc_dt = dt.datetime(2026, 12, 9, 12, 35, tzinfo=dt.timezone.utc)
    formatted = rfs._format_sync_timestamp(utc_dt)
    assert formatted == 'Dec 09, 2026 · 08:35 PM PHT'


def test_refresh_quick_vs_forced_full_and_env_restore(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _, _, report_dir, store_log = _patch_paths(monkeypatch, tmp_path)
    nb_path = tmp_path / 'fake.ipynb'
    nb_path.write_text('{"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}', encoding='utf-8')
    monkeypatch.setattr(rfs, 'NOTEBOOK_PATH', nb_path)

    _install_fake_from_db(monkeypatch, lambda url, out, backup: (_sample_sales_df(store_open=1), {'Egg Medium': 12}))

    # 1. When all required report files exist, quick=True skips notebook execution
    report_dir.mkdir(parents=True, exist_ok=True)
    for fname in rfs.REQUIRED_REPORT_FILES:
        (report_dir / fname).write_text('ok', encoding='utf-8')

    info_q = rfs.refresh(db_url='postgresql://u:p@localhost:5432/postgres', quick=True)
    assert info_q['mode'] == 'quick'
    assert info_q['rows'] == 1
    assert info_q['stock_skus'] == 1
    assert 'PHT' in info_q['synced_at']
    assert (report_dir / 'last_synced.txt').read_text(encoding='utf-8') == info_q['synced_at']

    # 2. When a core report file is missing, quick=True forces full recompute and restores env
    (report_dir / 'restock_next7.csv').unlink()

    captured_env: dict[str, str | None] = {}

    class _FakeClient:
        def __init__(self, nb, timeout, kernel_name, resources):
            self.timeout = timeout

        def execute(self):
            for k in ('MERKADO_DB_URL', 'MERKADO_DATA', 'MERKADO_OUT', 'MERKADO_LABEL', 'MPLBACKEND'):
                captured_env[k] = os.environ.get(k)
            (report_dir / 'backup').mkdir(exist_ok=True)

    fake_nbformat = types.ModuleType('nbformat')
    fake_nbformat.read = lambda path, as_version=4: {}  # type: ignore[attr-defined]
    fake_nbclient = types.ModuleType('nbclient')
    fake_nbclient.NotebookClient = _FakeClient  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'nbformat', fake_nbformat)
    monkeypatch.setitem(sys.modules, 'nbclient', fake_nbclient)
    monkeypatch.delenv('MERKADO_DATA', raising=False)
    monkeypatch.setenv('MERKADO_LABEL', 'OriginalLabel')

    info_f = rfs.refresh(db_url='postgresql://u:p@localhost:5432/postgres', quick=True)
    assert info_f['mode'] == 'full'
    assert captured_env['MERKADO_DATA'] == str(store_log)
    assert captured_env['MERKADO_OUT'] == str(report_dir)
    assert captured_env['MPLBACKEND'] == 'Agg'
    assert not (report_dir / 'backup').exists()
    # Environment restored cleanly
    assert 'MERKADO_DATA' not in os.environ
    assert os.environ.get('MERKADO_LABEL') == 'OriginalLabel'


def test_main_redacts_credentials_on_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _patch_paths(monkeypatch, tmp_path)
    monkeypatch.setenv('MERKADO_DB_URL', 'postgresql://reader:TopSecret99@db.example.com:5432/postgres')

    def _fail_db(url, out, backup):
        raise ConnectionError(f'Cannot connect to {url}')

    _install_fake_from_db(monkeypatch, _fail_db)
    monkeypatch.setattr(sys, 'argv', ['refresh_from_supabase.py', '--quick'])

    rc = rfs.main()
    captured = capsys.readouterr()
    assert rc == 1
    assert 'TopSecret99' not in captured.err
    assert '***@db.example.com' in captured.err
