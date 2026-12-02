#!/usr/bin/env python3
"""Install released demo-data ZIPs into a *fresh* TechStore checkout.

Download all dataset archives into one folder and run:
python scripts/install_demo_data.py --archive-dir /path/to/zips
If you already have a local DB, it will never be replaced unless --replace-demo-db is set.
"""
import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / 'scripts/demo-archive-manifest.json'
DATABASE = ROOT / 'backend/prisma/data/techstore.db'
GALLERY = ROOT / 'backend/public/images/products/demo-gallery'


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--archive-dir', required=True, type=Path, help='Folder containing every techstore-demo-*.zip')
    ap.add_argument('--replace-demo-db', action='store_true', help='REPLACES DATABASE: backup any existing local DB first!')
    args = ap.parse_args()
    if not EXPECTED.exists():
        sys.exit('Missing demo archive manifest in project. Download latest code package.')
    if DATABASE.exists() and not args.replace_demo_db:
        sys.exit('Database already exists. STOP. Backup first; then use --replace-demo-db if you want to discard it.')
    if GALLERY.exists() and any(GALLERY.iterdir()):
        sys.exit('Existing demo image folder found. STOP. Remove old synthetic gallery before re-installing.')
    archives = json.loads(EXPECTED.read_text(encoding='utf-8'))['archives']
    for item in archives:
        path = args.archive_dir / item['name']
        if not path.is_file() or path.stat().st_size != item['bytes'] or sha256(path) != item['sha256']:
            sys.exit(f'Missing, wrong size or SHA256 mismatch: {path}')
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                rel = Path(info.filename)
                if rel.is_absolute() or '..' in rel.parts or not (
                    str(rel).startswith('backend/public/images/products/demo-gallery/') or
                    str(rel) in ('backend/prisma/data/techstore.db', 'backend/prisma/data/demo-manifest.json')
                ):
                    sys.exit(f'Unexpected archive entry: {info.filename}')
            bad = zf.testzip()
            if bad:
                sys.exit(f'Corrupt ZIP: {path} entry {bad}')
    # The DB is protected by the explicit flag; all archives were verified first.
    if args.replace_demo_db and DATABASE.exists():
        DATABASE.unlink()
    for item in archives:
        path = args.archive_dir / item['name']
        print(f'Extracting {path.name} ...', flush=True)
        with zipfile.ZipFile(path) as zf:
            zf.extractall(ROOT)
    if not DATABASE.is_file():
        sys.exit('Extraction completed but SQLite is missing')
    with sqlite3.connect(f'file:{DATABASE}?mode=ro', uri=True) as conn:
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert not list(conn.execute('PRAGMA foreign_key_check'))
    print('Dataset installed. Run: python scripts/verify_demo_dataset.py')


if __name__ == '__main__':
    main()
