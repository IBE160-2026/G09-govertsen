# Project Log — PTS (Production Tracking System)

What was done, in which order, and why, from the start of the project to today. Each phase links to the documents, review reports, session logs and commits that show the work in detail.

- **Session logs** (task, plan, choices, result per working session): `.logs/radmila/`
- **Open and resolved points:** `.logs/radmila/issues.md`
- **Requirement changes with reasons:** brief *Change Log* and PRD §0.1
- **Traceability from success criterion to FR, story and test:** `.docs/planning-artifacts/traceability.md`

## How AI was used

**Tools.** Claude Code, with the models Claude Sonnet 5, Claude Sonnet 5.5 and Claude Opus 5.5. Each AI-assisted commit names its model in a `Co-Authored-By` line, so `git log` shows which model took part in which change.

**Method.** BMAD v6.12.4 for Claude Code, installed before PRD work started. The BMAD steps used, in order:

| Step | Used for |
|---|---|
| `bmad-prd` | PRD v1 and v2 |
| `bmad-review` | Structure, prose and requirement reviews of the PRD |
| `bmad-ux` | UX spines and mockups |
| `bmad-architecture` | Architecture spine |
| `bmad-create-epics-and-stories` | Epics, stories and their readiness review |
| `bmad-sprint-planning` | Sprint status and traceability |
| `bmad-build` | Building each story from a spec, with review |
| `bmad-project-context` | Agent instructions in `AGENTS.md` |

Brief v1 and v2 were written with Claude Code before BMAD was installed. v1 was written from the project owner's case description (`PTS.docx`).

**Independent reviewer agents.** Separate AI agents, with no part in writing the work, checked it before approval:
- UX and architecture reviewer gates: `review-rubric.md` and `review-accessibility.md` in the UX folder, `reviews/review-rubric.md` and `reviews/review-adversarial.md` in the architecture folder.
- Readiness reviews of the epics, before and after the fixes (`epics-review.md`, `implementation-readiness.md`).
- Code review of each story in three layers: *Blind Hunter* (looks at the diff only), *Edge Case Hunter* (edge cases, checked against the spec) and *Verification Gap* (whether the tests prove what the code claims). Every finding is verified against the code and logged with a verdict in the story spec.

**Session-log skill.** `sesjonslogg`, provided by the lecturer, logs every working session (task, plan, choices, result, open points) in `.logs/radmila/`, and keeps open points in `issues.md`.

**Control by the project owner.**
- Every planning step was drafted with AI and approved or corrected by the project owner.
- Inferences are marked `[ASSUMPTION]` until confirmed.
- Requirement changes go to the PRD first, then architecture, stories and code.
- Agents follow the rules in `AGENTS.md`. Each story gets its own branch and pull request, merged only after the project owner has checked it and says merge.

## Overview

| # | Phase | Result | Status |
|---|-------|--------|--------|
| 1 | Start and product brief v1 | Repository, brief v1 | Done |
| 2 | Lecturer feedback on the brief | `tilbakemelding-product-brief.md` | Done |
| 3 | Tooling | Session-log skill, BMAD installed | Done |
| 4 | Brief v2 and v3 | Brief rewritten after feedback | Done |
| 5 | PRD v1 and brief v4 | PRD `final` | Done |
| 6 | Lecturer feedback on the PRD | `tilbakemelding-prd.md` | Done |
| 7 | PRD v2 and brief v5 | Stage model, Core/Extension, answer to lecturer | Done |
| 8 | UX, architecture, epics, sprint plan, brief v6 | UX and architecture final; 36 stories | Done |
| 9 | Build: Story 1.1 | App shell, tests, review | Done |
| 10 | Open questions decided, epics approved | PRD §10 closed, brief v7, epics `final` | Done |
| 11 | Agent instructions | `AGENTS.md`, branch per story | Done |
| 12 | Build: Story 1.2 | Create a job, database, seed, reset | Done |
| 13 | Build: Story 1.3 | Job detail page, history, schema check | Done |
| 14 | Build: Story 1.4 | Register a new drawing revision | Done |
| 15 | Build: Story 2.1 | Generate and download a supplier file | Done |
| 16 | Build: Story 2.2 | Fixed Norwegian template and input rules | Done |
| 17 | Build: Story 2.3 | Revision marks in the file, demo data, `valid.xlsx` | Done |

