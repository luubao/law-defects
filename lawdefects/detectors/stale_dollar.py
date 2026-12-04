"""Small fixed fines in statutes that have not been amended in decades.
The dollar figure is the same number Congress wrote; inflation has
shrunk what it means."""
import re

from . import finding, snippet

DEFECT = "stale-dollar-amount"
FINE = re.compile(
    r"(?:fined?|penalty|forfeit(?:ure)?|liable)[^.;$]{0,80}?"
    r"(?:not more than|not exceeding|not to exceed|of|in the sum of)\s+\$([\d,]+)(?!\d)", re.I)
# CPI-U annual averages (BLS, 1982-84 = 100), rounded; other years are interpolated.
CPI = {1913: 9.9, 1920: 20.0, 1930: 16.7, 1940: 14.0, 1950: 24.1, 1960: 29.6, 1970: 38.8,
       1980: 82.4, 1990: 130.7, 2000: 172.2, 2010: 218.1, 2020: 258.8, 2025: 322.0}


def _cpi(year):
    ks = sorted(CPI)
    year = max(ks[0], min(ks[-1], year))
    for a, b in zip(ks, ks[1:]):
        if a <= year <= b:
            return CPI[a] + (CPI[b] - CPI[a]) * (year - a) / (b - a)


def detect(p, ctx):
    if p["corpus"] != "usc" or not p.get("last_year") or p["last_year"] > ctx["year"] - 35:
        return
    best = None
    for m in FINE.finditer(p["text"]):
        amt = int(m.group(1).replace(",", "") or 0)
        if 0 < amt <= 1000 and (best is None or amt < best[0]):
            best = (amt, m)
    if not best:
        return
    amt, m = best
    y = p["last_year"]
    detail = {"amount": amt, "last_amended": y}
    why = f"Sets a money penalty of ${amt:,} in a section last amended in {y}."
    if y >= 1913:
        today = round(amt * _cpi(ctx["year"]) / _cpi(y), -1)
        detail["approx_today"] = int(today)
        why += f" ${amt:,} in {y} is roughly ${int(today):,} in today's dollars."
    yield finding(p, DEFECT, 2, "medium", snippet(p["text"], m.start(), m.end()), why,
                  key="fine", **detail)
