---
title: 'Story 1.2: Create a job'
type: 'feature'
created: '2026-12-12'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: '6a82acce862bc3bd52f94039315cde93923bbcef'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The planner cannot register a job, so nothing can be followed, and no supplier exists to assign one to.

**Approach:** Add the database, the job and supplier data, a seed service with three fictional suppliers, and a Norwegian «Ny jobb» form reached from Jobber that creates a job through one service. Close the two items deferred to this story: a Norwegian page for invalid request input, and headers that stop other sites framing PTS.

## Boundaries & Constraints

**Always:** AD-1, AD-2, AD-6, AD-8, AD-9, AD-11, AD-13, AD-16; Norwegian screen text; fictional data only; one transaction per create; GET never writes.

**Never:** Job list, job detail, editing, history entries for creation, stage-date input, login, JavaScript build step, migrations.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| CREATE | Room, drawing number, revision, supplier, due date `27.11.2026`, no area | Job `PTS-0001` stored: open, no stage dates, Stoppet Nei; redirect to Jobber with the status message «Jobb PTS-0001 er opprettet» and the «Ny jobb» button | N/A |
| NEXT_ID | Two jobs created | `PTS-0001`, then `PTS-0002`; never reused | N/A |
| SAME_DRAWING | Drawing number already used | Second job with its own Job ID | N/A |
| MISSING | A required field empty or blank | Nothing stored; error at each field; input kept; focus on first invalid field | 200 re-render |
| BAD_DATE | Due date `31.02.2026` or `i morgen` | Nothing stored; date error at the field | 200 re-render |
| ISO_DATE | Due date `2026-11-27` | Accepted as 27.11.2026 | N/A |
| BAD_SUPPLIER | Supplier id not in database | Nothing stored; supplier error | 200 re-render |
| NO_DB | First start, no database file | Tables created and three suppliers seeded | N/A |
| RESET | Reset command | Database recreated with the seed; Job ID starts at `PTS-0001` | N/A |
| BAD_INPUT | Request fails FastAPI validation | Norwegian error page, no JSON | 400 |
| FRAMING | Any response | `Content-Security-Policy` with `frame-ancestors 'none'` and `X-Frame-Options: DENY` | N/A |

**Decision (project owner, 2026-12-12):** after saving, the planner lands on Jobber with a status message naming the Job ID. Story 1.3 may change the target to the job detail.

</frozen-after-approval>

## Code Map

