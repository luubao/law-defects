"""Parse eCFR title XML (ecfr.gov versioner API) into provisions.

Emits one provision per section, plus one `authority` provision per part
holding the part's "Authority:" citation, so that stale statutory authority
can be checked on its own.
"""
import re
import xml.etree.ElementTree as ET

YEAR = re.compile(r"\b(19\d\d|20\d\d)\b")
SKIP = {"HEAD", "CITA", "SECAUTH", "EDNOTE", "AUTH", "SOURCE"}


def _flat(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def _body(el):
    out = []
    for child in el:
        if child.tag not in SKIP:
            out.append(" ".join("".join(child.itertext()).split()))
    return " ".join(out)


def parse_title(fileobj):
    stack, title, chapter, part, part_year = [], None, None, None, None
    for ev, el in ET.iterparse(fileobj, events=("start", "end")):
        if ev == "start":
            stack.append(el)
            if el.tag == "DIV1":
                title = el.get("N")
            elif el.tag == "DIV5":
                part, part_year = el.get("N"), None
            continue
        stack.pop()
        parent = stack[-1] if stack else None
        if el.tag == "HEAD" and parent is not None and parent.tag == "DIV3":
            chapter = re.sub(r"^CHAPTER\s+\S+\s*[—-]\s*", "", _flat(el))
        elif el.tag == "SOURCE" and parent is not None and parent.tag == "DIV5":
            ys = [int(y) for y in YEAR.findall(_flat(el))]
            part_year = max(ys) if ys else None
        elif el.tag == "AUTH" and parent is not None and parent.tag == "DIV5":
            yield {
                "id": f"us/cfr/t{title}/pt{part}/authority",
                "jurisdiction": "us-federal", "corpus": "cfr", "kind": "authority",
                "title": title, "cite": f"{title} CFR part {part} (authority citation)",
                "heading": "Authority", "status": "active",
                "text": re.sub(r"^Authority:\s*", "", _flat(el)), "refs": [],
                "credit": "", "first_year": None, "last_year": None,
                "positive_law": None, "agency": chapter,
            }
        elif el.tag == "DIV8" and el.get("TYPE") == "SECTION":
            num = el.get("N") or ""
            heading = re.sub(r"^§+\s*\S+\s*", "", _flat(el.find("HEAD")))
            credit = " ".join(_flat(c) for c in el.findall("CITA"))
            ys = [int(y) for y in YEAR.findall(credit)]
            text = _body(el)
            status = "reserved" if "[Reserved]" in heading or not text else "active"
            yield {
                "id": f"us/cfr/t{title}/s{num}",
                "jurisdiction": "us-federal", "corpus": "cfr", "kind": "section",
                "title": title, "cite": f"{title} CFR {num}",
                "heading": heading, "status": status, "text": text, "refs": [],
                "credit": credit,
                "first_year": min(ys) if ys else part_year,
                "last_year": max(ys) if ys else part_year,
                "positive_law": None, "agency": chapter,
            }
            el.clear()
