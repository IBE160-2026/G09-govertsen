---
title: 'Story 8.2: Create the jobs from the preview'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** The previewed jobs cannot be created (FR-31).

**Approach:** A button on the preview creates every row that is not skipped, in one transaction, and says how many were created and skipped.

## Boundaries & Constraints

**Always:** All or nothing. Every row is checked again on the server. Nothing is kept between preview and confirmation on the server: the preview page carries the rows.

`[ASSUMPTION]` When the number of jobs with a previewed drawing number has changed since the preview, nothing is created; this also stops a second submit of the same preview.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Service, button, tests

## Review Triage Log

One reviewer: no defect in all-or-nothing or the round trip; fixed a double click that reported "nothing created" after creating, and two weak tests.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
