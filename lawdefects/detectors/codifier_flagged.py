"""Drafting errors that the Office of the Law Revision Counsel has already
footnoted in the Code ("So in original. Probably should be ..."). The
codifier may not correct enacted text, so each error stays until Congress
passes a fix."""
import re

from . import finding, snippet

DEFECT = "codifier-flagged-error"
SO = re.compile(r"^So in original\b", re.I)
FIX = re.compile(r"probably|should (?:be|not|have|precede|follow)|missing|misspell|duplicat", re.I)


def detect(p, ctx):
    seen = set()
    for n in p.get("footnotes", ()):
        if not SO.match(n["text"]) or n["text"] in seen:
            continue
        seen.add(n["text"])
        yield finding(
            p, DEFECT, 2, "high" if FIX.search(n["text"]) else "medium",
            snippet(p["text"], n["at"], n["at"], pad=120),
            f"The Code's editors footnote an error in the enacted text here: “{n['text'][:220]}”",
            footnote=n["text"], key=f"{n['at']}:{n['text'][:40]}")
