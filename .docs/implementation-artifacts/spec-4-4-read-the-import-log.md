---
title: 'Story 4.4: Read the import log'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-4-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Decisions are stored but cannot be read.

**Approach:** *Importlogg* lists the decided imports, newest first; an entry shows the change view rebuilt from its snapshot only, with the same template and filter, and the revision each row reported (FR-21, FR-16, AD-3).

## Boundaries & Constraints

**Always:** Each row of the list: time, file, Export ID, supplier, user, result, counts. An entry reads only its log row, so later job changes do not change it. No way to edit or delete. No entries: a short text.

**Never:** No search or filtering of the list.

## I/O & Edge-Case Matrix

| Scenario | Expected |
|----------|----------|
| Decided imports | Listed newest first |
| Job changed afterwards | Entry unchanged |
| None | A short text |
| Unknown entry | 404 |

</frozen-after-approval>

## Tasks & Acceptance

- [x] Rebuild the view from the snapshot, with a round-trip test over the example files
- [x] Services, routes, templates, texts, tests

## Review Triage Log

One reviewer: a date-typed revision cell would have shown as internal text (fixed: the cell is kept in the snapshot); a rejected entry now says it shows what approval would have changed; order, counts, the revision table and the script tag are now tested or fixed.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
