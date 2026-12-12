---
name: 'PTS'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'layered modular monolith with a pure domain core'
scope: 'PTS v1: one local web application and one local database'
status: final
created: '2026-12-04'
updated: '2026-12-04'
binds: [FR-1..FR-35, NFR-1..NFR-11]
sources:
  - ../../prds/prd-PTS-2026-11-08/prd.md
  - ../../prds/prd-PTS-2026-11-08/addendum.md
  - ../../ux-designs/ux-PTS-2026-12-04/EXPERIENCE.md
  - ../../ux-designs/ux-PTS-2026-12-04/DESIGN.md
companions: []
---

# Architecture Spine — PTS

Requirements are in the PRD. This file fixes only what stories built separately must share. `../technology.md` in the parent folder describes a different system and is **not** an input to this architecture.

## Design Paradigm

A layered modular monolith: one process, server-rendered pages, a pure domain core.

| Layer | Package | Holds |
| --- | --- | --- |
| Web | `pts/web` | Routes, forms, templates, static files, Norwegian texts |
| Services | `pts/services` | One function per use case; owns the transaction |
| Domain | `pts/domain` | Field registry, normalization, stages, flags, rules, E/D/F comparison, progress figures |
| Adapters | `pts/db`, `pts/excel` | SQLite persistence; reading and writing `.xlsx` |

## Invariants & Rules

```mermaid
graph TD
  web --> services
  web --> domain
  services --> domain
  services --> db
  services --> excel
  db --> domain
  excel --> domain
```

### AD-1 — The domain is pure [ADOPTED]

- **Binds:** all rules and calculations
- **Prevents:** the same rule written differently in a route, a query and a template
- **Rule:** `pts/domain` imports no web, database or Excel library. It receives plain data and today's date, and returns plain data. Rules F5, R1, R2, R5–R8, W8–W15, the FR-30 and closed-job (FR-29a) effects, active stage, flags and progress figures exist only here. File checks run in the order F1, F2, F4, F3, F5: `pts/excel` raises F1, F2, F4 and a missing or differing Export ID (F3); the upload service raises an unknown Export ID (F3). The parser reads sheet `Jobber` and finds columns by header name.

### AD-2 — One write path

- **Binds:** NFR-1, NFR-2, FR-1–FR-3, FR-6, FR-10, FR-18, FR-28, FR-29a, FR-29b, FR-31
- **Prevents:** job data changing without history, or half an operation being saved
- **Rule:** only `pts/services` writes. Each use case is one function and one transaction. A change to a supplier-reported field, a delivery, a close or a reopen goes through one shared function that writes the job and its history entry together. History and the import log are append-only. A GET request never writes.

### AD-3 — Imports are stored raw and evaluated on read

- **Binds:** FR-11–FR-17, FR-20, FR-21
- **Prevents:** stale validation results, and job data touched before approval
- **Rule:** an upload stores the file's cells per row with the Export ID, typed and lossless as in AD-13. Row results and the change view are computed by one domain function from those values, the stored export (E) and the current job (D). They are not stored while the import is pending. The change view is one domain structure rendered by one template, live and from the log. On approval or rejection it is stored as a self-contained snapshot (codes, values, job labels, reported revision, counts), and the log shows only the snapshot. *Changed jobs* are jobs with a non-empty write list; *warnings* is the number of warning results.

### AD-4 — Approval applies what was shown

- **Binds:** FR-12 (F5), FR-18, FR-29a
- **Prevents:** approving values that changed after the planner looked
- **Rule:** the change view carries a fingerprint, computed by the domain over everything shown that depends on current data (write list, rejected rows, warnings with values, closed rows). Approve and reject run in one write transaction in this order: the import is still `Pending`; evaluate; for approval, check F5 and the fingerprint; build the snapshot; write jobs, flags and history; set the state. If a check fails, nothing is applied and the current view is shown. The one-pending-import rule (FR-11) is checked inside the upload transaction. `[ASSUMPTION]`

### AD-5 — Exports are immutable

- **Binds:** FR-6, FR-8, FR-10, W10, W13–W15, F5
- **Prevents:** comparing a returned file with something other than what was sent
- **Rule:** an export stores every cell value of every row, normalized, with a per-supplier sequence number. It is never updated or deleted. "Latest export" means the highest sequence number for the supplier. One transaction reads the jobs, allocates the Export ID, builds and saves the file in the data folder, stores the rows from the same in-memory values, clears marks and commits. If any step fails there is no export and no downloadable file. The POST redirects to a confirmation page that starts a read-only GET download of the saved file.

### AD-6 — One field registry and one normalization

