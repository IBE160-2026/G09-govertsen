---
title: 'Story 7.2: Warnings for order, missing jobs and later changes'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Risks in a returned file, and changes made since its export, are not shown (FR-14b).

**Approach:** W12 to W15 in the evaluation, shown in the change view; W12 also after a manual update.

## Boundaries & Constraints

**Always:** Warnings come from the domain's evaluation and are part of the fingerprint and the log snapshot. An import with a conflict field cannot be approved until Story 7.3.

`[ASSUMPTION]` W14/W15 take their cause from the latest history entry of the field. W12 is given per stage, and not for rejected or closed rows. A job that moved to another supplier gives no W13.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Rules, evaluation, view, example files, tests

## Review Triage Log

One reviewer, all fixed: an R2 rejection could hide a conflict in *Stoppet*, reason or comment; the conflict refusal gave an error page; a conflicting empty cell was also called removed; W14 and the choice between W14 and W15 had no test.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
