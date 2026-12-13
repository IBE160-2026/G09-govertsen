---
title: 'Story 6.3: Filter by what needs action'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** The planner cannot pick out the jobs that need action (FR-25).

**Approach:** A flag filter (stopped, ready for inspection, delayed, new revision or mismatch) with a count on each choice, and *Vis lukkede jobber*, off by default.

## Boundaries & Constraints

**Always:** One flag filter at a time; combines with supplier, room and area; *Nullstill* clears all. Counts follow the other filters.

**Never:** No search (6.4).

`[ASSUMPTION]` The counts are of the jobs that match the other filters.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain filter and counts, page, tests

## Review Triage Log

One reviewer, all four fixed: the empty text when every job is closed, choices with only hidden jobs, and two test gaps.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
