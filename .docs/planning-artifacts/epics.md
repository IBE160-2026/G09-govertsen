---
status: final
stepsCompleted: [1, 2, 3, 4]
created: 2026-12-04
inputDocuments:
  - prds/prd-PTS-2026-11-08/prd.md
  - architecture/architecture-PTS-2026-12-04/ARCHITECTURE-SPINE.md
  - ux-designs/ux-PTS-2026-12-04/DESIGN.md
  - ux-designs/ux-PTS-2026-12-04/EXPERIENCE.md
---

# PTS - Epic Breakdown

## Overview

Stories follow PRD §7.1: Epics 1–5 are the Core minimum, Epic 6 completes Core, Epics 7–10 are the Extension. The PRD text is the full acceptance basis; the criteria here are the checks a story is closed against. The five open questions in PRD §10 were decided by the project owner on 2026-12-12, and the criteria follow those decisions.

## Requirements Inventory

### Functional Requirements

- FR-1: Create a job (Core)
- FR-2: Edit a job (Core)
- FR-3: Register a new revision (Core)
- FR-4: Manage suppliers (Extension)
- FR-5: Job detail (Core)
- FR-28: Manual update of supplier-reported fields (Extension)
- FR-29a: Register delivery (Core)
- FR-29b: Close and reopen a job by hand (Extension)
- FR-31: Import a job package (Extension)
- FR-6: Generate a supplier file (Core)
- FR-7: Fixed template (Core)
- FR-8: Pre-filled current values (Core)
- FR-9: Dropdowns and cell validation (Core)
- FR-10: New revision in the file and clearing the mark (Core)
- FR-11: Upload a supplier file (Core)
- FR-12: File checks (F1–F5) (Core)
- FR-13: Row rejection rules (R1–R9) (Core)
- FR-14a: Core warning rules (W8, W10, W11) (Core)
- FR-14b: Extension warning rules (W9, W12–W15) (Extension)
- FR-15a: Change view (Core)
- FR-15b: Conflict fields and the planner's choice (Extension)
- FR-16: Revision reported per import (Core)
- FR-30: The stop reason follows *Stoppet* (Core)
- FR-17: No change before approval (Core)
- FR-18: Approve or reject a whole import (Core)
- FR-19: Several pending imports (Extension)
- FR-20: Always current (Extension)
- FR-21: Import log (Core)
- FR-22: Fixed user name (Core)
- FR-23: Job overview (Core)
- FR-24: Flags (Core)
- FR-25: Action filters (Core)
- FR-32: Theme and text size (Extension)
- FR-33: Progress overview (Core)
- FR-34: Search the job list (Core)
- FR-35: Progress report (Extension)
- FR-26: Seed data and reset (Core)
- FR-27a: Example supplier files for Core rules (Core)
- FR-27b: Example files and scenario tests for the Extension (Extension)

### NonFunctional Requirements

- NFR-1: Data integrity
- NFR-2: Traceability
- NFR-3: Runnable locally
- NFR-4: Safe file handling
- NFR-5: Responsiveness
- NFR-6: Understandable messages
- NFR-7: Testability
- NFR-8: Fictional data only
- NFR-9: Platform
- NFR-10: Language
- NFR-11: Repository hygiene

### Additional Requirements

- AD-1 … AD-16 and the conventions in the architecture spine.
- No starter template; Story 1.1 creates the project with uv.
- Database tables are created by the first story that needs them.

### UX Design Requirements

- UX-DR1: Design tokens from DESIGN.md as CSS properties, font sizes in rem, focus styles (Story 1.1)
- UX-DR2: Side navigation with skip link and current page (Story 1.1)
- UX-DR3: Form fields, text date input, errors at the field, dialog focus rules (Story 1.2, 4.2)
- UX-DR4: Table semantics, sticky header and columns, row highlight, group buttons (Story 5.1)
- UX-DR5: Flag labels with text (Story 5.2)
- UX-DR6: Change view order, filter and unchanged jobs; buttons at the bottom (Story 3.4, 4.2)
- UX-DR7: States in EXPERIENCE.md State Patterns, announced as alert or status (Story 3.1, 3.2, 4.2, 5.1)
- UX-DR8: Action cards, progress rings and bars with readable numbers (Story 6.5)
- UX-DR9: Usable at 200 % zoom on 1920 px; keyboard check per screen (Story 6.6)

### FR Coverage Map

