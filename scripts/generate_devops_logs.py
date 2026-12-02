#!/usr/bin/env python3
"""Create reproducible, anonymized synthetic access logs for DevOps workload demos.

This fixture is NOT real production traffic and cannot prove actual application throughput.
"""
from __future__ import annotations
import argparse,json,os,math,sqlite3,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'backend/prisma/data/techstore.db'
MANIFEST=ROOT/'backend/prisma/data/demo-manifest.json'
OUT=ROOT/'data/devops/nginx-access-simulated.jsonl'
GIB=1024**3
ROUTES=(('GET','/api/products'),('GET','/api/categories'),('GET','/api/products/featured'),('GET','/api/products/best-sellers'),('GET','/api/products/brands'),('GET','/api/ready'),('GET','/api/orders/my'),('POST','/api/auth/login'),('GET','/api/wishlist'),('POST','/api/contacts'),('GET','/api/stats/dashboard'))

def generate_line(i,ids):
    # Variable record ids and time remain deterministic. No actual user IP or account data.
    d = 1 + (i // 450000) % 30
    hour = (i // 18750) % 24
    minute = (i // 313) % 60
    second = (i // 5) % 60
    k=i%15
    if k<5:
        method='GET';route=f'/api/products/{ids[(i*11)%len(ids)]}'
    else:
        method,route=ROUTES[(i//5)%len(ROUTES)]
    if i%1009==0: status=500
    elif i%251==0: status=429
    elif i%179==0:status=404
    elif i%91==0:status=401
    elif i%31==0:status=304
    elif i%17==0:status=201
    else:status=200
    latency=25 + ((i*13)%187) + (530 if status>=500 else 0)
    resp=480 + ((i*17)%6200)
    return (f'{{"timestamp":"2026-11-{d:02d}T{hour:02d}:{minute:02d}:{second:02d}+07:00",'
            f'"request_id":"sim-{i:09d}","method":"{method}","path":"{route}",'
            f'"status":{status},"latency_ms":{latency},"response_bytes":{resp},'
            f'"client_ip":"198.51.100.{1+i%250}","session":"synthetic-{i%12002:05d}"}}\n').encode('ascii')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--target-gib',type=float,default=2.202)
    ap.add_argument('--force',action='store_true')
    args=ap.parse_args()
    if OUT.exists() and not args.force:raise SystemExit('Log exists. Use --force to replace.')
    m=json.loads(MANIFEST.read_text('utf-8'))
    conn=sqlite3.connect(f'file:{DB}?mode=ro',uri=True)
    ids=[row[0] for row in conn.execute('SELECT id FROM Product WHERE id LIKE "demo_p%" ORDER BY id')]
    conn.close()
    assert len(ids)>4000
    total_target=math.ceil(args.target_gib*GIB)
    log_target=total_target-int(m['photo_bytes'])-DB.stat().st_size
    OUT.parent.mkdir(parents=True,exist_ok=True)
    tmp=OUT.with_suffix('.jsonl.tmp')
    t=time.monotonic()
    n=0;total=0
    with tmp.open('wb',buffering=4*1024*1024) as f:
        while total<log_target:
            buf=bytearray()
            for _ in range(12000):
                buf.extend(generate_line(n,ids))
                n+=1
            f.write(buf)
            total+=len(buf)
            if n % 1200000==0:
                print(f'Logs: {n:,} records, {total/GIB:.3f} GiB, elapsed {time.monotonic()-t:.1f}s',flush=True)
    os.replace(tmp,OUT)
    m['devops_log_path']=str(OUT.relative_to(ROOT)).replace('\\','/')
    m['devops_log_bytes']=OUT.stat().st_size
    m['devops_log_requests']=n
    m['total_bytes']=m['photo_bytes']+DB.stat().st_size+OUT.stat().st_size
    m['dataset_components']=['product_photos_jpeg','sqlite','simulated_devops_access_logs']
    tempmanifest=MANIFEST.with_suffix('.json.tmp')
    tempmanifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    os.replace(tempmanifest,MANIFEST)
    print(f'FINISHED: records={n:,}, log={total/GIB:.3f} GiB, total={m["total_bytes"]/GIB:.3f} GiB, time={time.monotonic()-t:.1f}s',flush=True)

if __name__=='__main__': main()
