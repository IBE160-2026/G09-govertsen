---
title: 'Story 3.1: Read a file safely and run F1 to F4'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: 'c1d8f54c398b38c50eef2efb1f19036235c94bc8'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** PTS cannot take a returned supplier file yet. A wrong, unsafe or broken file must be stopped as a whole before anything else looks at it, with a message that names the rule.

**Approach:** Add an upload on Importer. A safe reader in `pts/excel` checks size, zip and macro content, reads sheet «Jobber» as typed raw cells, and runs F1 → F2 → F4 → F3. The upload service adds the unknown-Export-ID check and keeps an accepted file in the data folder. Add `not-xlsx.csv`, `wrong-template.xlsx` and `empty.xlsx` to `testdata/`, built from the seeded exports.

## Boundaries & Constraints

**Always:**
- Follow AD-1, AD-2, AD-8 (rules return codes with values; Norwegian texts live only in `pts/web/texts.py`), AD-9, AD-10 and AD-13.
- Never evaluate formulas or follow external links. `defusedxml` stays active.
- A rejected file is never written to disk and creates nothing.
- Store an accepted file under a generated name in `settings.upload_dir`, never under the uploaded name.
- Rule order: F1 stops at once. When F2 fails, a missing Export ID (F3) is reported with it and checking stops. Otherwise F4, then F3.
- The screen is in Norwegian, and every rejection is announced as an alert (`role="alert"`).
- Use fictional data only.

**Never:**
- No import tables, no pending import, no F5 and no one-pending-import rule. These are Story 3.2.
- No list of pending imports, disabled button or progress indicator. These are Story 3.2.
- No row rules, warnings or comparison. These are Stories 3.3–3.6.
- No change to job data.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| ACCEPTED | `valid.xlsx` after `pts-reset` | Status: the file passed the file checks, with its job row count, Export ID and supplier. File stored in `upload_dir`. | N/A |
| NOT_XLSX | `not-xlsx.csv`, or any name not ending `.xlsx`, or bytes that are not a zip | «F1: …» only | alert, nothing stored |
| UNREADABLE | `.xlsx` zip that openpyxl cannot open | F1 | same |
| TOO_BIG | over 5 MB | F1, refused before parsing | same |
| BOMB | zip members over 50 MB uncompressed in total | F1, refused before parsing | same |
| MACRO | `xl/vbaProject.bin` present, or a macro-enabled content type, whatever the name | F1 | same |
| TOO_MANY_ROWS | 501 job rows | F1; reading stops at row 501 | same |
| WRONG_TEMPLATE | `wrong-template.xlsx` (column «Sveiset» renamed, Export ID cells cleared) | F2 «Kolonnen «Sveiset» mangler» and F3 «Eksport-ID mangler», together | same |
| NO_SHEET | no sheet «Jobber» | F2 naming the sheet | same |
| EMPTY | `empty.xlsx` (header only); fully empty rows don't count | F4 | same |
| DIFFERING | two Export IDs in the rows | F3 naming both IDs | same |
| UNKNOWN | well-formed ID that is not in the `export` table | F3 naming the ID | same |
| NO_FILE | form sent with no file | Short message asking for a file; no rule ID | re-rendered, 200 |

</frozen-after-approval>

## Code Map

