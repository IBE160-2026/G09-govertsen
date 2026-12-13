---
title: 'Story 2.3: Mark new revisions in the file'
type: 'feature'
created: '2026-12-13'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-2-context.md']
baseline_commit: ''
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A job with a new-revision mark looks like any other row in the supplier file, so the supplier may keep using the old drawing, and the mark never goes away. There is also no demo data: no jobs, no exports and no example file to try the import with in Epic 3.

**Approach:** In the file, highlight Revisjon and Revisjonsmerknad and write «NY REVISJON» for marked jobs; the same export transaction clears the mark on exactly the jobs in that file (FR-10). Extend the seed service with fixed fictional jobs and exports, created through the production code (AD-16), and commit `testdata/valid.xlsx`, produced by the production writer from a seeded export, with its expected result documented.

## Boundaries & Constraints

**Always:** AD-1, AD-2, AD-5 (marks are cleared in the export transaction; if the export fails, no mark is cleared), AD-6, AD-10, AD-16 (seed uses the same services and writer; fixed Job and Export IDs; the sequences end after the seeded IDs); fictional data only (`DEMO-…` drawings, the three demo suppliers); Norwegian in the file.

**Never:** The full demo data set for every active stage and flag (Story 5.3); other example files of FR-27a (built with the rule they test in Epic 3); reading or importing files (Epic 3); showing flags on screen (Story 5.2); a history entry for clearing a mark.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| MARKED | Alfa job with new-revision mark; generate for Alfa | Its Revisjon and Revisjonsmerknad cells have a light red fill and bold dark-red text; Revisjonsmerknad reads «NY REVISJON»; the stored export row has the note too | N/A |
| UNMARKED | Alfa job without mark | Revisjonsmerknad empty; normal locked style | N/A |
| CLEARED | After the Alfa export commits | The mark is off for every job in the file | N/A |
| OTHER_SUPPLIER | Beta job with mark; generate for Alfa | The Beta job keeps its mark | N/A |
| FAILED | Alfa export fails after the file is built | No mark is cleared (rollback with the export) | as Story 2.1 FAIL |
| SEED | `uv run pts-reset` | Fixed fictional jobs for the three suppliers across several rooms and two areas, some with stage dates, weight and Stoppet; Leverandør Alfa has two exports and Leverandør Beta one, with fixed Export IDs; one Beta job got a new revision after Beta's export and has the mark, so `valid.xlsx` (from Alfa) has no revision warning; the next new job and export continue after the seeded IDs | N/A |
| VALID_FILE | `testdata/valid.xlsx` | Made from Alfa's latest seeded export by the production writer, with correct supplier updates filled in for several jobs; a README in `testdata/` states its expected result: all rows accepted, changes shown | N/A |
| SAME_FILE | Test regenerates the export file from the seed and applies the same updates | Equal cell values to the committed `valid.xlsx`, so the example cannot drift from the seed | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/exports.py` -- `export_row` writes «NY REVISJON» in the revision note when the job has the mark (canonical value stored in the export too).
- `src/pts/excel/supplier_file.py`, `excel/texts.py` -- the highlight style for the two cells of a marked row; keep the cells locked.
- `src/pts/services/exports.py` -- in the same transaction, clear `new_revision_mark` on the jobs in the file, through the domain flag decision from Story 1.4 (`apply_flag_decision`; add the "exported" event so AD-7's one decision function stays the single rule).
- `src/pts/services/seed.py` -- demo data: jobs created through `create_job`, stage dates and other supplier fields set by the seed service, revision changed through `register_new_revision`, exports through `generate_supplier_file` with a fixed seed clock (fixed export dates in November 2026). Keep a way for tests to get a database with only the suppliers, so existing tests that expect PTS-0001 for the first new job still hold.
- `testdata/` -- new: `valid.xlsx`, `README.md` (expected result, which seed export and which updates), and a small script or test helper that builds `valid.xlsx` from the seed through production code.
- `README.md` -- one line: what `pts-reset` now loads, and where the example file is.

## Tasks & Acceptance

**Execution:**
- [ ] domain and excel: note, highlight -- FR-10
- [ ] services: clear marks in the export transaction -- FR-10, AD-5, AD-7
- [ ] seed: fixed demo jobs and exports through the production code -- FR-26 (part), AD-16
- [ ] testdata: `valid.xlsx`, README, builder -- FR-27a (`valid.xlsx` only)
- [ ] tests: one per matrix row

**Acceptance Criteria:**
- Given a fresh clone, when the README steps are followed and `uv run pts-reset` is run, then Leverandører shows Alfa's last sent date and `testdata/valid.xlsx` matches Alfa's latest export.

## Design Notes

- Revision highlight colours follow the template draft (`make_template.py`, `NEWREV`).
- The seed sets stage dates directly because no screen or import writes them yet; it is a service, so it may write (AD-2).

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- `uv run pts-reset`, open Leverandører and a seeded job; give an Alfa job a new revision, generate Alfa's file and check the red cells and «NY REVISJON» in Excel; generate again and check the mark is gone.

## Implementation Notes

## Spec Change Log

## Review Triage Log
