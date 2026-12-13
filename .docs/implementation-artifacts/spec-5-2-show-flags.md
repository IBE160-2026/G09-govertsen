---
title: 'Story 5.2: Show flags'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-5-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** The list and job detail do not show what needs action.

**Approach:** One pure domain function computes the FR-24 flags from job data and today's date; the list and the detail show them as text labels.

## Boundaries & Constraints

**Always:** Only the two marks are stored (AD-7). Every flag has a text label. The comment is not a flag.

**Never:** No flag filters or counts (6.3).

## I/O & Edge-Case Matrix

The FR-24 consequences, one test each, with a fixed date.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain function, list column, detail heading, tests

## Review Triage Log

One reviewer: a closed job could show «Forsinket», against the PRD glossary (fixed); two weak tests (fixed). Left for the owner: a delivered job with an empty inspection date can show «Klar for kontroll», since neither FR-24 nor the glossary excludes closed jobs.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
