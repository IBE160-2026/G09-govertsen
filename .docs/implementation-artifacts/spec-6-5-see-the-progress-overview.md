---
title: 'Story 6.5: See the progress overview'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** There is no view of how far production has come (FR-33).

**Approach:** Oversikt, the new start page: three rings (welded, surface treated, delivered), action cards with counts, and progress per stage and per room.

## Boundaries & Constraints

**Always:** Counts open and delivered jobs, not jobs closed by hand. Shares are whole percentages rounded half up. Every ring and bar has its numbers as text. Pure domain figures; no inline styles (content security policy). With no counted job: a short text and «Ny jobb».

The success link after a decision goes to Oversikt (Story 4.2 acceptance).

</frozen-after-approval>

## Tasks & Acceptance

- [x] Domain figures, page, start page, tests

## Review Triage Log

One reviewer with screenshots from headless Edge: layout holds at 1920 px and 200 %. Fixed: bars collapsing in narrow windows, room figures that read as jobs, the empty text when every job is closed by hand, test gaps.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
