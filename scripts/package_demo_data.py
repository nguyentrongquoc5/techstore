#!/usr/bin/env python3
"""Create independently downloadable ZIP shards and SHA256 manifest (ZIP_STORED for JPEG)."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DBROOT = ROOT / 'backend/prisma/data'
GALLERY = ROOT / 'backend/public/images/products/demo-gallery'

def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    archives=[]
    groups=[('techstore-demo-database.zip', [DBROOT/'techstore.db',DBROOT/'demo-manifest.json'])]
    for part in sorted(GALLERY.glob('part-*')):
        groups.append((f'techstore-demo-{part.name}.zip', sorted(part.glob('*.jpg'))))
    for name, files in groups:
        zippath=a.output/name
        with zipfile.ZipFile(zippath,'w',allowZip64=True,compression=zipfile.ZIP_STORED) as zf:
            for file in files:
                zf.write(file, arcname=file.relative_to(ROOT).as_posix())
        meta={'name':name,'bytes':zippath.stat().st_size,'sha256':sha256(zippath),'entries':len(files)}
        archives.append(meta)
        print(f'{name}: {meta["bytes"] / 1024**2:.1f} MiB, {len(files)} entries, sha256={meta["sha256"]}',flush=True)
    out={'version':1,'purpose':'synthetic demo dataset, NOT production records','archives':archives}
    (ROOT/'scripts/demo-archive-manifest.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
    (a.output/'techstore-demo-archive-manifest.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Total zipped GiB:', round(sum(x['bytes'] for x in archives)/1024**3,3),flush=True)


if __name__=='__main__':
    main()