## 1. Start and product brief v1

- Group repository created for IBE160 by the lecturer (`57e8cee`).
- First product brief for PTS: an internal web app to follow production jobs at external suppliers, who report through a controlled Excel file (`cb4be4a`).

## 2. Lecturer feedback on the brief

- Feedback in `tilbakemelding-product-brief.md` (`56f6328`): "good starting point with adjustments".
- Main points: testable success criteria, concrete Excel template and validation rules, decide users and login for v1, narrow the scope, fictional data only.
- It also gives the grading model for part 1. Process and AI control (a traceable path from plan to app) weigh 30 %. This is why every later step links back to the brief and PRD.

## 3. Tooling

- The lecturer added the `sesjonslogg` skill and its instructions, so each working session is logged with task, plan, result and open points (`f8a90c7`, `962da75`).
- Installed the BMAD Method for Claude Code (`a0291ee`).

## 4. Brief v2 and v3

- **v2** (`01b3474`) answered the feedback point by point:
  - nine testable success criteria
  - an Excel template with locked and editable columns
  - validation rules
  - one internal user with no login
  - a narrowed v1 and fictional data
- **v3** (`2781a00`) added Excel dropdowns, file-level checks F1–F4, revision marking, and several pending imports.
- The brief moved into the BMAD folder `.docs/planning-artifacts/briefs/` (`90da8e4`).
- Session log: `.logs/radmila/999-2026-11-08-17-00-29-product-brief-v3.md`.

## 5. PRD v1 and brief v4

- PRD written with `/bmad-prd` (`fdcef6b` … `965c0ce`). It defines:
  - FR-1–FR-30 with Core/Extension priority
  - rule IDs F/R/W
  - success metrics SM-1–SM-16, user journeys UJ-1–UJ-6 and NFR-1–NFR-11
- The supplier Excel template is generated by `make_template.py`.
- Checks before `final`:
  - reconciled with the brief and with the lecturer feedback
  - quality rubric
  - structure and prose review with `bmad-review`
- Brief updated to v4 so it agrees with the PRD.
- Documents: `.docs/planning-artifacts/prds/prd-PTS-2026-11-08/`.
- Session log: `.logs/radmila/998-2026-11-08-18-07-31-prd.md`.

## 6. Lecturer feedback on the PRD

- Feedback in `prd-PTS-2026-11-08/tilbakemelding-prd.md` (`ee1bcd9`). Points 4.1–4.4 cover:
  - the conflict rule, which was defined in several places
  - a Core scope that was too large
  - revision mismatch
  - the remaining assumptions

## 7. PRD v2 and brief v5

- A review of a real production status file showed the model had to change. The file is kept outside the repository and contains no data copied into it. The PRD was rewritten as v2 (`e079466` … `9e7c5e2`):
  - one job is one drawing, with progress as dates per stage
  - *Stopped* is its own field
  - *Delivered* closes the job
- Lecturer points answered:
  - one W14/W15 rule, with a choice per field on conflict
  - Core/Extension split of FR-14, 15, 27 and 29, and a Core minimum of 22 requirements
  - new file check F5
  - all assumptions confirmed
- Addendum, brief v5 and the Excel templates updated, with fictional `DEMO-…` drawings.
- Written answer to the lecturer's reflection questions: `response-to-prd-feedback.md` (`c489511`).
- Session log: `.logs/radmila/998-2026-11-08-18-07-31-prd.md` (second entry).

## 8. UX, architecture, epics and sprint plan

- **Requirements:** supplier-reported weight (kg) with rule R8, and FR-32 (theme and text size, last extension). Brief updated to v6 (`279c12d`, `fc89acf`).
- **UX** with `bmad-ux`:
  - outcome: progress overview, searchable job list, read-only table plus edit form
  - files: `DESIGN.md`, `EXPERIENCE.md`, mockups
  - checked by reviewer agents, with accessibility and rubric reports (`75dbabb` … `051d1d2`)