| FR | Priority | Stories |
|---|---|---|
| FR-1 | Core | 1.2 |
| FR-2 | Core | 6.1 |
| FR-3 | Core | 1.4 |
| FR-4 | Extension | 9.2 |
| FR-5 | Core | 1.3, 5.2 |
| FR-28 | Extension | 7.1 |
| FR-29a | Core | 6.2 |
| FR-29b | Extension | 9.1 |
| FR-31 | Extension | 8.1, 8.2 |
| FR-6 | Core | 2.1 |
| FR-7 | Core | 2.2 |
| FR-8 | Core | 2.1, 3.3, 3.4 |
| FR-9 | Core | 2.2 |
| FR-10 | Core | 2.3 |
| FR-11 | Core | 3.1, 3.2 |
| FR-12 | Core | 3.1, 3.2, 4.1, 4.2 |
| FR-13 | Core | 3.5 |
| FR-14a | Core | 3.6 |
| FR-14b | Extension | 7.2, 7.4 |
| FR-15a | Core | 3.3, 3.4, 7.3 |
| FR-15b | Extension | 7.3 |
| FR-16 | Core | 3.6, 4.4 |
| FR-30 | Core | 3.6, 4.1, 4.2, 7.1 |
| FR-17 | Core | 3.3, 3.4 |
| FR-18 | Core | 4.1, 4.2, 4.3 |
| FR-19 | Extension | 7.4 |
| FR-20 | Extension | 7.4 |
| FR-21 | Core | 4.4 |
| FR-22 | Core | 1.1, 4.1, 4.2, 4.3 |
| FR-23 | Core | 5.1 |
| FR-24 | Core | 4.1, 4.2, 5.2 |
| FR-25 | Core | 6.3 |
| FR-32 | Extension | 10.2 |
| FR-33 | Core | 6.5 |
| FR-34 | Core | 6.4 |
| FR-35 | Extension | 10.1 |
| FR-26 | Core | 1.2, 2.3, 5.3 |
| FR-27a | Core | 2.3, 3.1, 3.2, 3.5, 3.6, 6.6 |
| FR-27b | Extension | 7.2, 7.4, 8.1 |

### NFR Coverage Map

| NFR | Stories |
|---|---|
| NFR-1, NFR-2 | 4.1, 4.2 |
| NFR-3, NFR-9, NFR-11 | 1.1 |
| NFR-4 | 3.1, 3.2 |
| NFR-5 | 3.4 |
| NFR-6 | 3.1, 3.5 |
| NFR-7 | 6.6 |
| NFR-8 | 5.3 |
| NFR-10 | 1.1, 2.2 |

## Epic List

1. **Register jobs (Core minimum)** — The planner can create a job, change its revision and open it.
2. **Send a supplier file (Core minimum)** — The planner can generate the controlled Excel file for one supplier.
3. **Review a returned file (Core minimum)** — The planner can upload a file and see exactly what would change, without changing job data.
4. **Approve or reject (Core minimum)** — The planner decides, and every decision is traceable.
5. **See the job list with demo data (Core minimum)** — The planner and the examiner can see all jobs, flags and run the main journeys.
6. **Complete Core** — Editing, delivery, filters, overview, search and all Core example files.
7. **Handle conflicts (Extension)** — Phone updates and several files can be handled without losing newer information.
8. **Import a job package (Extension)** — Many jobs can be created at once.
9. **Close jobs and manage suppliers (Extension)** — Exceptions and suppliers can be handled.
10. **Report and display settings (Extension)** — Progress can be printed and the display adjusted.

## Epic 1: Register jobs (Core minimum)

The planner can create a job, change its revision and open it.

### Story 1.1: Set up the project so PTS starts locally

As a production planner,
I want to start PTS with one command,
So that I can try each following story.

**Covers:** NFR-3, NFR-9, NFR-10, NFR-11, FR-22; AD-1, AD-9, AD-11, AD-12

**Acceptance Criteria:**

**Given** a fresh clone  
**When** the README steps are followed  
**Then** the app starts on 127.0.0.1 with the side navigation and design tokens, and tests run.

**Given** a request with a foreign Host, or a POST with a missing or foreign Origin  
**When** it is received  
**Then** it is refused, and /docs is off.

**Given** no configuration  
**When** the app starts  
**Then** safe defaults from a committed example configuration apply, including the user name «Planlegger (demo)», and the data folder is ignored by git.

