# Epic 1 Context: Register jobs (Core minimum)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

The production planner can create a job, change its drawing revision and open it. The first story creates the project so everything after it starts locally and is testable.

## Stories

- Story 1.1: Set up the project so PTS starts locally
- Story 1.2: Create a job
- Story 1.3: Open a job and see its details
- Story 1.4: Register a new drawing revision

## Requirements & Constraints

- One planner, no login, desktop Chrome or Edge. Everything on screen is Norwegian; code and documents are English.
- Runs locally from the README with no accounts or keys. Only fictional data. Database, uploads and local configuration are not committed.

## Technical Decisions

- Layers: web -> services -> domain; services -> db, excel; db and excel -> domain. The domain imports no web, database or Excel library. Only services write.
- Server-rendered pages, POST then redirect, no JavaScript build step, no external resources.
- One injected clock and one settings object; nothing else reads the environment.
- Listen on 127.0.0.1; refuse a foreign Host and a POST with missing or foreign Origin; framework API docs off.
- Python 3.12 with uv, FastAPI, Uvicorn, Jinja2, SQLAlchemy (synchronous), openpyxl, defusedxml, pytest, httpx2, Ruff.
- Unexpected errors are logged and shown as one plain Norwegian page.

## UX & Interaction Patterns

- Dark green side navigation, light content, white cards. Colours as CSS custom properties named after the design tokens, font sizes in rem.
- Skip link first, current page marked, visible focus (dark outline on light, accent on dark).
- Navigation: Oversikt, Jobber, Importer, Leverandører, Importlogg.
