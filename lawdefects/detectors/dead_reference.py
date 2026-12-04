"""Operative text that cites a US Code section which is repealed, omitted,
moved, or absent from the Code.

US Code text carries machine-readable references, so those are checked
exactly. CFR text cites statutes in prose ("42 U.S.C. 1395x"), so those are
matched by pattern and only reported when the target's status is known.
"""
import re

from . import finding, snippet

DEFECT = "dead-reference"
SEC = re.compile(r"^/us/usc/t(\d+a?)/s([^/]+)")
HISTORICAL = re.compile(
    r"as in effect|as it existed|before (?:the|its|such) repeal|prior to (?:the|its) repeal|"
    r"formerly|former section|repealed|before the date of|as such section|was in effect|"
    r"on the day before|immediately before", re.I)
TOKEN = r"\d+[A-Za-z]{0,3}(?:[-–]\d+[a-z]{0,2})?"
USC_CITE = re.compile(
    rf"(?<![\d.])(\d+)\s+U\.\s?S\.\s?C\.\s+(?:§+\s*)?({TOKEN}(?:\([^)]{{1,6}}\))*(?:(?:,\s*|\s+and\s+|\s*,\s*and\s+)"
    rf"{TOKEN}(?![\dA-Za-z]|\s+(?:U\.\s?S\.\s?C|C\.?F\.?R|FR|Stat))(?:\([^)]{{1,6}}\))*)*)")
GONE = {"repealed": (3, "has been repealed"), "omitted": (3, "has been omitted from the Code"),
        "transferred": (1, "has been moved to a different section number"),
        "renumbered": (1, "has been renumbered")}


def _key(title, sec):
    return f"t{title}/s{sec.replace('-', '–').lower()}"


def _order(sec):
    """Sort key for US Code section numbers: 615 < 615a < 615z < 615aa < 615aa–1."""
    m = re.match(r"(\d+)([a-z]*)(?:–(\d+)([a-z]*))?", sec.lower().replace("-", "–"))
    if not m:
        return None
    return (int(m.group(1)), len(m.group(2)), m.group(2), int(m.group(3) or 0), m.group(4) or "")


def status_of(ctx, title, sec):
    """Status of a section, also resolving sections that only exist inside a
    grouped entry such as '§§ 615ii to 615zz. Omitted'."""
    st = ctx["usc_status"].get(_key(title, sec))
    if st is None:
        k = _order(sec)
        for lo, hi, rst in ctx["usc_ranges"].get(title, ()):
            if k and lo <= k <= hi:
                return rst
    return st


def _lookup(index, title, token):
    """Return (section, status) for a prose token; handles '2000e-5' and '1801-1810'."""
    k = _key(title, token)
    if k in index:
        return token, index[k]
    first = re.split(r"[-–]", token)[0]
    return first, index.get(_key(title, first))


def detect(p, ctx):
    index, titles = ctx["usc_status"], ctx["usc_titles"]
    text = p["text"]
    seen = set()
    if p["corpus"] == "usc":
        for r in p["refs"]:
            m = SEC.match(r["href"])
            if not m or m.group(1) not in titles:
                continue
            k = _key(m.group(1), m.group(2))
            if k in seen or f"us/usc/{k}" == p["id"].lower():
                continue
            st = status_of(ctx, m.group(1), m.group(2))
            if st in (None, "active"):
                after = text[r["at"]: r["at"] + 400]
                # a digit straight after the linked text means the source link was cut short
                cut = re.search(re.escape(m.group(2).replace("–", "-")).replace("\\-", "[-–]") + r"\d", after)
                if st is None and not cut and not HISTORICAL.search(text[max(0, r["at"] - 200): r["at"] + 260]):
                    seen.add(k)
                    yield finding(
                        p, DEFECT, 2, "low", snippet(text, r["at"], r["at"] + 30),
                        f"Cites {m.group(1)} U.S.C. § {m.group(2)}, and no section with that number is in the current Code.",
                        target=f"{m.group(1)} U.S.C. § {m.group(2)}", target_status="missing", key=k)
                continue
            if st not in GONE:
                continue
            seen.add(k)
            ctxt = text[max(0, r["at"] - 200): r["at"] + 260]
            sev, phrase = GONE[st]
            flagged = any(r["at"] <= n["at"] <= r["at"] + 160 and "References in Text" in n["text"]
                          for n in p.get("footnotes", ()))
            yield finding(
                p, DEFECT, sev, "low" if HISTORICAL.search(ctxt) and not flagged else "high",
                snippet(text, r["at"], r["at"] + 30),
                f"Cites {m.group(1)} U.S.C. § {m.group(2)}, which {phrase}."
                + (" The Code's own editors footnote this reference as outdated." if flagged else ""),
                target=f"{m.group(1)} U.S.C. § {m.group(2)}", target_status=st,
                codifier_flagged=flagged, key=k)
        return
    for m in USC_CITE.finditer(text):
        title = m.group(1)
        if title not in titles:
            continue
        for tok in re.findall(TOKEN, re.sub(r"\([^)]*\)", "", m.group(2))):
            sec, st = _lookup(index, title, tok)
            st = st or status_of(ctx, title, sec)
            k = _key(title, sec)
            if st not in GONE or k in seen:
                continue
            seen.add(k)
            sev, phrase = GONE[st]
            ctxt = text[max(0, m.start() - 200): m.end() + 200]
            authority = p.get("kind") == "authority"
            yield finding(
                p, DEFECT, sev, "low" if HISTORICAL.search(ctxt) else ("high" if authority else "medium"),
                snippet(text, m.start(), m.end()),
                (f"The authority citation for this part lists {title} U.S.C. {sec}, which {phrase}."
                 if authority else f"Cites {title} U.S.C. {sec}, which {phrase}."),
                target=f"{title} U.S.C. § {sec}", target_status=st, key=k)
