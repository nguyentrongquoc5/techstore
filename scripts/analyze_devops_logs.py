#!/usr/bin/env python3
"""Stream-analyze the synthetic access logs without loading the file into memory."""
import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'data/devops/nginx-access-simulated.jsonl'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('path', nargs='?', type=Path, default=DEFAULT)
    p.add_argument('--limit', type=int, default=100000, help='Number of log lines to sample, 0 for entire file')
    args=p.parse_args()
    statuses=collections.Counter()
    endpoints=collections.Counter()
    latencies=collections.Counter()
    total=0
    with args.path.open('rt', encoding='utf-8') as f:
        for line in f:
            if args.limit and total >= args.limit: break
            item=json.loads(line)
            total+=1
            statuses[item['status']]+=1
            endpoint=item['path'].split('?')[0]
            if endpoint.startswith('/api/products/') and endpoint.count('/') == 3:
                endpoint='/api/products/:id'
            endpoints[endpoint]+=1
            latency=int(item['latency_ms'])
            for bound in (50,100,200,500,1000,2000):
                if latency <= bound:
                    latencies[f'<= {bound}ms']+=1
                    break
            else: latencies['> 2000ms']+=1
    print(json.dumps({'sample_requests':total,'status_codes':statuses,
                      'top_endpoints':endpoints.most_common(10),
                      'latency_distribution':latencies}, ensure_ascii=False, indent=2))


if __name__=='__main__': main()
