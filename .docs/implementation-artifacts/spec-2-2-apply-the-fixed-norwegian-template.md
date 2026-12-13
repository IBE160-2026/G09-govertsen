---
title: 'Story 2.2: Apply the fixed Norwegian template'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-2-context.md']
baseline_commit: '0a8f7dc827f8991be6a2eba61ab122e08bb637bd'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The supplier file from Story 2.1 is a bare sheet: nothing shows the supplier what to fill in, nothing is locked, and wrong values are easy to type. Job text can also hold values that Excel cannot store or show, which makes generation fail.

**Approach:** Give the generated file the fixed template from PRD FR-7 and FR-9, using the template draft (`.docs/planning-artifacts/prds/prd-PTS-2026-11-08/make_template.py` and `pts-supplier-template.xlsx`) as the reference for colours, validation and instruction text. Tighten job input so every stored value can be written to the file: plausible dates, length limits and no control characters.

## Boundaries & Constraints

**Always:** AD-1, AD-6 (column order, labels and allowed values from the registry), AD-10 (never a formula from data; text starting with «=» stays text); Norwegian per PRD §3.1 and NFR-10; the export and its stored cell values stay exactly as in Story 2.1; the in-file checks only guide, PTS does not rely on them.

**Never:** Revision highlighting, the «NY REVISJON» note or clearing marks (Story 2.3); seeded exports or `testdata/` files (Story 2.3); a sheet password; reading or importing files (Epic 3); copying the draft script into `src/` as is.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| SHEETS | Any generated file | Sheets in order «Instruksjoner» (active when opened), «Jobber», «Lister» (hidden); all three protected without a password | N/A |
| COLOURS | Any file | Header row styled; columns A–I grey and locked; data cells in J–T yellow and unlocked; header row and columns A–E frozen | N/A |
| LOCKED | Supplier tries to type in A–I or add a row | Excel refuses (sheet protection); only J–T data cells are editable | N/A |
| DROPDOWNS | Stoppet and Årsak til stopp cells | Lists fed from «Lister» with exactly «Ja», «Nei» and «Tegningsfeil», «Mangler materiale», «Ønsker kontroll», «Annet» | N/A |
| DATE_CHECK | Stage columns and Forventet dato levert | Accept only dates after 01.01.2000; a stop-style error message in Norwegian otherwise | N/A |
| WEIGHT_CHECK | Vekt (kg) | Accepts only numbers greater than 0, with a Norwegian error message | N/A |
| HIGHLIGHT | Stoppet «Ja» and Årsak empty; Årsak «Annet» and Kommentar empty; a stage date with an earlier stage empty | Årsak red; Kommentar red; that stage date orange | N/A |
| INSTRUCTIONS | «Instruksjoner» sheet | Norwegian text: how to fill in the file, the allowed values, that locked columns and the Export ID must not be changed, and that every rule is checked again on import | N/A |
| ROOM_TEXT | Room «0101» | Stored and shown as text «0101» | N/A |
| FORMULA_TEXT | Comment «=SUM(A1)» | Written as text, not as a formula | N/A |
| DATE_RANGE | New job with due date 31.12.1999 or 01.01.2100 | Field error «Datoen må være mellom 01.01.2000 og 31.12.2099.»; nothing saved | 200 re-render |
| TEXT_LIMITS | Room, area, drawing number over 50 characters; revision over 10; any text with a control character; revision with an invisible character | Field error naming the limit or the character problem; nothing saved | 200 re-render |

</frozen-after-approval>

## Code Map

- `src/pts/excel/supplier_file.py`, `src/pts/excel/writer.py` -- add the template: three sheets, fills, protection with no password, unlocked data cells J–T, freeze panes, data validation, conditional formatting, header comments and instruction text, following the draft. Column letters and the list values come from the registry (`FILE_FIELDS`, `STOP_REASONS`, `CHOICE_LABELS`, `YES_NO_LABELS` in `domain/fields.py`), not from typed constants. Texts for the instructions sheet and the validation messages live in one place in `pts/excel` (the file is not a web page; AD-8 covers screens).
- `src/pts/domain/fields.py` -- input rules used by `normalize_text` and `normalize_date` (or by `validate_new_job` and `register_revision`): date range 2000-01-01 to 2099-12-31; maximum lengths per field in the registry; reject control characters (Unicode category `Cc`) in every text and, in a revision, also format characters (category `Cf`, e.g. zero-width space). New error codes with Norwegian texts in `web/texts.py`.
- `src/pts/domain/jobs.py`, `src/pts/domain/revisions.py` -- use the new rules so «Ny jobb» and «Ny revisjon» both refuse such input.
- `.docs/implementation-artifacts/deferred-work.md` -- mark the four Epic 2 input items closed by this spec.
- `tests/excel/`, `tests/domain/`, `tests/web/` -- tests.

## Tasks & Acceptance

**Execution:**
- [x] excel: template, validation, highlighting, instructions -- FR-7, FR-9, NFR-10, AD-10
- [x] domain: date range, length limits, character rules, error codes -- deferred items
- [x] web: Norwegian field error texts for the new codes
- [x] tests: one per matrix row; file tests open the generated workbook with openpyxl and check sheets, protection, fills, locked flags, validations (type, operator, list source) and conditional formatting rules; a test that the stored export rows are unchanged by the styling

**Acceptance Criteria:**
- Given a generated file opened in Excel or LibreOffice, when the supplier fills in a stage date, a weight and Stoppet, then the dropdowns, checks and highlighting work as in FR-9.

## Design Notes

