# Epic 5 Context: See the job list with demo data

<!-- Compiled from planning artifacts. -->

## Goal

The planner and the examiner see all jobs with their flags and can try the main journeys on fictional data.

## Stories

- Story 5.1: List jobs grouped by area and room
- Story 5.2: Show flags
- Story 5.3: Load and reset seed data

## Requirements & Constraints

- The list shows all job fields, is grouped by area then room («Uten område» for none), sorted by due date in each group, and filtered by supplier, room and area. Groups collapse; headings show the job count. Closed jobs are listed until Story 6.3.
- Flags: Stoppet (with reason), Klar for kontroll (active stage Inspected or Final inspection and not stopped), Forsinket (expected delivery after due date, or due date passed and job open), new revision, revision mismatch. The comment is not a flag. Every flag has a text label.
- Seed data: at least three suppliers, two areas, a job without area, delivered jobs, weights, every stage and flag, two exports for one supplier and a revision changed after export. The committed example files keep their documented results.

## Technical Decisions

- Active stage and flags are computed, never stored; grouping, sorting and flags are pure domain functions using `casefold`.
- Filters are query parameters. Plain JavaScript only for collapsing and similar, in files.

## UX & Interaction Patterns

- Sticky header and sticky identification columns (Job ID, drawing, revision); Job ID is the row header and only tab stop; the whole row opens the job.
- No jobs: a short text and «Ny jobb». Filter without result: «Ingen jobber passer filteret» and a way to clear it.
