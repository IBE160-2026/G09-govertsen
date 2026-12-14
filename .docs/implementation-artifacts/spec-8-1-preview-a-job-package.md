---
title: 'Story 8.1: Preview a job package'
type: 'feature'
created: '2026-12-14'
status: 'done'
route: 'dispatch'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** Many jobs cannot be entered at once (FR-31).

**Approach:** *Importer jobbpakke* from Jobber: choose a supplier and a file, and see what would be created, which rows are skipped and why, and which drawing numbers already exist. Creating is Story 8.2.

## Boundaries & Constraints

**Always:** Nothing is created or stored by the preview. The file is data only, with the limits of a supplier file (NFR-4). A row is checked with the rules of a new job.

`[ASSUMPTION]` Drawing numbers are compared ignoring case. A cell with a formula or a yes/no value makes its field invalid.

</frozen-after-approval>

## Tasks & Acceptance

- [x] Reader, rules, page, example files, tests

## Review Triage Log

One reviewer, all fixed: the template kept leading zeros only in its first rows; a formula gave an unhelpful reason; no test guarded the two new files; a very long supplier value gave a server error.

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
