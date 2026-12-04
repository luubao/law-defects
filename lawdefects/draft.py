"""Draft the fix for a finding.

    python -m lawdefects.draft 3fa2c1d9e0          # prints a draft, saves drafts/<id>.md
    python -m lawdefects.draft --list defunct-agency --limit 20

The route depends on where the text lives:

* CFR            -> petition for rulemaking to the issuing agency. Any
                    interested person has the right to petition for the
                    amendment or repeal of a rule (5 U.S.C. 553(e)).
* US Code, positive-law title -> the title itself is the law, so Congress
                    amends the section directly. The Office of the Law
                    Revision Counsel prepares technical-correction bills.
* US Code, other titles -> the Code is only evidence of the law. The fix
                    must amend the underlying Act named in the source credit.

Every draft is a starting point for a human to check against the current
text before sending. Nothing here is legal advice.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINDINGS = ROOT / "data" / "findings" / "findings.jsonl"

CHANGE = {
    "defunct-agency": lambda f: (
        f"strike “{f['detail']['entity']}” each place it appears and insert the name of the body that "
        f"now holds the function ({f['detail']['successor'] or 'to be confirmed'})"),
    "defunct-country": lambda f: (
        f"replace the reference to “{f['detail']['entity']}” with the successor state or states intended, "
        f"or strike the provision if it no longer has any application"),
    "dead-reference": lambda f: (
        f"replace the reference to {f['detail']['target']} with the provision that now carries that "
        f"content, or strike the reference if nothing replaced it"),
    "expired-authorization": lambda f: (
        "either reauthorize the program with current fiscal years or repeal the section, so the text "
        "matches what Congress actually funds"),
    "spent-deadline": lambda f: "strike the executed one-time requirement",
    "stale-dollar-amount": lambda f: (
        f"restate the ${f['detail']['amount']:,} figure at a current value, or tie it to an inflation "
        f"adjustment so it does not erode again"),
    "obsolete-technology": lambda f: (
        f"replace “{f['detail']['entity']}” with technology-neutral wording"),
    "codifier-flagged-error": lambda f: "correct the enacted text as the editorial footnote indicates",
}


def load():
    if not FINDINGS.exists():
        sys.exit("no findings yet: run `python -m lawdefects.scan` first")
    with open(FINDINGS, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def route(f):
    if f["corpus"] == "cfr":
        return ("Petition for rulemaking",
                f"{(f['agency'] or 'the issuing agency').title()}",
                "5 U.S.C. 553(e) gives any interested person the right to petition an agency to amend "
                "or repeal a rule. The agency must respond, and a denial must be explained (5 U.S.C. 555(e)).")
    if f["positive_law"]:
        return ("Technical-correction amendment to the US Code",
                "Your Representative and Senators; copy the Office of the Law Revision Counsel, "
                "U.S. House of Representatives",
                f"Title {f['provision'].split('/')[2][1:]} is enacted as positive law, so the section "
                "itself is amended. The Law Revision Counsel drafts technical-correction bills, which "
                "go through the House Judiciary Committee.")
    return ("Amendment to the underlying Act",
            "Your Representative and Senators, and the committee with jurisdiction over the Act",
            "This title of the Code is not positive law. The Code text only restates the Act named in "
            "the section's source credit, so the amendment must be made to that Act.")


def draft(f):
    kind, to, basis = route(f)
    change = CHANGE[f["defect"]](f)
    return f"""# {kind}: {f['cite']}

**Finding** `{f['id']}` · {f['defect']} · confidence {f['confidence']}

**To:** {to}

**Provision:** {f['cite']} — {f['heading']}

## The defect

{f['explanation']}

Text as currently published:

> {f['evidence']}

## Requested change

Amend {f['cite']} to {change}.

## Why this route

{basis}

## Before sending

- Read the full current text of {f['cite']} and confirm the quoted language is still there.
- Confirm the replacement wording with the agency or committee staff; this draft names the likely fix, not the only one.
- Sign with your own name and address. Petitions and constituent letters carry weight when they come from an identifiable person.
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("id", nargs="?")
    ap.add_argument("--list", metavar="DEFECT")
    ap.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()
    fs = load()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.list:
        for f in [x for x in fs if x["defect"] == a.list and x["confidence"] == "high"][: a.limit]:
            print(f"{f['id']}  {f['cite']:<28} {f['explanation'][:110]}")
    elif a.id:
        f = next((x for x in fs if x["id"] == a.id), None)
        if not f:
            sys.exit(f"no finding with id {a.id}")
        text = draft(f)
        (ROOT / "drafts").mkdir(exist_ok=True)
        (ROOT / "drafts" / f"{a.id}.md").write_text(text, encoding="utf-8")
        print(text)
    else:
        ap.print_help()
