---
title: 'Story 7.4: Allow several pending imports'
type: 'feature'
created: '2026-12-14'
status: 'in-review'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A second file of a supplier is refused, and so is a file from an earlier export (FR-19).

**Approach:** Remove both restrictions; an earlier export gives W9; the pending list shows unresolved conflicts.

## Boundaries & Constraints

**Always:** F5 still rejects a file from an export with an approved import, at upload and at approval. The views are computed from current data (FR-20).

`[ASSUMPTION]` A field PTS changed without a history entry is reported as W15 «endret i PTS etter eksporten». The old one-pending index is dropped from an existing database at startup.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Rules, upload, list, example files, tests

## Review Triage Log

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
