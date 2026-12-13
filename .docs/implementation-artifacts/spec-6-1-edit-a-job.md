---
title: 'Story 6.1: Edit a job'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A registered job cannot be corrected.

**Approach:** A *Rediger* form on the job for room, area, drawing number, supplier and due date, with the rules of «Ny jobb» (FR-2).

## Boundaries & Constraints

**Always:** Only those five fields are written. No history entry. Invalid input is shown in the form and nothing is stored.

**Never:** No change of revision or supplier-reported fields.

## I/O & Edge-Case Matrix

| Scenario | Expected |
|----------|----------|
| Valid change | Stored, 303 to the job with a status |
| Invalid or missing value | Form with errors, nothing stored |
| Supplier changed while in a pending import | The row fails R6 |
| Unknown job | 404 |

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain validation, service, routes, form, tests

## Review Triage Log

One reviewer: no defect in the change. Added a test of the prefilled form. Deferred: a job moved to another supplier and back can lose a value from the old file without notice (needs conflict fields, Epic 7).

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
