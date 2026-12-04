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

Top navigation: **Oversikt**, **Importer**, **Leverandører**, **Importlogg**.

| Surface | Reached from | Content | FRs |
|---|---|---|---|
| Oversikt (start page) | Navigation | Action filters, other filters, grouped job table | FR-23 … FR-25 |
| Jobb (job detail) | Click a job row | All fields, stage dates, flags, last export, history, actions | FR-2, FR-3, FR-5, FR-29a; FR-28, FR-29b (Ext.) |
| Ny jobb | Button on Oversikt | Form | FR-1 |
| Importer jobbpakke (Ext.) | Button on Oversikt | Supplier, upload, preview, confirm | FR-31 |
| Leverandører | Navigation | Supplier list, **Lag leverandørfil** per supplier | FR-6; FR-4 (Ext.) |
| Importer | Navigation, **Importer fil** on Oversikt | Upload, pending imports | FR-11, FR-19 |
| Endringsvisning | After upload, or from a pending import | Review, approve, reject | FR-15a, FR-18; FR-15b (Ext.) |
| Importlogg | Navigation | Decided imports and their frozen change views | FR-21 |
| Visningsvalg (Ext.) | Navigation, right side | Theme, text size | FR-32 |

The job register is a read-only table plus a separate detail view with forms. There is no editing in table cells.

## Voice and Tone

Short, factual Norwegian. A message says what is wrong, names the values and carries the rule ID (PRD NFR-6). Buttons are verbs: *Godkjenn import*, *Avvis import*, *Registrer levert*. No exclamation marks, no blame.

Example: «R2: Stoppet er Ja, men årsak til stopp mangler. Raden importeres ikke.»

## Component Patterns

### Oversikt

- **Action filters**, in the order the planner works in the morning: *Klar for kontroll*, *Stoppet*, *Forsinket*, *Ny revisjon / avvik*. Each shows its count. `[ASSUMPTION]` One is active at a time, and clicking it again clears it.
- Other filters: *Leverandør*, *Område*, *Rom*, and *Vis lukkede jobber* (off by default).
- **Importer fil** is the primary button. `[ASSUMPTION]` A notice shows the number of pending imports and links to them.
- **Grouping:** by area, then room, ascending. Jobs without an area are under *Uten område* `[ASSUMPTION]`. Groups are open by default `[ASSUMPTION]` and can be collapsed.
- **Group heading:** area and room, number of jobs, number with a date per stage, number stopped. Counts cover the jobs listed.
- **Sorting:** by due date within each group.
- **Columns:** frozen: *Jobb-ID*, *Rom*, *Tegningsnummer*, *Revisjon*. Then flags, supplier, area, active stage, the six stage dates, weight, stopped and reason, due date, expected date, comment, last export. `[ASSUMPTION]` column order.
- A whole row opens the job.

### Jobb

- Order: heading with Job ID, drawing, revision and flags; stage dates as a row of six steps; other fields; history, newest first.
- Actions open a form or dialog: *Rediger*, *Ny revisjon*, *Registrer levert*.
- **Registrer levert:** date suggested as today, no future date. The confirmation names stages without a date.

### Endringsvisning

- Order: header (file, supplier, Export ID, upload time); summary; filter (*Alle*, *Endret*, *Avvist*, *Advarsler*); rejected rows; warnings; changes per job (field, *I PTS nå*, *I fila*); jobs with no change.
- **Avvis import** and **Godkjenn import** are at the bottom, after the content. Neither is preselected or pre-focused.
- `[ASSUMPTION]` Both ask for confirmation; approval states how many jobs change and how many rows are not imported.
- A job that has both a warning and changes shows the warning with its changes, and is counted in both filters `[ASSUMPTION]`.
- Extension: conflict fields come first, above everything else, with both values and no preselected choice (FR-15b).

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

## Interaction Primitives

Mouse and keyboard. Click to open, buttons to act. No drag and drop is required, no inline editing, no bulk actions. The browser's back button returns to Oversikt with filters kept `[ASSUMPTION]`.

## Accessibility Floor

- Every action can be reached with the keyboard, with visible focus.
- Flags and rule results have text, not only colour or icon.
- Tables use header cells; form fields have labels and show errors next to the field.
- The layout works with browser zoom (see `DESIGN.md`).
- Text contrast meets WCAG AA `[ASSUMPTION]`.

## Key Flows

The protagonist is Ingrid, the fictional production planner of PRD §2.4.

### Morning round (UJ-4)

1. Ingrid opens PTS and lands on Oversikt.
2. She clicks *Klar for kontroll* and books inspections.
3. She clicks *Stoppet*, then *Forsinket*, and phones the suppliers.
4. She imports the files that have arrived.
5. She clears the filters and reads progress per room from the group headings. **Climax:** without opening a spreadsheet, she knows which rooms are behind.

### Import and approve (UJ-2)

1. Ingrid clicks *Importer fil* and chooses the returned file.
2. The change view opens with the summary and the rejected rows first.
3. She reads the warnings and then the changes.
4. At the bottom she clicks *Godkjenn import* and confirms. **Climax:** she has seen every change before it reached the job data.

### Other journeys

UJ-1 (create jobs and generate a file) and UJ-3 (new revision) follow the PRD with the surfaces above. UJ-5 and UJ-6 are Extension and are detailed when conflict handling is built.
