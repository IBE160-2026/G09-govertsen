---
title: 'Story 7.1: Record a manual update'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** What a supplier says by phone cannot be recorded (FR-28).

**Approach:** *Manuell oppdatering* on a job: a form with the supplier-reported fields, checked with the rules of an imported row.

## Boundaries & Constraints

**Always:** A change that breaks R1, R2, R5, R8 or R9 is refused with rule ID and text. Each changed field gives a history entry. *Stoppet* Nei clears the reason and keeps the comment (FR-30). Only fields that differ are written.

`[ASSUMPTION]` Only open jobs can be updated by hand. When the job has changed since the form was opened, nothing is saved. The weight may be typed with a comma.

**Never:** W12 and W15 are Story 7.2.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Rules, use case, form, tests

## Review Triage Log

One reviewer, all fixed: a manual change under a pending import could leave a stopped job without its comment (R2 is now also checked on the job as it would become); a very large imported weight blocked every update; an ignored stop reason was silent; fields not sent were cleared.

Until Story 7.3, a value changed both by hand and in a returned file keeps the PTS value without being shown.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
