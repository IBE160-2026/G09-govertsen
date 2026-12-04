---
name: PTS
status: draft
updated: 2026-12-04
sources:
  - ../../prds/prd-PTS-2026-11-08/prd.md
  - ../../prds/prd-PTS-2026-11-08/addendum.md
  - ../../briefs/PRODUCT_BRIEF.md
---

## Foundation

Desktop web application in current Chrome or Edge (PRD NFR-9). One user role, the production planner, without login. Everything on screen is Norwegian, with the labels in PRD §3.1. Visual tokens are in `DESIGN.md`. Requirements live in the PRD; if this file and the PRD disagree, the PRD wins.

## Information Architecture

Side navigation: **Oversikt**, **Jobber**, **Importer**, **Leverandører**, **Importlogg**, **Rapport** (Ext.), **Visningsvalg** (Ext.).

| Surface | Reached from | Content | FRs | Mockup |
|---|---|---|---|---|
| Oversikt (start page) | Navigation | Progress figures, action cards, stage and room progress | FR-33 | [oversikt](mockups/oversikt.html) |
| Jobber | Navigation, action cards | Search, filters, grouped job table | FR-23 … FR-25, FR-34 | [jobber](mockups/jobber.html) |
| Jobb (job detail) | A job row | Stage steps, fields, flags, history, actions | FR-2, FR-3, FR-5, FR-29a; FR-28, FR-29b (Ext.) | [jobb](mockups/jobb.html) |
| Ny jobb | Button on Jobber | Form | FR-1 | – |
| Importer jobbpakke (Ext.) | Button on Jobber | Supplier, upload, preview, confirm | FR-31 | – |
| Leverandører | Navigation, **Lag leverandørfil** | Supplier list, one **Lag leverandørfil** per supplier | FR-6; FR-4 (Ext.) | – |
| Importer | Navigation, **Importer fil** | Upload, pending imports | FR-11, FR-19 | – |
| Endringsvisning | After upload, or a pending import | Review, approve, reject | FR-15a, FR-18; FR-15b (Ext.) | [endringsvisning](mockups/endringsvisning.html) |
| Importlogg | Navigation | Decided imports and their frozen change views | FR-21 | – |
| Rapport (Ext.) | Navigation | Printable progress report | FR-35 | – |
| Visningsvalg (Ext.) | Navigation | Theme, text size | FR-32 | – |

Surfaces without a mockup are built from this document. The mockups are static illustrations with fictional data; where they differ from the PRD or this document, the document wins. The job register is a read-only table plus a separate detail view with forms; there is no editing in table cells.

## Inspiration & Anti-patterns

- From the owner's status spreadsheet: one row per job, frozen identification columns, grouping by area and room, a date per stage.
- From an example prototype: side navigation, progress figures, search.
- Avoid: editing in cells, comments from several sources in one field, and colour as the only signal.

## Voice and Tone

Short, factual Norwegian. A message says what is wrong, names the values and carries the rule ID (PRD NFR-6). Buttons are verbs: *Godkjenn import*, *Avvis import*, *Registrer levert*. No exclamation marks, no blame.

Example: «R2: Stoppet er Ja, men årsak til stopp mangler. Raden importeres ikke.»

## Component Patterns

### Oversikt

- Order: progress panel with three rings (*Sveiset*, *Overflatebehandlet*, *Levert*); action cards; progress per stage and per room.
- **Action cards**, in the planner's morning order: *Klar for kontroll*, *Stoppet*, *Forsinket*, *Ny revisjon / avvik*, *Importer som venter*. A card opens Jobber with that filter, or Importer.
- Counting rules are in PRD FR-33.
- Before any job exists: a short text and a link to **Ny jobb** instead of empty rings.

### Jobber

- Search field (Job ID, drawing number, room, comment) and filters: *Område*, *Rom*, *Leverandør*, flag, *Vis lukkede jobber* (off by default). Each flag choice shows its count.
- `[ASSUMPTION]` One flag filter is active at a time. **Nullstill** clears search and filters.
- **Grouping:** by area, then room, ascending; jobs without an area under *Uten område* `[ASSUMPTION]`. Groups are open by default `[ASSUMPTION]` and can be collapsed. The heading shows area, room and job count.
- **Sorting:** by due date within each group.
- **Columns:** frozen *Jobb-ID*, *Tegningsnummer*, *Revisjon*; then area and room, supplier, active stage, flags, the six stage dates, weight, comment, stopped and reason, due date, expected date, last export. `[ASSUMPTION]` column order.
- **Flags:** as PRD FR-24. *Stoppet* hides *Klar for kontroll*; the comment is a column, not a flag.
- The whole row opens the job; the Job ID is a link, so the keyboard can reach it.

### Jobb

- Order: heading with Job ID, drawing, revision and flags; stage dates as a row of six steps; other fields; history, newest first.
- Actions open a form or dialog: *Rediger*, *Ny revisjon*, *Registrer levert*.
- The history and the mockup columns follow PRD FR-5, including the user name.
- **Registrer levert:** date suggested as today, no future date. The confirmation names stages without a date.

### Endringsvisning