- Limits `[ASSUMPTION]`: dates 01.01.2000–31.12.2099 (matches the file's date check); room, area and drawing number at most 50 characters; revision at most 10; comment at most 1000 (not typed in PTS before Epic 7, but checked when a value is stored). Recorded for the project owner to confirm.
- Freeze at F2, as the draft does: the header row and columns A–E stay visible.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Generate a file, open it in Excel, check the colours, the locked columns, the dropdowns, a wrong date and the red highlight for Stoppet «Ja» without a reason.

## Implementation Notes

- The file's date check uses `between` DATE(2000,1,1) and DATE(2099,12,31), the same `MIN_DATE`/`MAX_DATE` as the domain (Design Notes), rather than the draft's `greaterThan` 2000-01-01; so 01.01.2000 itself is accepted and dates after 2099 are refused in the file too.
- The draft set `error_style`, which openpyxl ignores; the writer sets `errorStyle="stop"`, checked in the XML.
- Dropdown sources are `'Lister'!$A$2:$A$3` and `'Lister'!$B$2:$B$5` (openpyxl quotes the sheet name; valid in Excel).
- Protection on «Jobber»: no password; inserting/deleting rows and columns and formatting cells stay refused; resizing rows and columns is allowed. Only data rows 2..n in J–T are unlocked.
- Text cells (TEXT and supplier columns) get number format `@`, so Rom «0101» and typed comments stay text.
- New input rules: `Field.max_length` and `Field.visible_only` in the registry; `text_error` and `date_error` in `domain/fields.py`, used by `validate_new_job` and `register_revision`. Codes `date_out_of_range`, `too_long`, `control_character`, `invisible_character`. Leading/trailing whitespace controls (tab, newline) are trimmed before the check, so only inner ones are refused. `field_error` now takes the registry `Field` so a message can name the limit.
- `write_sheet` was replaced by `write_table` + `workbook_bytes`; supplier-file texts live in `pts/excel/texts.py`.
- Deferred work: three entries closed (the Story 1.2 entry covers both the date range and the text length).
- Review fixes: `normalize_text` applies NFC, turns `\r\n` and a lone `\r` into `\n` (a lone CR would come back as LF from the XML anyway), and treats text of only spaces and invisible characters as empty. The comment (`multi_line`) may hold tab and line breaks; other text fields may not. Refused everywhere: other Cc, Cs, U+FFFE/U+FFFF. The revision also refuses U+034F, U+FE00–U+FE0F, U+115F, U+1160, U+3164 and U+2800 (`is_invisible`). `same_revision` compares after NFC.
- Review fixes in the file: the workbook structure is locked without a password, «Lister» is `veryHidden`, conditional fills set both colours (Excel reads `bgColor`), and Kommentar has a `textLength` ≤ 1000 check.
- The header comment and an instruction line explain «NY REVISJON»; the row highlighting and the note itself remain Story 2.3.

## Spec Change Log

## Review Triage Log

Review 2026-12-13, three layers on the diff since `0a8f7dc`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG). Item 1 was also found by Claude when reading the implementation report.

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | BH | `domain/fields.py` | A line break inside a comment is refused | high | patch | Alt+Enter in Excel gives one; a multi-line deviation description is normal. Only XML-illegal characters are refused now. |
| 2 | EC | `domain/fields.py` | U+FFFE and U+FFFF pass and make the file unreadable | high | patch | Reload of a generated file fails with a parse error. |
| 3 | BH | `excel/supplier_file.py` | Conditional fills set only `fgColor`; Excel may not show them | medium | patch | Excel reads a solid conditional fill from `bgColor`. |
| 4 | EC | `domain/jobs.py` | A required value of only invisible characters counts as filled | low | patch | Treated as empty now. |
| 5 | BH, EC | `domain/fields.py` | Some invisible characters outside Cf pass in a revision; no NFC | low | patch | Listed blank characters refused; text NFC-normalised. |
| 6 | BH | `excel/supplier_file.py` | Workbook structure not protected; «Lister» only hidden | low | patch | A renamed «Jobber» breaks import (F2); `lockStructure` and `veryHidden`. |
| 7 | BH | `excel/supplier_file.py` | No length check on the comment column | low | patch | The import would reject what the file allowed. |
| 8 | VG, BH | `tests/excel` | Allowed resizing is not asserted | low | patch | Removing the two lines passed every test. |
| 9 | BH | `tests/` | Invisible characters written literally in tests | low | patch | Escapes. |
| 10 | VG, BH, EC | `deferred-work.md` | Control-character item closed too broadly | low | patch | Note narrowed: jobs stored earlier need `pts-reset`; such an export fails with nothing stored. |
| 11 | EC | file date check | The frozen matrix says «after 01.01.2000»; the code accepts 01.01.2000–31.12.2099 | low | bad_spec | The Design Notes ask the file to match PTS; one day of difference at the lower edge. Named in the pull request. |
| 12 | BH | `excel/texts.py` | Instructions mention NY REVISJON before Story 2.3 marks rows | low | reject | Story 2.3 is next; no file reaches a supplier before it. |
| 13 | BH | `excel/supplier_file.py` | No test for a file with no rows | false | reject | An export with no open jobs is never created (Story 2.1, NO_JOBS). |
| 14 | BH | `web/texts.py` | The date range message does not name the field | low | reject | The wording is fixed in the approved matrix; it shows next to the field. |
| 15 | BH | `domain/fields.py` | Zero-width characters allowed in a drawing number | low | reject | Not compared like a revision; an invisible-only value is now empty (item 4). |
| 16 | BH | `sprint-status.yaml` | Status mismatch with the spec | false | reject | Step 5 sets `review`. |
