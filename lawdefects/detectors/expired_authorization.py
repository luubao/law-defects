"""Statutes that authorize appropriations only for fiscal years that have
already ended. The program text stays in the Code while its funding
authority has lapsed."""
import re

from . import finding, snippet

DEFECT = "expired-authorization"
AUTH = re.compile(r"authorized to be appropriated|authorization of appropriations", re.I)
OPEN_ENDED = re.compile(
    r"thereafter|succeeding|subsequent|each fiscal year(?! (?:19|20)\d\d)|"
    r"such sums as (?:may be|are) necessary(?![^.;]*fiscal year)|until expended", re.I)
FY = re.compile(r"fiscal years? ((?:19|20)\d\d(?:(?:,| and| through|,? and|–|-| to)+ ?(?:(?:19|20)\d\d))*)", re.I)
SENT = re.compile(r"[^.;]+[.;]?")


def detect(p, ctx):
    if p["corpus"] != "usc":
        return
    text = p["text"]
    if not AUTH.search(text):
        return
    latest, where = None, None
    for s in SENT.finditer(text):
        sent = s.group(0)
        if not AUTH.search(sent):
            continue
        if OPEN_ENDED.search(sent):
            return                      # any open-ended authorization keeps the section alive
        years = [int(y) for grp in FY.findall(sent) for y in re.findall(r"(?:19|20)\d\d", grp)]
        if not years:
            return                      # no year stated: treat as permanent
        if latest is None or max(years) > latest:
            latest, where = max(years), s
    if latest is None or latest >= ctx["fiscal_year"]:
        return
    lapsed = ctx["fiscal_year"] - latest
    yield finding(
        p, DEFECT, 2 if lapsed >= 5 else 1, "medium",
        snippet(text, where.start(), min(where.end(), where.start() + 260), pad=0),
        f"The last fiscal year this section authorizes appropriations for is {latest}, "
        f"{lapsed} fiscal year{'s' if lapsed != 1 else ''} ago.",
        last_fiscal_year=latest, years_lapsed=lapsed, key="auth")
