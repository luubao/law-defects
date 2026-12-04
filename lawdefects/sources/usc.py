"""Parse US Code USLM XML (uscode.house.gov release points) into provisions.

Only the operative text of each section is kept. Editorial notes and the
source credit are excluded from `text`, because notes describe history and
routinely mention repealed law on purpose.
"""
import re
import zipfile
import xml.etree.ElementTree as ET

NS = "{http://xml.house.gov/schemas/uslm/1.0}"
SECTION_ID = re.compile(r"^/us/usc/t(\d+a?)/s([^/]+)$")
SKIP = {NS + "notes", NS + "sourceCredit"}
HEAD_STATUS = re.compile(r"^\W*(Repealed|Omitted|Transferred|Renumbered|Reserved)\b", re.I)
YEAR = re.compile(r"\b(1[789]\d\d|20\d\d)\b")


def _walk(el, parts, refs, notes, pos, top=False):
    """Append the text of `el` to parts, recording (offset, href) for each ref
    and (offset, text) for each codifier footnote."""
    for child in el:
        if child.tag in SKIP:
            pass
        elif top and child.tag in (NS + "num", NS + "heading"):
            pass
        elif child.tag == NS + "note" and child.get("type") == "footnote":
            notes.append({"at": pos[0], "text": re.sub(r"^\d+\s*", "", _flat(child))})
        elif child.tag == NS + "ref" and child.get("class") == "footnoteRef":
            pass
        else:
            if child.tag == NS + "ref" and child.get("href"):
                refs.append({"at": pos[0], "href": child.get("href")})
            if child.text:
                parts.append(child.text)
                pos[0] += len(child.text)
            _walk(child, parts, refs, notes, pos)
        if not top and child.tail:
            parts.append(child.tail)
            pos[0] += len(child.tail)
        elif top:
            parts.append(" ")
            pos[0] += 1


def _flat(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def parse_title(fileobj):
    positive = None
    for _, el in ET.iterparse(fileobj, events=("end",)):
        if el.tag == NS + "property" and el.get("role") == "is-positive-law":
            positive = (el.text or "").strip().lower() == "yes"
        if el.tag != NS + "section":
            continue
        m = SECTION_ID.match(el.get("identifier") or "")
        if not m:
            continue
        title, num = m.group(1), m.group(2)
        heading = _flat(el.find(NS + "heading"))
        parts, refs, notes, pos = [], [], [], [0]
        _walk(el, parts, refs, notes, pos, top=True)
        text = re.sub(r"[\r\n\t]", " ", "".join(parts))
        status = el.get("status")
        if not status:
            hm = HEAD_STATUS.match(heading)
            status = hm.group(1).lower() if hm else "active"
        credit = _flat(el.find(NS + "sourceCredit"))
        years = [int(y) for y in YEAR.findall(credit)]
        yield {
            "id": (el.get("identifier") or "").lstrip("/"),
            "jurisdiction": "us-federal",
            "corpus": "usc",
            "title": title,
            "cite": f"{title.rstrip('a')} U.S.C. {'App. ' if title.endswith('a') else ''}§ {num}",
            "heading": heading,
            "status": status,
            "text": text,
            "refs": refs,
            "footnotes": notes,
            "credit": credit,
            "first_year": min(years) if years else None,
            "last_year": max(years) if years else None,
            "positive_law": positive,
            "agency": None,
        }
        el.clear()


def parse_zip(path):
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if name.endswith(".xml"):
                with z.open(name) as f:
                    yield from parse_title(f)
