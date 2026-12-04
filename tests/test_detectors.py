"""Run with: python -m unittest discover tests"""
import unittest

from lawdefects.detectors import (codifier_flagged, dead_reference, defunct_entity,
                                  expired_authorization, spent_deadline, stale_dollar)
from lawdefects.detectors.dead_reference import _order

CTX = {
    "usc_status": {"t16/s2": "repealed", "t16/s1": "active", "t42/s2000e–5": "active",
                   "t42/s1973ff": "transferred", "t5/s552": "active"},
    "usc_titles": {"5", "16", "42", "43"},
    "usc_ranges": {"43": [(_order("615ii"), _order("615zz"), "omitted")]},
    "year": 2026, "fiscal_year": 2027,
}


def prov(text, corpus="usc", **kw):
    p = {"id": "us/usc/t1/s1", "jurisdiction": "us-federal", "corpus": corpus, "title": "1",
         "cite": "1 U.S.C. § 1", "heading": "Test", "status": "active", "text": text, "refs": [],
         "footnotes": [], "credit": "", "first_year": None, "last_year": None,
         "positive_law": True, "agency": None}
    p.update(kw)
    return p


class DeadReference(unittest.TestCase):
    def test_usc_ref_to_repealed_section(self):
        p = prov("as provided in section 2 of title 16.", refs=[{"at": 15, "href": "/us/usc/t16/s2/a"}])
        f = list(dead_reference.detect(p, CTX))
        self.assertEqual([(x["detail"]["target_status"], x["confidence"]) for x in f], [("repealed", "high")])

    def test_historical_context_lowers_confidence(self):
        p = prov("section 2 of title 16, as in effect before its repeal,",
                 refs=[{"at": 0, "href": "/us/usc/t16/s2"}])
        self.assertEqual(next(dead_reference.detect(p, CTX))["confidence"], "low")

    def test_active_ref_is_clean(self):
        p = prov("see section 552 of title 5", refs=[{"at": 4, "href": "/us/usc/t5/s552"}])
        self.assertEqual(list(dead_reference.detect(p, CTX)), [])

    def test_grouped_omitted_range(self):
        p = prov("under section 615ww of title 43", refs=[{"at": 6, "href": "/us/usc/t43/s615ww"}])
        self.assertEqual(next(dead_reference.detect(p, CTX))["detail"]["target_status"], "omitted")

    def test_cfr_list_does_not_swallow_next_title(self):
        p = prov("42 U.S.C. 2000e-5(a), 5 U.S.C. 552; 16 U.S.C. 1, 2.", corpus="cfr", kind="authority")
        f = list(dead_reference.detect(p, CTX))
        self.assertEqual([x["detail"]["target"] for x in f], ["16 U.S.C. § 2"])


class Others(unittest.TestCase):
    def test_defunct_agency(self):
        f = list(defunct_entity.detect(prov("filed with the Interstate Commerce Commission."), CTX))
        self.assertEqual((f[0]["defect"], f[0]["confidence"]), ("defunct-agency", "high"))

    def test_former_agency_is_low(self):
        f = list(defunct_entity.detect(prov("the former Interstate Commerce Commission"), CTX))
        self.assertEqual(f[0]["confidence"], "low")

    def test_current_agency_is_clean(self):
        self.assertEqual(list(defunct_entity.detect(prov("the Surface Transportation Board"), CTX)), [])

    def test_expired_authorization(self):
        t = "There are authorized to be appropriated $5,000,000 for each of fiscal years 1998 through 2002."
        f = list(expired_authorization.detect(prov(t), CTX))
        self.assertEqual(f[0]["detail"]["last_fiscal_year"], 2002)

    def test_open_ended_authorization_is_clean(self):
        t = "There are authorized to be appropriated $5,000,000 for fiscal year 1998 and each fiscal year thereafter."
        self.assertEqual(list(expired_authorization.detect(prov(t), CTX)), [])

    def test_spent_deadline(self):
        t = "The Secretary shall submit a report not later than January 1, 1998."
        self.assertEqual(next(spent_deadline.detect(prov(t), CTX))["detail"]["years_past"], 28)

    def test_recurring_deadline_is_clean(self):
        t = "The Secretary shall submit a report not later than January 1, 1998, and annually thereafter."
        self.assertEqual(list(spent_deadline.detect(prov(t), CTX)), [])

    def test_stale_dollar(self):
        f = list(stale_dollar.detect(prov("shall be fined not more than $100.", last_year=1940), CTX))
        self.assertEqual(f[0]["detail"]["amount"], 100)
        self.assertGreater(f[0]["detail"]["approx_today"], 2000)

    def test_recent_fine_is_clean(self):
        self.assertEqual(list(stale_dollar.detect(prov("fined not more than $100.", last_year=2015), CTX)), [])

    def test_codifier_footnote(self):
        p = prov("each two sets;", footnotes=[{"at": 4, "text": "So in original. Probably should be followed by a comma."}])
        self.assertEqual(next(codifier_flagged.detect(p, CTX))["confidence"], "high")


if __name__ == "__main__":
    unittest.main()
