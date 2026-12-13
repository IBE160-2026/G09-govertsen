---
title: 'Story 9.2: Create and rename suppliers'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Only the seeded suppliers can be used (FR-4).

**Approach:** On Leverandører: a form for a new supplier, and *Endre navn* per supplier.

## Boundaries & Constraints

**Always:** Names are unique, on create and on rename. No delete.

`[ASSUMPTION]` Names are compared ignoring case; a name is one line of visible characters, at most 100.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain rule, services, pages, tests

## Review Triage Log

One reviewer, all fixed: two requests at once could store the same name twice or fail with a server error; names that differ only in spacing looked identical; lists sorted by case; no test of renaming a supplier with a file out.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
