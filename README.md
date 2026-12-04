# law-defects

Scans published law for defects that can be checked against the text, and drafts the paperwork to get each one fixed.

A defect here is a fact, not an opinion. The scanner never says a law is bad policy. It says things like "this section cites a statute that was repealed" or "this section assigns a duty to an agency that was abolished in 1995", and quotes the text so anyone can verify it.

## What it covers now

| Source | Scope | Where it comes from |
|---|---|---|
| US Code | all 54 titles plus appendices | uscode.house.gov release-point XML |
| Code of Federal Regulations | all 49 active titles | ecfr.gov versioner API |

States, cities and other countries are not loaded yet. See "Adding a jurisdiction".

## Defects detected

| Defect | What it means | How it is checked |
|---|---|---|
| `dead-reference` | Operative text cites a US Code section that is repealed, omitted, moved, or absent | The Code's own machine-readable links (US Code) or citation patterns (CFR), looked up against every section's status |
| `codifier-flagged-error` | A drafting error the Code's editors have already footnoted ("So in original. Probably should be…") | The footnotes in the official XML |
| `defunct-agency`, `defunct-country` | Text names a body that no longer exists | `lawdefects/lexicon/defunct.csv` |
| `expired-authorization` | Funding is authorized only for fiscal years that have ended | Fiscal years in the authorizing sentence; open-ended wording is skipped |
| `spent-deadline` | A one-time duty with a calendar deadline more than ten years past | Deadline phrases; recurring duties are skipped |
| `stale-dollar-amount` | A fine of $1,000 or less in a section untouched for 35+ years | Amount plus the last year in the section's source credit |
| `obsolete-technology` | Telegraph, telex, microfiche and similar | Lexicon; always low confidence |

Each finding carries a `confidence`. `high` means the check is exact. `low` means the text around the hit suggests the reference is deliberate history ("as in effect before its repeal", "the former Soviet Union") or the pattern is known to be noisy. Start with `high`.

Only operative text is scanned. Editorial notes are excluded, because they discuss repealed law on purpose.

## Run it

Python 3.10+, no dependencies.

```
python -m lawdefects.fetch usc ecfr     # about 110 MB + 1 GB
python -m lawdefects.parse              # data/parsed/*.jsonl.gz
python -m lawdefects.scan               # data/findings/findings.jsonl, reports/summary.md
python -m lawdefects.draft --list defunct-agency
python -m lawdefects.draft <finding-id> # drafts/<id>.md
python -m unittest discover tests
```

`reports/summary.md` holds the counts and sample findings from the last full scan.

## Getting a defect fixed

`lawdefects.draft` picks the route from where the text lives:

- **CFR**: a petition for rulemaking to the issuing agency. Any interested person may petition for the amendment or repeal of a rule (5 U.S.C. 553(e)).
- **US Code, positive-law title**: the section is the law, so Congress amends it directly. The Office of the Law Revision Counsel prepares technical-correction bills.
- **US Code, other titles**: the Code only restates the underlying Act, so the Act is what must be amended.

Drafts are starting points. Read the current text and confirm the fix before sending anything. Nothing in this repo is legal advice.

## Adding a jurisdiction

A source is a module in `lawdefects/sources/` that yields one dict per provision with these keys: `id`, `jurisdiction`, `corpus`, `title`, `cite`, `heading`, `status`, `text`, `refs`, `credit`, `first_year`, `last_year`. Register it in `parse.py`. `defunct-agency`, `spent-deadline` and `obsolete-technology` work on any English text as they are; the others need the jurisdiction's own section index or lexicon.

## Not built yet

- Laws held unconstitutional but never repealed. The Constitution Annotated publishes a table of them for federal law; states need court data.
- Duplicate and conflicting provisions.
- State codes, municipal codes, other countries.
- Cross-state comparison of penalties and licensing burdens.
