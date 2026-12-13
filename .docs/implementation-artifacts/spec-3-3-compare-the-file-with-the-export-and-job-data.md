---
title: 'Story 3.3: Compare the file with the export and job data'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: 'eed22896a320513ac65850573764223a9956e12c'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A pending import holds raw cells, but nothing yet decides which of them the supplier actually changed. An old exported value must never overwrite newer job data. Equal values written another way, such as a date typed as text, must not count as changes.

**Approach:**
- Add one pure domain function that evaluates a pending import (AD-3, AD-14).
- It normalizes each editable file cell to its canonical value (AD-13).
- It compares F (file), E (export) and D (current job) per field into the five FR-15a cases, and returns the exact write list `(field, old, new)` per row.
- A read-only service loads an import's cells, export rows and jobs in bulk and calls it.
- No screen yet. The change view is Story 3.4.

## Boundaries & Constraints

**Always:**
- Follow AD-1 (pure domain), AD-2 (the evaluation only reads and never commits), AD-6 (driven by the registry: the editable `FILE_FIELDS`), AD-13 (one normalizer per type, and equality on canonical values) and AD-14 (one function and one write list, with all five cases from the start).
- An `INVALID` file value is never in the write list and never treated as empty.
- Job data is identical before and after any upload or evaluation (FR-17).