**Given** any page  
**When** it is used by keyboard  
**Then** a «Hopp til innhold» link comes first, the current page is marked, focus is visible and font sizes are in rem.

**Given** an unexpected error  
**When** it happens  
**Then** one plain Norwegian error page says nothing was changed.

### Story 1.2: Create a job

As a production planner,
I want to register a job with room, drawing number, revision, supplier, due date and optional area,
So that it can be followed.

**Covers:** FR-1, FR-26; AD-2, AD-6

**Acceptance Criteria:**

**Given** three fictional suppliers loaded by the seed service of AD-16, which later stories extend  
**When** I save a complete form  
**Then** the job gets the next Job ID, no stage dates and Stoppet Nei.

**Given** a required field is empty or the date is invalid  
**When** I save  
**Then** the error is shown at the field, my input is kept and nothing is stored.

**Given** the drawing number already exists  
**When** I save  
**Then** a second job is created with its own Job ID.

**Given** an invalid form  
**When** it is shown again  
**Then** focus is on the first invalid field.

### Story 1.3: Open a job and see its details

As a production planner,
I want to see all fields, stage steps and history,
So that I know where the job stands.

**Covers:** FR-5; AD-7, AD-15

**Acceptance Criteria:**

**Given** a job  
**When** I open it  
**Then** all FR-23 fields except flags, the active stage and an empty history text are shown; flags are added in Story 5.2.

**Given** history entries set up in test data  
**When** I view them  
**Then** they are newest first with time, user, source, field, old and new value.

### Story 1.4: Register a new drawing revision

As a production planner,
I want to change the current revision,
So that the supplier can be told.

**Covers:** FR-3; AD-2, AD-7

**Acceptance Criteria:**

**Given** a job with revision B  
**When** I save revision C  
**Then** the new-revision mark is set, the mismatch flag cleared and stage dates unchanged.

**Given** a job with revision B  
**When** I save B again  
**Then** no mark is set.

## Epic 2: Send a supplier file (Core minimum)

The planner can generate the controlled Excel file for one supplier.

### Story 2.1: Generate and download a supplier file

As a production planner,
I want to generate a file with a supplier's open jobs,
So that I can send it.

**Covers:** FR-6, FR-8; AD-5, AD-6, AD-13, AD-15

**Acceptance Criteria:**

**Given** open jobs for two suppliers  
**When** I generate for one  
**Then** only that supplier's open jobs are included, sorted by room, drawing number and Job ID, with one Export ID and the current values pre-filled.

**Given** the file is built  
**When** the export is committed  
**Then** every cell value is stored, I see a confirmation and the download starts, and the last export date updates.

**Given** saving the file or the commit fails, or there are no open jobs  
**When** I generate  
**Then** no export or file exists and a message says why.

**Given** the Leverandører screen  
**When** I open it  
**Then** each supplier has one «Lag leverandørfil» button and its last sent date.

**Given** a generated file  
**When** read  
**Then** every row has the same unique Export ID and the export date.

### Story 2.2: Apply the fixed Norwegian template

As a production planner,
I want the file to guide the supplier,
So that fewer errors come back.

**Covers:** FR-7, FR-9, NFR-10; AD-6, AD-10

**Acceptance Criteria:**

**Given** a generated file  
**When** it is opened  
**Then** columns, order, Norwegian labels, grey locked and yellow editable columns, instruction sheet and dd.mm.yyyy follow FR-7.

**Given** the editable columns  
**When** values are typed  
**Then** dropdowns, date validation, weight greater than 0 and highlighting of missing conditional fields work as in FR-9.

**Given** a text value starting with «=»  
**When** it is written  
**Then** it is stored as text, not as a formula.

### Story 2.3: Mark new revisions in the file

As a production planner,
I want changed revisions to stand out,
So that the supplier uses the right drawing.

**Covers:** FR-10, FR-26, FR-27a; AD-5

**Acceptance Criteria:**

**Given** a job with a new-revision mark  
**When** I generate  
**Then** Revision is highlighted, the note says NY REVISJON and the mark is cleared.

**Given** another supplier's file is generated  
**When** it commits  
**Then** this job keeps its mark.

**Given** the seed service  
**When** it runs  
**Then** fixed fictional jobs and exports with fixed IDs exist, including a supplier with two exports and a job whose revision changed after export, and testdata/valid.xlsx is produced by the production writer from a seeded export and committed, with its expected result documented.

