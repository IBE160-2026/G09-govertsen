---
title: 'Story 4.1: Apply an approved import safely'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-4-context.md']
baseline_commit: '1f42c91e0b531f9aad738191a39a5b9ef3f72595'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A pending import can be read but never applied, so no returned file changes any job.

**Approach:**
- One approval use case applies exactly the write list of the evaluation in one transaction, with history, the mismatch flag and a stored log entry with its snapshot (FR-18, FR-22, FR-24).
- It applies nothing when anything has changed since the view was shown.
- No screen: the buttons come in Story 4.2.

## Boundaries & Constraints

**Always:**
- Order inside one write transaction: still pending, evaluate, F5, fingerprint, snapshot, write jobs, flags and history, set state. The write lock is taken before anything is read, so two approvals cannot both pass.
- The fingerprint covers the write list, rejected rows, warnings with their values, ignored stop reasons and closed rows.
- One history entry per written field: source `import`, import id, configured user, time, old and new as canonical text.
- Rows of closed jobs write nothing and leave the flag.
- Mismatch flag per applied row: set when the reported revision differs from the current one, cleared when equal, left for an empty cell, a rejected row or a closed job.
- The snapshot holds everything the change view shows, plus job labels and the revision each row reported, and is never changed.
- An import whose rows are all rejected or unchanged can still be approved.

**Never:**
- No buttons, dialog, rejection or log screen (Stories 4.2 to 4.4).
- No change to an existing table's columns, so no `pts-reset` is needed.
- The new-revision mark is not touched.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| APPROVE | `valid.xlsx` pending | Exactly its writes on the jobs, one history entry each, state Approved, one log entry with counts and snapshot | N/A |
| REJECTED_ROWS | `invalid-weight.xlsx` | Only the accepted row is applied | N/A |
| STOPPED_NEI | Row sets *Stoppet* to *Nei* | Reason cleared, comment kept | N/A |
| FLAG | `revision-mismatch.xlsx`; a row with the current revision; an empty cell; a closed job | Set; cleared; left; left | N/A |
| CHANGED | A job changed after the view was shown | Nothing applied | Refused as changed |
| NEWER_EXPORT | A newer export exists | Nothing applied | Refused with F5 |
| DECIDED | Approving again, or an unknown id | Nothing applied | Refused |
| FAILURE | A write fails half way | No job, history, log or state change | The error is raised |
| REUSED | `reused-export.xlsx` after approving an import of that export | Upload rejected | F5 |

</frozen-after-approval>

## Code Map

- `src/pts/services/imports.py` -- `evaluate_pending_import`, `get_change_view` (add the fingerprint), `_latest_export_id`, `_has_approved_import`; add `approve_import`.
- `src/pts/services/sequences.py` -- the «UPDATE first takes the write lock» pattern.
- `src/pts/domain/file_checks.py` `check_export` -- F5, reused.
- `src/pts/domain/revisions.py` -- `FlagDecision`, `mismatch_flag_decision`; add the approved-row event.
- `src/pts/domain/comparison.py` -- closed rows write nothing; `is_open` in `domain/jobs.py` if present, else add it there.
- `src/pts/domain/change_view.py` -- the structure the snapshot stores; new `domain/approval.py` for fingerprint and snapshot.
- `src/pts/db/tables.py` -- new `ImportLog` table; `PendingImport.state`, `HistoryEntry`.
- `src/pts/domain/fields.py` `canonical_to_text` -- history values.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/` -- fingerprint, flag decision, closed rows, snapshot -- AD-4, FR-24
- [x] `src/pts/db/tables.py` -- the log table -- FR-21
- [x] `src/pts/services/imports.py` -- `approve_import` with one shared write of job and history -- FR-18, AD-2
- [x] `tests/` -- every matrix row, one test per flag case, two approvals at once

**Acceptance Criteria:**
- Given an approved import, when job data is compared with before, then the differences equal the write list exactly, apart from the mismatch flag.

## Implementation Notes

- Built in the main session; the three review subagents run in step 4.
- `change_job` in `services/jobs.py` is the one write of job values with history.
- The write lock is taken by an UPDATE that sets the state to what it is, before anything is read.
- New table `import_log` is created at start, so no `pts-reset` is needed.
- The closed-job rule is in the evaluation, so view and approval agree; the note in the view comes with delivery.

## Spec Change Log

## Review Triage Log

BH = blind hunter, EC = edge case hunter, VG = verification gap.

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | BH, EC | A revision cell that is no text reports nothing, so the flag is left while W8 warns | medium | FR-24 leaves the flag only for an empty cell | patch |
| 2 | BH | The snapshot has no counts | low | AD-3 lists them | patch |
| 3 | BH | Nothing shows the snapshot can be turned back into the view | low | The reader is Story 4.4 | defer |
| 4 | BH, VG | Snapshot warnings, ignored reasons, closed rows and several log columns are unasserted | medium | Dropping them passed all tests; the log is append-only | patch: tests |
| 5 | BH | Approval of an import with only rejected rows is untested | low | Named in the spec | patch: test |
| 6 | BH, VG | The new domain rules have no domain tests; parts of the fingerprint are unpinned | medium | Removing `closed`, rejections or ignored reasons passed all tests | patch: tests |
| 7 | BH, EC | A locked database gives a raw error | low | Single local user; Story 4.2 needs one «nothing was applied» message for any failure | defer |
| 8 | BH | `FileRejected` is documented as an upload refusal only | low | Approval raises it for F5 | patch: docstring |
| 9 | BH, EC | A closed job's row shows and counts as unchanged | low | Closing does not exist until Story 6.2 | defer |
| 10 | BH, EC | Rejected rows of existing jobs get no labels | low | Labels came from matched rows only | patch |
| 11 | BH | The flag decision does not use `RevisionEvent` | low | Naming only | reject; docstring corrected |
| 12 | BH | Comments about PENDING and one function per transaction are out of date | low | True | patch |
| 13 | EC | An approval committing during an upload of the same export can leave a pending import that F5 refuses | low | Needs both within milliseconds by one local user; nothing can be applied, and rejection (4.3) clears it | reject |
| 14 | VG | A job closed by hand is untested | medium | Only `delivered_date` was set | patch: test |
| 15 | VG | No approval test has an unmatched row | medium | Such a mistake would block those imports | patch: test |

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings
