---
title: 'Story 6.4: Search the job list'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A job cannot be searched for (FR-34).

**Approach:** A search field on Jobber that matches part of the Job ID, drawing number, room or comment, ignoring case, together with the filters.

## Boundaries & Constraints

**Always:** A pure domain rule with `casefold`; a query parameter; *Nullstill* clears search and filters. The counts follow the search.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain rule, field, tests

## Review Triage Log

One reviewer: no functional defect; two weak tests tightened, and a search of spaces only no longer counts as a filter.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
