---
title: 'Story 10.2: Choose theme and text size'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** The display cannot be adjusted (FR-32).

**Approach:** *Visningsvalg* with light (default) or dark theme and small, normal (default) or large text.

## Boundaries & Constraints

**Always:** The choice survives a browser restart and changes no job data and no supplier file. The dark theme passes a contrast check.

The architecture leaves the storage to this story: two cookies in the browser, set by a form, read by the server. No script and no database. `[ASSUMPTION]` The choice is per browser.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Page, cookies, dark colours, sizes, tests

## Review Triage Log

One reviewer, all four fixed: visited links looked like unvisited; the cookie was withheld when PTS was opened from another site; browsers keep a cookie at most 400 days (recorded as the limit: the choice must then be saved again); untested colour pairs.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