**Never:**
- No change view or web route (Story 3.4).
- No row rules R1–R8 or rejection messages (Story 3.5). A row whose job is missing, belongs to another supplier or is not in the export gets no comparison here, only a marker.
- No warnings W8, W10 or W11. No FR-30 stop-reason effect and no locked-column comparison (Story 3.6).
- No closed-job note, no approval and no history.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| CASE_1 | D = E, F = E | case 1, nothing to write | N/A |
| CASE_2 | D = E, F ≠ E | case 2, writes `(field, D, F)` | N/A |
| CASE_3 | D ≠ E, F = E | case 3, nothing to write (PTS value kept) | N/A |
| CASE_4 | D ≠ E, F ≠ E, F ≠ D | case 4 conflict, nothing to write (the planner's choice is Extension) | N/A |
| CASE_5 | D ≠ E, F = D | case 5, nothing to write | N/A |
| DATE_FORMS | E = 23.11.2026; F is an Excel date, «23.11.2026» or «2026-11-23» | equal, so not changed | N/A |
| WEIGHT_EQUAL | E = 64.5; F is the number 64.50 | equal | N/A |
| STOPPED_EMPTY | E = Nei; F is empty | equal (empty Stoppet is Nei) | N/A |
| INVALID | F is a weight as text, a formula in a date, or an unknown Stoppet value | field marked invalid; not in the write list | N/A |
| NO_JOB | row's Job ID unknown, of another supplier, or not in the export | row marked unmatched; no comparisons | N/A |
| VALID_FILE | `valid.xlsx` after `pts-reset` | write list equals the updates listed in `testdata/README.md`; PTS-0005 and PTS-0006 have none | N/A |
| NO_CHANGE | upload plus evaluation of every example file | job data identical before and after | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/fields.py`:
  - Reuse `FILE_FIELDS`, `FileColumn.EDITABLE`, `normalize_text`, `normalize_date`, `text_error`, `date_error`, `MIN_DATE`/`MAX_DATE`, `CHOICE_LABELS`, `YES_NO_LABELS`, `INVALID` and `canonical_from_text`.
  - Do not change the behaviour of the existing normalizers. Forms use them.
- `src/pts/domain/cells.py` -- `RawCell` and `CellKind`, the file cell input.
- `src/pts/domain/comparison.py` (new):
  - `normalize_file_cell(spec, raw) -> canonical | None | INVALID`, one rule per field type, as in the Design Notes.
  - `compare_field(E, D, F) -> case`.
  - `evaluate_import(rows, export_values, jobs) -> ImportEvaluation`. Per row it gives the Excel row number, the Job ID, a matched or unmatched marker, and per editable field `(case, E, D, F)` plus the write list.
  - Story 3.5 and 3.6 extend this function with rejections and warnings, so give it a structure they can add to.
- `src/pts/services/imports.py`:
  - Add `evaluate_pending_import(session, import_id) -> ImportEvaluation`.
  - It uses `get_import_rows`, the import's `ExportRow` values (canonical text → `canonical_from_text`), and the current `Job` values of those Job IDs, all loaded in bulk.
  - The supplier of each job is checked against the import's supplier for the NO_JOB marker.
  - It reads only. Unknown id → `AppError(UNKNOWN_IMPORT)`.
- `src/pts/services/exports.py` -- shows how job values are turned into canonical values (`export_row`). Reuse the same mapping for D.
- `testdata/README.md` -- the `valid.xlsx` update table is the expected write list.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/comparison.py` -- add the normalizers per type, the five cases, the write list and `evaluate_import` -- FR-8, FR-15a, AD-14
- [x] `src/pts/services/imports.py` -- add `evaluate_pending_import`, read-only and with bulk loads -- AD-3, FR-17
- [x] `tests/domain/test_comparison.py` -- add:
  - the five cases as domain inputs
  - every normalizer rule in the Design Notes
  - DATE_FORMS, WEIGHT_EQUAL, STOPPED_EMPTY, INVALID and NO_JOB
- [x] `tests/services/test_imports.py` -- add VALID_FILE against the README table, NO_CHANGE for every file in `testdata/` that is accepted, and an unknown id

**Acceptance Criteria:**
- Given any example file uploaded and evaluated, when job, export and history tables are compared before and after, then they are identical.

## Design Notes

**File cell normalization.** `[ASSUMPTION]`; the PRD settles the rest.
- **Date:**
  - These give the date: a date, a datetime at 00:00, and text in `dd.mm.yyyy` or `yyyy-mm-dd`.
  - These are INVALID: a datetime with a time, any other kind, and a date outside 2000–2099.
  - Empty or blank is None.
- **Weight:**
  - A number cell gives a Decimal, compared numerically, so 64.50 = 64.5.
  - Text, a formula, a bool or an error is INVALID (R8).
  - Empty is None. Rejecting 0 or a negative weight is Story 3.5.
- **Stoppet:**
  - «Ja» gives true and «Nei» gives false, matched after trimming and ignoring case.
  - Empty gives false.
  - Anything else, including a bool cell, is INVALID.
- **Stop reason:** the Norwegian label from `CHOICE_LABELS` (trimmed, case ignored) gives the English value. Empty is None, and anything else is INVALID.
- **Comment:**
  - Text goes through `normalize_text`, then `text_error`; an error makes it INVALID.
  - A formula is plain text, using its text (AD-10).
  - A number gives its decimal text.
  - Anything else is INVALID.

**The five cases.** In Core only cases 1 and 2 can occur, but all five are computed (AD-14). Case 4 writes nothing until the Extension lets the planner choose.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

## Implementation Notes

- `evaluate_import(rows, export_values, jobs, supplier)` takes a fourth argument, the import's supplier name. D comes from `export_row(job_values(job, name), …)`, so it carries the job's supplier as its name, and the domain compares the two for the NO_JOB marker. `job_values` in `services/exports.py` was made public (renamed from `_job_values`) for this reuse; behaviour unchanged.
- The unmatched marker is `Match` with a reason: `UNKNOWN_JOB` (no job, or the Job ID cell holds no text), `OTHER_SUPPLIER`, `NOT_IN_EXPORT`. Checked in that order. No message and no rule ID; Story 3.5 maps them to R6.
- `[ASSUMPTION]` One emptiness rule for every editable type: an empty cell, or a text cell that `normalize_text` makes None (only whitespace or invisible characters such as U+200B). So a blank weight, date or stop reason is None, not INVALID, and a blank *Stoppet* is false.
- An INVALID field gets `case = None` (`FieldComparison.invalid`), so the five `Case` values stay the FR-15a cases.
- A file weight is one canonical Decimal (`canonical_decimal`): no trailing zeros and no positive exponent, so 65.0 and 65 are both `Decimal("65")` and 64.50 is `Decimal("64.5")`. Below 1E-6 Python's `str()` still writes an exponent; such a weight is not realistic.
- `evaluate_pending_import` evaluates any existing import, not only a pending one; only an unknown id raises `UNKNOWN_IMPORT`. Four queries: import with supplier and export, cells, export rows, jobs (`IN` on the file's Job IDs).

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | BH, EC | Text of only invisible characters (e.g. U+200B) is empty for the comment but INVALID for date, weight, Stoppet and stop reason | medium | Confirmed by probe: `is_blank` strips only whitespace, `normalize_text` also drops invisible characters | patch: one emptiness rule for every editable type, with tests |
| 2 | BH | Weight writes keep the file's form (65.0 vs 65), so stored and history text can differ for one number | medium | `_file_decimal` returns the reader's Decimal as is; `DecimalText` and `canonical_to_text` store `str(value)`; tests compare with numeric `==` | patch: return one canonical decimal (no trailing zeros, no exponent), assert its text |
| 3 | BH | Stop reason and Stoppet «Ja» as a case-2 write, and an invisible-only comment, are untested at domain level | low | No such test rows | patch: add them |
| 4 | BH, EC | Two rows with the same Job ID both write | low | Real until R7; the frozen Never excludes row rules, and Story 3.5 rejects both rows (R7) before approval exists | reject |
| 5 | BH | Unmatched marker drops a non-text Job ID cell's value | low | The raw cells stay in the rows given to the evaluation; Story 3.5 decides what R6 shows | reject |
| 6 | BH | Supplier compared by name, not id | false | Both names are read from the current `supplier` table at evaluation time, so a rename changes both | reject |
| 7 | BH, EC | `evaluate_pending_import` also evaluates decided imports | low | No import can be decided before Epic 4; Epic 4 evaluates only pending imports and logs a snapshot (AD-3) | reject |
| 8 | BH | NFR-5 not timed here | low | Story 3.4 has the 500-row timing acceptance criterion | reject |
| 9 | BH | D is built from a whole export row, so its locked metadata keys describe the export | low | Only editable keys of D are compared; W10 (Story 3.6) compares F with E | reject |
| 10 | BH | Code Map signature is stale | low | Implementation Notes record the extra `supplier` argument; fixing it edits this spec | reject |
| 11 | EC | A comment from a NaN/Infinity number cell | false | The reader turns non-finite numbers into ERROR cells (Story 3.1), so a NUMBER cell is always finite | reject |
| 12 | EC | Job ID in another letter case is unknown | low | Job ID is a locked column; Story 3.5 decides R6 | reject |
| 13 | EC | Unparseable `ExportRow` text becomes E as a string | false | Export rows are written only by PTS from canonical values | reject |
| 14 | BH | Spec status vs sprint status | false | The workflow sets sprint `review` in step 5 | reject |
| 15 | VG | — | — | No verification gaps found | — |
