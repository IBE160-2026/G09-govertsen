---
title: 'Story 5.1: List jobs grouped by area and room'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-5-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Jobber is a placeholder.

**Approach:** One table of all jobs, grouped by area and room, sorted by due date, filtered by supplier, room and area (FR-23).

## Boundaries & Constraints

**Always:** Grouping, sorting and filtering are pure domain functions. Filters are query parameters. Works without JavaScript; the script only collapses groups and makes a row click open the job.

**Never:** No flags (5.2), search or flag filters (6.3, 6.4).

## I/O & Edge-Case Matrix

| Scenario | Expected |
|----------|----------|
| Jobs in several rooms | Groups by area then room, «Uten område» last, due date order |
| Filter | Only matching jobs; survives reload |
| Filter without result | «Ingen jobber passer filteret» and a link that clears |
| No jobs | A short text and «Ny jobb» |
| Unknown filter value | No jobs match |

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain grouping, service read, page, script, tests

## Review Triage Log

One reviewer, who measured the page in headless Edge. All six findings fixed: group row style, focus under the sticky header, heading scope, two primary buttons, weak tests, modified clicks.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
