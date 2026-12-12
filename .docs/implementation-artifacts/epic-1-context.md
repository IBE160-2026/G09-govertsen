# Epic 1 Context: Register jobs (Core minimum)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

The production planner can create a job, open it to see where it stands, and register a new drawing revision so the supplier can be told. The epic also creates the project itself: after Story 1.1, PTS starts locally with one command, has its layering, safety middleware, configuration, clock, design tokens and navigation in place, and every later story builds on that skeleton. It is the first slice of the Core minimum and establishes the job, supplier and history data that every later epic reads.

## Stories

- Story 1.1: Set up the project so PTS starts locally
- Story 1.2: Create a job
- Story 1.3: Open a job and see its details
- Story 1.4: Register a new drawing revision

## Requirements & Constraints

- One user role, the production planner, with no login; desktop Chrome or Edge only. A configured user name (default «Planlegger (demo)») is recorded on every planner action.
- Runs on one machine from the README: no paid services, accounts, API keys or secrets. Same commands on Windows and Linux.
- Everything a user sees is Norwegian, using the fixed labels (for example Jobb-ID, Rom, Område, Tegningsnummer, Revisjon, Leverandør, Frist, Aktivt trinn). Code, docs and stored enum values are English. Dates shown as `dd.mm.yyyy`, decimals with a comma, empty values as `–`.
- Fictional data only: invented suppliers and `DEMO-…` drawings; no real companies, drawings or project names anywhere.
- Database, uploads and generated files live in a git-ignored data folder. Configuration has a committed example file with safe defaults.
- **Create a job:** room, drawing number, revision, supplier and due date are required; area is optional. Due date must be a valid date. Drawing numbers are not unique; each job gets its own never-reused Job ID. A new job is open, has no stage dates, *Stoppet* = Nei, and its active stage is Material.
- **Job detail:** shows every job-list field (Job ID, drawing and revision, room and area, supplier, active stage and the six stage dates, weight, stopped and reason, due and expected delivery dates, comment, last export date). Flags arrive in Story 5.2. History is newest first with time, user, source, field, old and new value; an empty history shows a short text.
- **New revision:** saving a different revision sets the new-revision mark and clears the revision mismatch flag; saving the same revision sets no mark. Stage dates are never changed by a revision. Only the current revision is stored, with no revision history. A new revision does not raise the mismatch flag.
- Unexpected errors show one plain Norwegian page saying nothing was changed.

## Technical Decisions

- Python 3.12 with uv (Python pinned in `.python-version`, versions locked in `uv.lock`), FastAPI, Uvicorn, Jinja2, python-multipart, synchronous SQLAlchemy on SQLite, pytest with httpx2, Ruff. openpyxl and defusedxml arrive with the Excel work.
- Layout: `src/pts/{web,services,domain,db,excel}/`, `tests/{domain,services,web}/`, `testdata/`, ignored `data/`. One entry command starts the app; a reset command follows with seed data.
- Layering: web → services, domain; services → domain, db, excel; db and excel → domain. The domain imports no web, database or Excel library and is tested for that.
- Only services write. One use case is one function and one transaction; a GET never writes. History is append-only.
- Server-rendered pages. Success is POST then redirect; an invalid form is re-rendered in the POST response with the entered values. Plain JavaScript only where needed, no build step, no external resources.
- Local only: listen on `127.0.0.1`; one middleware refuses a foreign `Host` and a POST with a missing or foreign `Origin`; `/docs`, `/redoc` and OpenAPI are off.
- Today and now come from one injected clock; user name, database path and upload folder from one settings object. Nothing else reads the environment.
- One field registry in the domain lists every column (key, Norwegian label, locked/editable, type, order), including job fields not in the supplier file. Form input is normalized through the same per-type functions the file parser will use; equality is on canonical values.
- Derived values (active stage, flags, progress) are computed, never stored. Only the new-revision mark and the revision mismatch flag are stored on the job; one domain function decides whether the mismatch flag is set, cleared or left.
- A history entry is one changed field or one event, with sequence number, job, source (`import`, `manual_update`, `delivery`, `close`, `reopen`), import reference, user, time, old and new value. A job stores `delivered_date` and `closed_by_hand`; open/closed is one domain function.
- Seeding is a service with fixed IDs that advances the sequences; tests always fix the demo date.
- Conventions: Job ID `PTS-0001` from a sequence; stage keys `material`, `welded`, `inspected`, `blasted`, `painted`, `final_inspection`; `date` in code and DB, ISO in URLs; weight as `Decimal`, never float; paths via `pathlib`. The domain returns results rather than raising for invalid user data; services raise one application error type with a code. Rule and error results are codes; Norwegian texts come from one catalogue in the web layer.
- Tables are created by the first story that needs them; no migrations in v1.
- Tests: domain tests without a database, service tests on a temporary SQLite file, test names cite FR or rule IDs, test paths anchored to `Path(__file__)`.

## UX & Interaction Patterns

- Calm work tool: dark green side navigation (210 px), light content area, white cards, flat with borders. Wordmark is the text "PTS"; no logos or company names.
- Colours are CSS custom properties named after the design tokens; font sizes in rem; system font; tabular figures for dates and IDs.
- Navigation: Oversikt, Jobber, Importer, Leverandører, Importlogg (Rapport and Visningsvalg are Extension). A «Hopp til innhold» link comes first; the current page is marked with `nav-active`, accent text and weight.
- Focus: 2 px outline with 2 px offset, never removed; dark on light areas, accent on dark areas.
- Forms: visible labels, errors next to the field and linked to it, focus on the first invalid field, input kept. Dates are typed as `dd.mm.åååå` in a text field with that hint. At most one primary button per screen.
- Ny jobb is reached from a button on Jobber. The job detail shows a heading with Job ID, drawing, revision (and flags later), the six stage dates as a row of steps, the other fields, then history. Actions *Rediger*, *Ny revisjon*, *Registrer levert* open a form or dialog.
- Dialogs: initial focus on **Avbryt**, Esc closes, focus returns to the opening button.
- Failures are announced as alerts, confirmations as status messages. Voice is short, factual Norwegian with no exclamation marks.
- Usable at 200 % zoom on a 1920 px screen; text contrast 4.5:1, input borders and focus 3:1; one main heading per screen.

## Cross-Story Dependencies

- Story 1.1 is the base for everything: project setup, middleware, settings, clock, error page, base layout, tokens and navigation.
- Story 1.2 needs three fictional suppliers loaded through the seed service; Story 5.3 later extends that seed to the full demo data set.
- Story 1.3 shows history entries prepared in test data; real entries come from approvals (Epic 4) and deliveries (Story 6.2). Flags are added to the detail in Story 5.2.
- Story 1.4's new-revision mark is consumed by the supplier file (Epic 2), which highlights and then clears it, and by the flags and filters in Epics 5–6. Pending imports containing the job must recompute W8 against the new revision (Epic 3).
- Editing other job fields is Story 6.1, not this epic.
