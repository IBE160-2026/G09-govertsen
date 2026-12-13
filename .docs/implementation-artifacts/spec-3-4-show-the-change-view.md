---
title: 'Story 3.4: Show the change view'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-3-context.md']
baseline_commit: '607952e20ca6206c3b40d1aa331722be638f0623'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The planner cannot yet see what a pending import would change. The evaluation from Story 3.3 exists, but nothing shows it.

**Approach:**
- A pure domain function turns the evaluation into one change-view structure (AD-3). It holds the counts, the rejected rows, the warnings, the changes per job and the unchanged jobs.
- One template renders that structure at `/importer/{id}`, in the UX order.
- After an upload, the planner lands on the change view.
- The Importer list and the pending-import refusal link to it.
- A test shows that 500 rows are validated and shown in under 5 seconds.

## Boundaries & Constraints

**Always:**
- Follow AD-1, AD-2 (the GET never writes), AD-3 (one domain structure and one template, later reused for the log snapshot), AD-8, AD-11 (the filter is a query parameter, so back and reload keep it) and AD-14 (changes and counts come only from the write list).
- Use the UX order: header, summary, filter, rejected rows, warnings, changes per job (*Felt*, *I PTS nå*, *I fila*), jobs with no change.
- Values are shown through `web/display.py`.
- Never use colour alone, and never collapse warnings.
- Text is in Norwegian.

**Never:**
- No row rules or warnings are computed here (Stories 3.5, 3.6). Their sections show a short empty text until then.
- No approve or reject buttons (Epic 4).
- No FR-30 or closed-job notes.
- No change to job data.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| VALID | `valid.xlsx` uploaded after `pts-reset` | Header: file, Leverandør Alfa, EXP-20261120-0003 and upload time. Summary: 4 changed jobs, 2 unchanged, 0 rejected rows, 0 warnings. One change row per README update with the PTS value and the file value. PTS-0005 and PTS-0006 under *Ingen endring*. | N/A |
| AFTER_UPLOAD | POST of a valid file | Redirect 303 to its change view, with the upload status shown there | N/A |
| LINKS | Importer list; pending-import refusal | Each pending import links to its change view, and so does the refusal | N/A |
| FILTER | `?vis=endret`, `avvist`, `advarsler`, `alle`, or a missing or unknown value | Only that section's content shows; the current filter is marked (`aria-current`). A missing or unknown value means *Alle*. | N/A |
| EMPTY_SECTIONS | No rejected rows or warnings | «Ingen avviste rader» and «Ingen advarsler» | N/A |
| UNKNOWN | `/importer/999` or a non-number id | The Norwegian 404 page | 404 |
| LIVE | A job changed in PTS after the upload | The view shows the current value as *I PTS nå* when shown again | N/A |
| SPEED | 500 jobs exported and returned with changes | Upload and change view under 5 s (timed test) | N/A |
| NO_CHANGE | Every view of every example file | Job data identical before and after | N/A |

</frozen-after-approval>

## Code Map

- `src/pts/domain/comparison.py`:
  - `ImportEvaluation`, `RowEvaluation`, `Write`, `Case` and `Match`. Reuse them as they are.
  - Rows that are not `MATCHED` get their rejection in Story 3.5, so they are not counted or listed here.
- `src/pts/domain/change_view.py` (new):
  - `build_change_view(evaluation) -> ChangeView`, pure.
  - It holds:
    - `changed`: per job in file order, the Job ID and its writes
    - `unchanged`: Job IDs
    - `rejected` and `warnings`: empty tuples, to be filled by 3.5 and 3.6
    - counts that equal those lists
  - A job counts once, even if it is changed and has warnings.
- `src/pts/services/imports.py`:
  - `evaluate_pending_import` gives the evaluation.
  - Add `get_change_view(session, import_id)`, which returns the header (file name, supplier, Export ID, upload time) and the `ChangeView`. It reads only. An unknown id raises `AppError(UNKNOWN_IMPORT)`.
- `src/pts/web/app.py`:
  - Add `GET /importer/{import_id}` (an int path parameter) and the template `change_view.html`.
  - The POST `/importer` redirects to `/importer/{id}?lastet=1`.
  - The pending list rows and the refusal link point to `/importer/{id}`.
  - Keep the `import-<id>` anchors.
  - Set `nav_path="/importer"`.
- `src/pts/web/texts.py` -- add the section titles, summary labels, filter labels, column headers and empty texts. Follow the mockup wording in `.docs/planning-artifacts/ux-designs/ux-PTS-2026-12-04/mockups/endringsvisning.html`.
- `src/pts/web/display.py` -- use `show_value(key, value)` and `field_label`.
- `src/pts/web/static/pts.css` -- reuse `card`, `table` and `status`. Add only what the summary and filter need.
- `tests/web/test_importer_page.py` -- the upload tests expect `/importer?lastet=` today. Update them to the new redirect.

## Tasks & Acceptance

**Execution:**
- [x] `src/pts/domain/change_view.py` -- add the change-view structure and counts from the write list -- AD-3, AD-14
- [x] `src/pts/services/imports.py` -- add `get_change_view` (read only) -- FR-15a, FR-17
- [x] `src/pts/web/…` -- add the route, the template, the texts, the redirect and links, the filter and the CSS -- FR-15a, UX
- [x] `tests/` -- add:
  - domain tests for the structure and counts
  - one web test per matrix row
  - the UX section order checked in the HTML
  - SPEED as a timed test