## Epic 3: Review a returned file (Core minimum)

The planner can upload a file and see exactly what would change, without changing job data.

### Story 3.1: Read a file safely and run F1 to F4

As a production planner,
I want to upload a returned file safely,
So that a wrong or unsafe file is stopped at once.

**Covers:** FR-11, FR-12, FR-27a, NFR-4, NFR-6; AD-1, AD-3, AD-10, AD-13

**Acceptance Criteria:**

**Given** not-xlsx.csv, wrong-template.xlsx or empty.xlsx  
**When** it is uploaded  
**Then** it is rejected with the rule of FR-27a, in the order F1, F2, F4, F3, where F1 stops at once and F2 and a missing Export ID are reported together, the rejection is announced as an alert, and no import exists.

**Given** a file over 5 MB, over 50 MB uncompressed, over 500 rows or with macro content  
**When** it is uploaded  
**Then** it is rejected under F1.

**Given** an unknown or differing Export ID, or a missing column  
**When** uploaded  
**Then** the message names the rule and the problem.

**Given** an accepted upload  
**When** stored  
**Then** the file is kept in the data folder, and formulas and external links are never evaluated.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds not-xlsx.csv, and wrong-template.xlsx and empty.xlsx produced from the seeded exports, with the expected result per row documented and checked by a test.

### Story 3.2: Check the export (F5) and keep a pending import

As a production planner,
I want a file from an old or already used export refused, and a valid file kept as pending,
So that nothing is applied before I decide.

**Covers:** FR-11, FR-12, FR-27a, NFR-4; AD-1, AD-3, AD-10, AD-13

**Acceptance Criteria:**

**Given** a valid file  
**When** it is uploaded  
**Then** a pending import stores typed raw cells; a second upload for the supplier is refused with a link to the pending import in the Importer list (to its change view once Story 3.4 is built).

**Given** older-export.xlsx or reused-export.xlsx  
**When** it is uploaded  
**Then** it is rejected under F5 and no import exists; the approved-import part of F5 uses an import state set up in test data.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds older-export.xlsx and reused-export.xlsx, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** the Importer screen  
**When** opened  
**Then** it has the upload field and lists pending imports with supplier, Export ID, file name and time, or a short text; the button is disabled with no file and while reading, with a progress indicator.

### Story 3.3: Compare the file with the export and job data

As a production planner,
I want only the cells the supplier changed to count as changes,
So that old values never overwrite newer data.

**Covers:** FR-15a, FR-17, FR-8, NFR-5; AD-3, AD-6, AD-14

**Acceptance Criteria:**

**Given** any upload or view  
**When** job data is compared before and after  
**Then** it is identical.

**Given** all five FR-15a cases as domain inputs  
**When** the write list is computed  
**Then** each case gives the table's result.

**Given** dates as text or Excel date, numerically equal weights, or empty Stoppet against Nei  
**When** compared  
**Then** they are not supplier-changed cells.

### Story 3.4: Show the change view

As a production planner,
I want to see each change next to the current value,
So that I can trust the update.

**Covers:** FR-15a, FR-17, FR-8, NFR-5; AD-3, AD-6, AD-14

**Acceptance Criteria:**

**Given** valid.xlsx  
**When** I open the change view  
**Then** each supplier-changed cell shows the PTS value and file value, unchanged jobs are listed, and the summary counts match.

**Given** 500 rows  
**When** the file is validated and shown  
**Then** it takes under 5 seconds.

**Given** the change view  
**When** opened  
**Then** it shows header, summary, filter (Alle, Endret, Avvist, Advarsler), rejected rows, warnings, changes and unchanged jobs in that order.

### Story 3.5: Reject invalid rows

As a production planner,
I want bad rows named with a rule,
So that I can ask the supplier to fix them.

**Covers:** FR-13, FR-27a, NFR-6; AD-8, AD-14

**Acceptance Criteria:**

**Given** invalid-stopped, invalid-date, invalid-weight, invalid-comment, unknown-job and duplicate-job-id  
**When** each is evaluated  
**Then** each row gives the FR-27a result with R1, R2, R5, R6, R7, R8 or R9 and a Norwegian message; all broken rules are listed.

**Given** a formula or number-as-text in a weight cell  
**When** evaluated  
**Then** the row gets R8.

**Given** a comment over 1000 characters, with control characters or not text  
**When** evaluated  
**Then** the row gets R9.

