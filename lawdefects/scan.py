"""Run every detector over the parsed law.

    python -m lawdefects.scan       # writes data/findings/findings.jsonl and reports/summary.md
"""
import collections
import datetime
import json
from pathlib import Path

from . import detectors
from .detectors.dead_reference import _order
from .parse import load

ROOT = Path(__file__).resolve().parent.parent
RANK = {"high": 0, "medium": 1, "low": 2}


def context(today=None):
    today = today or datetime.date.today()
    status, titles, ranges = {}, set(), collections.defaultdict(list)
    for p in load("usc"):
        key = p["id"].lower().removeprefix("us/usc/")
        status[key] = p["status"]
        titles.add(p["title"])
        if "..." in key:                      # grouped entry, e.g. t43/s615ii...615zz
            lo, hi = (_order(x) for x in key.split("/s", 1)[1].split("...", 1))
            if lo and hi:
                ranges[p["title"]].append((lo, hi, p["status"]))
    return {"usc_status": status, "usc_titles": titles, "usc_ranges": ranges, "year": today.year,
            "fiscal_year": today.year + (1 if today.month >= 10 else 0)}


def run(ctx):
    for corpus in ("usc", "cfr"):
        for p in load(corpus):
            if p["status"] != "active" or not p["text"].strip():
                continue
            for d in detectors.ALL:
                yield from d.detect(p, ctx)


def summarize(findings, counts):
    by = collections.defaultdict(list)
    for f in findings:
        by[f["defect"]].append(f)
    out = ["# Findings summary", "",
           f"Scanned {counts['usc']:,} US Code sections and {counts['cfr']:,} CFR provisions "
           f"on {datetime.date.today()}. {len(findings):,} findings.", "",
           "| Defect | US Code | CFR | High confidence |", "|---|--:|--:|--:|"]
    for d, fs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        out.append(f"| {d} | {sum(f['corpus'] == 'usc' for f in fs):,} | "
                   f"{sum(f['corpus'] == 'cfr' for f in fs):,} | "
                   f"{sum(f['confidence'] == 'high' for f in fs):,} |")
    for d, fs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        out += ["", f"## {d}", ""]
        top = sorted(fs, key=lambda f: (RANK[f["confidence"]], -f["severity"], f["provision"]))
        step = max(1, len([f for f in top if f["confidence"] == top[0]["confidence"]]) // 12)
        for f in top[::step][:12]:
            out.append(f"- **{f['cite']}** ({f['heading'][:70]}) `{f['id']}`: {f['explanation']}  \n"
                       f"  > {f['evidence'][:300]}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ctx = context()
    counts = {c: sum(1 for _ in load(c)) for c in ("usc", "cfr")}
    findings = list(run(ctx))
    out = ROOT / "data" / "findings" / "findings.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for x in findings:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "summary.md").write_text(summarize(findings, counts), encoding="utf-8")
    print(f"{len(findings):,} findings -> {out}")
    for d, n in collections.Counter(f["defect"] for f in findings).most_common():
        print(f"  {n:>7,}  {d}")
