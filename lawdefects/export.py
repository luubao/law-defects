"""Write the findings browser's data files.

    python -m lawdefects.export     # site/findings.json, site/meta.json
"""
import datetime
import json
from pathlib import Path

from .parse import load

ROOT = Path(__file__).resolve().parent.parent
RANK = {"high": 0, "medium": 1, "low": 2}
KEEP = ("id", "defect", "confidence", "corpus", "cite", "heading", "agency",
        "positive_law", "explanation", "evidence")

if __name__ == "__main__":
    src = ROOT / "data" / "findings" / "findings.jsonl"
    with open(src, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    rows.sort(key=lambda f: RANK[f["confidence"]])
    out = ROOT / "site"
    out.mkdir(exist_ok=True)
    with open(out / "findings.json", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[\n")
        for i, f in enumerate(rows):
            r = {k: f[k] for k in KEEP}
            r["heading"], r["evidence"] = r["heading"][:120], r["evidence"][:340]
            fh.write(json.dumps(r, ensure_ascii=False) + (",\n" if i < len(rows) - 1 else "\n"))
        fh.write("]\n")
    meta = {"usc": sum(1 for _ in load("usc")), "cfr": sum(1 for _ in load("cfr")),
            "scanned": datetime.date.fromtimestamp(src.stat().st_mtime).isoformat()}
    (out / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print(f"{len(rows):,} findings -> {out}")
