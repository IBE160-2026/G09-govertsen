---
title: 'Story 5.3: Load and reset seed data'
type: 'feature'
created: '2026-12-13'
status: 'in-review'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-5-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** The seed data has no delivered job and not every stage and flag (FR-26).

**Approach:** Add fictional jobs after the seeded exports, so the committed example files keep their results. Document the expected FR-33 figures and the demo date.

## Boundaries & Constraints

**Always:** Fixed IDs; fictional data; `valid.xlsx` and the other example files unchanged byte for byte.

**Never:** No new commands.

`[ASSUMPTION]` Delivery dates, the mismatch flag and the stage dates are written directly by the seed, as the earlier seed values are, so seeded delivered jobs have no history entry.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Seed jobs, tests, testdata and README notes

## Review Triage Log

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
