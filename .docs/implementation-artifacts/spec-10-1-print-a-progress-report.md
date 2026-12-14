---
title: 'Story 10.1: Print a progress report'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Progress cannot be printed for a meeting (FR-35).

**Approach:** *Rapport*: date, the main figures and stages, and a table per area and per room; limitable to an area or room; print leaves out navigation and buttons.

## Boundaries & Constraints

**Always:** The same counting as Oversikt (FR-33). Printed in the light colours whatever the theme.

`[ASSUMPTION]` "The figures of FR-33" means the three main figures and the six stages, not the action counts or pending imports.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Figures, page, print style, tests

## Review Triage Log

One reviewer who printed the report to PDF, all four fixed: main figures and stages were one confusing table; a long unbroken name cut off columns; the selection line doubled a word; a choice could give an empty report.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
