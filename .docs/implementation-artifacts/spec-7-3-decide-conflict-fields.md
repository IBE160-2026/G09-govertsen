---
title: 'Story 7.3: Decide conflict fields'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A field changed both in PTS and in the file stops the import (FR-15b).

**Approach:** *Use file value* or *Keep PTS value* per conflict field, stored until approval and kept in the import log.

## Boundaries & Constraints

**Always:** No choice is preselected and Approve is blocked while one is missing. A choice counts only while the PTS values it was made on are unchanged. Only *Use file value* writes. *Stoppet*, reason and comment are one decision.

`[ASSUMPTION]` Choices are saved with one button, before approval. For the joint decision, *Use file value* keeps a value the supplier did not touch, unless that would break R2 or FR-30.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Table, evaluation, view, log, tests

## Review Triage Log

One reviewer, all fixed: approval did not see unsaved radio changes; more than 500 decisions could not be saved; the joint decision could undo a hand change the supplier never touched; missing tests. The frozen assumption about the joint decision was narrowed with the second fix.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
