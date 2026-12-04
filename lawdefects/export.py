"""Write the findings browser's data files.

    python -m lawdefects.export     # site/findings.json, site/meta.json
"""
import collections
import datetime
import json
import re
from pathlib import Path

from .parse import load

ROOT = Path(__file__).resolve().parent.parent
RANK = {"high": 0, "medium": 1, "low": 2}
SENTENCE = re.compile(r"(?<=[a-z\)”])\.\s+(?=[A-Z\(])")
KEEP = ("id", "defect", "confidence", "corpus", "cite", "heading", "agency",
        "positive_law", "explanation", "evidence")

if __name__ == "__main__":
    src = ROOT / "data" / "findings" / "findings.jsonl"
    with open(src, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    rows.sort(key=lambda f: (RANK[f["confidence"]], -f["severity"]))
    out = ROOT / "site"
    out.mkdir(exist_ok=True)
    with open(out / "findings.json", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[\n")
        for i, f in enumerate(rows):
            r = {k: f[k] for k in KEEP}
            r["heading"], r["evidence"] = r["heading"][:120], r["evidence"][:340]
            fh.write(json.dumps(r, ensure_ascii=False) + (",\n" if i < len(rows) - 1 else "\n"))
        fh.write("]\n")
    meta = {"scanned": datetime.date.fromtimestamp(src.stat().st_mtime).isoformat(),
            "defects": dict(collections.Counter(f["defect"] for f in rows))}
    for corpus in ("usc", "cfr"):
        meta[corpus] = 0
        words = long = 0
        longest = (0, "")
        for p in load(corpus):
            meta[corpus] += 1
            if p["status"] != "active" or p.get("kind") == "authority":
                continue
            words += len(p["text"].split())
            if corpus == "usc":           # CFR is full of tables, which are not sentences
                for s in SENTENCE.split(p["text"]):
                    n = len(s.split())
                    long += n >= 200
                    if n > longest[0]:
                        longest = (n, p["cite"])
        meta[corpus + "_words"] = words
        if corpus == "usc":
            meta["long_sentences"] = long
            meta["longest_sentence"] = {"words": longest[0], "cite": longest[1]}
    (out / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print(f"{len(rows):,} findings -> {out}")