**Acceptance Criteria:**
- Given `valid.xlsx`, when its change view is opened, then each supplier-changed cell shows the PTS value and the file value, unchanged jobs are listed, and the summary counts match.

## Design Notes

- **Example texts:**
  - «Endringsvisning» as the page title
  - «endrede jobber», «uendrede jobber», «avviste rader», «advarsler»
  - the filter labels «Alle», «Endret», «Avvist» and «Advarsler»
  - the column headers «Jobb», «Felt», «I PTS nå» and «I fila»
  - «Ingen endring»
- **Filter semantics:** «Endret» shows the changes per job, and later also the warnings of those jobs. «Avvist» shows the rejected rows. «Advarsler» shows the warnings, with their jobs' changes. Story 3.6 adds the warnings to these filters.
- **SPEED test:**
  - Create 500 jobs for one supplier through the services and generate the export.
  - Fill a date in each row with the production writer's file.
  - Time the POST upload plus the GET of the view through the test client.

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` and `uv run ruff format --check` -- expected: no findings

**Manual checks:**
- Run `uv run pts-reset`, then upload `valid.xlsx` and check the change view against `testdata/README.md`.
- Try each filter.
- Open the view from the Importer list.

## Implementation Notes

- **LIVE in Core:** a write is case 2, where D = E, so *I PTS nå* in a write always equals the exported value. A job changed in PTS after the upload makes that field case 4 or 5 and takes it out of the write list. The view is recomputed on every GET, so the job's changes and the counts follow. The tests check that, because a different *I PTS nå* value can only be shown with conflict fields (Extension).
- **Only pending imports have a live view.** `get_change_view` refuses a decided import with `UNKNOWN_IMPORT` (so 404), because AD-3 says a decided import is shown from its log snapshot. [ASSUMPTION] Epic 4 may change this.
- **Upload status:** the redirect is `/importer/{id}?lastet=1`. The change view shows the status only with that flag. Importer no longer reads `lastet`.
- **Non-number ids:** the route is `/importer/{import_id:int}`, so a non-number id matches no route and gets the 404 page. An id of 0, or one over SQLite's integer range, is refused in the service.
- **Filter:** «Advarsler» shows only the warnings section until Story 3.6 adds those jobs' changes. «Endret» shows only the changes. «Ingen endring» shows under «Alle» only.
- **A job counts once:** if a Job ID is in two matched rows (R7 comes in Story 3.5), its writes are listed together under its first row.

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | VG | «I PTS nå» is only tested with empty PTS values | medium | Every expected change row has «–»; hard-coding the column would pass | patch: test a write over an exported date and weight |
| 2 | BH | With no matched row the page says «Ingen endringer» and «Alle jobbene i fila har endringer» | low | `NO_UNCHANGED_JOBS` assumes at least one change | patch: neutral or count-based text, with a test |
| 3 | BH | `ImportChangeView` is filled by position from a SQL row | low | Reordering columns would swap str fields silently | patch: keyword arguments |
| 4 | BH | `.sr-only` lacks margin, padding, border and clip-path | low | The hidden heading can take space | patch |
| 5 | EC | `tr:target` CSS is dead now that the refusal links to the change view | low | Nothing links to the row anchor | patch: remove the rule |
| 6 | (own check) | `testdata/README.md` still says an accepted upload stays on Importer | low | Stale after the new redirect | patch |
| 7 | EC, BH | Rows not matched (unknown job, other supplier, not in export) are left out, so counts do not add up to the row count | medium | Real until Story 3.5; the frozen Never excludes row rules, and Story 3.5 (next) lists them as R6 rejections | reject |
| 8 | EC | Same Job ID in two rows lists its writes together | low | Story 3.5 rejects both rows (R7) | reject |
| 9 | EC, BH | The upload status shows again on reload of `?lastet=1` | low | Only repeats a correct confirmation; nothing is stored twice | reject |
| 10 | EC | Filter labels and sections are two mappings | low | Same module pair, covered by the filter tests | reject |
| 11 | EC | A pending import with a missing export gives 404 | false | Exports are immutable and the import has a foreign key to its export | reject |
| 12 | EC | Old `/importer?lastet=N` links lose their status | low | Such links were never stored or shared | reject |
| 13 | EC | Placeholder `rejected` and `warnings` hold nothing | low | Intended; Stories 3.5 and 3.6 fill them | reject |
| 14 | BH | Spec and sprint status differ; tasks unticked | low | Workflow sets sprint `review` in step 5; tasks ticked at verification | reject |
| 15 | BH | `get_change_view` loads the import twice; pending rule only in the caller | low | Both reads are in one read transaction; Epic 4 owns decided imports | reject |
| 16 | BH | LIVE matrix row not tested as written | false | *I PTS nå* is D, read live at every view; a test changes a job after upload and the view follows | reject |
| 17 | BH | Summary wording differs from the mockup («uendrede» vs «uendrede jobber») | low | The mockup is a sketch; the full noun is clearer | reject |
| 18 | BH | Job links built in two places and not URL-encoded | low | Job IDs are generated `PTS-nnnn` | reject |
| 19 | BH | Placeholder types are `tuple[object, ...]` | low | Story 3.5 sets the type | reject |
| 20 | BH | SPEED test may be slow on CI | low | Runs in 0.7 s against 5 s | reject |
| 21 | BH | Test helpers are duplicated between two web test files | low | No behaviour impact | reject |
