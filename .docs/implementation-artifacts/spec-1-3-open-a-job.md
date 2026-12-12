---
title: 'Story 1.3: Open a job and see its details'
type: 'feature'
created: '2026-12-12'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: ''
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A created job cannot be seen anywhere, so the planner cannot tell where it stands.

**Approach:** Add a job detail page at `/jobber/{job_id}` that shows every FR-23 field except flags, the six stage dates as steps, the computed active stage and the history, newest first. Add the remaining job columns and the history table, send the planner to the new job after «Ny jobb», and refuse to start on a database from an older schema with a clear message.

## Boundaries & Constraints

**Always:** AD-1, AD-2, AD-6, AD-7, AD-8, AD-11, AD-13, AD-15; Norwegian screen text; dates `dd.mm.yyyy`, decimal comma, empty as `–`; GET never writes.

**Never:** Flags (Story 5.2), actions *Rediger*, *Ny revisjon*, *Registrer levert* (Stories 6.1, 1.4, 6.2), job list (5.1), writing history entries from the app, migrations.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| NEW_JOB | Job just created, area empty | Heading Job ID, drawing, «Rev. A»; all six stages `–`; Aktivt trinn Material; Område `–`; Stoppet Nei; Sist sendt `–`; «Ingen historikk ennå.» | N/A |
| ACTIVE | Material and Sveiset dated, rest empty | Aktivt trinn Kontrollert | N/A |
| ALL_DONE | All six stages dated | Aktivt trinn Klargjøring og forsendelse | N/A |
| GAP | Material empty, Sveiset dated | Aktivt trinn Material (first stage without a date) | N/A |
| VALUES | Weight 42.5, Stoppet yes, reason `missing_material`, expected 07.12.2026, comment | «42,5», «Ja», «Mangler materiale», «07.12.2026», comment text | N/A |
| HISTORY | Three entries in test data | Newest first by sequence number; each shows time `dd.mm.yyyy hh:mm`, user, source, field label, old and new value | N/A |
| UNKNOWN | `/jobber/PTS-9999` or `/jobber/xyz` | Norwegian «Siden finnes ikke» page | 404 |
| AFTER_CREATE | «Ny jobb» saved | Redirect to the new job's detail with «Jobb PTS-0001 er opprettet» | N/A |
| OLD_SCHEMA | Database file whose tables lack a current column | `pts` stops with a Norwegian message to run `uv run pts-reset`; no data changed | exit 1 |

**Decision (project owner, Story 1.2):** Story 1.3 may move the landing page after «Ny jobb» to the job detail; this story does so.

</frozen-after-approval>

## Code Map

- `src/pts/domain/fields.py` -- `FIELDS` registry; add `stop_reason` (Årsak til stopp, enum: `drawing_issue`, `missing_material`, `check_requested`, `other`), `expected_delivery_date` (Forventet dato levert), `comment` (Kommentar / avviksbeskrivelse), in FR-7 order after `stopped`. `STAGE_KEYS`, `_STAGE_LABELS` give stage labels.
- `src/pts/db/tables.py` -- `Job`; add the three columns; add `HistoryEntry` (AD-15: `seq` primary key, `job_id`, `source`, `import_id` nullable without foreign key, `user`, `time`, `field`, `old_value`, `new_value` as canonical text). `test_ad6_job_table_has_a_column_for_every_registry_field` must keep passing.
- `src/pts/services/seed.py` -- `_open_database`; add the schema check here (compare each table's columns with `Base.metadata`), raising the app error with a code.
- `src/pts/services/jobs.py` -- add `get_job_detail(session, job_id)` returning plain data with history ordered by `seq` descending, or None.
- `src/pts/domain/` -- new `active_stage(job_dates) -> key` per PRD glossary (first stage without a date; all dated → `preparation_and_shipping`).
- `src/pts/web/app.py` -- `CREATED_JOB_ID`, `/jobber` and `/jobber/ny`; route `/jobber/{job_id}` must be declared after `/jobber/ny`. Redirect target changes to the detail.
- `src/pts/web/texts.py` -- one catalogue for Norwegian texts (AD-8): add stage, active stage, stop reason and source labels.
- `src/pts/__main__.py` -- `main()` prints the schema message and exits 1 on the schema error.
- `src/pts/web/templates/jobs.html` -- keeps working; the confirmation moves to the detail.
- `tests/web/test_new_job_page.py` -- redirect tests change from `/jobber?opprettet=` to the detail.

## Tasks & Acceptance

**Execution:**
- [ ] `src/pts/domain/fields.py`, `src/pts/domain/stages.py` -- registry fields and `active_stage` -- AD-6, AD-7
- [ ] `src/pts/db/tables.py` -- new job columns and `HistoryEntry` -- AD-15
- [ ] `src/pts/services/jobs.py`, `src/pts/services/seed.py` -- `get_job_detail`; schema check -- AD-2 reads, OLD_SCHEMA
- [ ] `src/pts/web/` -- detail route and template `job_detail.html` (heading, stage steps as an ordered list with the active step marked by text, a definition list of fields, history table with header cells or the empty text), redirect after create, Norwegian labels in `texts.py` -- AD-8, AD-11
- [ ] `src/pts/__main__.py` -- schema message and exit code
- [ ] `tests/` -- domain tests for ACTIVE, ALL_DONE, GAP, NEW_JOB stage; service test for HISTORY order; web tests for NEW_JOB, VALUES, HISTORY, UNKNOWN, AFTER_CREATE; test for OLD_SCHEMA -- one test per matrix row

**Acceptance Criteria:**
- Given the detail page, when used by keyboard, then it has one main heading, the stage steps and history are readable as text, and nothing relies on colour alone.

## Design Notes

- Source labels `[ASSUMPTION]`: `import` Import, `manual_update` Manuell oppdatering, `delivery` Levering, `close` Lukket, `reopen` Gjenåpnet. The PRD names the sources but only shows «Import» in Norwegian.
- Stop reason labels and «Klargjøring og forsendelse» come from PRD §3.1.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Create a job, land on its detail page, and check the fields, steps and empty history text.

## Implementation Notes

## Spec Change Log

## Review Triage Log