- **Binds:** FR-7, FR-8, FR-9, FR-13, FR-15a, FR-27a, NFR-10
- **Prevents:** the file writer, the parser and the screens disagreeing on columns, order or equality
- **Rule:** one registry in `pts/domain` lists every column: key, Norwegian label, locked or editable, type and order. Writer, parser, comparison and tables are driven by it. One function per type turns a raw value into a canonical value or an invalid marker; form input uses the same functions, where a form accepts a decimal comma and a file requires a numeric cell for weight. The registry also lists job fields that are not in the supplier file. Equality is always on canonical values. An invalid value is never applied and never treated as empty.

### AD-7 — Derived values are never stored

- **Binds:** FR-23–FR-25, FR-33–FR-35
- **Prevents:** a stored status that disagrees with the dates
- **Rule:** active stage, *Ready for inspection*, *Delayed*, progress and counts are computed from job data and today's date. Only the new-revision mark and the revision mismatch flag are stored. One domain function decides whether the mismatch flag is set, cleared or left, and approval calls it for every row. Search, grouping and sorting are domain functions and use `casefold`. Dashboard, filters, counts and report call the same domain functions.

### AD-8 — Results are codes; texts live in the web layer

- **Binds:** NFR-6, NFR-10, FR-12–FR-14
- **Prevents:** two wordings for one rule, and tests tied to wording
- **Rule:** a rule result is a rule ID plus named values. Norwegian messages come from one catalogue in `pts/web`. Supplier-file texts come from the field registry and one module in `pts/excel`. Stored enum values are English.

### AD-9 — One clock and one configuration

- **Binds:** FR-22, FR-24, W11, W12, NFR-3
- **Prevents:** tests that depend on the real date
- **Rule:** today and now come from one injected clock. User name, database path and upload folder come from one settings object with committed safe defaults. Nothing else reads the environment.

### AD-10 — Spreadsheet content is data only

- **Binds:** NFR-4, F1, R5, R8
- **Prevents:** formula injection, and a formula without a cached value read as "empty"
- **Rule:** files over 5 MB, or over 50 MB uncompressed, are refused before parsing `[ASSUMPTION]`, and reading stops after 500 job rows. `defusedxml` is installed. A workbook with macro content is refused whatever its file name. External links are not followed. A formula cell is an invalid value for date, number and yes/no fields, and plain text in text fields. Text written to `.xlsx` is always stored as a string, never as a formula. A fully empty row is ignored. `[ASSUMPTION]`

### AD-11 — Server-rendered pages

- **Binds:** all screens, FR-32
- **Prevents:** part of the app becoming a separate client with its own rules
- **Rule:** pages are rendered on the server. A successful change is POST followed by redirect; an invalid form is rendered again in the POST response with the entered values. Search and filters are query parameters, so back and reload keep them. Plain JavaScript is only for dialogs, collapsing groups and similar behaviour, with no build step and no external network resources. Colours are CSS custom properties named after the `DESIGN.md` tokens.

### AD-12 — Local only [ADOPTED]

- **Binds:** NFR-3, NFR-8, NFR-11
- **Prevents:** exposing an app without login
- **Rule:** the server listens on `127.0.0.1`. One middleware refuses a `Host` other than the local address, and a POST whose `Origin` is missing or foreign. The framework's `/docs`, `/redoc` and OpenAPI routes are off. No external services. Database, uploads and generated files are in an ignored data folder.

### AD-13 — One value encoding

- **Binds:** export rows, import rows, history, snapshots
- **Prevents:** a number, text or formula looking the same after storage
- **Rule:** `pts/domain` defines both forms, keyed by registry key. A raw cell is `{kind: empty|text|number|date|bool|formula|error, value}`. A canonical value is null, an ISO date, a decimal string, an English enum, a boolean or trimmed text; an empty string is null, and an empty *Stoppet* is no. Weight is stored as canonical decimal text through one column type.

### AD-14 — One write list per row

- **Binds:** FR-8, FR-15a, FR-15b, FR-18, FR-30
- **Prevents:** the view, the approval and the history disagreeing on what changes
- **Rule:** one domain function returns, for each row, the FR-15a case per field and the exact list of `(field, old, new)` to write, including FR-30. All five cases exist from the first version. The view, fingerprint, approval, history and counts use only this list. R1, R2, R5 and R8 are evaluated on the file row.

### AD-15 — History, sequence and closed jobs

