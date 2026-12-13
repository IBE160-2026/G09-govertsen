---
title: 'Story 6.2: Register delivery'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A job that has arrived cannot be closed (FR-29a).

**Approach:** *Registrer levert* on an open job opens a dialog with today suggested and the stages without a date named; confirming closes the job with a history entry. Closed jobs' rows are shown for themselves in the change view.

## Boundaries & Constraints

**Always:** One transaction writes the job and its history entry (source delivery). No future date. A closed job cannot be delivered again. Delivered jobs show their date in the list and detail.

**Never:** No manual close or reopen (Extension).

## I/O & Edge-Case Matrix

| Scenario | Expected |
|----------|----------|
| Today or an earlier date | Closed, history with user and time |
| Future, empty or unreadable date | Refused, job unchanged |
| Already closed or unknown job | Refused |
| Returned file with a closed job | Row listed as closed, not applied, also when approved |
| Next supplier file | The job is not in it |

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain check, service, dialog, change view, list and detail, tests

## Review Triage Log

One reviewer, all five fixed: a delivered job showed an active stage and «Klar for kontroll»; it could get a new revision (`[ASSUMPTION]`: refused); a rejected row of a closed job had no closed note; a misleading «all have changes» text; the missing stages were not announced.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
