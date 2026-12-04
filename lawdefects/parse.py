"""Turn raw downloads into one provision per line.

    python -m lawdefects.parse        # writes data/parsed/{usc,cfr}.jsonl.gz
"""
import gzip
import json
from pathlib import Path

from .sources import ecfr, usc

DATA = Path(__file__).resolve().parent.parent / "data"


def _write(name, provisions):
    out = DATA / "parsed" / f"{name}.jsonl.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with gzip.open(out, "wt", encoding="utf-8", compresslevel=5) as f:
        for p in provisions:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
            n += 1
    print(f"{name}: {n:,} provisions -> {out}")


def _usc():
    for z in sorted((DATA / "raw" / "usc").glob("xml_uscAll@*.zip")):
        yield from usc.parse_zip(z)


def _cfr():
    files = (DATA / "raw" / "ecfr").glob("title-*.xml")
    for x in sorted(files, key=lambda p: int(p.stem.split("-")[1])):
        with open(x, "rb") as f:
            yield from ecfr.parse_title(f)


def load(name):
    path = DATA / "parsed" / f"{name}.jsonl.gz"
    if not path.exists():
        return
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


if __name__ == "__main__":
    _write("usc", _usc())
    _write("cfr", _cfr())