- `src/pts/web/app.py` -- `create_app`, `PAGES`, `render`, error handlers; add routes, startup DB init, validation handler, security headers. Keep the `/jobber` placeholder route but give it a «Ny jobb» button.
- `src/pts/web/security.py` -- `local_only` middleware (Host, Origin); POST forms must send same-origin, which browsers do.
- `src/pts/settings.py` -- `database_path`, `data_dir`; only place reading config (AD-9).
- `src/pts/clock.py` -- not needed by this story.
- `src/pts/__main__.py` -- `main()`; add `reset()` entry point. `pyproject.toml` `[project.scripts]` gets `pts-reset`.
- `src/pts/{domain,db,services}/__init__.py` -- empty packages to fill.
- `tests/web/test_shell.py` -- fixture `client` with `Settings()`; switch to a `tmp_path` data dir so tests never touch `data/`.
- `tests/test_layers.py` -- AD-1 test, must keep passing.
- `.docs/implementation-artifacts/deferred-work.md` -- the 422 and framing entries are closed by this story.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/fields.py` -- field registry (key, Norwegian label, type, required, order) for the job fields of this story and the stage, stopped and weight fields; `normalize_text` and `normalize_date` returning a canonical value or an invalid marker (`dd.mm.yyyy` and `yyyy-mm-dd`) -- AD-6, AD-13
- [x] `src/pts/domain/jobs.py` -- `validate_new_job(raw) -> result` with field error codes; `format_job_id(n)` -- AD-1, domain returns results
- [x] `src/pts/db/` -- SQLAlchemy engine/session from settings, tables `supplier`, `job` (all job columns of the registry, `new_revision_mark`, `revision_mismatch_flag`, `delivered_date`, `closed_by_hand`), `sequence`; `create_all` -- one store
- [x] `src/pts/services/jobs.py` -- `create_job(session, data, user) -> job_id` in one transaction, next ID from `sequence`; raises the app error with a code on invalid data -- AD-2
- [x] `src/pts/services/seed.py` -- `seed(session)` loads Leverandør Alfa, Beta, Gamma with fixed IDs and resets the Job ID sequence; `init_database(settings)` creates tables and seeds when the file is missing; `reset_database(settings)` recreates -- AD-16
- [x] `src/pts/web/` -- GET/POST `/jobber/ny`, template with labelled fields, supplier select, date hint `dd.mm.åååå`, errors linked by `aria-describedby`, focus on first invalid field via `autofocus`; text catalogue for error codes; «Ny jobb» button on Jobber; status message after redirect; `RequestValidationError` handler; security headers middleware -- AD-8, AD-11
- [x] `README.md` -- document `uv run pts-reset`
- [x] `tests/` -- domain tests for normalization and validation; service tests on a temporary SQLite file for CREATE, NEXT_ID, SAME_DRAWING, RESET; web tests for MISSING, BAD_DATE, BAD_SUPPLIER, BAD_INPUT, FRAMING and the redirect -- one test per matrix row

**Acceptance Criteria:**
- Given a fresh clone, when the README steps are followed, then «Ny jobb» creates a job without any other setup.
- Given the full test suite, when run from any folder, then all tests pass and no test writes to `data/`.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Start the app, open Jobber, click «Ny jobb», save an empty form, then a valid one; check the field errors, the focus and the confirmation.

## Implementation Notes

- The registry order is the position in `FIELDS` (FR-7 order, with area after room); each field also records whether it is a locked, editable or absent supplier-file column (AD-6).
- `validate_new_job(raw, supplier_ids)` takes the known supplier IDs as plain data, so the BAD_SUPPLIER check stays in the domain. Codes: `required`, `invalid_date`, `unknown_supplier`, `invalid_value` (a non-text value; never treated as empty, AD-6). Date patterns use ASCII digits only; a `datetime` is not accepted yet and is left to the file parser.
- `create_job` must get a fresh session (it calls `session.begin()`); the web layer opens one per request. The sequence is advanced with an UPDATE before the read, so the write lock is held. A refused job uses no Job ID.
- The job row stores `created_by` with the configured user name, since creation has no history entry. The table holds the registry fields of this story only; stop reason, expected delivery date and comment arrive with the stories that need them (reset rebuilds the file; no migrations).
- Web never imports SQLAlchemy: `init_database` returns a session factory kept in `app.state.sessions`; the database is opened and, on first start, seeded inside `create_app`.
- The POST form takes every field as optional text, so a missing field is a field error (200), not a validation error. The `RequestValidationError` handler is therefore tested on a test-only route with an integer parameter.
- The confirmation is the query parameter `opprettet`, echoed only when it is a well-formed Job ID. On Ny jobb the nav item Jobber is marked with `aria-current="true"`.
- Tests run in a temporary working folder (autouse fixture in `tests/conftest.py`), so a relative `data/` can never reach the repository.
- Found in the project owner's browser check: the browser kept the old stylesheet, so the new form looked unstyled until a hard refresh. The stylesheet link now carries a version from the file's hash (`pts.css?v=…`), so a changed stylesheet is always fetched.

## Spec Change Log

## Review Triage Log

Review 2026-12-12, three layers on the diff since `6a82acc`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG). One row per distinct claim; sources list every layer that raised it.

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | BH, EC, VG | `web/app.py` `unexpected_error`, `web/security.py` | 500 page has no CSP or X-Frame-Options; framing test has no 500 or 400 case | medium | patch | Probe: `/crash` → 500 with both headers `None`. Starlette serves the Exception handler outside user middleware. Matrix FRAMING says any response. |
| 2 | EC | `domain/jobs.py` `_supplier_id` | Supplier value of over 4300 digits gives 500 | low | patch | Probe: 5000 digits → 500 (`int()` limit). Only a hand-made request; fix is a length check. |
| 3 | BH, EC, VG | `services/seed.py` `_open_database` | A database file that exists but was never seeded (killed first start) is never seeded; every create then fails | low | patch | Code seeds only when the file is missing. Fix: seed when the sequence row is missing. VG: cleanup path untested. |
| 4 | BH, EC | `services/seed.py` `reset_database` | Leftover `-journal`/`-wal`/`-shm` files survive reset | low | patch | Code deletes only the main file; direct deletion of the side files. |
| 5 | BH, EC | `services/seed.py` `reset_database` | Reset while the app runs loses data or raises; no confirmation | low | reject | README and command say to stop the app first; one local planner. |
| 6 | EC | `services/jobs.py` `create_job` | Supplier read runs outside the transaction (pysqlite emits BEGIN late) | low | reject | True for pysqlite, but suppliers are never deleted (no delete in FR-4) and there is one user, so the read cannot go stale. |
| 7 | BH, EC | `web/app.py` `/jobber` | `?opprettet=PTS-9999` shows a confirmation for a job that does not exist; shows again on reload | low | reject | Only a typed URL; no data changes. |
| 8 | EC | `job_new.html` | Supplier `01` loses its selection on re-render | low | reject | The select only sends plain ids. |
| 9 | BH, EC | `domain/fields.py` `normalize_date` | Any four-digit year is accepted (0001, 9999) | medium (unverified) | defer | Excel cannot show dates before 1900; matters when the supplier file is written (Epic 2). |
| 10 | BH, EC | `domain/jobs.py`, `job_new.html` | Text fields have no length limit | medium (unverified) | defer | Excel cell limit is 32,767 characters; settle with the supplier file (Epic 2). |
| 11 | EC | `db/tables.py` `DecimalText` | NaN or exponent decimals stored as text | false | reject | No code path writes weight in this story. |
| 12 | BH | `sprint-status.yaml` | Story status `in-progress` while spec is `in-review` | false | reject | Step 5 of `bmad-build` sets `review`; the order is by design. |
| 13 | BH | spec | Deviations only in Implementation Notes, not the Spec Change Log | false | reject | The Change Log is for review loopbacks; the notes record the decisions. |
| 14 | BH | `tests/test_layers.py` | Layer test still checks only the domain, now that web, services and db have code | medium | patch | Deferred item said to extend it when the layers get code; they now have code. |
| 15 | BH | `services/seed.py` | An old database from before a schema change gives SQL errors, not a message to run `pts-reset` | medium (unverified) | defer | No schema change yet; first reachable when Story 1.3 adds job columns. |
| 16 | BH | `db/tables.py` | No `created_at` on a job | low | reject | Not required by FR-1; history starts with later changes. |
| 17 | BH | `web/app.py` `invalid_request` | 400 handler logs nothing | low | reject | Not an unexpected error; nothing is changed. |
| 18 | BH | `services/suppliers.py` | Binary sort puts Æ, Ø, Å and lowercase names wrong | low | reject | Demo names only; supplier names come with FR-4 (Extension). |
| 19 | BH | `job_new.html` | The alert does not list the invalid fields | low | reject | UX asks for errors at the field and focus on the first; both are met. |
| 20 | VG | `services/seed.py` | Cleanup after a failed first seed is untested | medium | patch | Same fix as #3, with a test. |
