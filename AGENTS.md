<!-- bmad:context -->
<!-- Verified 2026-12-12 against 4c47648. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## PTS – Production Tracking System

Internal web app that follows production jobs at external suppliers. Suppliers never use the system; they return a controlled Excel file that is validated and approved before job data changes. Python 3.12, FastAPI, SQLite, server-rendered Jinja pages, openpyxl. Radmila's project in IBE160, planned with BMAD; planning lives in `.docs/planning-artifacts/`, build specs in `.docs/implementation-artifacts/`.

## Policy

- The brief and the PRD govern. When a requirement changes, update the PRD first, then architecture, stories and code — never code first.
- Ask the project owner before any decision not in the brief or PRD; mark unconfirmed inferences `[ASSUMPTION]`.
- Fictional data only. Never write real company, customer or supplier names, real drawings or data from the example files kept outside the repo (`/home/radmila/projects/`); use `DEMO-…` drawings and invented suppliers.
- Chat in Norwegian. Documents, code and comments in English. Text shown on screen and in the supplier file is Norwegian.
- One branch and one pull request per story. Merge only after the project owner has checked the story and says to merge. Small doc and log changes between stories go straight to `main`.
- Commit after each finished step. Push only when the project owner says so.
- Never commit Office lock files (`~$*`, `.~lock.*#`) — one slipped into a commit before; check `git status` before committing.

## Where things are

- Requirements: `.docs/planning-artifacts/prds/prd-PTS-2026-11-08/prd.md` (FR, rule IDs F/R/W, example files in FR-27a/27b); brief: `.docs/planning-artifacts/briefs/PRODUCT_BRIEF.md`.
- Before writing code in `src/pts/`, read `.docs/planning-artifacts/architecture/architecture-PTS-2026-12-04/ARCHITECTURE-SPINE.md`; AD-1–AD-16 are binding.
- Screens: `.docs/planning-artifacts/ux-designs/ux-PTS-2026-12-04/EXPERIENCE.md` and `DESIGN.md`.
- Stories: `.docs/planning-artifacts/epics.md`; status in `.docs/implementation-artifacts/sprint-status.yaml`. Before starting a story, check `.docs/implementation-artifacts/deferred-work.md` for items that belong to it.
- Project history for the examiner: `PROJECT-LOG.md` — add a section after each finished story or phase, with no working dates.

## Running and verifying

- Run everything through uv from the repo root: `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run pts`. Plain `pytest` runs outside the project environment.
- The owner often has the app running on port 8000; to start a second copy, set `port` in a local `pts.toml` (git-ignored).
- A story is done only after the three-layer review in `bmad-build` step 4 and a run of its Verification section.

## Conventions that differ from defaults

- Only `pts/services` writes; one use case is one transaction; a GET never writes (AD-2).
- `pts/domain` imports no web, database or Excel library (AD-1, tested in `tests/test_layers.py`).
- Read today's date and configuration only through `pts/clock.py` and `pts/settings.py`; nothing else reads the environment (AD-9).
- Spreadsheet content is data only: never evaluate formulas or follow links, and write text starting with `=` as a string (AD-10).
- Anchor test file paths to `Path(__file__)`, not the current folder — cwd-relative tests passed while checking nothing.

## Session log

- When a task or session ends, before the final summary, use the `sesjonslogg` skill: log task, plan, result and open points in `.logs/<user>/`, and carry open points to `.logs/<user>/issues.md`. The skill commits the log locally.

<!-- /bmad:context -->
