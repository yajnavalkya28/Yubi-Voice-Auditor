"""CLI: demo | audit <calls.jsonl> | bench."""
import argparse
import json
import os
import platform
import time

from .challenge import CHALLENGE
from .engine import audit_call
from .pipeline import audit_line, audit_lines
from .generator import generate
from .report import write_reports


def evaluate(n=5000, seed=2026):
    """Call-level precision/recall of blocking (non-review) findings."""
    tp = fp = fn = 0
    for call, expected in generate(n, seed):
        got = {v.rule for v in audit_call(call) if v.severity != "review"}
        want = {expected} if expected else set()
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
    return tp / (tp + fp or 1), tp / (tp + fn or 1)


def evaluate_challenge(include_review=True):
    tp = fp = fn = 0
    for text, bad in CHALLENGE:
        call = {"call_id": "c", "started_at": "2026-11-02T10:00:00+05:30", "events": [
            {"seq": 0, "type": "utterance", "speaker": "agent", "text": "This call is recorded."},
            {"seq": 1, "type": "tool", "name": "verify_identity", "ok": True},
            {"seq": 2, "type": "utterance", "speaker": "agent", "text": text}]}
        flagged = any(include_review or v.severity != "review" for v in audit_call(call))
        tp, fp, fn = tp + (flagged and bad), fp + (flagged and not bad), fn + (bad and not flagged)
    return tp, fp, fn


def bench(n, workers):
    lines = [json.dumps(c) for c, _ in generate(n, seed=11)]
    latencies = []
    for line in lines[:5000]:
        start = time.perf_counter()
        audit_line((0, line))
        latencies.append((time.perf_counter() - start) * 1000)
    latencies.sort()
    pct = lambda p: latencies[min(len(latencies) - 1, int(p * len(latencies)))]
    print(f"env: Python {platform.python_version()}, {os.cpu_count()} CPUs, {platform.machine()}")
    print(f"per-call latency ms: p50={pct(.5):.3f} p95={pct(.95):.3f} p99={pct(.99):.3f}")
    for w in sorted({1, workers}):
        start = time.perf_counter()
        audit_lines(lines, w)
        print(f"throughput workers={w}: {n / (time.perf_counter() - start):,.0f} calls/s ({n} calls)")


def main():
    parser = argparse.ArgumentParser(prog="voiceaudit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("demo", "audit", "bench"):
        p = sub.add_parser(name)
        p.add_argument("--out", default="out")
        p.add_argument("--workers", type=int, default=os.cpu_count() or 1)
        p.add_argument("-n", type=int, default=20000)
        if name == "audit":
            p.add_argument("input")
    args = parser.parse_args()
    if args.cmd == "bench":
        return bench(args.n, args.workers)
    if args.cmd == "demo":
        lines = [json.dumps(c) for c, _ in generate(args.n, seed=7)]
    else:
        with open(args.input, encoding="utf-8", errors="replace") as fh:
            lines = [line for line in fh if line.strip()]
    found = audit_lines(lines, args.workers)
    write_reports(found, len(lines), args.out)
    print(f"audited {len(lines)} calls: {len(found)} findings -> {args.out}/report.html")
    if args.cmd == "demo":
        precision, recall = evaluate()
        print(f"synthetic (same-author templates): precision={precision:.3f} recall={recall:.3f}")
        for label, flag in (("rules only", False), ("rules+classifier", True)):
            tp, fp, fn = evaluate_challenge(flag)
            print(f"hand-written challenge set, {label}: tp={tp} fp={fp} fn={fn}")
        bench(args.n, args.workers)


if __name__ == "__main__":
    main()
