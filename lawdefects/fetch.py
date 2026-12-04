"""Download source law.

    python -m lawdefects.fetch usc              # whole US Code, current release point
    python -m lawdefects.fetch ecfr             # every CFR title
    python -m lawdefects.fetch ecfr --titles 21 29 36
"""
import argparse
import gzip
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
UA = {"User-Agent": "Mozilla/5.0 (law-defects research client)", "Accept-Encoding": "gzip"}


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600)


def _save(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with _open(url) as r, open(tmp, "wb") as f:
        src = gzip.GzipFile(fileobj=r) if r.headers.get("Content-Encoding") == "gzip" else r
        shutil.copyfileobj(src, f, 1 << 20)
    tmp.replace(dest)
    print(f"  {dest.name}  {dest.stat().st_size / 1e6:.1f} MB")


def fetch_usc():
    base = "https://uscode.house.gov/"
    page = _open(base + "download.html")
    html = (gzip.decompress(page.read()) if page.headers.get("Content-Encoding") == "gzip"
            else page.read()).decode("utf-8", "replace")
    m = re.search(r'href="(download/releasepoints/[^"]+/xml_uscAll@[^"]+\.zip)"', html)
    if not m:
        sys.exit("could not find the all-titles XML link on uscode.house.gov/download.html")
    dest = RAW / "usc" / m.group(1).rsplit("/", 1)[1]
    if dest.exists():
        print(f"  {dest.name} already present")
        return
    for old in (RAW / "usc").glob("xml_uscAll@*.zip"):
        old.unlink()
    _save(base + m.group(1), dest)


def fetch_ecfr(titles):
    with _open("https://www.ecfr.gov/api/versioner/v1/titles.json") as r:
        body = r.read()
        meta = json.loads(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)["titles"]
    for t in meta:
        n = t["number"]
        if t.get("reserved") or (titles and n not in titles):
            continue
        dest = RAW / "ecfr" / f"title-{n}.xml"
        stamp = RAW / "ecfr" / f"title-{n}.date"
        date = t["up_to_date_as_of"]
        if dest.exists() and stamp.exists() and stamp.read_text() == t["latest_amended_on"]:
            continue
        try:
            _save(f"https://www.ecfr.gov/api/versioner/v1/full/{date}/title-{n}.xml", dest)
        except Exception as e:  # large titles sometimes time out on the API
            print(f"  title {n}: ecfr.gov failed ({e}); using govinfo bulk data")
            _save(f"https://www.govinfo.gov/bulkdata/ECFR/title-{n}/ECFR-title{n}.xml", dest)
        stamp.write_text(t["latest_amended_on"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="+", choices=["usc", "ecfr"])
    ap.add_argument("--titles", nargs="*", type=int, default=[])
    a = ap.parse_args()
    if "usc" in a.sources:
        print("US Code"); fetch_usc()
    if "ecfr" in a.sources:
        print("eCFR"); fetch_ecfr(set(a.titles))
