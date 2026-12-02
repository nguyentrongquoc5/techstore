#!/usr/bin/env python3
"""Validate synthetic SQLite referential integrity and product image references.

Usage: python scripts/verify_demo_dataset.py [--samples 100]
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'backend/prisma/data/techstore.db'
BASE = ROOT / 'backend/public'
MANIFEST = ROOT / 'backend/prisma/data/demo-manifest.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--samples', type=int, default=80, help='Number of generated JPGs to decode with Pillow, or 0 to skip')
    ap.add_argument('--strict', action='store_true', help='Fail if mutable table counts changed since initial snapshot')
    args = ap.parse_args()
    if not DB.is_file() or not MANIFEST.is_file():
        sys.exit('ERROR: Missing dataset. Run generate_demo_dataset.py or install_demo_data.py.')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    conn = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'SQLite integrity_check failed'
    assert not list(conn.execute('PRAGMA foreign_key_check')), 'Foreign key violations'
    counts = {}
    for table, expected in manifest['tables'].items():
        counts[table] = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        assert counts[table] >= expected, f'{table}: initial dataset is missing rows; expected >= {expected}, got {counts[table]}'
        if args.strict:
            assert counts[table] == expected, f'{table}: expected {expected}, got {counts[table]}'
    missing = []
    image_refs = 0
    for (raw,) in conn.execute('SELECT "images" FROM "Product"'):
        for rel in json.loads(raw):
            image_refs += 1
            # Products are intentionally local images; no external URLs or path traversal.
            if not isinstance(rel,str) or not rel.startswith('/images/products/') or '..' in Path(rel).parts:
                missing.append(rel)
                continue
            path = BASE / rel.lstrip('/')
            if not path.is_file() or path.stat().st_size < 200:
                missing.append(rel)
    assert not missing, f'{len(missing)} missing/invalid JPG paths, sample: {missing[:5]}'
    gallery_files = sorted((BASE / 'images/products/demo-gallery').rglob('*.jpg'))
    assert len(gallery_files) == manifest['photos'], f'JPG count mismatch {len(gallery_files)}'
    photo_bytes = sum(p.stat().st_size for p in gallery_files)
    assert photo_bytes == manifest['photo_bytes'], 'Gallery byte size differs from current manifest'
    demo_log_bytes = int(manifest.get('devops_log_bytes', 0))
    if demo_log_bytes:
        log = ROOT / manifest['devops_log_path']
        assert log.is_file() and log.stat().st_size == demo_log_bytes, 'Synthetic DevOps access log missing/incomplete'
        with log.open('rb') as f:
            json.loads(f.readline())
        with log.open('rb') as f:
            f.seek(-min(4096, log.stat().st_size), 2)
            last_line = f.read().splitlines()[-1]
            json.loads(last_line)
    if args.samples:
        try:
            from PIL import Image
            step = max(1, len(gallery_files) // args.samples)
            for file in gallery_files[::step][:args.samples]:
                with Image.open(file) as img:
                    img.verify()
        except ImportError:
            print('Pillow not installed: skipped visual decode verification')
    print(json.dumps({
        'sqlite_integrity': 'ok', 'foreign_keys': 'ok', 'tables': counts,
        'image_references': image_refs, 'image_files': len(gallery_files),
        'photo_gib': round(photo_bytes / 1024**3, 3),
        'database_mib': round(DB.stat().st_size / 1024**2, 2),
        'devops_log_mib': round(demo_log_bytes / 1024**2, 2),
        'synthetic_requests': manifest.get('devops_log_requests', 0),
        'total_gib': round((photo_bytes + DB.stat().st_size + demo_log_bytes) / 1024**3, 3),
    }, indent=2, ensure_ascii=False))
    conn.close()


if __name__ == '__main__':
    main()
