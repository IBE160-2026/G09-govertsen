---
title: 'Story 3.2: Check the export (F5) and keep a pending import'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: '0184be5fef37369d240450d38bdc3a5e5ab3b8f0'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A file that passes F1–F4 is only confirmed and then forgotten. A file from an old or already used export would be accepted, and the planner cannot see which files are waiting.

**Approach:**
- Add F5 to the domain and run it in the upload service.
- In the same transaction, refuse a second upload while the supplier has a pending import.
- Store an accepted file as a pending import, with its typed raw cells (AD-3, AD-13).
- The Importer screen lists pending imports. Its upload button is disabled with no file chosen and while a file is read.
- Add `older-export.xlsx` and `reused-export.xlsx` to `testdata/`.

## Boundaries & Constraints

**Always:**
- Follow AD-1 (F5 lives only in `pts/domain`), AD-2 (one upload is one transaction, and a GET never writes), AD-3, AD-5, AD-8, AD-11 (POST, then redirect; plain JavaScript from a static file, because CSP blocks inline script) and AD-13 (`pts/domain` defines the raw-cell text form).
- The one-pending rule holds even for two uploads at once.
- If storing fails, neither the import nor its file is left behind.
- Show Norwegian texts with the rule ID.
- Use fictional data only.

**Never:**
- No row rules, warnings, comparison, change view, approval or rejection. Those come in Stories 3.3–3.6 and Epic 4.
- No change to job data or exports.
- No approved import in the seed, because approval does not exist yet (AD-16).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| ACCEPTED | `valid.xlsx` after `pts-reset` | A pending import with supplier, Export ID, file name, time, user, stored file name, and one typed raw cell per row and file column. Redirect to Importer, which shows a status and lists the import. | N/A |
| OLDER | `older-export.xlsx` (Alfa's EXP-20261106-0001, not her latest) | «F5: …» naming the file's export and the latest one. No import is created and no file is kept. | alert |
| REUSED | `reused-export.xlsx` (Beta's latest export), with an approved import for that export set up in test data | F5 saying the export already has an approved import. Nothing is stored. | alert |
| REUSED_AFTER_RESET | `reused-export.xlsx` after a plain `pts-reset` | Accepted, because the seed has no approved import. The README says so. | N/A |
| SECOND | Alfa already has a pending import, and another valid Alfa file is uploaded | Refused with a message to approve or reject the first, and a link to it in the Importer list. Nothing is stored. | alert |
| ORDER | A file that breaks F1–F4 or F5, for a supplier with a pending import | The F rule is shown, not the pending refusal | alert |
| RACE | Two uploads for one supplier commit at the same time | Exactly one pending import. The other gets the SECOND result. | alert |
| SAVE_FAILS | The database commit fails after the file is written | No import and no file | 500 alert, as in Story 3.1 |
| LIST_EMPTY | No pending imports | A short text and the upload field | N/A |
| BUTTON | No file chosen, or a file being read | The button is disabled. While reading, a status «Leser fila …» with a progress indicator. Without JavaScript, the form still works. | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/db/tables.py`:
  - Add `PendingImport`, table `pending_import` (AD names): `id`, `export_id` (FK), `supplier_id` (FK), `state` (`pending`, `approved` or `rejected`; only `pending` is written here), `file_name`, `stored_name`, `uploaded_at`, `user`.
  - Add a partial unique index on `supplier_id` where `state = 'pending'`, for RACE.
  - Add `ImportCell`: `import_id`, `row_number`, `field` (a registry key), `kind`, `value` text.
  - New tables need no `pts-reset`: `_check_schema` lets missing tables be created.
- `src/pts/domain/cells.py` -- add the raw cell's text form, `raw_to_text` and `raw_from_text`. It must round-trip every value kind the reader produces, including date, datetime, time and timedelta.
- `src/pts/domain/file_checks.py` -- add F5 as a pure function, plus its codes `older_export` (values: `export_id`, `latest_export_id`) and `export_already_approved` (values: `export_id`).
- `src/pts/services/imports.py`:
  - `receive_upload` keeps the Story 3.1 order, then runs F5, then the pending check, all in one transaction.
  - It writes the file before the commit and deletes it if the commit fails.
  - The pending refusal is `AppError(SUPPLIER_HAS_PENDING_IMPORT)`, which carries the pending import's id.
  - An `IntegrityError` from the unique index maps to the same refusal.
  - Add `list_pending_imports(session)`, sorted by upload time.
- `src/pts/excel/reader.py` -- reuse `SupplierFileContent` and `FileRow` as they are.
- `src/pts/web/app.py`, `templates/importer.html`, `texts.py`, `static/importer.js` (new), `static/pts.css`:
  - The POST redirects 303 to `/importer?lastet=<id>`. The status shows only while that id is still pending.
  - Pending imports are listed with the anchor `import-<id>`. A refusal links to that anchor.
  - Keep the Story 3.1 Content-Length cap and rejection rendering.
- `testdata/build_examples.py`, `README.md`, `tests/test_testdata.py`:
  - `older-export.xlsx` is Alfa's older seeded export file with one supplier update.
  - `reused-export.xlsx` is Beta's seeded export with one supplier update.
  - Add a drift test for each, as for `valid.xlsx`.
- `tests/conftest.py` -- add a helper that sets an approved import in test data, written through the table only in tests.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/db/tables.py` -- add the import tables and the index -- FR-11, AD-3
- [x] `src/pts/domain/cells.py`, `file_checks.py` -- add the raw-cell text form and F5 -- AD-13, FR-12
- [x] `src/pts/services/imports.py` -- add F5, the one-pending rule and storing a pending import in one transaction, plus the list -- FR-11, AD-2, AD-4
- [x] `src/pts/web/…` -- show the PRG status, the pending list, the refusal with its link, the disabled button and the progress indicator -- FR-11, UX states
- [x] `testdata/…` -- add the two example files, the README and the drift tests -- FR-27a
- [x] `tests/` -- add:
  - one test per matrix row
  - the raw-cell round trip for every kind
  - the stored cells of `valid.xlsx` equal the reader's raw cells
  - job data and exports unchanged after each upload

**Acceptance Criteria:**
- Given `uv run pts-reset`, when `valid.xlsx` is uploaded and the page is reloaded, then exactly one pending import for Leverandør Alfa is listed with its Export ID, file name and time.
- Given a pending import, when the app restarts, then it is still listed and its cells read back equal to the file's raw cells.

## Design Notes

- **F5 «latest».** The latest export is the supplier's highest `Export.number`, never a date.
- **Text examples:**
  - «F5: Fila er fra eksport EXP-20261106-0001, men siste eksport til Leverandør Alfa er EXP-20261120-0003.»
  - «F5: Eksport EXP-20261113-0002 har allerede en godkjent import.»
  - Refusal: «Leverandør Alfa har allerede en import som venter. Godkjenn eller avvis den først.», with the link «Se importen som venter».
- **Status after upload:** «Fila «valid.xlsx» er lastet opp og venter på gjennomgang: 6 jobbrader fra eksport EXP-20261120-0003 (Leverandør Alfa).»
- **No undo before Epic 4.** A manual trial leaves Alfa blocked until `pts-reset`. The README says so.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings
- `uv run python testdata/build_examples.py`, then `git status testdata` -- expected: no change

**Manual checks:**
- After `uv run pts-reset`, upload `older-export.xlsx` and expect F5.
- Upload `valid.xlsx` and expect it to be listed. Upload it again and expect the refusal with its link.
- Check that the button is disabled until a file is chosen.

## Implementation Notes

- **F5 values.** `older_export` carries `supplier` (the supplier's name) beside `export_id` and `latest_export_id`, because the Norwegian text names the supplier and the web layer cannot read the database. `check_export` reports both F5 problems when a file is from an older export *and* that export has an approved import.
- **Service signature.** `receive_upload` takes `user` as a last argument, as the other write use cases do. `AcceptedUpload` gained `import_id`. Two reads were added: `list_pending_imports` (each item carries `row_count`, which the status after the redirect needs) and `get_import_rows(session, import_id)`, which reads the stored raw cells back as reader `FileRow`s. Story 3.3 can use it; here it serves the round-trip and restart tests.
- **Refusal error.** `SupplierHasPendingImport(AppError)` in `services/errors.py` has the code `SUPPLIER_HAS_PENDING_IMPORT` and carries `import_id` and `supplier_name`.
- **Import states.** `PENDING`, `APPROVED` and `REJECTED` are constants in `db/tables.py`. The partial unique index is named `one_pending_import_per_supplier`.
- **Raw-cell text.** A number is stored as the Decimal's own text, so the exponent and trailing zeros are kept. A date cell's text is prefixed with its value type (`date:`, `datetime:`, `time:`, `timedelta:<days>,<seconds>,<microseconds>`).
- **RACE.** The SQLite driver opens the write transaction at the first INSERT, so the reads before it take no lock. The partial unique index keeps the rule, and only that index's violation (`pending_import.supplier_id` in the SQLite message) becomes the same refusal, once the winner is read in a new transaction. Every other `IntegrityError` is `UPLOAD_FAILED`. A test runs two real threads that both pass the pending check before either writes.
- **Screen.** Rejections and the refusal are rendered in the POST response with status 200, as in Story 3.1. The refusal also says «Ingenting er lagret.» and links to `/importer#import-<id>`; the row is highlighted with `:target`. If the Importer page cannot be rendered after an `UPLOAD_FAILED`, the plain error page shows the same message.
- **JavaScript.** `static/importer.js` is loaded with `defer` and a content hash. It disables the button until a file is chosen, then on submit shows `<progress>` and «Leser fila …» in an `aria-live` region; the text comes from the page. The hint «Velg en .xlsx-fil først.» is linked to the button with `aria-describedby` and hidden once a file is chosen. It resets on `pageshow`, so the back button never leaves the button disabled. Its logic was checked in Node with a DOM stub, not in a real browser.

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | VG | F5 "highest number, not date" untested in the import service | medium | Seeded exports sort the same by number, date and ID; swapping `order_by` passes every F5 test | patch: add the test |
| 2 | VG, BH, EC | Any `IntegrityError` maps to the pending refusal when a pending import exists; the other-error and failed-re-read paths are untested | low | The branch does not check which constraint failed; no test raises `IntegrityError` | patch: map only the one-pending index (`pending_import.supplier_id` in the message), add a test that another `IntegrityError` is `UPLOAD_FAILED` |
| 3 | VG, BH | The error.html fallback after `UPLOAD_FAILED` is untested | low | Removing the inner try/except fails no test | patch: add the test |
| 4 | VG, BH | BUTTON behaviour in `importer.js` is checked only as source text | medium | No JS test setup in the repo; the Node check was not committed | defer: manual browser check now, a browser test when a JS harness exists |
| 5 | EC, BH | F3/F5/pending reads are not serialized (SQLite opens the write lock at the first INSERT) | low | One-pending is held by the index; a stale F5 pass cannot be approved, because AD-4 checks F5 again at approval (Epic 4); single local user | reject |
| 6 | EC | A loser waiting over the 5 s busy timeout gets `UPLOAD_FAILED` | low | The winning upload transaction takes milliseconds | reject |
| 7 | EC | `list_pending_imports` failing while a rejection renders gives the generic 500 | low | The generic page still says nothing changed; the database failing is outside this flow | reject |
| 8 | BH | No check constraint on `state` and `kind` | low | Only module constants are written | reject |
| 9 | BH | `_check_schema` ignores indexes | low | Only a database from unmerged development could lack the index; the missing-table case is tested | reject |
| 10 | BH | `get_import_rows` sorts unknown keys first and hides an unknown id | low | Not used in production yet; Story 3.3 defines its consumer | reject |
| 11 | BH | Disabled button has no hint for keyboard and screen-reader users | low | Nothing tells why the button is disabled | patch: a short hint linked with `aria-describedby` |
| 12 | BH | Rejections render in the POST response, not PRG | false | AD-11 renders an invalid form again in the POST response; only a successful change redirects | reject |
| 13 | BH | Spec status vs sprint status | false | The workflow sets sprint `review` in step 5 | reject |
| 14 | BH | Query name `lastet` written twice | low | Renaming the constant would break the redirect silently | patch: bind the route parameter to the constant |
| 15 | BH | `row_count in (3, 6)` and a misleading file name in two tests | low | A wrong count would pass | patch: exact counts, honest names |
| 16 | BH | README says "her" for a supplier, and has a broken line | low | Wording | patch |
| 17 | BH | Pending list does not show user and row count | low | UX lists supplier, Export ID, file name and time | reject |
| 18 | VG | `get_import_rows` column order not asserted | low | Dict equality ignores order; no production consumer yet | reject |
