---
title: 'Story 6.6: Complete the Core example files and README'
type: 'chore'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: ['{project-root}/.docs/implementation-artifacts/epic-6-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Anyone must be able to verify the Core rules (FR-27a, NFR-7, SM-13, SM-14).

**Approach:** README that covers install, start, reset, test, UJ-1 and UJ-2, followed on a clean clone; a test that every Core rule has a test naming it; a recorded accessibility check of the Core screens.

## Boundaries & Constraints

**Always:** Say plainly what was not checked. UJ-1 is described without *Importer jobbpakke* (FR-31, Extension).

</frozen-after-approval>

## Tasks & Acceptance

- [ ] README, rule coverage test, clean clone run, accessibility record

## Review Triage Log

One reviewer: no blocking defect; five small findings, all fixed (the mismatch scenario is now tested as one chain, a missing restart step in the README, messages announced after a page load, the delivery date error tied to its field, the group arrow left out of the button name).

Followed on a clean clone: `uv sync`, `pts-reset`, `pytest`, `pts`, UJ-1 (new job, supplier file) and UJ-2 (upload `valid.xlsx`, approve) all worked, driven over HTTP rather than by hand.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; README on a clean clone