- **Architecture** with `bmad-architecture`:
  - choice: Python, FastAPI, SQLite, server-rendered HTML and openpyxl, as one local app with no external services
  - reviewed by agents (`f6c6b2e`, `bacd65f`)
  - reasons in `architecture-PTS-2026-12-04/rationale.md` (`b8e9c34`)
- **Epics and stories:** 10 epics and 36 stories (`8e334a1`). The readiness review led to split stories and missing criteria being added (`5a5aa93`). Approved later, see phase 10.
- **Sprint plan and traceability table:** `sprint-status.yaml`, `implementation-readiness.md`, `traceability.md` (`ac58835`).
- Session log: `.logs/radmila/997-2026-12-04-11-30-00-ux-arkitektur-og-stories.md`.

## 9. Build: Story 1.1 — set up the project

- **Built** with `bmad-build` from spec `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md` (`4b680b3`):
  - layered project with a local web shell, Norwegian side navigation and placeholder pages
  - settings, clock and request protection (local host only, Origin check)
  - 22 tests
- **Checked in the browser** by the project owner.
- **Reviewed** by three independent AI agents (Blind Hunter, Edge Case Hunter, Verification Gap):
  - 28 distinct claims, each verified against the code and logged with a verdict in the spec's *Review Triage Log*
  - 8 fixed (`1089231`), including a malformed Host giving 500, wrong error title, tests that passed vacuously, and missing tests for logging, the 404 page and the 127.0.0.1 binding
  - 4 deferred to `.docs/implementation-artifacts/deferred-work.md`
  - the rest rejected with reasons
- **Acceptance criterion verified:** a fresh clone run by the README steps installs, passes 25 tests and serves the app on 127.0.0.1 (`8e4e435`).
- Session log: `.logs/radmila/996-2026-12-04-12-03-10-story-1-1-prosjektoppsett.md`.

## 10. Open questions decided and epics approved

- The project owner went through the epic order and the stories, and approved them.
- The five open questions in PRD §10 were decided, each as suggested, and written into the requirements (FR-12, R6, FR-15b, FR-19, FR-24). Brief v7 and the architecture spine follow (`1080259`).
- Epics cleaned up: pending markers removed, split stories got their own user story, and the F5 criteria moved to the story that builds them.
- An independent agent re-checked readiness. All earlier blockers were resolved. The remaining minor findings were fixed, and `epics.md` is `final`. Result in `.docs/planning-artifacts/implementation-readiness.md`.

## 11. Agent instructions

- `bmad-project-context` turned the old `CLAUDE.md` into `AGENTS.md`: policy, where things are, how to run and verify, the architecture rules that must hold in code, and the session-log rule. Nothing was removed; outdated paths were corrected. `CLAUDE.md` now only imports `AGENTS.md` (`d5718cf`).
- New rules decided by the project owner: one branch and one pull request per story, merged only by the project owner. After Story 1.2 she changed it: an agent may merge once she has checked the story and says merge (`b58dcf3`).
- Added the section *How AI was used* to this log.

## 12. Build: Story 1.2 — create a job

- First story on its own branch (`story-1-2-create-a-job`) with a pull request for the project owner to merge.
- Spec `.docs/implementation-artifacts/spec-1-2-create-a-job.md`, approved after one owner decision: after saving, the planner lands on Jobber with a confirmation.
- **Built** by an implementation agent from the spec:
  - field registry and date rules in the domain
  - SQLite tables, a create-job service in one transaction, and a seed with three fictional suppliers
  - `uv run pts-reset`
  - the Norwegian «Ny jobb» form with errors at each field
  - the two items deferred from Story 1.1: a Norwegian page for invalid requests, and headers that stop framing