**Given** a job of the supplier that was not in the export  
**When** evaluated  
**Then** the row is rejected under R6.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds invalid-stopped.xlsx, invalid-date.xlsx, invalid-weight.xlsx, invalid-comment.xlsx, unknown-job.xlsx and duplicate-job-id.xlsx, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** domain tests  
**When** run  
**Then** they cover R2 for Annet without comment, R6 for another supplier's job, R5 on expected delivery date, and both text date formats.

### Story 3.6: Warn about revision, locked columns and delay

As a production planner,
I want warnings on risky rows,
So that I act before approving.

**Covers:** FR-14a, FR-16, FR-27a, FR-30; AD-7, AD-8

**Acceptance Criteria:**

**Given** revision-mismatch.xlsx, locked-field-changed.xlsx and delay.xlsx  
**When** evaluated  
**Then** W8, W10 and W11 name the values, and locked values are never in the write list.

**Given** a row with a stop reason and Stoppet Nei  
**When** evaluated  
**Then** the reason is ignored and the view says so.

**Given** a stored import  
**When** the current revision changes later  
**Then** the reported revision per row is kept and W8 follows the current one.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds revision-mismatch.xlsx, locked-field-changed.xlsx and delay.xlsx, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** a row with warnings  
**When** shown  
**Then** warnings are never collapsed or switched off, the row can still be approved, and it counts in both filters.

## Epic 4: Approve or reject (Core minimum)

The planner decides, and every decision is traceable.

### Story 4.1: Apply an approved import safely

As a production planner,
I want to approve the whole import,
So that job data matches what I saw.

**Covers:** FR-18, FR-22, FR-12, FR-30, FR-24, NFR-1, NFR-2; AD-2, AD-4, AD-14, AD-15

**Acceptance Criteria:**

**Given** a pending import  
**When** I confirm approval  
**Then** exactly the write list is applied in one transaction, with history entries and the user name, and the mismatch flag is set, cleared or left as defined in FR-24, with one test per case.

**Given** data changed after the view was shown, a newer export exists, or the import is no longer pending  
**When** I approve  
**Then** nothing is applied and the current view is shown.

**Given** a failure during apply  
**When** it happens  
**Then** nothing is applied.

**Given** a mismatch row for a closed job set up in test data or with an empty revision  
**When** approved  
**Then** the flag is unchanged.

**Given** an applied change or a decision  
**When** stored  
**Then** history refers to the import, rejected rows and unchanged cells are not applied, and a self-contained snapshot, time and user name are stored.

**Given** a row setting Stoppet to Nei  
**When** approved  
**Then** the stop reason is cleared and the comment kept.

**Given** an approved import  
**When** reused-export.xlsx is uploaded  
**Then** it is rejected under F5.

### Story 4.2: Approve from the change view

As a production planner,
I want clear buttons and a confirmation step,
So that I never approve or reject by mistake.

**Covers:** FR-18, FR-22, FR-12, FR-30, FR-24, NFR-1, NFR-2; AD-2, AD-4, AD-14, AD-15

**Acceptance Criteria:**

**Given** the confirmation dialog  
**When** it opens  
**Then** focus is on Avbryt.

**Given** a pending import from an older export  
**When** opened  
**Then** approval is disabled with the F5 message.

**Given** the buttons and dialog  
**When** used  
**Then** Godkjenn is at the bottom and not pre-focused; the dialog states how many jobs change and rows are not applied, Esc closes it and focus returns.

**Given** an approval succeeds or fails  
**When** shown  
**Then** success is announced as status with focus on it and a link to Importer (Jobber after 5.1, Oversikt after 6.5); failure is an alert saying nothing was applied.

### Story 4.3: Reject an import

As a production planner,
I want to reject the whole import,
So that nothing from it is applied.

**Covers:** FR-18, FR-22

**Acceptance Criteria:**

**Given** a pending import  
**When** I confirm rejection  
**Then** job data is unchanged, the state is Rejected and it cannot be decided again.

**Given** a rejected import  
**When** stored  
**Then** a snapshot, time and user name are stored.

**Given** the change view  
**When** shown  
**Then** Avvis is at the bottom beside Godkjenn, neither is pre-focused, an import from an older export can be rejected, and success and failure are announced as in Story 4.2.

### Story 4.4: Read the import log

As a production planner,
I want to see every decision,
So that I can trace a change.

