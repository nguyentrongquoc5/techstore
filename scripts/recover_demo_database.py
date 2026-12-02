#!/usr/bin/env python3
"""Rebuild the missing SQLite demo catalog from the bundled 8,420 gallery images.
Does not alter source images or synthetic DevOps logs; will never overwrite a database.
"""
import argparse
import importlib.util
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'scripts/generate_demo_dataset.py'
spec = importlib.util.spec_from_file_location('techstore_dataset_generator', SRC)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--users', type=int, default=12000)
    parser.add_argument('--orders', type=int, default=40000)
    parser.add_argument('--reviews', type=int, default=40000)
    args = parser.parse_args()
    if module.DB_PATH.exists():
        parser.error(f'Database already exists; refusing to overwrite: {module.DB_PATH}')
    manifest = json.loads(module.MANIFEST.read_text(encoding='utf-8'))
    products = module.parse_original_products()
    mapping = {}
    for photo in module.GALLERY.rglob('*.jpg'):
        match = re.fullmatch(r'demo-(\d{6})-([12])\.jpg', photo.name)
        if not match:
            parser.error(f'Unexpected gallery photo: {photo}')
        index, slot = int(match[1]), int(match[2])
        mapping.setdefault(index, {})[slot] = photo.relative_to(module.PHOTO_ROOT).as_posix()
    expected = manifest['gallery_products']
    if len(mapping) != expected or sum(map(len, mapping.values())) != manifest['photos']:
        parser.error('Photo counts do not match the manifest; refusing incomplete reconstruction')
    gallery = []
    for index in range(expected):
        slots = mapping.get(index, {})
        if set(slots) != {1, 2}:
            parser.error(f'Missing pair for product {index}')
        gallery.append({'base_idx': index % len(products), 'files': [slots[1], slots[2]]})
    size, counts = module.create_database(products, gallery, random.Random(762024), args.users, args.orders, args.reviews)
    manifest['database_bytes'] = size
    manifest['tables'] = counts
    manifest['total_bytes'] = size + manifest['photo_bytes'] + manifest.get('devops_log_bytes', 0)
    module.MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Recovered SQLite database and synchronized manifest.')

if __name__ == '__main__':
    main()
