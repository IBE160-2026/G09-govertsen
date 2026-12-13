---
title: 'Story 2.1: Generate and download a supplier file'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-2-context.md']
baseline_commit: 'da9538fb4ebacbf5676e9e906ab6674f9755328a'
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
- [x] domain: open-job rule, sort key, export row values, Export ID format -- FR-6, FR-8, AD-13, AD-15
- [x] db: `Export`, `ExportRow`, export sequence -- AD-5
- [x] excel: writer -- FR-7 order, AD-10
- [x] services: generate, read helpers, last export date on the job -- AD-2, AD-5
- [x] web: Leverandører list and button, confirmation, download, messages -- AD-8, AD-11
- [x] tests: one per matrix row; the FAIL row by making the file save and the commit fail in turn and checking that no export and no file remain; a test that reads the generated file back with openpyxl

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

- File-only columns (Export ID, Export date, Revision note) are `Field`s in `domain/fields.py` and `FILE_FIELDS` lists all 20 file columns in FR-7 order; `FIELDS` stays the job fields, so the AD-6 table test and the job detail are unchanged.
- The stop-reason and yes/no labels moved from `web/texts.py` to `domain/fields.py` (`CHOICE_LABELS`, `YES_NO_LABELS`) so the file writer and the screens share one mapping; the screens import them from there.
- The canonical-to-cell mapping (yes/no and choices in Norwegian) is in `excel/supplier_file.py`; `excel/writer.py` only knows text, date and number cells.
- `_next_value` moved to `services/sequences.py` (`next_value`) for the job and export sequences. The export sequence is allocated first, so the write lock is held before the jobs are read; a refusal rolls it back.
- Any failure while building, saving or committing removes the files this call wrote (a failing removal is logged, never hides the cause) and raises `AppError(EXPORT_FAILED)` with the cause chained; the web logs the cause and re-renders Leverandører with status 500 and a Norwegian alert, or shows the error page with the same «nothing was created» message when Leverandører cannot be read either. A file that already has the export's name is never overwritten: the export fails. `pts-reset` also empties `data/exports`, since the export sequence starts again.
- "Latest export" is never the latest date, which a changed demo date could reorder: on Leverandører it is the supplier's highest per-supplier number (AD-5); on the job page it is the highest global `sequence_number` (the Export ID's `nnnn`, stored on `Export`), so a job that moved supplier shows its truly latest export.
- The confirmation's `h1` is «Leverandørfil laget». When the export exists but its file is gone, the page says so and has no meta refresh and no download link.
- A database seeded before this story has the job sequence but no export sequence; startup now refuses it as `OLD_SCHEMA` (run `uv run pts-reset`), since there are no migrations in v1.
- `last_history_seq` is 0 when there is no history yet. Export date comes from `Clock.today()` (demo date), `created_at` from `Clock.now()` (real time).

## Spec Change Log

## Review Triage Log

Review 2026-12-13, three layers on the diff since `da9538f`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG).

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | VG, BH | `services/jobs.py` | «Sist sendt» on the job page compares per-supplier export numbers | medium | patch | A job can change supplier (FR-2, Story 6.1); store the global sequence and order by it. |
| 2 | BH, EC | `services/seed.py`, `services/exports.py` | Reset keeps old export files; a new export can overwrite one, and cleanup can delete it | medium | patch | Reset restarts the sequence; same demo date gives the same Export ID. |
| 3 | EC | `excel/writer.py` | A control character in job text makes every export for the supplier fail | medium | defer | Input rules for text belong to Story 2.2 with the deferred text limits; nothing is stored when it fails. |
| 4 | BH, EC | `services/exports.py` | A failing `unlink` in cleanup hides the original error | low | patch | `except BaseException` block unlinks without a guard. |
| 5 | BH, EC | `web/app.py` | The failure page reads the database again | low | patch | A database-caused failure then gives the generic page. |
| 6 | EC | `web/app.py` | Export row without its file still starts a download into a 404 | low | patch | Possible after a crash between rename and commit, or manual deletion. |
| 7 | BH | `export_done.html` | A `role="status"` present at load is not announced | low | patch | The `h1` now states the confirmation. |
| 8 | BH | `web/texts.py` | Docstring says one catalogue; two names for one mapping | low | patch | Labels moved to the domain so the file and screens share them. |
| 9 | BH | `services/seed.py` | Over-complex sequence condition | low | patch | Named set of required sequences. |
| 10 | BH | services | Literal `"job_id"` repeated | low | patch | One constant. |
| 11 | BH | `tests/services/test_excel_writer.py` | Writer tests in the wrong folder; no unit test for `cell_value` | low | patch | Moved to `tests/excel/`. |
| 12 | BH | tests | A supplier with exports but no open jobs: «Sist sendt» untested | low | patch | Added. |
| 13 | BH, EC | `web/app.py` | A double click creates two exports | low | reject | The browser shows only the last response, so the planner downloads and sends the latest export, which is the one F5 accepts. Disabling the button needs JavaScript. |
| 14 | BH | `export_done.html` | The meta refresh downloads again on reload or back | low | reject | A repeated download of the same saved file changes nothing; the link stays. |
| 15 | BH | `services/exports.py` | No `fsync` before commit | low | reject | Local demo on one machine; case 6 now shows a clear message if the file is missing. |
| 16 | VG, EC | `excel/supplier_file.py` | A stored choice without a label raises instead of falling back | low | reject | Validation keeps such values out; failing loudly with nothing stored is safer than raw English in a supplier file. |
| 17 | BH | tests | Export number above 9999 untested | false | reject | Four digits are a display width, not a limit; far beyond the demo. |
| 18 | EC | `web/app.py` | File removed while streaming | false | reject | Files are never deleted while the app runs, except by reset, which stops the app. |
| 19 | BH | `sprint-status.yaml` | Status mismatch with the spec | false | reject | Step 5 sets `review`. |
