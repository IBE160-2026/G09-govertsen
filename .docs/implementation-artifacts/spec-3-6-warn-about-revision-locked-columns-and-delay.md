---
title: 'Story 3.6: Warn about revision, locked columns and delay'
type: 'feature'
created: '2026-12-13'
status: 'in-progress'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: 'b134ee3d1544cf0af8a9de8b4966e45296b1ee20'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The change view warns about nothing. An outdated drawing revision, a changed locked cell or a late delivery date passes unnoticed, and a stop reason sent with *Stoppet* = *Nei* is not handled.

**Approach:**
- The domain evaluation gives each row its warnings (W8, W10, W11) and applies FR-30 to the write list (AD-14).
- The change view lists the warnings with their values, counts them, and shows them with their job's changes.
- Three example files in `testdata/` show the warnings (FR-27a).

## Boundaries & Constraints

**Always:**
- Rules live in `pts/domain` and return codes with values. Norwegian texts live only in `pts/web` (AD-1, AD-8).
- Warnings are checked on every row whose job can be compared, also a rejected row. A row failing R6 has none.
- W8: the file's revision differs from the job's current revision (`same_revision`); an empty cell differs. Recomputed on every view.
- W10: a locked cell differs from its exported value, one warning per column. Locked values are never written.
- W11: the file's expected delivery date is later than the job's current due date.
- FR-30: with *Stoppet* = *Nei* the file's stop reason is ignored and the job's stop reason is cleared by the write list. A note says the file's reason was ignored. The comment is kept.
- The note has no rule ID, is shown under the warnings and is not counted as a warning.
- The summary counts warning results. Warnings are never collapsed. *Endret* and *Advarsler* both show a job's warnings with its changes.
- The revision each row reported stays as stored (FR-16).

**Never:**
- No W9 or W12–W15, no conflict fields, no closed-job note.
- No approve or reject buttons, no change to job data, nothing stored about results.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| W8 | `revision-mismatch.xlsx` (Beta) | `PTS-0008`: W8 names file revision B and current C | N/A |
| W10 | `locked-field-changed.xlsx` | Due date and room of one job each warn with both values; neither is written | N/A |
| W11 | `delay.xlsx` | W11 names the expected date and the due date | N/A |
| REVISED_LATER | Revision registered after upload | W8 appears on the next view; the stored cell is unchanged | N/A |
| FR30_REASON | Reason given, *Stoppet* *Nei*, job not stopped | No write of the reason; note shown | N/A |
| FR30_CLEAR | Job stopped in PTS, file says *Nei* and keeps the reason | Writes *Stoppet* *Nei* and clears the reason; note shown | N/A |
| REJECTED | Rejected row with a changed revision | Listed as rejected and warned | N/A |
| REUSED | `reused-export.xlsx` | Accepted, with W8 on `PTS-0008` | N/A |
| NONE | `valid.xlsx` | 0 warnings, view as before | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/comparison.py` -- `_evaluate_row`, `RowEvaluation`; `export_values` and `jobs` already hold the locked values. Add warnings and FR-30 before the write list is built.
- `src/pts/domain/row_rules.py` -- pattern (`RuleResult`); put warnings in a sibling module.
- `src/pts/domain/revisions.py` `same_revision`; `fields.py` `FILE_FIELDS`, `FileColumn.LOCKED`, `normalize_date`.
- `src/pts/domain/change_view.py` -- `warnings` is an empty tuple today.
- `src/pts/web/app.py` (`FILTER_SECTIONS`, `_change_view_page`), `texts.py`, `display.py` (`show_cell`, `show_file_text`), `templates/change_view.html` (`warning` tokens).
- `testdata/build_examples.py`, `README.md`, `tests/test_testdata.py` -- `locked-field-changed` needs to write locked cells.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/` -- warnings, FR-30 and the change-view structure -- FR-14a, FR-30
- [x] `src/pts/web/` -- messages, warnings section, filters -- NFR-6
- [x] `testdata/` -- three example files, README, the W8 of `reused-export.xlsx` -- FR-27a
- [x] `tests/` -- every matrix row, a test per message, filters

**Acceptance Criteria:**
- Given any example file, when its change view is opened, then job data is unchanged.
- Given a row with warnings, when shown, then each names rule ID, Job ID and the values.

## Implementation Notes

- Built in the main session; the three review subagents run in step 4.
- New module `domain/warnings.py`. Locked cells are compared without the input rules, so an unchanged cell never warns.
- W10 compares export date, room, drawing number, revision, revision note, supplier and due date. The Export ID is F3's and the Job ID matched the row.
- FR-30 replaces the file's stop reason with empty before the FR-15a cases; a write of *Stoppet* = *Nei* also clears a reason changed after the export.
- FR-16 needs no new storage: the revision each row reported is in the stored raw cells.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- After `uv run pts-reset`, upload each new file and compare with `testdata/README.md`.
