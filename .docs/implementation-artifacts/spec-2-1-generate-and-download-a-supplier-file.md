---
title: 'Story 2.1: Generate and download a supplier file'
type: 'feature'
created: '2026-12-13'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-2-context.md']
baseline_commit: ''
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The planner cannot send a supplier its jobs; there is no file, no record of what was sent, and the Leverandører screen is a placeholder.

**Approach:** On Leverandører, list the suppliers with their last sent date and one «Lag leverandørfil» button each. Generating builds an `.xlsx` with the supplier's open jobs in FR-7 column order, saves it in the data folder and stores an immutable export with every cell value, all in one transaction (AD-5). The planner lands on a confirmation page that starts the download.

## Boundaries & Constraints

**Always:** AD-1, AD-2, AD-5, AD-6, AD-10 (never a formula: text starting with «=» is written as text), AD-13 (export cells stored as canonical text), AD-15 (the export records the last history sequence number); Norwegian headers and sheet name «Jobber» from PRD §3.1; dates as real Excel dates shown `dd.mm.yyyy`; weight as a number; the export date and time from `Clock`.

**Never:** Template styling, locked or coloured columns, dropdowns, cell validation, the «Instruksjoner» and «Lister» sheets (Story 2.2); highlighting or the «NY REVISJON» note and clearing marks (Story 2.3 — the Revisjonsmerknad column stays empty); seeded jobs or exports (Story 2.3); updating or deleting an export; a downloadable file without a committed export.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| ONE_SUPPLIER | Open jobs for Alfa and Beta; generate for Alfa | File has only Alfa's open jobs, one row each | N/A |
| ORDER | Alfa jobs in rooms «0102», «0101», «0101» with drawings «B», «A» | Sorted by room, then drawing number, then Job ID, ignoring case | N/A |
| COLUMNS | Any file | Sheet «Jobber»; headers in order: Eksport-ID, Eksportdato, Jobb-ID, Rom, Tegningsnummer, Revisjon, Revisjonsmerknad, Leverandør, Frist, Material, Sveiset, Kontrollert, Sandblåst, Malt, Sluttkontroll, Vekt (kg), Stoppet, Årsak til stopp, Forventet dato levert, Kommentar / avviksbeskrivelse | N/A |
| VALUES | Job with Material 18.11.2026, Sveiset 20.11.2026, weight 42,5, Stoppet yes, reason missing material, comment «=SUM(A1)» | Dates as date cells, later stages empty; 42.5 as a number; «Ja»; «Mangler materiale»; the comment as text, not a formula | N/A |
| EXPORT_ID | Two generations on 13.12.2026 | Every row has the same Export ID `EXP-20261213-nnnn` and export date; the two IDs differ; the supplier's export numbers are 1 and 2 | N/A |
| STORED | After generation | One export row per job and column with canonical text equal to the file's cells; the export records the last history sequence number | N/A |
| CLOSED | Alfa has a delivered job and a job closed by hand | Neither is in the file | N/A |
| NO_JOBS | Supplier with no open jobs | Leverandører again with a message saying the supplier has no open jobs; no export, no file | 200 re-render |
| FAIL | Saving the file or the commit fails | No export row and no file left in the data folder; a Norwegian message says nothing was created | 500 page or message |
| CONFIRM | Generation succeeds | 303 to a confirmation page naming supplier, Export ID and job count, with a download link; the page starts the download of the saved file | N/A |
| DOWNLOAD | GET the file for an Export ID | The saved `.xlsx` as an attachment named `<Export ID>.xlsx`; GET writes nothing | unknown ID → 404 |
| LAST_SENT | After generation | Leverandører shows the export date as «Sist sendt» for that supplier; the job page shows it as «Sist sendt» for each job in the file; others show `–` | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/` -- add `is_open(delivered_date, closed_by_hand)` (AD-15: open and closed are one domain function); a sort key for export rows (room, drawing number, Job ID, `casefold`); a function that turns a job's values into the export row of canonical values in FR-7 order; `format_export_id(date, n)`. Registry: add Export ID, Export date and Revision note as locked file columns if needed, without breaking `test_ad6_job_table_has_a_column_for_every_registry_field`.
- `src/pts/db/tables.py` -- `Export` (Export ID primary key, supplier, per-supplier number unique with supplier, export date, created time, user, last history sequence number, file name) and `ExportRow` (export, job, field key, canonical text; primary key on the three). No update or delete paths.
- `src/pts/excel/` -- new `writer.py`: takes plain header labels and typed cell values and writes one sheet; sets text cells explicitly as strings so «=» never becomes a formula; date cells get the `dd.mm.yyyy` number format. `excel` imports only `domain` (AD-1; extend `tests/test_layers.py` if needed).
- `src/pts/services/exports.py` -- `generate_supplier_file(session, supplier_id, settings, clock, user)`: one transaction reads open jobs, allocates the Export ID from a sequence, builds the workbook, writes it to a temporary file in `data/exports/` and renames it, stores export and rows from the same in-memory values, commits; on any failure removes the file and stores nothing. Read helpers for the supplier list with last sent date, the export file path and the confirmation data.
- `src/pts/services/jobs.py` -- `get_job_detail` fills the last export date from the latest export containing the job.
- `src/pts/services/seed.py` -- the export sequence row is created with the job sequence.
- `src/pts/web/app.py`, `templates/suppliers.html`, `templates/export_done.html`, `texts.py` -- GET `/leverandorer`; POST `/leverandorer/{supplier_id}/leverandorfil`; GET `/eksporter/{export_id}` (confirmation, download started by `<meta http-equiv="refresh">` to the file URL; no JavaScript); GET `/eksporter/{export_id}/fil`.

## Tasks & Acceptance

**Execution:**
- [ ] domain: open-job rule, sort key, export row values, Export ID format -- FR-6, FR-8, AD-13, AD-15
- [ ] db: `Export`, `ExportRow`, export sequence -- AD-5
- [ ] excel: writer -- FR-7 order, AD-10
- [ ] services: generate, read helpers, last export date on the job -- AD-2, AD-5
- [ ] web: Leverandører list and button, confirmation, download, messages -- AD-8, AD-11
- [ ] tests: one per matrix row; the FAIL row by making the file save and the commit fail in turn and checking that no export and no file remain; a test that reads the generated file back with openpyxl

**Acceptance Criteria:**
- Given the Leverandører screen, when used by keyboard, then each supplier's button is reachable and names the supplier for screen readers, and the confirmation is announced as a status.

## Design Notes

- The Export ID number `nnnn` comes from one global export sequence, so IDs are unique across suppliers and days; the per-supplier number is stored separately for "latest export" (AD-5).
- The confirmation page starts the download with a meta refresh, which the CSP allows; the link stays as a fallback.
- Date range and text length limits from `deferred-work.md` belong to Story 2.2, where the file's cell validation is built.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Create two jobs for Leverandør Alfa, click «Lag leverandørfil», open the downloaded file in Excel or LibreOffice and check columns, order and values.

## Implementation Notes

## Spec Change Log

## Review Triage Log
