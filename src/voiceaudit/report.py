"""JSONL findings plus a self-contained HTML triage page."""
import html
import json
from collections import Counter
from pathlib import Path

_ORDER = {"critical": 0, "high": 1, "review": 2}


def write_reports(violations, total_calls: int, outdir: str, limit: int = 500):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    ranked = sorted(violations, key=lambda v: (_ORDER[v.severity], v.call_id, v.seq, v.rule))
    with open(out / "violations.jsonl", "w", encoding="utf-8") as fh:
        for v in ranked:
            fh.write(json.dumps(v.to_dict()) + "\n")
    counts = Counter((v.rule, v.severity) for v in ranked)

    def table(head, rows):
        cells = lambda tag, r: "".join(f"<{tag}>{html.escape(str(c))}</{tag}>" for c in r)
        body = "".join(f"<tr>{cells('td', r)}</tr>" for r in rows)
        return f"<table><tr>{cells('th', head)}</tr>{body}</table>"

    page = (
        "<!doctype html><meta charset=utf-8><title>Voice audit</title>"
        "<style>body{font:14px system-ui;margin:24px}table{border-collapse:collapse;margin:12px 0}"
        "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}</style>"
        f"<h1>Voice agent audit</h1><p>{total_calls} calls, "
        f"{len({v.call_id for v in ranked})} flagged, {len(ranked)} findings.</p>"
        + table(["Rule", "Severity", "Count"], [[r, s, n] for (r, s), n in sorted(counts.items())])
        + f"<h2>Top {min(limit, len(ranked))} findings</h2>"
        + table(["Call", "Severity", "Rule", "Seq", "Evidence"],
                [[v.call_id, v.severity, v.rule, v.seq, v.evidence] for v in ranked[:limit]])
    )
    (out / "report.html").write_text(page, encoding="utf-8")