- **Reviewed** by the same three independent agents as Story 1.1. Of 20 distinct claims, 6 were fixed, including the 500 page missing the anti-framing headers, a database left unseeded after an interrupted first start, and the layer test extended to all layers. 3 were deferred to the stories where they matter, and the rest were rejected with reasons in the spec.
- The project owner's browser check found that the browser kept the old stylesheet. The stylesheet link now carries a version (`0d6bfef`). 125 tests pass, and Ruff reports nothing.
- Merged into `main` through pull request #1 after the project owner's check.

## 13. Build: Story 1.3 — open a job

- Built on its own branch from spec `.docs/implementation-artifacts/spec-1-3-open-a-job.md`, as far as possible without the project owner, as she asked. The open choices were decided by Claude and recorded in the spec:
  - after «Ny jobb» the planner lands on the new job, an option the owner had allowed in Story 1.2
  - Norwegian names for history sources, marked `[ASSUMPTION]`
- **Built:**
  - the job detail page, with the six stages as steps, the active stage, every FR-23 field except flags, and the history, newest first
  - the remaining job columns and the history table
  - a refusal to start on a database from another version or a file that is not a PTS database, with a Norwegian message to run `pts-reset`; this closes a deferred item from Story 1.2
- **Reviewed** by the three agents. Of 19 distinct claims, 5 were fixed, 2 were deferred to the delivery and close stories, and the rest were rejected with reasons in the spec.
- 162 tests pass, and Ruff reports nothing.
- The project owner checked the job page in the browser and confirmed the history source names, which were then added to PRD §3.1. Merged into `main` through pull request #2.

## 14. Build: Story 1.4 — register a new drawing revision

- Built on its own branch from spec `.docs/implementation-artifacts/spec-1-4-register-a-new-drawing-revision.md`, without the project owner, as she asked.
- **Built:** a «Ny revisjon» button on the job page and a form. A different revision sets the new-revision mark and clears the revision mismatch flag; the same revision changes nothing. Stage dates are never touched, and no history is written (PRD §7.2). The domain decides both stored flags (AD-7).
- **Decided by Claude, recorded in the spec:** a form page rather than a dialog; revisions compared exactly after trimming spaces, so «b» and «B» differ.
- **Spec error:** the spec said 400 for an empty field, while «Ny jobb» re-renders with 200. Changed to 200 and named in the pull request for the owner.
- **Reviewed** by the three agents: of 14 claims, 7 were fixed, 1 deferred to Epic 2 and the rest rejected with reasons in the spec.
- 211 tests pass, and Ruff reports nothing.
- The project owner checked «Ny revisjon» in the browser and merged it into `main` through pull request #3. This completes Epic 1.

## 15. Build: Story 2.1 — generate and download a supplier file

- Epic 2 context compiled from the planning artifacts. Built on its own branch from spec `.docs/implementation-artifacts/spec-2-1-generate-and-download-a-supplier-file.md`.
- **Built:**
  - the Leverandører screen, with each supplier's last sent date and a «Lag leverandørfil» button
  - the Excel writer, which never writes a formula
  - the immutable export: in one transaction PTS reads the open jobs, allocates the Export ID, saves the file and stores every cell value; on any failure nothing is left behind
  - a confirmation page that starts the download, and «Sist sendt» on the job page
- **Decided by Claude, recorded in the spec:** Export ID `EXP-yyyymmdd-nnnn` from one global sequence; the file is named after the Export ID; template styling, validation and revision marking are left to Stories 2.2 and 2.3.
- **Reviewed** by the three agents: of 19 claims, 10 were fixed, 1 deferred to Story 2.2 (control characters in text) and the rest rejected with reasons in the spec.
- 280 tests pass, and Ruff reports nothing.
- The project owner generated a file in the browser; Claude read it back and confirmed columns, order and values. Merged into `main` through pull request #4.

## 16. Build: Story 2.2 — the fixed Norwegian template

- Built on its own branch from spec `.docs/implementation-artifacts/spec-2-2-apply-the-fixed-norwegian-template.md`. The template draft from the PRD phase was the reference.
- **Built:**
  - the supplier file gets the sheets «Instruksjoner», «Jobber» and «Lister», grey locked and yellow editable columns, protection without a password, dropdowns, date and weight checks, red and orange highlights, and Norwegian instructions
  - input rules so every stored value can be written to Excel: dates 01.01.2000–31.12.2099, length limits, no control or invisible characters; this closes the input items deferred from Epic 1