- Order: header (file, supplier, Export ID, upload time); summary; filter (*Alle*, *Endret*, *Avvist*, *Advarsler*); rejected rows; warnings; changes per job (field, *I PTS nå*, *I fila*); jobs with no change.
- **Avvis import** and **Godkjenn import** are at the bottom, after the content. Neither is preselected or pre-focused.
- `[ASSUMPTION]` Both ask for confirmation; approval states how many jobs change and how many rows are not imported.
- A job that has both a warning and changes shows the warning with its changes, and is counted in both filters `[ASSUMPTION]`.
- Extension: conflict fields come first, above everything else, with both values and no preselected choice (FR-15b).

### Shared components

| Component (see `DESIGN.md`) | Behaviour |
|---|---|
| Navigation | Marks the current page. A «Hopp til innhold» link comes first |
| Progress ring, Progress bar | Not interactive. Label, percentage and count are readable text |
| Action card | A link to the filtered list |
| Flag label | Not interactive |
| Primary button | One per screen |
| Form field | Errors are linked to the field; focus moves to the first invalid field. Dates are typed as `dd.mm.åååå` in a text field with that hint |
| Dialog | Initial focus on **Avbryt**, Esc closes, focus returns to the opening button. Enter or Space on a focused action button is a deliberate click (PRD SM-C2) |
| Table | Header cells for columns, Job ID as row header, sticky header and identification columns inside one scroll area, row highlight on hover and focus. The Job ID link is the only tab stop per row |
| Group heading | A button that opens and closes the group |

### Change view details

A stop reason ignored because *Stoppet* is *Nei* is said in the change view (PRD FR-30).

## State Patterns

| State | What the planner sees |
|---|---|
| No jobs yet | Short text and **Ny jobb** |
| Filter gives no jobs | «Ingen jobber passer filteret» and a way to clear it |
| File rejected (F1–F5) | Rule ID and message on the upload screen; nothing is stored |
| Supplier already has a pending import (Core) | Message with a link to that import |
| Reading a file | Progress indicator; the upload button is disabled |
| Pending import from an older export | Approval disabled with the F5 message; rejection possible |
| Row for a closed job | Shown with a note that it is not applied |
| Approval fails | Nothing is applied; message says so and the import stays pending |
| Approval or rejection done | Confirmation and a link to Oversikt |
| Supplier has no open jobs | Message; no file is created |
| Supplier file generated | Confirmation; the supplier's last sent date is updated |
| No pending imports | Text and the upload field |
| No file chosen | Upload button disabled |
| Empty import log or job history | Short text instead of an empty table |
| New job with a missing field or invalid date | Error next to the field; nothing is saved |
| Same revision saved again | Saved without a new-revision mark (FR-3) |
| Loading or saving fails | Message that says nothing was changed |
| Job package preview (Ext.) | Rows to create, skipped rows with reasons; nothing created until confirmed |

Rejections and failures are announced as alerts, and progress and confirmations as status messages. After approval or rejection, focus moves to the confirmation.

## Interaction Primitives

Mouse and keyboard. Click to open, buttons to act. No drag and drop is required, no inline editing, no bulk actions. The browser's back button returns to the previous list with search and filters kept `[ASSUMPTION]`.

## Accessibility Floor

- Every action can be reached with the keyboard, with visible focus.
- Flags and rule results have text, not only colour or icon.
- Tables use header cells; form fields have labels and show errors next to the field.
- The layout works with browser zoom (see `DESIGN.md`).
- Text contrast 4.5:1 (3:1 for large text); input borders and focus indicators 3:1. Checked by keyboard, at 200 % zoom and with the browser's accessibility audit.
- One main heading per screen and a heading per section.

## Key Flows

The protagonist is Ingrid, the fictional production planner of PRD §2.4.

### UJ-4: morning round and delivery

1. Ingrid opens PTS and lands on Oversikt.
2. She selects the *Klar for kontroll* card and books inspections.
3. Back on Oversikt she selects *Stoppet*, then *Forsinket*, and phones the suppliers.
4. She imports the files that have arrived.
5. A job has arrived: she opens it, clicks *Registrer levert* and confirms.
6. She reads progress per room on Oversikt. **Climax:** without opening a spreadsheet, she knows how far each room has come.

Failure: if the delivered date is in the future, the dialog shows an error and the job stays open. Recording the phone call (FR-28) is Extension.

### UJ-2: import and approve

1. Ingrid clicks *Importer fil* and chooses the returned file.
2. The change view opens with the summary and the rejected rows first.
3. She reads the warnings and then the changes.
4. At the bottom she clicks *Godkjenn import* and confirms. **Climax:** she has seen every change before it reached the job data.

Failures: a file that is not a PTS file is rejected on the upload screen with its F rule; a rejected row (for example R2) is listed first and the other rows can still be approved.

### UJ-1: new jobs and supplier file

1. Ingrid opens Jobber and clicks *Ny jobb* (or imports a job package, Extension), fills in the form and saves.
2. She opens Leverandører and clicks *Lag leverandørfil* for Leverandør Alfa.
3. The file downloads and the last sent date updates. **Climax:** one file holds all the supplier's open jobs, ready to email.

Failure: a supplier with no open jobs gives a message and no file.

### UJ-3: new revision

1. Ingrid opens the job and clicks *Ny revisjon*.
2. She types revision C and saves. **Climax:** the job shows *Ny revisjon* until the next file is generated, so she cannot forget to send it.

Failure: saving the same revision sets no mark.

### Other journeys

UJ-5 and UJ-6 are Extension and are detailed when conflict handling is built.
