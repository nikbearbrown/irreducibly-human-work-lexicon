# Deepa Shenoy: notes

Contributor notes for the Irreducibly Human Work Lexicon. My issues and pull requests are listed under Status.

## Status

| # | Work | Status | Where |
|---|---|---|---|
| 1 | Reproduction check of the manuscript numbers + roll-up count fix | Merged | #4, #5 |
| 2 | Credential check: 88 data and IT credentials against each issuer's own page | Merged | #6, #7 |
| 3 | Apply the credential check to 80 entries (issuer page read + named human check) | Merged | #8, #9 |
| 4 | Recount on merged main; update the manuscript's human-check statement and add the credential check as a targeted-sample finding | In review | this branch |
| 5 | Jobs MCP crosswalk as a worked example: all 149 Lexicon IDs resolve across projects (manuscript §4.2) | In review | this branch |

## Proposed next (not yet claimed)

Proposals, not commitments. I'll open an issue for each one only after the previous one is delivered, and after checking with Nik.

| # | Proposal | Source | Why |
|---|---|---|---|
| 6 | Held-out matching evaluation (manuscript §5.1): test set, annotation rules and an exact-form baseline; I would not be a rater | Openly reusable job and course text | The manuscript describes the design |
| 7 | Human review of the claims two or more models contradicted, starting with data and software entries | Vendor documentation | `docs/REVIEW-FLAGS.md` lists 114 such claims |
| 8 | Review the 110 drafted hot-technology entries (Excel, Git, MySQL, Power BI and others) so they can be merged | O\*NET 31.0 listing, vendor documentation | Branch `data/onet-hot-tech-entries-20261107` |
| 9 | Check programming and markup language entries against a language reference such as GitHub Linguist | GitHub Linguist (MIT licence) | Accepted evidence for language claims in `docs/SCHEMAS.md`; the source would first need adding to `docs/SOURCES.md` |

## Files

| File | What it is |
|---|---|
| `verify_paper_claims.py` | Re-checks every number the manuscript (v0.2) reports against a checkout. Read-only; standard library plus `tools/lexicon.py` for the backing rule. |
| `recount_merged_main.py` | Recounts the same numbers on the current checkout and sets them beside the draft's pinned baseline, including claims and entries with a named human check. |
| `crosswalk-check/check_crosswalk_ids.py` | Checks that each of the 149 Jobs MCP crosswalk links resolves to the same Lexicon entry and that the Jobs MCP record carries the ID. |
| `credential-check/` | The credential check: scope, confirmed links, results and the script that rebuilds them. |

Run them from the repository top:

```sh
python3 -I notes/deepa-shenoy/verify_paper_claims.py
python3 -I notes/deepa-shenoy/recount_merged_main.py
```

`verify_paper_claims.py` prints `OK` when a count matches the manuscript and `DIFF` when it does not.

## Recount on merged main (2026-12-27)

At the audit pin (`3cd82a4`) the recount reproduces every baseline number. On merged main (`21d5de5`), after the credential check:

| Count | Audit pin | Merged main |
|---|---|---|
| Canonical concepts | 3,754 | 3,754 |
| Assertion fields | 17,229 | 17,229 |
| Backed assertions | 1,455 (8.45%) | 1,535 (8.91%) |
| Claims with a named human check | 0 | 80 |
| Entries with a named human check | 0 | 80 |
| Reviewed entries | 0 | 0 |

All other class and status counts are unchanged. The 80 new backed claims are certification fields with both an issuer page read and a named human check. The 19 name differences found in the credential check are a result for that targeted list of 88 credentials, not an error rate for the Lexicon. The manuscript keeps the pinned counts as its baseline and reports these in a short update section (§4.1).

## Crosswalk identifier check (2026-12-27)

The Jobs MCP dataset (commit `4412bfb`) links 149 records to Lexicon IDs: 120 O\*NET-backed skills, knowledge areas and abilities matched on element code, name and family, and 29 identities checked from primary sources. All 149 IDs resolve to the same entry with the same key at the audit pin (`3cd82a4`), at the crosswalk's own Lexicon commit (`5a2b44d`) and at merged main (`21d5de5`), and every linked Jobs MCP record carries the ID. This shows identifiers carrying across projects, not matching accuracy.

```sh
python3 -I notes/deepa-shenoy/crosswalk-check/check_crosswalk_ids.py /path/to/jobs-mcp-dataset   # at commit 4412bfb
```

## Reproduction check (2026-11-28)

I ran the script against the pinned commit the manuscript names (`3cd82a4`) and against `main` at `5a2b44d`. Every number matched on both: 14 of 14 checks print `OK`.

| Manuscript number | Result |
|---|---|
| 3,754 canonical concepts; 1,988 skill, 550 knowledge, 67 ability, 290 language, 859 certification | matches |
| 723 entries of kind `skill` | matches |
| 3,555 machine-drafted, 199 proposed, 0 reviewed | matches |
| 17,229 assertion fields, 1,455 backed (8.45%) | matches |
| Backed claims by source | 1,217 descriptions, 120 kinds, 118 definitions, all `dump-match` |
| Claims backed by a person | 0 |
| PostgreSQL example (Postgres; PG case-sensitive with "database" context; broader to SQL with `rolls_up: true`) | matches |
| Service orientation counterexample (definition about helping people, description about software architecture) | matches |

## Roll-up count fix

`scripts/summary_stats.py` counted roll-ups with `r.get('rollup')`, but the schema and `tools/lexicon.py` use `rolls_up`. The count therefore reported 0 while one relation (PostgreSQL → SQL) has `rolls_up: true`. `REPRODUCE.md` already notes the mismatch.

This branch changes:

- `scripts/summary_stats.py`: reads `rolls_up` (one line). Output is now `rollup_enabled: 1`.
- `README.md`: "Relations with count roll-up enabled" from 0 to 1.
- `docs/IRREDUCIBLY-HUMAN-WORK-LEXICON-REPORT.md`: the sentence "No relation has count roll-up enabled" now says one relation does.

Left unchanged on purpose: dated snapshots (`docs/summary-stats-2026-11-14.json`, the paper's `inventory-recount.json`), which record what was run at the time, and the manuscript itself.

## AI use

An AI coding assistant helped write the scripts and draft these notes. I checked each number against the manuscript and the repository.
