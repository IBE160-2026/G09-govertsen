---
title: 'Story 3.5: Reject invalid rows'
type: 'feature'
created: '2026-12-13'
status: 'in-progress'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: '2a776a3c6749498ee098c89cd06bf8e889833bc9'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The change view shows no rejected rows. A bad value is silently left out, and rows that cannot be matched to a job disappear from the view.

**Approach:**
- The domain evaluation gives every row the list of rules it breaks (R1, R2, R5, R6, R7, R8, R9). A rejected row has no writes (FR-13, AD-14).
- The change view lists the rejected rows with Job ID, rule ID and a Norwegian message.
- Six example files in `testdata/` show the rules (FR-27a).

## Boundaries & Constraints

**Always:**
- Rules live in `pts/domain` and return codes with values. Norwegian texts live only in `pts/web` (AD-1, AD-8).
- All broken rules of a row are listed. R1, R2, R5, R8 and R9 are checked on every file row, also a row that fails R6 or R7.
- A rejected row writes nothing, and its job counts neither as changed nor as unchanged. The summary counts rejected rows.
- R1: *Stoppet* or the stop reason has a value with no mapping, also when *Stoppet* is *Nei*.
- R2: *Stoppet* is *Ja* and the reason is empty, or *Annet* with an empty comment. An invalid reason gives R1 only.
- R5: a stage date or the expected date is not a valid date (AD-13, years 2000–2099).
- R6: unknown Job ID, no Job ID, another supplier's job, or a job not in the export.
- R7: a Job ID in more than one row rejects all of them.
- R8: a weight that is not empty and not a number cell greater than 0.
- R9 (owner decision 2026-12-13): a comment over 1000 characters, with control characters other than tab and line break, or not text or a number.
- A row without a readable Job ID, or with R7, also shows its Excel row number.

**Never:**
- No warnings (W8, W10, W11), no FR-30 effect (Story 3.6). No closed-job note (Story 6.2 onwards).
- No approve or reject buttons, no change to job data, nothing stored about results (AD-3).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| R1_R2 | `invalid-stopped.xlsx` | Unknown *Stoppet* gives R1; *Ja* without reason gives R2 | N/A |
| R5 | `invalid-date.xlsx` | The non-date row rejected; the valid text date is a change | N/A |
| R8 | `invalid-weight.xlsx` | Text, zero and negative rejected; one decimal is a change | N/A |
| R9 | `invalid-comment.xlsx` | The too long comment rejects its row; the valid comment is a change | N/A |
| R6 | `unknown-job.xlsx` | The row rejected, with its Job ID | N/A |
| R7 | `duplicate-job-id.xlsx` | Both rows rejected; the job is in no other section | N/A |
| SEVERAL | A row with a bad date and a bad weight | R5 and R8 both listed | N/A |
| SUPPLIER_MOVED | Job's supplier changed after upload | Its row shows R6 on the next view | N/A |
| NOT_EXPORTED | A supplier's job created after the export | R6 | N/A |
| VALID | `valid.xlsx` | 0 rejected rows, view as before | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/comparison.py` -- `evaluate_import`, `_evaluate_row`, `RowEvaluation`, `Match`, `row_job_id`. Add the rule results here; `normalize_file_cell` already returns `INVALID`. Zero and negative weights are valid decimals there, so R8 must check > 0.
- `src/pts/domain/change_view.py` -- fill `rejected`; leave rejected rows out of `changed` and `unchanged`.
- `src/pts/web/app.py` `_change_view_page` -- `rejected` is `str(item)` today.
- `src/pts/web/texts.py` -- change view texts; add one message per rule code.
- `src/pts/web/templates/change_view.html` -- `#rejected` section; use the `danger` token and a text tag with the rule ID.
- `src/pts/services/imports.py` `evaluate_pending_import` -- already loads E, D and supplier.
- `testdata/build_examples.py`, `testdata/README.md`, `tests/test_testdata.py` -- pattern for new example files.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/` -- add the row rules to the evaluation and the change view -- FR-13
- [x] `src/pts/web/` -- add messages and show the rejected rows -- NFR-6
- [x] `testdata/` -- add the six example files and document each row's result -- FR-27a
- [x] `tests/` -- domain tests for every matrix row, both text date formats, R5 on the expected date, formula and number-as-text weight; web and example-file tests

**Acceptance Criteria:**
- Given any example file, when its change view is opened, then job data is unchanged.
- Given a rejected row, when shown, then it names Job ID, rule ID and a Norwegian message.

## Implementation Notes

- Built in the main session, not by an implementation subagent; the three review subagents run in step 4.
- New module `domain/row_rules.py` holds the rule codes and the value rules; R6 and R7 are decided in `comparison.py`, which knows the jobs and the other rows.
- A rejected matched row keeps its field comparisons but has no writes.
- R1, R2, R5, R8 and R9 read the canonical values of `normalize_file_cell`, so the rules and the write list cannot disagree.
- Three tests from Stories 3.3 and 3.4 described the behaviour before row rules and were updated.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- After `uv run pts-reset`, upload each new file and compare with `testdata/README.md`.