**Covers:** FR-21, FR-16; AD-3

**Acceptance Criteria:**

**Given** decided imports  
**When** I open the log  
**Then** each shows time, file, Export ID, supplier, user, result and counts.

**Given** job data has changed since  
**When** I open an entry  
**Then** the stored snapshot is shown unchanged, and it cannot be edited or deleted.

**Given** no decided imports  
**When** the log is opened  
**Then** a short text shows instead of an empty table.

**Given** a decided import  
**When** its entry is opened after the job's revision has changed  
**Then** it shows the revision each row reported.

## Epic 5: See the job list with demo data (Core minimum)

The planner and the examiner can see all jobs, flags and run the main journeys.

### Story 5.1: List jobs grouped by area and room

As a production planner,
I want one table of jobs,
So that I find a job quickly.

**Covers:** FR-23; AD-7, AD-11

**Acceptance Criteria:**

**Given** jobs in several rooms  
**When** I open Jobber  
**Then** they are grouped by area then room, «Uten område» for none, sorted by due date, with the columns in EXPERIENCE.md.

**Given** the list  
**When** I filter by supplier, room or area, or collapse a group  
**Then** the list follows, and filters survive back and reload.

**Given** a newly created job  
**When** the list is opened  
**Then** it shows at once with all FR-23 fields and active stage Material; Jobber is the start page until 6.5, and closed jobs are listed until 6.3.

**Given** the table  
**When** used  
**Then** header and identification columns are sticky, Job ID is the row header and only tab stop, rows highlight, group headings are buttons showing the job count.

**Given** no jobs, or a filter with no result  
**When** shown  
**Then** a short text offers «Ny jobb», or «Ingen jobber passer filteret» with a way to clear.

### Story 5.2: Show flags

As a production planner,
I want flags on jobs,
So that I see what needs action.

**Covers:** FR-24, FR-5; AD-7

**Acceptance Criteria:**

**Given** the FR-24 scenarios with a fixed date  
**When** flags are computed  
**Then** each gives the stated result, including Stoppet hiding Klar for kontroll.

**Given** a job with a comment  
**When** listed  
**Then** the comment is in its column and is not a flag.

**Given** a job detail  
**When** opened  
**Then** the same flags are shown.

**Given** any flag  
**When** shown  
**Then** it has a text label.

### Story 5.3: Load and reset seed data

As a production planner,
I want fictional data and a reset command,
So that the examiner can try UJ-1 and UJ-2.

**Covers:** FR-26, NFR-8; AD-16

**Acceptance Criteria:**

**Given** the reset command  
**When** it runs  
**Then** at least three suppliers, two areas, a job without area, delivered jobs, weights, every stage and flag, and the seeded exports exist with fixed IDs.

**Given** valid.xlsx from the seed  
**When** UJ-2 is followed from the README  
**Then** it works, and works again after reset.

**Given** the seed data  
**When** loaded  
**Then** it includes two exports for one supplier and a revision changed after export; expected FR-33 figures and the demo date are documented in testdata/; UJ-1 can be followed, and the example files committed so far still give their documented results.

## Epic 6: Complete Core

Editing, delivery, filters, overview, search and all Core example files.

### Story 6.1: Edit a job

As a production planner,
I want to change room, area, drawing number, supplier and due date,
So that the register stays correct.

**Covers:** FR-2

**Acceptance Criteria:**

**Given** a job in a pending import  
**When** I change its supplier  
**Then** its row fails R6.

**Given** the edit form  
**When** saved  
**Then** supplier-reported fields are untouched and no history entry is made.

### Story 6.2: Register delivery

As a production planner,
I want to sign that a job has arrived,
So that it closes.

**Covers:** FR-29a; AD-2, AD-15

**Acceptance Criteria:**

**Given** an open job  
**When** I register today's date  
**Then** it is closed and history records user and time.

**Given** a future date  
**When** I save  
**Then** it is refused.

**Given** missing stage dates  
**When** I confirm  
**Then** the dialog names them.

**Given** a closed job in a returned file  
**When** approved  
**Then** the row is shown as closed and not applied.

**Given** the delivery dialog  
**When** opened  
**Then** today is suggested, Esc closes the dialog and focus returns to the button that opened it; afterwards the job is not in the next supplier file.

### Story 6.3: Filter by what needs action

As a production planner,
I want action filters with counts,
So that I work through them.

