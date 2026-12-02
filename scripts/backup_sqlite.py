#!/usr/bin/env python3
"""Safe online SQLite backup, using SQLite's backup API (not copying an active DB)."""
import argparse
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'backend/prisma/data/techstore.db'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--db', type=Path, default=DEFAULT)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    if not a.db.is_file():
        p.error(f'Database not found: {a.db}')
    if a.out.exists():
        p.error('Backup destination exists: choose a new filename, never overwrite backups.')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sqlite3.connect(f'file:{a.db}?mode=ro', uri=True) as src:
            with sqlite3.connect(a.out) as dst:
                src.backup(dst, pages=300)
                if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise RuntimeError('Backup database integrity check failed')
        print(f'Backup valid: {a.out} ({a.out.stat().st_size:,} bytes)')
    except Exception:
        a.out.unlink(missing_ok=True)
        raise


if __name__ == '__main__':
    main()
