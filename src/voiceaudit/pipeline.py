"""Batch pipeline. Lives outside __main__ so Windows spawn workers can import it."""
import json
from multiprocessing import Pool

from .engine import Violation, audit_call


def audit_line(item):
    number, line = item
    try:
        call = json.loads(line)
    except (ValueError, RecursionError) as exc:
        return [Violation(f"line-{number}", "INTEGRITY", "high", -1, f"invalid JSON: {exc}"[:200])]
    return audit_call(call)


def audit_lines(lines, workers=1):
    items = enumerate(lines, 1)
    if workers == 1:
        return [v for item in items for v in audit_line(item)]
    with Pool(workers) as pool:  # imap keeps input order, so output is deterministic
        return [v for r in pool.imap(audit_line, items, chunksize=200) for v in r]