- **Binds:** FR-5, FR-14b, FR-15b, FR-20, FR-29a, FR-29b, NFR-2
- **Prevents:** two definitions of "after the export" or of "closed"
- **Rule:** a history entry is one changed field or one event, with sequence number, job, source (`import`, `manual_update`, `delivery`, `close`, `reopen`), import reference, user, time, old and new value. Each export records the last sequence number; "after the export" means a higher number, never a time comparison. A job stores `delivered_date` and `closed_by_hand`; open and closed are one domain function. In the Extension, a planner's conflict choice is stored as `(import row, field, choice, current value seen)` and is valid only while the current value is unchanged.

### AD-16 — Seed through the same code

- **Binds:** FR-26, FR-27a, FR-27b, SM-17
- **Prevents:** example files that do not match the database, and demo flags that change with the calendar
- **Rule:** seeding is a service with fixed Job and Export IDs that advances the sequences. Example files are produced by the production writer from the seeded exports and committed. Settings may fix the demo date, which the seed command's documentation states; tests always fix it. `[ASSUMPTION]`

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Names | PRD Glossary terms in English in code: `job`, `supplier`, `export`, `pending_import`, `stage`, `manual_update` |
| Stage keys | `material`, `welded`, `inspected`, `blasted`, `painted`, `final_inspection` |
| IDs | Job ID `PTS-0001` from a sequence, never reused. Export ID `EXP-yyyymmdd-nnnn` |
| Dates | `date` in code and database; ISO in URLs; `dd.mm.yyyy` on screen and in files; local time for timestamps |
| Weight | `Decimal` everywhere, stored without floating point; decimal comma on screen |
| Errors | Domain returns results, it does not raise for invalid user data. Services raise one application error type with a code |
| Logging | Unexpected errors are logged to the console and shown as one plain Norwegian error page; nothing is half saved |
| Performance | Evaluation loads jobs and export rows in bulk; a test times 500 rows against NFR-5 |
| Platform | Runs with the same commands on Windows and Linux; paths through `pathlib` |
| Tests | Domain tests without database; service tests on a temporary SQLite file; example files in `testdata/`; test names cite FR or rule IDs |

## Stack

| Name | Version |
| --- | --- |
| Python | 3.12 |
| uv | 0.12 or newer, Python pinned in `.python-version` |
| FastAPI | 0.165 |
| Uvicorn | 0.55 |
| Jinja2 | 3.1 |
| python-multipart | 0.0.34 |
| SQLAlchemy (synchronous) | 2.1 |
| SQLite | bundled with Python |
| openpyxl | 3.1 |
| pytest | 9.2 |
| httpx2 (tests) | 2.17 |
| defusedxml | 0.7 |
| Ruff | 0.17 |

Exact versions are locked in `uv.lock` when the project is created.

## Structural Seed

```text
src/pts/{web,services,domain,db,excel}/
tests/{domain,services,web}/
testdata/          # seed data and example files
data/              # ignored: database, uploads, generated files
```

```mermaid
erDiagram
  SUPPLIER ||--o{ JOB : has
  SUPPLIER ||--o{ EXPORT : receives
  EXPORT ||--|{ EXPORT_ROW : contains
  EXPORT ||--o{ IMPORT : answered_by
  IMPORT ||--o{ IMPORT_ROW : contains
  JOB ||--o{ HISTORY_ENTRY : has
  IMPORT ||--o{ HISTORY_ENTRY : causes
```

One entry command starts the app and one resets to seed data. The README documents both (NFR-3).

## Capability → Architecture Map

| Capability | Lives in | Governed by |
| --- | --- | --- |
| Job register (FR-1–5, 28, 29, 31) | services, web | AD-2, AD-11 |
| Supplier file (FR-6–10) | services, excel | AD-5, AD-6, AD-10 |
| Import and validation (FR-11–16, 30) | domain, excel, services | AD-3, AD-6, AD-8, AD-10 |
| Approval and log (FR-17–22) | services | AD-2, AD-3, AD-4 |
| Dashboard and report (FR-23–25, 33–35) | domain, web | AD-7, AD-11 |
| Seed and examples (FR-26, 27) | testdata, services | AD-5, AD-9 |

## Open Questions for the Project Owner

None. The five questions that changed product behaviour were decided by the project owner on 2026-12-12 and are written into the PRD (§10).

## Deferred

| Decision | Why it can wait |
| --- | --- |
| Display settings storage (FR-32) | Decided with its story; it holds no job data |
| Database migrations | v1 data is demo data and is rebuilt by reset |
| Login and roles | Out of scope for v1 |
| Deployment, hosting, backup, monitoring | v1 runs on one developer machine |
| Concurrent users | One planner. SQLite serializes writes |
| Retention of uploaded files | Kept in the data folder; no deletion in v1 |
