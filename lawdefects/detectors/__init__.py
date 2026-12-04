"""Defect detectors.

Each detector is a function `detect(provision, ctx)` that yields findings.
A finding states a fact that a reader can check against the cited text; it
never states an opinion about whether the law is good policy.
"""
import hashlib
import re


def snippet(text, start, end, pad=140):
    a, b = max(0, start - pad), min(len(text), end + pad)
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("…" if a else "") + s + ("…" if b < len(text) else "")


def finding(p, defect, severity, confidence, evidence, explanation, **detail):
    key = f"{p['id']}|{defect}|{detail.get('key', evidence)}"
    detail.pop("key", None)
    return {
        "id": hashlib.sha1(key.encode()).hexdigest()[:10],
        "defect": defect,
        "severity": severity,          # 3 = text points at law that is gone, 1 = housekeeping
        "confidence": confidence,      # high | medium | low
        "provision": p["id"],
        "cite": p["cite"],
        "heading": p["heading"],
        "corpus": p["corpus"],
        "jurisdiction": p["jurisdiction"],
        "agency": p.get("agency"),
        "positive_law": p.get("positive_law"),
        "last_amended": p.get("last_year"),
        "evidence": evidence,
        "explanation": explanation,
        "detail": detail,
    }


from . import codifier_flagged, dead_reference, defunct_entity, expired_authorization, spent_deadline, stale_dollar  # noqa: E402

ALL = [codifier_flagged, dead_reference, defunct_entity, expired_authorization, spent_deadline, stale_dollar]