- `src/pts/excel/writer.py`, `supplier_file.py`, `texts.py` -- the template being read back: header row 1 of sheet `texts.JOBS_SHEET` holds the `FILE_FIELDS` labels, and every job row carries `export_id`. Don't change them.
- `src/pts/domain/fields.py` -- `FILE_FIELDS`, `EXPORT_ID_FIELD`, `normalize_text`. Reuse these; no normalizers are added here.
- `src/pts/services/errors.py` -- `AppError(code)`. A file rejection needs a list of results, so add a subclass or field carrying them.
- `src/pts/services/exports.py` -- the pattern for a service writing a file safely: temporary name, then rename, with cleanup on failure.
- `src/pts/web/app.py` -- `/importer` is a placeholder from `PAGES`. Replace it with GET and POST. Follow `_new_job_page` (the form is re-rendered with status 200) and the export status pattern.
- `src/pts/__main__.py` `reset` and `services/seed.py` `reset_database` -- reset clears `data/exports`. Clear `upload_dir` the same way.
- `testdata/build_valid.py`, `README.md`, `tests/test_testdata.py` -- the builder and drift-test pattern. Rename the builder to `build_examples.py`, one script for all example files, and keep `valid.xlsx` unchanged.
- `tests/test_layers.py` -- must stay green: the domain stays pure and web imports no excel.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/cells.py` (new) -- `RawCell(kind, value)` with the kinds empty, text, number, date, bool, formula and error, and the `is_blank` test. It is pure, because the domain evaluates raw cells in Story 3.3.
- [x] `src/pts/domain/file_checks.py` (new) -- `FileProblem(rule, code, values)`, the code constants, and the limits: 5 MB, 50 MB uncompressed, 500 rows.
- [x] `src/pts/excel/reader.py` (new) -- `read_supplier_file(name, data) -> SupplierFileContent | list[FileProblem]`:
  - zip, size and macro checks before openpyxl.
  - `load_workbook(read_only=True, keep_vba=False, keep_links=False, data_only=False)`.
  - Find columns by header text, compared after stripping.
  - Typed raw cells per job row, keyed by registry key, with the Excel row number.
  - Order F1 → F2 (+ missing Export ID) → F4 → F3 (missing, then differing).
- [x] `src/pts/services/imports.py` (new) -- `receive_upload(session, settings, clock, file_name, data) -> AcceptedUpload`:
  - Calls the reader.
  - Unknown-ID F3 by looking up the `export` table.
  - Raises the file rejection with every problem.
  - When the file is accepted, writes it under a generated name and returns the export, the supplier name, the row count and the stored name.
- [x] `src/pts/web/app.py`, `templates/importer.html`, `texts.py` -- GET and POST `/importer`:
  - Upload field with `accept=".xlsx"`.
  - The size cap is enforced while reading the upload (read at most limit + 1 bytes).
  - Rejection: an alert listing each message, plus a «Ingenting er lagret» line.
  - Accepted: a status message.
  - One Norwegian text per code, naming the values.
- [x] `src/pts/services/seed.py` / `__main__.py` -- reset also clears `upload_dir`.
- [x] `testdata/build_examples.py`, `README.md`, `not-xlsx.csv`, `wrong-template.xlsx`, `empty.xlsx` -- build the files from Alfa's latest seeded export:
  - the CSV with the export's header and rows
  - the renamed column with the cleared Export IDs
  - all job rows deleted
  
  Document each expected result.
- [x] `tests/` -- one test per matrix row, and every check at the reader level as well as one web test per rule. Also add:
  - a formula cell read as kind formula with its text, not evaluated
  - `openpyxl.xml.DEFUSEDXML` is true
  - a rejected upload leaves `upload_dir` empty
  - job and export tables are unchanged after any upload
  - drift tests for the three new files
  - a timing test: reading 500 rows takes under 5 s

**Acceptance Criteria:**
- Given `uv run pts-reset`, when each `testdata/` file is uploaded on Importer, then the screen shows exactly the result documented in `testdata/README.md`.
- Given any upload, when it finishes, then job data and exports are identical to before.

## Design Notes

- **Accepted file, until Story 3.2.** `[ASSUMPTION]` The accepted file is stored and a status is shown in the POST response, for example «Fila «x.xlsx» besto filkontrollene: 6 jobbrader fra eksport EXP-20261120-0003 (Leverandør Alfa).». There is no redirect, because nothing is stored in the database yet. Story 3.2 turns this into a pending import.
- **Raw values are lossless.** A float becomes `Decimal(repr(value))`. A date is kept as openpyxl returns it. Text is not stripped. A blank cell is `None` or whitespace-only text, and a row is ignored only if all its cells are blank.
- **Missing Export ID column.** When the Eksport-ID column itself is missing, report F2 for the column and F3 «Eksport-ID mangler».
- **Extra columns** are ignored. Story 3.6 handles locked columns.
- **Example texts:**
  - «F1: Fila er ikke en Excel-fil (.xlsx).»
  - «F1: Fila er større enn 5 MB.»
  - «F1: Fila inneholder makroer.»
  - «F1: Fila har mer enn 500 jobbrader.»
  - «F2: Kolonnen «Sveiset» mangler.»
  - «F4: Fila har ingen jobbrader.»
  - «F3: Eksport-ID mangler.»
  - «F3: Fila har flere eksport-ID-er: …»
  - «F3: Eksport-ID «…» er ikke laget av PTS.»

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings
- `uv run python testdata/build_examples.py` then `git status testdata` -- expected: no change

**Manual checks:**
- After `uv run pts-reset`, open Importer and upload each `testdata/` file. Check that the messages match the README and that `data/uploads` holds only `valid.xlsx` copies.

## Implementation Notes

- `testdata/valid.xlsx` keeps every cell and its structure, but its bytes changed once: the builder now saves every `.xlsx` with fixed document and zip times (the export's time, 20.11.2026 12:00), so `build_examples.py` followed by `git status testdata` shows no change. A test compares each member's content and time.
- Check order inside F1: size, zip, unpacked size, macro content, then the `.xlsx` name, then parsing. So an `.xlsm` with macros says «inneholder makroer», and an oversize file is refused before anything else.
- `FileRejected(AppError)` in `services/errors.py` carries the problems. A failed save of an accepted file raises `AppError(UPLOAD_FAILED)`, shown as an alert with status 500 and no file left.
- Extra texts not in the Design Notes: «F1: Fila kan ikke leses som en Excel-fil.», «F1: Fila er større enn 50 MB når den pakkes ut.», «F2: Arket «Jobber» mangler.», the lead line «Fila «…» ble avvist:» and «Velg en fil å laste opp.».
- With duplicate header texts the first column is used; with several missing and differing Export IDs both F3 results are listed (missing first).
- `not-xlsx.csv` uses `;`, UTF-8, `dd.mm.yyyy` and decimal comma.
- The reset failure text now also names the uploaded files.

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | VG, EC, EC-claim, BH | Upload size cap reads limit + 1 from an already spooled body; the request itself is not capped | medium | Starlette parses and spools the whole multipart body before the handler runs; `read(MAX_FILE_BYTES + 1)` only bounds what reaches the reader | patch: refuse on `Content-Length` before parsing the form |
| 2 | VG | No test that the first of equal headers wins | low | No test in `tests/` repeats a header; `setdefault` → assignment passes all tests | patch: add the test |
| 3 | EC | Sheet with very many styled blank rows is walked in full | maybe-false | Blank rows are skipped uncounted after `reset_dimensions()`; a timing on ~1M styled empty rows would settle whether it exceeds NFR-5 | defer (medium, unverified) |
| 4 | EC | `1E999` becomes `Decimal('Infinity')` as a NUMBER cell | low | `float('1E999')` is `inf`; R8 (Story 3.5) would see an infinite positive weight | patch: a non-finite float becomes an ERROR raw cell |
| 5 | EC | `epic-3-context.md` names the removed `build_valid.py` | low | Line 136 named the old script | patch (fixed directly in the context file) |
| 6 | BH | Every exception becomes F1 «kan ikke leses» with no log | medium | `read_supplier_file` catches `Exception` around PTS's own code; a bug would reject every file silently | patch: log the exception (no file content) |
| 7 | BH | NFR-5 timing test uses a bare workbook | low | The test builds a plain `Workbook()`, not the production template | patch: time a 500-row file from the production writer |
| 8 | BH | Reload after an accepted upload stores another copy | low | Spec `[ASSUMPTION]`: POST response without redirect until Story 3.2; only `pts-reset` cleans up | reject: decided interim behaviour, replaced by the pending import in 3.2 |
| 9 | BH | `_save` has no fsync; `exists()` check is TOCTOU | low | Local demo data; generated UUID name cannot collide in practice | reject |
| 10 | BH | Byte-identical rebuild not guaranteed across platforms | low | Test compares member content and times; zlib or host differences only matter on another machine and change no content | reject |
| 11 | BH | Spec status `in-review` vs sprint-status `in-progress` | false | The workflow sets sprint status `review` in step 5; the two are in step | reject |
| 12 | BH | Frozen `FileProblem` with a dict is unhashable and mutable | low | No caller hashes or mutates a problem | reject |
| 13 | BH | Code-set test finds codes by naming convention | low | Only a future code starting with «F» would be missed; fix adds public surface | reject |
| 14 | BH | Web tests hold no-op `assert FILE_PROBLEMS[...]` lines and a partial `unescape` | low | The asserts only check a non-empty string; the helper misses `&lt;`/`&gt;` | patch: remove the no-op asserts, use `html.unescape` |
| 15 | BH | No-change test swallows `FileRejected` without asserting it, and skips `Supplier` | medium | `try/except FileRejected: pass` passes even if a bad file were accepted | patch: assert each case's outcome and snapshot every table |
| 16 | BH | Importer shows no file limits; no `required` on the input | low | UX spec lists no hint; the button and empty state are Story 3.2 | reject |
| 17 | BH | `file_problem` formats only `export_ids` as a list | low | No other code has a list value | reject |
| 18 | BH | No web test for a `.xlsx` name with non-zip bytes | low | Only the reader covers it; the spec asks for a web test per rule | patch: add the web test |
