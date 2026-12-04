"""Operative text that names an agency or country that no longer exists, or
a technology that has dropped out of use. The list is lexicon/defunct.csv."""
import csv
import re
from pathlib import Path

from . import finding, snippet

DEFECT = {"agency": "defunct-agency", "country": "defunct-country", "technology": "obsolete-technology"}
HISTORICAL = re.compile(
    r"former(?:ly)?|predecessor|abolish|terminat|successor|transferred from|known as|"
    r"before (?:the )?(?:date|enactment)|prior to|dissol|independent states of the former|"
    r"agreement|treaty|convention|protocol|claims? against|sunset|before its", re.I)

with open(Path(__file__).resolve().parent.parent / "lexicon" / "defunct.csv", encoding="utf-8") as f:
    LEX = [dict(r, rx=re.compile(r"\b(?:" + r["pattern"] + r")\b",
                                 re.I if r["kind"] == "technology" else 0))
           for r in csv.DictReader(f, delimiter=";")]
QUICK = re.compile("|".join(f"(?:{r['pattern']})" for r in LEX), re.I)


def detect(p, ctx):
    text = p["text"]
    if not QUICK.search(text):
        return
    for e in LEX:
        hits = list(e["rx"].finditer(text))
        if not hits:
            continue
        m = hits[0]
        near = text[max(0, m.start() - 120): m.end() + 120]
        tech = e["kind"] == "technology"
        if tech:
            why = f"Refers to “{m.group(0)}”, a technology that is no longer in general use."
        else:
            verb = "dissolved" if e["kind"] == "country" else "ceased to exist under that name"
            the = "" if " " not in e["name"] else "the "
            why = f"Names {the}{e['name']}, which {verb} in {e['ended']}."
            if e["successor"]:
                why += f" Its functions now sit with the {e['successor']}."
        yield finding(
            p, DEFECT[e["kind"]], 1 if tech else 2,
            "low" if tech or HISTORICAL.search(near) else "high",
            snippet(text, m.start(), m.end()), why,
            entity=e["name"], ended=e["ended"] or None, successor=e["successor"] or None,
            mentions=len(hits), key=e["name"])
