---
name: 'PTS'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'layered modular monolith with a pure domain core'
scope: 'PTS v1: one local web application and one local database'
status: draft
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
- **Rule:** `pts/domain` imports no web, database or Excel library. It receives plain data and today's date, and returns plain data. Rules F5, R1–R8, W8–W15, active stage, flags and progress figures exist only here. F1–F4 are raised by `pts/excel` using domain result codes.

### AD-2 — One write path

- **Binds:** NFR-1, NFR-2, FR-1–FR-3, FR-6, FR-10, FR-18, FR-28, FR-29a, FR-29b, FR-31
- **Prevents:** job data changing without history, or half an operation being saved
- **Rule:** only `pts/services` writes. Each use case is one function and one transaction. A change to a supplier-reported field, a delivery, a close or a reopen goes through one shared function that writes the job and its history entry together. History and the import log are append-only. A GET request never writes.

### AD-3 — Imports are stored raw and evaluated on read

- **Binds:** FR-11–FR-17, FR-20, FR-21
- **Prevents:** stale validation results, and job data touched before approval
- **Rule:** an upload stores the file's cell values as read, per row, with the Export ID. Row results and the change view are computed by one domain function from those values, the stored export (E) and the current job (D). They are not stored while the import is pending. On approval or rejection the evaluated change view is stored as a snapshot, and the import log shows only the snapshot.

### AD-4 — Approval applies what was shown

- **Binds:** FR-12 (F5), FR-18, FR-29a
- **Prevents:** approving values that changed after the planner looked
- **Rule:** the change view carries a fingerprint of its evaluated result. Approval re-evaluates inside the transaction; if the fingerprint differs or F5 now fails, nothing is applied and the new view is shown. `[ASSUMPTION]`

### AD-5 — Exports are immutable

- **Binds:** FR-6, FR-8, FR-10, W10, W13–W15, F5
- **Prevents:** comparing a returned file with something other than what was sent
- **Rule:** an export stores every cell value of every row, normalized, with a per-supplier sequence number. It is never updated or deleted. "Latest export" means the highest sequence number. The export is stored and new-revision marks cleared in one transaction, after the file has been built.

### AD-6 — One field registry and one normalization

- **Binds:** FR-7, FR-8, FR-9, FR-13, FR-15a, FR-27a, NFR-10
- **Prevents:** the file writer, the parser and the screens disagreeing on columns, order or equality
- **Rule:** one registry in `pts/domain` lists every column: key, Norwegian label, locked or editable, type and order. Writer, parser, comparison and tables are driven by it. One function per type turns a raw value into a canonical value or an invalid marker. Equality is always on canonical values. An invalid value is never applied and never treated as empty.

### AD-7 — Derived values are never stored

- **Binds:** FR-23–FR-25, FR-33–FR-35
- **Prevents:** a stored status that disagrees with the dates
- **Rule:** active stage, *Ready for inspection*, *Delayed*, progress and counts are computed from job data and today's date. Only the new-revision mark and the revision mismatch flag are stored, and only services set or clear them. Dashboard, filters, counts and report call the same domain functions.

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
- **Rule:** files over 5 MB are refused before parsing. Workbooks are opened without macros or external links. A formula cell is an invalid value for date, number and yes/no fields, and plain text in text fields. Text written to `.xlsx` is always stored as a string, never as a formula. A fully empty row is ignored. `[ASSUMPTION]`

### AD-11 — Server-rendered pages

- **Binds:** all screens, FR-32
- **Prevents:** part of the app becoming a separate client with its own rules
- **Rule:** pages are rendered on the server. Changes are POST followed by redirect. Search and filters are query parameters, so back and reload keep them. Plain JavaScript is only for dialogs, collapsing groups and similar behaviour, with no build step and no external network resources. Colours are CSS custom properties named after the `DESIGN.md` tokens.

### AD-12 — Local only [ADOPTED]

- **Binds:** NFR-3, NFR-8, NFR-11
- **Prevents:** exposing an app without login
- **Rule:** the server listens on `127.0.0.1`. A POST from another origin is refused. No external services. Database, uploads and generated files are in an ignored data folder.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Names | PRD Glossary terms in English in code: `job`, `supplier`, `export`, `pending_import`, `stage`, `manual_update` |
| Stage keys | `material`, `welded`, `inspected`, `blasted`, `painted`, `final_inspection` |
| IDs | Job ID `PTS-0001` from a sequence, never reused. Export ID `EXP-yyyymmdd-nnnn` |
| Dates | `date` in code and database; ISO in URLs; `dd.mm.yyyy` on screen and in files; local time for timestamps |
| Weight | `Decimal` everywhere, stored without floating point; decimal comma on screen |
| Errors | Domain returns results, it does not raise for invalid user data. Services raise one application error type with a code |
| Tests | Domain tests without database; service tests on a temporary SQLite file; example files in `testdata/`; test names cite FR or rule IDs |

## Stack

| Name | Version |
| --- | --- |
| Python | 3.12 |
| uv | 0.12 |
| FastAPI | 0.165 |
| Uvicorn | 0.55 |
| Jinja2 | 3.1 |
| python-multipart | 0.0.34 |
| SQLAlchemy (synchronous) | 2.1 |
| SQLite | bundled with Python |
| openpyxl | 3.1 |
| pytest | 9.2 |
| httpx | 0.29 |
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

## Deferred

| Decision | Why it can wait |
| --- | --- |
| Database migrations | v1 data is demo data and is rebuilt by reset |
| Login and roles | Out of scope for v1 |
| Deployment, hosting, backup, monitoring | v1 runs on one developer machine |
| Concurrent users | One planner. SQLite serializes writes |
| Retention of uploaded files | Kept in the data folder; no deletion in v1 |
