"""One-time duties with a fixed calendar deadline that passed long ago
("shall submit a report not later than January 1, 1998"). The duty has
been met or missed; either way the text no longer does anything."""
import re

from . import finding, snippet

DEFECT = "spent-deadline"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DEADLINE = re.compile(rf"(?:not later than|no later than|on or before)\s+((?:{MONTHS})\s+\d{{1,2}},\s+((?:19|20)\d\d))")
RECURRING = re.compile(r"annual|each year|every \w+ years?|thereafter|biennial|quarterly|periodic", re.I)
SENT = re.compile(r"[^.;]+[.;]?")


def detect(p, ctx):
    if "later than" not in p["text"] and "on or before" not in p["text"]:
        return
    cutoff = ctx["year"] - 10
    best = None
    for s in SENT.finditer(p["text"]):
        sent = s.group(0)
        if "shall" not in sent or RECURRING.search(sent):
            continue
        for m in DEADLINE.finditer(sent):
            y = int(m.group(2))
            if y <= cutoff and (best is None or y < best[0]):
                best = (y, m.group(1), s.start() + m.start(), s.start() + m.end())
    if best:
        y, date, a, b = best
        yield finding(
            p, DEFECT, 1, "medium", snippet(p["text"], a, b),
            f"Sets a one-time deadline of {date}, which passed {ctx['year'] - y} years ago.",
            deadline=date, years_past=ctx["year"] - y, key="deadline")
