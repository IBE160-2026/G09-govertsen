---
title: 'Story 1.2: Create a job'
type: 'feature'
created: '2026-12-12'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: ''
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
- [ ] `src/pts/domain/fields.py` -- field registry (key, Norwegian label, type, required, order) for the job fields of this story and the stage, stopped and weight fields; `normalize_text` and `normalize_date` returning a canonical value or an invalid marker (`dd.mm.yyyy` and `yyyy-mm-dd`) -- AD-6, AD-13
- [ ] `src/pts/domain/jobs.py` -- `validate_new_job(raw) -> result` with field error codes; `format_job_id(n)` -- AD-1, domain returns results
- [ ] `src/pts/db/` -- SQLAlchemy engine/session from settings, tables `supplier`, `job` (all job columns of the registry, `new_revision_mark`, `revision_mismatch_flag`, `delivered_date`, `closed_by_hand`), `sequence`; `create_all` -- one store
- [ ] `src/pts/services/jobs.py` -- `create_job(session, data, user) -> job_id` in one transaction, next ID from `sequence`; raises the app error with a code on invalid data -- AD-2
- [ ] `src/pts/services/seed.py` -- `seed(session)` loads Leverandør Alfa, Beta, Gamma with fixed IDs and resets the Job ID sequence; `init_database(settings)` creates tables and seeds when the file is missing; `reset_database(settings)` recreates -- AD-16
- [ ] `src/pts/web/` -- GET/POST `/jobber/ny`, template with labelled fields, supplier select, date hint `dd.mm.åååå`, errors linked by `aria-describedby`, focus on first invalid field via `autofocus`; text catalogue for error codes; «Ny jobb» button on Jobber; status message after redirect; `RequestValidationError` handler; security headers middleware -- AD-8, AD-11
- [ ] `README.md` -- document `uv run pts-reset`
- [ ] `tests/` -- domain tests for normalization and validation; service tests on a temporary SQLite file for CREATE, NEXT_ID, SAME_DRAWING, RESET; web tests for MISSING, BAD_DATE, BAD_SUPPLIER, BAD_INPUT, FRAMING and the redirect -- one test per matrix row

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

## Spec Change Log

## Review Triage Log
