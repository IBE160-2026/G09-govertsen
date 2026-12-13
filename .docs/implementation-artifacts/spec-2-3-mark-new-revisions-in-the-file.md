---
title: 'Story 2.3: Mark new revisions in the file'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-2-context.md']
baseline_commit: 'ecfa41043625e31ef79bcf47aee05d4920854a75'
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
- [x] domain and excel: note, highlight -- FR-10
- [x] services: clear marks in the export transaction -- FR-10, AD-5, AD-7
- [x] seed: fixed demo jobs and exports through the production code -- FR-26 (part), AD-16
- [x] testdata: `valid.xlsx`, README, builder -- FR-27a (`valid.xlsx` only)
- [x] tests: one per matrix row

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

- The demo data is loaded by `uv run pts-reset` only (`reset_database` → `seed_demo`). The first start (`init_database`) still seeds only the three suppliers; that is the way for tests to get a database with only the suppliers, so no existing test fixture changed. `[ASSUMPTION]` for the project owner to confirm: the alternative was to load the demo data on the first start too.
- `seed_demo` runs each step as its own production transaction (`create_job`, `generate_supplier_file`, `register_new_revision`), checks that every job and export got its fixed ID, and on any failure `reset_database` deletes the database and the export files again.
- Seeded timeline: 11 jobs `PTS-0001`–`PTS-0011` (Alfa 6, Beta 3, Gamma 2; rooms 0101–0412; areas A, B and none) → first supplier values → `EXP-20261106-0001` (Alfa) and `EXP-20261113-0002` (Beta) → more values → `EXP-20261120-0003` (Alfa) → `PTS-0008` (Beta) revision B → C, so it carries the mark. Next IDs: `PTS-0012`, export `…-0004`.
- The mark decision: `RevisionEvent.EXPORTED` and `new_revision_mark_decision` (SET on a new revision, CLEARED on export) next to `mismatch_flag_decision` (LEFT on export). The export applies both through `apply_flag_decision` to the ORM jobs inside the export transaction; no history entry.
- `NEW_REVISION_NOTE = "NY REVISJON"` lives in `domain/fields.py` beside `REVISION_NOTE_FIELD`, because it is the canonical stored value; `excel/texts.py` uses it.
- `Clock` got an optional `fixed_now`; seeded exports are made at 12:00 on their export date, so `created_at` matches the export date. `DEMO_TODAY` (27.11.2026) and `ALFA`, `BETA`, `GAMMA` are defined once in `services/seed.py`.
- A failed `pts-reset` prints a Norwegian message and exits 1. The cleanup after a failed demo seed logs its own `OSError` and re-raises the original error.
- `testdata/build_valid.py` edits the saved export file with openpyxl (values via `set_cell`); round trip keeps protection, validation, conditional formatting, comments and the very hidden «Lister».

## Spec Change Log

## Review Triage Log

Review 2026-12-13, three layers on the diff since `ecfa410` (without the binary `valid.xlsx`): Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG).

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | VG, BH, EC | `tests/test_testdata.py` | The drift check compares values only; a stripped or stale `valid.xlsx` passes | medium | patch | `cells()` reads `values_only=True`; the README claimed more. |
| 2 | BH | `excel/supplier_file.py` | The red style follows any non-empty note | low | patch | Holds today only because the note has one value. |
| 3 | BH, EC | `services/seed.py` | Seed values bypass the domain rules; a mistyped Job ID gives `AttributeError` | medium | patch | Beta and Gamma values are never checked. |
| 4 | EC | `services/seed.py` | Seeded `created_at` uses the real time, weeks after the export date | low | patch | `Clock.now()` is not pinned. |
| 5 | EC | `services/seed.py` | A cleanup failure masks the original seed error | low | patch | Same pattern as Story 2.1 #4. |
| 6 | BH | `__main__.py` | A failed reset prints a raw traceback | medium | patch | `reset()` catches nothing. |
| 7 | BH | `tests/services` | Missing: a closed job keeps its mark; mark set again after an export | low | patch | Only the other-supplier case was tested. |
| 8 | BH | seed and tests | Demo date and supplier IDs are repeated literals | low | patch | One source. |
| 9 | BH, EC | `tests/services/test_seed.py` | Order asserted without `ORDER BY` | low | patch | Relies on SQLite row order. |
| 10 | BH | `tests/web` | Leverandører dates not tied to their rows | low | patch | Swapped dates would pass. |
| 11 | BH | `testdata/README.md` | Next IDs after reset missing; two wordings of the delivery rule | low | patch | |
| 12 | BH, VG | `testdata/` | `valid.xlsx` not in the diff | false | reject | Untracked at review time; staged with the commit. |
| 13 | BH | `sprint-status.yaml` | Status mismatch with the spec | false | reject | Step 5 sets `review`. |
