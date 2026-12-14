---
title: 'Story 9.1: Close and reopen a job'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A cancelled job stays open, and a closed job cannot be opened again (FR-29b).

**Approach:** *Lukk jobb* on an open job and *Gjenåpne jobb* on a closed one, each confirmed in a dialog.

## Boundaries & Constraints

**Always:** Each writes one history entry with who and when, in the same transaction (AD-15). Reopening keeps the stage dates and clears the delivered date. A job closed by hand leaves supplier files and progress.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Services, buttons, tests

## Review Triage Log

One reviewer, all fixed: a close arriving during a delivery or a new revision was overwritten (reproduced); the reopen dialog spoke of a delivered date for a job closed by hand; test gaps.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
