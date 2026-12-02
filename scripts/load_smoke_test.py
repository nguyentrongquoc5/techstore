#!/usr/bin/env python3
"""Basic HTTP concurrency smoke test against a RUNNING TechStore API.

It is not a proper load-test replacement for k6/JMeter. Use demo data only.
Example: python scripts/load_smoke_test.py --url http://localhost:4000 --requests 500 --workers 10
"""
import argparse
import concurrent.futures
import json
import statistics
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--url', default='http://localhost:4000')
    p.add_argument('--requests', type=int, default=200)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--timeout', type=float, default=12.0)
    p.add_argument('--token', default='', help='JWT for /api/stats/dashboard (optional)')
    a = p.parse_args()
    if a.requests < 1 or a.workers < 1:
        p.error('Requests and workers must be >= 1')
    tasks = ['/api/health', '/api/ready', '/api/products?page=1&limit=12', '/api/products?page=2&limit=12']
    if a.token:
        tasks.append('/api/stats/dashboard')
    def hit(i):
        url = a.url.rstrip('/') + tasks[i % len(tasks)]
        headers = {'Authorization': f'Bearer {a.token}'} if a.token else {}
        start = time.perf_counter()
        try:
            with urlopen(Request(url, headers=headers), timeout=a.timeout) as r:
                r.read(256)
                status = r.status
        except HTTPError as exc:
            status = exc.code
        except (URLError, TimeoutError, OSError):
            status = 0
        return status, (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        results = list(pool.map(hit, range(a.requests)))
    elapsed = time.perf_counter() - start
    latencies = sorted(lat for _, lat in results)
    counts = {str(code): sum(1 for s, _ in results if s == code) for code, _ in results}
    report = {'requests': a.requests, 'workers': a.workers, 'duration_seconds': round(elapsed,2),
              'requests_per_second': round(a.requests/elapsed, 1), 'p50_ms': round(statistics.median(latencies),1),
              'p95_ms': round(latencies[min(len(latencies)-1, int(0.95 * len(latencies)))],1),
              'status_counts': counts}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if any(code != 200 for code,_ in results):
        raise SystemExit('Smoke test failed: non-200 responses (consider rate limiting)')


if __name__ == '__main__':
    main()