- **Assumed by Claude, marked `[ASSUMPTION]` for the owner:** the date range and the length limits.
- **Reviewed** by the three agents: of 16 claims, 10 were fixed, 1 small spec deviation is named in the pull request, and the rest were rejected with reasons in the spec. A line break in a comment, wrongly refused at first, is now allowed.
- 414 tests pass, and Ruff reports nothing.
- The project owner checked the file in Excel, accepted the limits, and merged it into `main` through pull request #5.

## 17. Build: Story 2.3 — mark new revisions in the file

- Built on its own branch from spec `.docs/implementation-artifacts/spec-2-3-mark-new-revisions-in-the-file.md`.
- **Built:**
  - a job with a new-revision mark gets red Revisjon and Revisjonsmerknad cells and «NY REVISJON» in the file; the export clears the mark on exactly the jobs in the file, in the same transaction
  - demo data loaded by `uv run pts-reset` through the production code (AD-16): 11 fictional jobs for three suppliers, three exports with fixed IDs, and one job with a new revision after its export
  - `testdata/valid.xlsx`, built by the production writer from a seeded export, with its expected result in `testdata/README.md`; a test fails if the file drifts from the seed in values or structure
- **Assumed by Claude, marked `[ASSUMPTION]`:** demo data loads only on `pts-reset`; the first start has only the three suppliers.
- **Reviewed** by the three agents: of 13 claims, 11 were fixed and 2 rejected as false.
- 446 tests pass, and Ruff reports nothing.
- The project owner checked it and merged it into `main` through pull request #6. This completes Epic 2.

## 18. Build: Story 3.1 — read a returned file safely (F1–F4)

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-1-read-a-file-safely-and-run-f1-to-f4.md`. Epic 3's requirements were first compiled into `.docs/implementation-artifacts/epic-3-context.md`.
- **Built:**
  - an upload on Importer; a safe reader checks size (5 MB), unpacked size (50 MB), zip and macro content before parsing, and reads sheet «Jobber» as typed raw cells without evaluating formulas or following links
  - the file checks in the order F1, F2 (reported with a missing Export ID), F4, F3, each with its rule ID and the problem in Norwegian; a rejected file is never stored
  - an accepted file is kept under a generated name in the data folder; `pts-reset` also empties it
  - `not-xlsx.csv`, `wrong-template.xlsx` and `empty.xlsx` in `testdata/`, built from the seeded exports, with their expected results documented and tested
- **Assumed by Claude, marked `[ASSUMPTION]`:** until Story 3.2 an accepted file only gets a confirmation message; extra columns in the file are ignored.
- **Reviewed** by the three agents: of 18 claims, 9 were fixed (among them a size cap that now stops a too large upload before it is read), 8 rejected with reasons, and 1 deferred (very many blank formatted rows).
- 539 tests pass, and Ruff reports nothing.
- The project owner checked it in the browser and merged it into `main` through pull request #7.

## 19. Build: Story 3.2 — check the export (F5) and keep a pending import

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-2-check-the-export-f5-and-keep-a-pending-import.md`.
- **Built:**
  - file check F5 in the domain: a file from an older export than the supplier's latest (highest number), or from an export with an approved import, is refused
  - an accepted file is stored as a pending import with every cell typed and lossless, in one transaction; one pending import per supplier, also for two uploads at once (database index)
  - Importer lists pending imports; a second upload for the supplier is refused with a link to the waiting one; the upload button is disabled until a file is chosen and shows progress while reading
  - `older-export.xlsx` and `reused-export.xlsx` in `testdata/`, built from the seed
- **Reviewed** by the three agents: of 18 claims, 8 were fixed, 9 rejected with reasons, and 1 deferred (a browser test of the button script).
- 624 tests pass, and Ruff reports nothing.
- The project owner checked it in the browser and merged it into `main` through pull request #8. She noticed that the file field says «Choose file / No file chosen»: that text comes from the browser's language, not from PTS.

