---
title: 'Story 1.3: Open a job and see its details'
type: 'feature'
created: '2026-12-12'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: '880aa56936429d254a5015fb91d9bda8dfee2844'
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
- [x] `src/pts/domain/fields.py`, `src/pts/domain/stages.py` -- registry fields and `active_stage` -- AD-6, AD-7
- [x] `src/pts/db/tables.py` -- new job columns and `HistoryEntry` -- AD-15
- [x] `src/pts/services/jobs.py`, `src/pts/services/seed.py` -- `get_job_detail`; schema check -- AD-2 reads, OLD_SCHEMA
- [x] `src/pts/web/` -- detail route and template `job_detail.html` (heading, stage steps as an ordered list with the active step marked by text, a definition list of fields, history table with header cells or the empty text), redirect after create, Norwegian labels in `texts.py` -- AD-8, AD-11
- [x] `src/pts/__main__.py` -- schema message and exit code
- [x] `tests/` -- domain tests for ACTIVE, ALL_DONE, GAP, NEW_JOB stage; service test for HISTORY order; web tests for NEW_JOB, VALUES, HISTORY, UNKNOWN, AFTER_CREATE; test for OLD_SCHEMA -- one test per matrix row

**Acceptance Criteria:**
- Given the detail page, when used by keyboard, then it has one main heading, the stage steps and history are readable as text, and nothing relies on colour alone.

## Design Notes

- Source labels (confirmed by the project owner, added to PRD §3.1): `import` Import, `manual_update` Manuell oppdatering, `delivery` Levering, `close` Lukket, `reopen` Gjenåpnet. The PRD names the sources but only shows «Import» in Norwegian.
- Stop reason labels and «Klargjøring og forsendelse» come from PRD §3.1.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Create a job, land on its detail page, and check the fields, steps and empty history text.

## Implementation Notes

- Registry: `FieldType.CHOICE` with `Field.choices`; `STOP_REASONS` holds the English values. `canonical_to_text` / `canonical_from_text` in `domain/fields.py` define the history text form (AD-13): ISO date, plain decimal, `true`/`false`, enum or text. History text that does not fit its type is shown unchanged.
- `HistoryEntry` table `history_entry`: `seq` with `sqlite_autoincrement`, so a number is never reused; `field` is nullable for events without a field; index on `job_id`.
- Schema check runs before `create_tables`: an existing table whose column set differs from the code raises `AppError(OLD_SCHEMA)`; a missing table is created as before. The file is left byte-identical (checked on a copy of a real Story 1.2 database).
- Detail is registry-driven: field list = registry minus heading fields and stages, with *Aktivt trinn* first and *Sist sendt* last. *Sist sendt* is always `–` until exports exist (Epic 2).
- Confirmation: redirect to `/jobber/{id}?opprettet=1`; the page names its own Job ID, so nothing from the URL is echoed. `/jobber` no longer reads `opprettet`; `CREATED_JOB_ID` is gone.
- When all six stages are dated, no step is marked active; *Aktivt trinn* shows «Klargjøring og forsendelse».
- History source labels «Manuell oppdatering» (`manual_update`), «Levering» (`delivery`), «Lukket» (`close`) and «Gjenåpnet» (`reopen`) were confirmed by the project owner before merge and added to PRD §3.1.
- Startup refusals: a changed table gives `OLD_SCHEMA` («laget av en annen versjon av PTS», also for extra columns); a file that is not SQLite gives `NOT_A_DATABASE`. Both print a Norwegian message, exit 1 and leave the file untouched. Source values are `pts.domain.history.SOURCES`.
- Display formatting lives in `web/display.py`; Norwegian labels in `web/texts.py`, including the schema message printed by `pts`.

## Spec Change Log

## Review Triage Log

Review 2026-12-12, three layers on the diff since `880aa56`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG).

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | EC | `__main__.py`, `services/seed.py` | A corrupt or non-SQLite database file stops `pts` with a raw traceback | low | patch | Probe: text file as `pts.sqlite3` → `DatabaseError` traceback. Fix: Norwegian message and exit 1. |
| 2 | BH, EC | `services/seed.py` `_check_schema` | A database with extra columns (newer PTS) is called «older» | low | patch | Code raises one code for both directions; fix the wording to «en annen versjon». |
| 3 | BH, EC | `services/seed.py` `_check_schema` | Only column names are compared, not types, keys or indexes | low | reject | Stories add columns; type changes without a rename are not planned, and a full comparison adds much code. |
| 4 | BH | `web/texts.py`, `domain/fields.py` | No test that every stop reason and every history source has a Norwegian label | low | patch | A value added later would show as raw English; a direct test. |
| 5 | BH | `web/texts.py` `HISTORY_SOURCES` | Four invented labels marked `[ASSUMPTION]` are not tracked for confirmation | medium | patch | Not in Implementation Notes or `issues.md`; record them so the project owner confirms. |
| 6 | BH | `pts.css` | The active step has no visual style of its own | low | patch | `step-active` has no rule; the text «Aktivt trinn» is there, but the step is not easier to spot. |
| 7 | BH, EC | `domain/stages.py` | A delivered job still shows «Klargjøring og forsendelse» | medium (unverified) | defer | Nothing sets `delivered_date` until Story 6.2. |
| 8 | VG, BH | `web/display.py` | History rows without a field, and `delivered_date` rows, are untested | medium (unverified) | defer | Nothing writes such rows until delivery and close/reopen (Stories 6.2, 9.1). |
| 9 | BH | `job_detail.html` | Delivered date and stored marks are not shown | false | reject | FR-23 lists no delivered date; flags come in Story 5.2 by design. |
| 10 | BH | `services/jobs.py` | Inner join hides a job whose supplier row is missing | false | reject | `PRAGMA foreign_keys = ON` (Story 1.2) and no supplier delete exists. |
| 11 | BH | `web/display.py` `show_time` | History times have no time zone | false | reject | Architecture conventions: local time for timestamps. |
| 12 | BH | spec notes | Byte-identical claim rests on a manual check, not a test of the real 1.2 schema | low | reject | The test checks the same property on a smaller schema. |
| 13 | BH | `services/jobs.py` `JobDetail` | Return type of `job_id` and a half-frozen dataclass | low | reject | No type checker in the project; no behaviour change. |
| 14 | BH | `sprint-status.yaml` | Story status `in-progress` while the spec is `in-review` | false | reject | Step 5 sets `review`, as in Story 1.2. |
| 15 | EC | `web/app.py` | `?opprettet=1` shows the confirmation on reload or for an old job | low | reject | Same as Story 1.2 #7; only a typed or reloaded URL, no data changes. |
| 16 | EC | `domain/fields.py` | History text `NaN` or non-canonical ISO dates are shown oddly | low | reject | Only canonical text is ever written (AD-13). |
| 17 | EC | `web/display.py` | Supplier history shows an id | false | reject | Supplier is locked in files and editing makes no history (Story 6.1). |
| 18 | EC | `web/display.py` | Whitespace-only text shows blank | false | reject | `normalize_text` stores blank text as `None`. |
| 19 | EC | `services/jobs.py` | Job and history are read in two snapshots | low | reject | One planner; the page is read-only. |