**Covers:** FR-25

**Acceptance Criteria:**

**Given** seeded jobs  
**When** I choose a filter  
**Then** exactly those jobs show and counts are visible beforehand.

**Given** default view  
**When** opened  
**Then** closed jobs are hidden until chosen.

**Given** the filters  
**When** used  
**Then** one flag filter is active at a time and «Nullstill» clears search and filters.

### Story 6.4: Search the job list

As a production planner,
I want to search,
So that I find a job.

**Covers:** FR-34, SM-17; AD-7

**Acceptance Criteria:**

**Given** a comment containing «Ø»  
**When** I search in lower case  
**Then** it is found.

**Given** search and a filter  
**When** both set  
**Then** both apply; clearing restores.

**Given** part of a Job ID, drawing number or room  
**When** searched ignoring case  
**Then** it matches.

### Story 6.5: See the progress overview

As a production planner,
I want progress at a glance,
So that I know how far each room has come.

**Covers:** FR-33, SM-17; AD-7, AD-16

**Acceptance Criteria:**

**Given** seed data and fixed date  
**When** I open Oversikt  
**Then** figures equal the documented values, rounded half up, counting open and delivered jobs.

**Given** an action card  
**When** selected  
**Then** the job list opens with that filter, or pending imports.

**Given** no jobs  
**When** opened  
**Then** a short message and a link to «Ny jobb» show instead of figures.

**Given** this story  
**When** finished  
**Then** Oversikt is the start page.

### Story 6.6: Complete the Core example files and README

As a production planner,
I want every Core example file documented,
So that anyone can verify the rules.

**Covers:** FR-27a, NFR-7, SM-13, SM-14

**Acceptance Criteria:**

**Given** testdata/  
**When** tests run  
**Then** every FR-27a file gives its documented result per row, and job data is unchanged after upload and view of each file (FR-17).

**Given** the README  
**When** followed on a clean machine  
**Then** install, start, reset, test, UJ-1 and UJ-2 work.

**Given** every rule F1–F5, R1, R2, R5–R9, W8, W10, W11, FR-17 and the FR-18 approval rules  
**When** tests run  
**Then** each has a test naming it, including the FR-24 mismatch scenario.

**Given** each Core screen  
**When** checked by keyboard, at 200 % zoom on 1920 px and with the browser accessibility audit  
**Then** findings are fixed, or recorded as an issue with an owner.

## Epic 7: Handle conflicts (Extension)

Phone updates and several files can be handled without losing newer information.

### Story 7.1: Record a manual update

As a production planner,
I want to type in what a supplier says,
So that it is not lost.

**Covers:** FR-28, FR-30; AD-2, AD-6, AD-15

**Acceptance Criteria:**

**Given** a rule break (R1, R2, R5, R8, R9)  
**When** I save  
**Then** it is refused, and the message shows the rule ID and text.

**Given** a valid change  
**When** saved  
**Then** history has time, user, field, old and new value; Stoppet Nei clears the reason and keeps the comment.

### Story 7.2: Add warnings for order, missing jobs and later changes

As a production planner,
I want W12 to W15,
So that I see risks.

**Covers:** FR-14b, FR-27b

**Acceptance Criteria:**

**Given** stage-out-of-order.xlsx and missing-job.xlsx  
**When** evaluated  
**Then** W12 and W13 show.

**Given** a manual update after export  
**When** the file is evaluated  
**Then** W15 shows per field.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds stage-out-of-order.xlsx and missing-job.xlsx, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** a manual update leaving a stage out of order  
**When** saved  
**Then** it is saved and W12 is shown; all four W12 cases are covered.

**Given** a job missing from the file  
**When** evaluated  
**Then** it is unchanged with W13, and closed jobs give no W13.

**Given** an import with a conflict field before 7.3 is built  
**When** viewed  
**Then** it cannot be approved.

### Story 7.3: Decide conflict fields

As a production planner,
I want to choose per field,
So that nothing is decided for me.

**Covers:** FR-15b, FR-15a; AD-4, AD-14, AD-15

**Acceptance Criteria:**

**Given** a case 4 field  
**When** shown  
**Then** both values, no preselection, and Approve disabled until chosen.

**Given** the value changes again  
**When** viewed  
**Then** the choice is reset.

**Given** choices that give Stoppet Ja without reason  
**When** approving  
**Then** Stoppet, reason and comment are one decision.