## 20. Build: Story 3.3 — compare the file with the export and job data

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-3-compare-the-file-with-the-export-and-job-data.md`.
- **Built:** one pure domain function that normalizes each editable file cell, compares the file value with the exported value and the current job value in the five FR-15a cases, and returns the exact write list per row; a read-only service evaluates a pending import. No screen yet (Story 3.4).
- **Assumed by Claude, marked `[ASSUMPTION]`:** «Ja», «Nei» and stop reasons are matched without regard to letter case; a date with a time of day is invalid; a number in the comment is kept as text.
- **Reviewed** by the three agents: of 15 claims, 3 were fixed (one rule for empty cells, one canonical weight, more tests) and the rest rejected with reasons.
- 763 tests pass, and Ruff reports nothing.
- The project owner merged it into `main` through pull request #9.

## 21. Build: Story 3.4 — show the change view

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-4-show-the-change-view.md`.
- **Built:** the change view at `/importer/{id}`, from one domain structure: header, summary, filter, rejected rows and warnings (filled by Stories 3.5 and 3.6), changes per job with the PTS value and the file value, and jobs with no change. An upload opens its change view; 500 rows show in under a second.
- **Reviewed** by the three agents: of 21 claims, 6 were fixed and 15 rejected with reasons.
- 813 tests pass, and Ruff reports nothing.
- Merged into `main` through pull request #10 at the project owner's request; she checked the change view in the browser afterwards.

