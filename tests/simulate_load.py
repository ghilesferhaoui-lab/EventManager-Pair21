#!/usr/bin/env python3
"""Traffic generator for the Lab 9 incident drill.

    python tests/simulate_load.py --target http://localhost:8081/events/ --rate 50 --inject-errors

Stop it with Ctrl+C. Pytest does not collect this file (name is not test_*.py).
"""
import argparse
import random
import threading
import time
import urllib.error
import urllib.request
from collections import Counter


def hit(url, timeout):
    start = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            resp.read()
            code = resp.status
    except urllib.error.HTTPError as exc:
        code = exc.code
    except Exception:
        code = 0  # connection failure / timeout
    return code, time.monotonic() - start


def main():
    parser = argparse.ArgumentParser(description="HTTP load generator")
    parser.add_argument("--target", default="http://localhost:8081/events/")
    parser.add_argument("--rate", type=float, default=50, help="requests per second")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--inject-errors", action="store_true",
                        help="send a share of requests to the fault-injection route")
    parser.add_argument("--error-ratio", type=float, default=0.2)
    parser.add_argument("--error-url", default="http://localhost:8000/debug/error")
    parser.add_argument("--duration", type=float, default=0, help="seconds (0 = until Ctrl+C)")
    parser.add_argument("--timeout", type=float, default=5)
    args = parser.parse_args()

    stop = threading.Event()
    lock = threading.Lock()
    window = {"codes": Counter(), "lat": []}
    total = Counter()
    interval = args.workers / args.rate

    def worker():
        next_at = time.monotonic()
        while not stop.is_set():
            url = args.target
            if args.inject_errors and random.random() < args.error_ratio:
                url = args.error_url
            code, latency = hit(url, args.timeout)
            with lock:
                window["codes"][code] += 1
                window["lat"].append(latency)
                total[code] += 1
            next_at += interval
            delay = next_at - time.monotonic()
            if delay > 0:
                stop.wait(delay)
            else:
                next_at = time.monotonic()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(args.workers)]
    for t in threads:
        t.start()

    print(f"target={args.target} rate={args.rate}/s inject_errors={args.inject_errors}")
    started = time.monotonic()
    try:
        while not stop.is_set():
            stop.wait(1)
            with lock:
                codes, lats = window["codes"], window["lat"]
                window["codes"], window["lat"] = Counter(), []
            count = sum(codes.values())
            if count:
                errors = sum(n for c, n in codes.items() if c >= 500 or c == 0)
                lats.sort()
                p95 = lats[int(len(lats) * 0.95) - 1] * 1000 if lats else 0
                print(f"{time.strftime('%H:%M:%S')}  {count:4d} req/s  "
                      f"5xx/failed={errors:3d} ({errors / count * 100:4.1f}%)  p95={p95:6.1f} ms")
            if args.duration and time.monotonic() - started >= args.duration:
                break
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        print("\nSummary:", dict(sorted(total.items())))


if __name__ == "__main__":
    main()