**Given** conflict fields  
**When** shown  
**Then** they are at the top, never collapsed, with cause; case 3 shows «kept»; the summary and Approve show how many remain.

**Given** a choice  
**When** approved  
**Then** only «Use file value» is applied and gives history, and the choice is in the log snapshot.

### Story 7.4: Allow several pending imports

As a production planner,
I want several files waiting,
So that work is not blocked.

**Covers:** FR-19, FR-20, FR-14b, FR-27b, SM-8

**Acceptance Criteria:**

**Given** a pending import  
**When** a second is uploaded  
**Then** both exist; the older export gets W9 instead of F5.

**Given** one is approved  
**When** the other is viewed  
**Then** it shows current values and W14 where it conflicts.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds outdated-export.xlsx, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** the pending list  
**When** shown  
**Then** it has supplier, Export ID, file name, upload time and unresolved conflicts.

**Given** scenario tests with concrete values  
**When** run  
**Then** every FR-15a case is covered for W14 and W15, W14 appears only where the conflict rule applies, and the latest change after export decides W14 or W15, with both orders tested.

**Given** an import from an earlier export  
**When** I approve it  
**Then** it can be approved; the approval-time F5 check now covers only an export that already has an approved import, and older-export.xlsx is documented as accepted with W9, with its test updated.

**Given** a reused export with an approved import  
**When** uploaded  
**Then** it is still rejected under F5.

## Epic 8: Import a job package (Extension)

Many jobs can be created at once.

### Story 8.1: Preview a job package

As a production planner,
I want to preview a drawing list before import,
So that I see what will be created.

**Covers:** FR-31, FR-27b

**Acceptance Criteria:**

**Given** job-package.xlsx  
**When** uploaded  
**Then** the preview shows creations, a skipped row and a duplicate warning; nothing exists yet.

**Given** this story  
**When** it is finished  
**Then** testdata/ holds job-package.xlsx and a job package template, produced from the seeded exports, with the expected result per row documented and checked by a test.

**Given** a supplier and a file  
**When** previewed  
**Then** rows missing room, drawing number or revision or with a bad date are skipped with reason, duplicates in PTS or the file warn, and NFR-4 limits apply.

### Story 8.2: Create the jobs from the preview

As a production planner,
I want to create all valid jobs from the preview at once,
So that I avoid typing each job.

**Covers:** FR-31

**Acceptance Criteria:**

**Given** I confirm  
**When** saving  
**Then** all non-skipped rows are created in one all-or-nothing operation, and PTS shows how many jobs were created and how many rows were skipped.

## Epic 9: Close jobs and manage suppliers (Extension)

Exceptions and suppliers can be handled.

### Story 9.1: Close and reopen a job

As a production planner,
I want to close or reopen by hand,
So that cancelled jobs leave the list.

**Covers:** FR-29b; AD-15

**Acceptance Criteria:**

**Given** an open job  
**When** closed by hand  
**Then** history records who and when, and it leaves files and progress.

**Given** a closed job  
**When** reopened  
**Then** stage dates stay, delivered date is cleared, and history records who and when.

### Story 9.2: Create and rename suppliers

As a production planner,
I want to manage suppliers,
So that new workshops can be used.

**Covers:** FR-4

**Acceptance Criteria:**

**Given** suppliers  
**When** managed  
**Then** I can create and rename, a duplicate name is refused on both, and there is no delete.

## Epic 10: Report and display settings (Extension)

Progress can be printed and the display adjusted.

### Story 10.1: Print a progress report

As a production planner,
I want a printable report,
So that I can use it in meetings.

**Covers:** FR-35

**Acceptance Criteria:**

**Given** seed data  
**When** the report is opened for one area  
**Then** date, figures and tables match, and print hides navigation.

**Given** the report  
**When** opened  
**Then** it has date, FR-33 figures and tables per area and room with job count, jobs per stage, delivered and progress, limitable to one area or room.

### Story 10.2: Choose theme and text size

As a production planner,
I want to adjust the display,
So that it is comfortable.

**Covers:** FR-32

**Acceptance Criteria:**

**Given** a chosen theme and size  
**When** the browser restarts  
**Then** they remain, flags are told apart by text or symbol, not colour alone, in both themes and data is unchanged.

**Given** display settings  
**When** opened  
**Then** light is default with dark as option, normal is default of small, normal and large, the dark theme passes a contrast check and the supplier file is unaffected.
