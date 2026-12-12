---
title: 'Story 1.4: Register a new drawing revision'
type: 'feature'
created: '2026-12-12'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: '9968cbdefc5d088808647234f1dadf5366d01d80'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** When a drawing gets a new revision, the planner cannot record it, so the supplier is never told.

**Approach:** Add a «Ny revisjon» action on the job detail page that opens a form. Saving a different revision changes the current revision, sets the new-revision mark and clears the revision mismatch flag in one transaction; saving the same revision changes nothing. The planner returns to the job with a status message saying which happened.

## Boundaries & Constraints

**Always:** AD-1, AD-2 (one use case, one transaction; GET never writes), AD-6, AD-7 (the mark and the mismatch flag are the only stored flags; one domain function decides them), AD-8, AD-11; Norwegian screen text; FR-3 consequences.

**Never:** Revision history or a stored previous revision (PRD §7.2); a job history entry for the change (§7.2); touching stage dates or any other field; showing flags (Story 5.2); recalculating pending imports (no imports exist until Epic 3); JavaScript dialogs.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| NEW_REV | Job rev B, mark off, flag on; save «C» | Revision C, mark on, flag off, stage dates and all other fields unchanged; redirect to job with «Revisjon C er registrert. Jobben merkes for ny leverandørfil.» | N/A |
| SAME_REV | Job rev B, mark off; save «B» or « B » | Nothing changes, mark stays off; redirect to job with «Revisjonen er uendret (B).» | N/A |
| SAME_REV_MARKED | Job rev C with mark on; save «C» | Mark stays on, nothing changes | N/A |
| EMPTY | Save empty or only spaces | Form again with «Revisjon må fylles ut.» next to the field; nothing saved | 200 re-render, as «Ny jobb» |
| FORM | GET the form | One main heading naming the job; current revision shown as text; empty required field «Ny revisjon»; «Lagre revisjon» and «Avbryt» (back to the job) | N/A |
| UNKNOWN | Form or save for `/jobber/PTS-9999/ny-revisjon` | «Siden finnes ikke» | 404 |
| ACTION | Job detail page | A «Ny revisjon» button that opens the form | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/` -- add a pure function, e.g. `register_revision(current_revision, raw_new) -> result` that normalises with `normalize_text`, returns an error code when empty, and decides changed or unchanged. The mismatch-flag rule lives in one domain function (AD-7) that later import approval will also call; this story adds only the "new revision registered → cleared" case.
- `src/pts/services/jobs.py` -- add `register_new_revision(session, job_id, raw, user)` in one `session.begin()`; returns whether it changed; raises `AppError` for an unknown job or invalid input. Stage dates must not be read or written.
- `src/pts/web/app.py` -- GET and POST `/jobber/{job_id}/ny-revisjon`, declared before the generic `/jobber/{job_id}` route if needed; POST redirects (303) to the job with a query flag that selects the status text, like `?opprettet=1` in Story 1.3.
- `src/pts/web/templates/job_detail.html` -- add the «Ny revisjon» button (`.button`, in `.actions`) near the heading.
- `src/pts/web/templates/` -- new `job_revision.html`, built like `job_new.html` (alert, field error, `.form`).
- `src/pts/web/texts.py` -- texts for the form and the two status messages.
- `tests/` -- domain, service and web tests.

## Tasks & Acceptance

**Execution:**
- [x] domain function for registering a revision and its decision -- FR-3, AD-7
- [x] service `register_new_revision` -- AD-2
- [x] web routes, form template, button on the job page, texts -- AD-8, AD-11
- [x] tests: one per matrix row, plus a test that all six stage dates and every other field are unchanged after NEW_REV, and that no history entry is written

**Acceptance Criteria:**
- Given the form, when used by keyboard only, then the field has a label, the error is next to it, focus goes to the field with the error, and «Avbryt» returns to the job.

## Design Notes

- Revisions are compared exactly after trimming spaces; «b» and «B» count as different. The same comparison must be reused by W8 in Epic 3, so it lives in one domain function.
- The mark is not visible as a flag until Story 5.2; the status message tells the planner what happened.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Open a job, click «Ny revisjon», save a new letter, and check the heading and message; save the same letter and check the unchanged message.

## Implementation Notes

- Domain: `src/pts/domain/revisions.py` holds `same_revision` (exact after trimming, for W8 too), `register_revision`, and the AD-7 flag rule `mismatch_flag_decision(event) -> FlagDecision` (SET/CLEARED/LEFT) with `apply_flag_decision`. Only `NEW_REVISION_REGISTERED` exists; approval adds its event in Epic 4.
- Service: `register_new_revision` selects only `revision`, `revision_mismatch_flag` and `new_revision_mark`, and writes what the domain decides for all three with one `UPDATE`, so no other column is read or written. `user` is accepted but not stored (no history, §7.2). Unknown job is checked before input, so an empty save for an unknown job is 404.
- Web: the redirect carries `?revisjon=ny|uendret&rev=<saved revision>`; the message is shown only when `rev` equals the current revision (review #2). `.form > p { margin: 0; }` added for the current-revision line.

## Spec Change Log

- EMPTY row: status 400 changed to 200 re-render, so the form behaves like «Ny jobb» (Story 1.2). Spec error found when checking the implementation; no intent change.

## Review Triage Log

Review 2026-12-12, three layers on the diff since `9968cbd`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG).

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | BH | spec matrix | The EMPTY row inside the frozen block was changed from 400 to 200 | high | bad_spec | The 400 was an error when the spec was written; «Ny jobb» re-renders with 200. Kept at 200 and named in the pull request for the project owner. |
| 2 | BH, EC | `web/app.py` `_detail_status` | A reload or bookmark of `?revisjon=ny` claims a revision was registered | medium | patch | The message is built from the current revision; the saved revision now travels in the URL and must match. |
| 3 | BH | `domain/revisions.py`, `services/jobs.py` | The new-revision mark is decided in the service, not the domain (AD-7) | low | patch | `new_revision_mark=True` chosen from `result.changed` in the service. |
| 4 | BH | templates | Button and form texts typed into templates (AD-8) | low | patch | «Ny revisjon» also exists as a constant. |
| 5 | BH | `job_detail.html` | Status message comes after the action button | low | patch | Reading order for keyboard and screen-reader users. |
| 6 | BH | `web/app.py` `_revision_page` | Error text uses «Revisjon» while the label is «Ny revisjon» | low | patch | Intentional; a comment keeps it from being «fixed». |
| 7 | VG | `tests/services` | No test that a padded new revision is stored trimmed | medium | patch | All service and web new-revision inputs were already trimmed. |
| 8 | EC | `tests/services` | SAME_REV_MARKED asserts only the mark | low | patch | The same-revision test compares the full row. |
| 9 | BH, VG | `sprint-status.yaml` | Story status `in-progress` while the spec is `in-review` | false | reject | Step 5 sets `review`, as in earlier stories. |
| 10 | BH | `domain/revisions.py` | The unknown-event `ValueError` branch is untested | low | reject | Unreachable with one event; Epic 4 adds the second event and its test. |
| 11 | BH | spec | No record that checks were run | low | reject | Verification results go into the pull request and PROJECT-LOG. |
| 12 | EC | `services/jobs.py` | Two concurrent saves compare a stale revision | low | reject | One planner; SQLite serialises writes; both saves would store the same intent. |
| 13 | EC | `domain/revisions.py` | Invisible characters or unbounded length | low | defer | Text length and allowed characters are already deferred to Epic 2. |
| 14 | EC | `web/app.py` | The job disappearing between two reads gives 404 | false | reject | Jobs are never deleted (PRD §7.2). |