## 22. Build: Story 3.5 — reject invalid rows

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-5-reject-invalid-rows.md`.
- **Decided by the project owner:** a comment that cannot be stored (over 1000 characters, control characters or not text) rejects the row under a new rule, **R9**. The brief (version 8), PRD, architecture and stories were updated before the code.
- **Built:** the row rules R1, R2 and R5–R9 in the domain, with every broken rule of a row listed; a rejected row writes nothing; the change view names job, rule and problem in Norwegian; six new example files in `testdata/`.
- **Reviewed** by the three agents: of 17 claims, 7 were fixed (mainly how file values are shown in messages, and missing tests) and 10 rejected with reasons.
- 947 tests pass, and Ruff reports nothing.
- The project owner checked it in the browser and it was merged into `main` through pull request #11 at her request.

## 23. Build: Story 3.6 — warn about revision, locked columns and delay

- Built on its own branch from spec `.docs/implementation-artifacts/spec-3-6-warn-about-revision-locked-columns-and-delay.md`.
- **Built:** warnings W8, W10 and W11 in the domain, and FR-30 (the stop reason follows *Stoppet*); the change view lists the warnings with their values and shows them with their job's changes; three new example files in `testdata/`.
- **Reviewed** by the three agents: of 17 claims, 10 were fixed, 6 rejected with reasons and 1 deferred (conflict fields, Epic 7).
- 1018 tests pass, and Ruff reports nothing.
- The project owner checked it in the browser and it was merged into `main` through pull request #12 at her request. Epic 3 is done.

## 24. Build: Story 4.1 — apply an approved import safely

- Built on its own branch from spec `.docs/implementation-artifacts/spec-4-1-apply-an-approved-import-safely.md`.
- **Built:** the approval use case. It applies exactly the write list in one transaction, with job history, the revision mismatch flag and a stored log entry with its snapshot, and refuses when anything has changed since the view was shown. No screen yet (Story 4.2).
- **Reviewed** by the three agents; the triage is in the spec. A revision cell that is not text now counts as a reported value, the snapshot keeps the counts and labels rejected rows, and missing tests were added. Three items are deferred to Stories 4.2, 4.4 and 6.2.
- 1060 tests pass, and Ruff reports nothing.

## 25. Build: Story 4.2 — approve from the change view

- **Built:** *Godkjenn import* at the bottom of the change view with a confirmation dialog, a result page, the F5 message with a disabled button for an older export, and one alert for every failure.
- **Reviewed** by one agent (the owner's permission for the evening): seven findings, all fixed, among them a failure message that could have denied an approval that had happened.
- 1069 tests pass, and Ruff reports nothing. The dialog has not been tried in a browser yet; see `.docs/implementation-artifacts/browser-checklist.md`.
- Merged without the owner's browser check, as she agreed for this evening.

## 26. Build: Story 4.3 — reject an import

- **Built:** *Avvis import* beside *Godkjenn import*, with its own dialog and result page; the decision, snapshot, time and user are stored and no job changes.
- **Reviewed** by one agent: no defects in the code, three test gaps closed.
- All tests pass, and Ruff reports nothing. Not yet tried in a browser.
- One assumption for the owner: the log counts 0 changed jobs for a rejected import.

## 27. Build: Story 4.4 — read the import log

- **Built:** *Importlogg* with the decided imports, and an entry page that shows the change view rebuilt from the stored snapshot, with the revision each row reported.
- **Reviewed** by one agent; findings fixed.
- All tests pass, and Ruff reports nothing. Not yet tried in a browser. Epic 4 is built.

## 28. Build: Story 5.1 — list jobs

- **Built:** Jobber as one table grouped by area and room, sorted by due date, filtered by supplier, room and area, with collapsible groups and sticky header and identification columns.
- **Reviewed** by one agent, who measured the layout in a headless browser; six findings fixed.
- All tests pass, and Ruff reports nothing.

## 29. Build: Story 5.2 — show flags

- **Built:** the FR-24 flags as one domain function, shown in the job list and on each job.
- **Reviewed** by one agent: a closed job could show *Forsinket* against the PRD glossary; fixed, and two tests tightened.
- All tests pass, and Ruff reports nothing.

## 30. Build: Story 5.3 — seed data

- **Built:** seventeen fictional jobs showing every stage and flag, two of them delivered, with the expected progress figures and the demo date documented; the example files are unchanged.
- **Reviewed** by one agent: figures completed, an out-of-date README status corrected, tests tightened.
- All tests pass, and Ruff reports nothing. Epic 5, and with it the Core minimum, is built.

## 31. Build: Story 6.1 — edit a job

- **Built:** *Rediger* on a job for room, area, drawing number, supplier and due date.
- **Reviewed** by one agent: one test added, one rare case deferred to the conflict story.
- All tests pass, and Ruff reports nothing.

## 32. Build: Story 6.2 — register delivery

- **Built:** *Registrer levert* with a dialog, history entry and no future date; closed jobs' rows are listed for themselves in the change view and log, and delivered jobs show their date.
- **Reviewed** by one agent: five findings, all fixed.
- All tests pass, and Ruff reports nothing. The dialog has not been tried in a browser.

## 33. Build: Story 6.3 — action filters

- **Built:** the four action filters with counts, and closed jobs hidden unless *Vis lukkede jobber* is chosen.
- **Reviewed** by one agent: four findings, all fixed.
- All tests pass, and Ruff reports nothing.

## 34. Build: Story 6.4 — search

- **Built:** search on Jobber in Job ID, drawing number, room and comment, ignoring case, together with the filters.
- **Reviewed** by one agent: no functional defect; small fixes.
- All tests pass, and Ruff reports nothing.

## 35. Build: Story 6.5 — progress overview

- **Built:** *Oversikt*, the new start page: three rings, five action cards, and progress per stage and room.
- **Reviewed** by one agent with screenshots in a headless browser at 1920 px and 200 %; small fixes.
- All tests pass, and Ruff reports nothing.

## 36. Build: Story 6.6 — Core complete

- **Built:** README for install, reset, test and both main journeys; a test that every Core rule has a test naming it; a record of the accessibility check.
- **Verified** on a clean copy of the repository: install, reset, tests and both journeys work. All screens hold at 200 % zoom.
- **Open:** the browser's accessibility audit and a keyboard-only run, both listed for the owner.
- **Reviewed** by one agent: five small findings, all fixed.

## 37. Build: Story 9.2 — suppliers (Extension)

- **Built:** create and rename suppliers on *Leverandører*; names are unique; no delete.
- **Reviewed** by one agent: a race that could store a name twice, and look-alike names; both fixed.
- All tests pass, and Ruff reports nothing.

## 38. Build: Story 10.2 — theme and text size (Extension)

- **Built:** *Visningsvalg* with a light or dark theme and three text sizes, kept in the browser; a test checks the contrast of both themes.
- **Reviewed** by one agent: four small findings, all fixed.
- All tests pass, and Ruff reports nothing.

## 39. Build: Story 10.1 — progress report (Extension)

- **Built:** *Rapport* with date, main figures, stages and a table per area and per room, limitable to one area or room; printing leaves out menu and buttons.
- **Reviewed** by one agent who printed it to PDF: four findings, all fixed.
- All tests pass, and Ruff reports nothing.

## 40. Build: Story 9.1 — close and reopen (Extension)

- **Built:** *Lukk jobb* and *Gjenåpne jobb* with a confirmation, each with a history entry.
- **Reviewed** by one agent: it reproduced a race where a delivery overwrote a close; fixed.
- All tests pass, and Ruff reports nothing.

## 41. Build: Story 8.1 — job package preview (Extension)

- **Built:** *Importer jobbpakke* with a preview: jobs to be created, skipped rows with reasons, and drawing numbers that already exist. Nothing is stored.
- **Reviewed** by one agent: the template lost leading zeros below row 7; fixed with three smaller findings.
- All tests pass, and Ruff reports nothing.

## 42. Build: Story 8.2 — create jobs from a package (Extension)

- **Built:** the preview can be confirmed; all rows that are not skipped are created in one operation.
- **Reviewed** by one agent: a double click showed a misleading message; fixed.
- All tests pass, and Ruff reports nothing.

## 43. Build: Story 7.1 — manual update (Extension)

- **Built:** *Manuell oppdatering* on a job, with the same rules as an imported row and a history entry per field.
- **Reviewed** by one agent: an approval could leave a stopped job without its comment; fixed with three smaller findings.
- All tests pass, and Ruff reports nothing.

## 44. Build: Story 7.2 — warnings W12 to W15 (Extension)

- **Built:** warnings W12 to W15 in the change view and W12 after a manual update; `stage-out-of-order.xlsx` and `missing-job.xlsx`. An import with a conflict field cannot be approved yet.
- **Reviewed** by one agent: a rule rejection could hide a conflict; fixed with three smaller findings.
- All tests pass, and Ruff reports nothing.

## 45. Build: Story 7.3 — decide conflict fields (Extension)

- **Built:** the planner chooses *Bruk verdien fra fila* or *Behold verdien i PTS* per conflict field; only a choice on unchanged values counts, and the import log keeps it.
- **Reviewed** by one agent: approval ignored unsaved choices on screen; fixed with two smaller findings and more tests.
- All tests pass, and Ruff reports nothing.

## 46. Build: Story 7.4 — several pending imports (Extension)

- **Built:** several pending imports, also for one supplier; an earlier export gives W9 instead of rejection; the list shows open conflicts; `outdated-export.xlsx`.
- **Reviewed** by one agent: an import that can only be rejected looked like any other; fixed with three smaller findings.
- All tests pass, and Ruff reports nothing.

## 47. Check of the built app

- **Claude:** walked through the browser checklist against a running clean clone, with an automated accessibility audit, a keyboard run and 200 % zoom. No fault found in the app; three checklist items were out of date.
- **Owner:** then checked the supplier file in Excel, the job package template and the screens by hand, and approved the marked choices.
- **Limitation:** on a PC with British settings Excel refuses a date typed as `dd.mm.åååå`.
- **Traceability:** the test column in `.docs/planning-artifacts/traceability.md` is filled in.

## Open now

- Ask the study programme leader whether `architecture/technology.md` (which describes another system) is a requirement.
- Course criteria and deadline for the next delivery are not known.
- Reflection report: template uploaded by the project owner; draft started in `.docs/reflection/refleksjonsrapport.md`, to be completed at the end.
- Next: All stories are built and checked; the reflection report and delivery remain.
