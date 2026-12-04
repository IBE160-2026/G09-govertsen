# Reviewer gate: PTS architecture spine

- **Spine:** `../ARCHITECTURE-SPINE.md` (status: draft)
- **Sources:** PRD, addendum, UX `EXPERIENCE.md` and `DESIGN.md`. `architecture/technology.md` was ignored.
- **Date:** 2026-12-04
- **Lenses:** (1) good-spine checklist with input reconciliation, (2) technology and version check
- **Lint:** `lint_spine.py` reports 0 findings.

## Verdict

**Pass with changes.** The paradigm, layering and core invariants (AD-1 to AD-7) are sound and cover the main flow. No critical findings. Four high findings should be closed before epics and stories are written, because separately built stories could diverge or an NFR would not be met. All four can be fixed with a few lines in the spine.

Severity counts: critical 0, high 4, medium 12, low 6.

## High

### H1. AD-3 does not fix how "cell values as read" keep their type

- **Where:** AD-3, AD-6, AD-10. Affects FR-13 (R5, R8), FR-8, AD-4.
- **Problem:** R8 accepts only a numeric cell (a number stored as text is rejected). R5 treats a real Excel date and date text differently from other values. AD-10 treats a formula cell differently from text. Results are re-evaluated on every read from the stored values. The spine does not say how the type is stored. A parser or persistence story that stores strings, or plain JSON without a type tag, loses "number versus text", "date versus text" and "formula versus text". The same file would then evaluate differently at upload and on later reads.
- **Fix (autofix):** Add to AD-3: each stored cell is a typed raw value (`empty`, `text`, `number`, `date`, `bool`, `formula`, `error`) with a lossless encoding, defined once in `pts/domain`. `pts/excel` produces it, `pts/db` round-trips it, and numbers become `Decimal` through their string form.

### H2. The supplier file download is not designed, and it conflicts with AD-11

- **Where:** AD-5, AD-11, AD-2. Affects FR-6, FR-10, UX "Supplier file generated".
- **Problem:** FR-6 downloads a file and changes data (export stored, marks cleared). AD-11 says changes are POST followed by redirect, and AD-2 says a GET never writes. UX also wants a confirmation and an updated last-sent date. One response cannot both redirect and deliver the file. One story may return the file from the POST, so the page does not update. Another may redirect to a download link, which needs the file to be persisted or rebuilt. AD-5 does not say whether the file is kept. If it is lost after commit, the planner has an export they never received, and F5 then refuses the supplier's previous file.
- **Fix (autofix, tag `[ASSUMPTION]` if wanted):** The POST builds the file, writes it to the data folder and commits the export. It then redirects to a confirmation page that links to (and may start) a read-only GET download of the stored file. State what happens if writing the file or the commit fails.

### H3. NFR-4 is not met by the named stack: XML attacks are unguarded

- **Where:** AD-10, Stack. Affects NFR-4.
- **Problem:** The openpyxl package page says that by default it does not guard against quadratic blowup or billion laughs XML attacks, and that `defusedxml` is needed. `defusedxml` is not in the Stack (checked: `openpyxl.xml.DEFUSEDXML` is `False` with the listed packages). The 5 MB limit applies to the compressed `.xlsx`. A small archive can expand to a very large size before the 500-row check runs.
- **Fix (autofix):** Add `defusedxml` 0.7.1 to the Stack. In AD-10, add a limit on total uncompressed size, checked before parsing, and say that reading stops once the 500-row limit is passed.

### H4. History provenance and ordering are not fixed, and the conflict design is neither decided nor deferred

- **Where:** AD-2, AD-3, Consistency Conventions ("local time for timestamps"), ER diagram, Deferred. Affects FR-5, FR-21, FR-14b, FR-15b, FR-20, NFR-2.
- **Problem:**
  - W14 and W15 need "the latest change after the export" and whether it came from an import or a manual update. The spine fixes neither the history entry shape (one entry per field, source kind, import reference, user) nor how "after the export" is ordered. Naive local timestamps repeat during the autumn DST change and tie under a fixed test clock.
  - FR-15b needs a place for conflict choices, and FR-20 needs them reset when D changes. AD-3 says pending results are not stored, and nothing says where a choice lives (submitted with the approval form, or stored with the D it was made against). Neither the spine nor Deferred mentions it.
- **Fix (discuss / autofix):** Fix the history entry fields in an AD, including a source enum (`import`, `manual_update`, `delivery`, `close`, `reopen`). Order history and exports by a monotonic sequence, not by timestamp. Either decide that choices are submitted with the approval together with the fingerprint (AD-4), or list the choice storage under Deferred with that constraint.

## Medium

| ID | Finding | Suggested fix |
| --- | --- | --- |
| M1 | **AD-1 contradicts the dependency diagram on F3.** F1 to F4 are "raised by `pts/excel`", but F3 includes "was not generated by PTS", which needs a database lookup. `excel` may not depend on `db`. | `excel` raises F1, F2, F4 and the structural part of F3. `services` and `domain` raise "unknown Export ID" and F5. |
| M2 | **`httpx` for tests is deprecated.** With the listed versions, `TestClient` warns: "Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead." FastAPI 0.165.1 extras list `httpx2>=2.0.0`. | Replace `httpx` 0.29 with `httpx2` (2.17.2 on PyPI) as the test client dependency. |
| M3 | **Weight storage is under-specified.** SQLAlchemy `Numeric` on SQLite stores `REAL` (checked: `typeof` returns `real`, and the value comes back as `Decimal('0.100')`). This contradicts "stored without floating point" unless a custom type is used. Precision is not stated. | Name one custom column type (canonical decimal text or scaled integer) and the allowed number of decimals, used by job, export and snapshot. |
| M4 | **Validation errors versus "POST followed by redirect".** UX requires errors next to fields, kept input and focus on the first invalid field. | AD-11: a successful POST redirects; an invalid form is re-rendered in the POST response. |
| M5 | **Search ignoring case (FR-34).** SQLite `lower` and `LIKE` fold only ASCII (checked: `ÆØÅ` stays unchanged). Norwegian comments and rooms would be missed if search is done in SQL. AD-7 covers filters and counts but not search, grouping or sorting. | Search, grouping and sort order are domain functions that use `casefold`. |
| M6 | **AD-12 is not enough to protect a login-less local app.** There is no `Host` header check (DNS rebinding), and the behaviour when `Origin` is missing is undefined. | Allow only `127.0.0.1` and `localhost` as `Host`. Define the rule for a missing `Origin`. |
| M7 | **FastAPI's default `/docs` and `/redoc` load scripts from a CDN**, against AD-11 "no external network resources". | Disable `docs_url`, `redoc_url` and `openapi_url`. |
| M8 | **AD-10 says nothing on `.xlsm` content or zip type.** NFR-4 and F1 require macro-enabled files to be rejected. openpyxl will open an `.xlsm` renamed to `.xlsx`. | Reject on macro content or content type, not only on the file extension. |
| M9 | **NFR-5 (5 s for 500 rows) is bound in the front matter but no AD, convention or test addresses it.** AD-3 re-evaluates on every read, including the pending list (FR-19). | Add a 500-row timing test and require bulk loading of jobs and exports (no per-row queries). |
| M10 | **Seed data against a real date.** AD-9 injects the clock for tests, but the running demo uses today. Fixed seed due dates will age, and open jobs all become *Delayed*, which breaks FR-26 "show every flag" over time. It is also not said whether seed exports and the committed example files come from one generator with stable IDs (FR-27a). | Decide: relative or far-future seed dates, or an optional demo date in settings. One generator with fixed Export and Job IDs produces both. |
| M11 | **Environment envelope is partly silent.** The target OS for the examiner (Windows with Edge or Chrome, NFR-9, versus Linux development), the command names, and handling of unexpected errors and logging are not decided or deferred. | State supported OS, the entry and reset commands, and one error and logging convention. |
| M12 | **Stopped and stop reason are linked (FR-30, R2), but per-field conflict choices can split them**, giving *Stoppet* = *Ja* without a reason. This is an Extension case that the PRD does not spell out either. | Record as an open question for the PRD owner. Do not settle it in the spine alone. |

## Low

- **L1.** `uv` 0.12 is not current: PyPI shows 0.13.12. The memlog records the locally installed 0.12.7. 0.13 makes Python 3.15 the default download, so pin Python in `.python-version`.
- **L2.** Python 3.12 is in security-only support (until 2028-10). It satisfies all listed packages. 3.13 or 3.14 would also be reasonable. Keeping 3.12 is fine if it is a conscious choice.
- **L3.** AD-1 lists "R1–R8", which includes the retired R3 and R4. FR-30 (clearing the stop reason) and the closed-job rule of FR-29a are not named among the domain rules.
- **L4.** AD-2 and AD-4 do not say that the import state ("still pending") and the one-pending-import rule are checked inside the write transaction. A double click runs in two threads. Define the SQLite transaction mode, and enable foreign keys.
- **L5.** FR-32 must survive a browser restart. Cookie or database is not decided (AD-11 binds all screens but is silent on this).
- **L6.** openpyxl turns any assigned string starting with `=` into a formula (checked). Setting `data_type = 's'` keeps it a string (checked). AD-10 is right; add a test and name the writer helper. The same applies to illegal control characters, which make openpyxl raise.

## Good-spine checklist

| Criterion | Result |
| --- | --- |
| Fixes the real divergence points | Mostly. Gaps: H1, H2, H4. |
| Every AD Rule is enforceable and prevents its divergence | Mostly. AD-1 (M1), AD-3 (H1), AD-10 (H3, M8), AD-12 (M6). |
| Nothing under Deferred lets units diverge | Deferred items are safe. The problem is what is missing from it (H4). |
| Named technology is verified current | Yes except `uv` (L1) and the `httpx` fit (M2). |
| Ratifies brownfield code | Not applicable. Greenfield. |
| Covers the spec's capabilities | FR groups are all mapped. NFR-5 (M9) and NFR-4 (H3, M8) are weak. NFR-9 is not mentioned (M11). |
| Parent spine | None. |
| All altitude dimensions decided, deferred or open | Partly. See M11. |

## Technology check

PyPI JSON and public documentation pages, 2026-12-04. No project data was sent.

| Name | Spine | Latest found | Result |
| --- | --- | --- | --- |
| Python | 3.12 | 3.15.2 (3.12.16 in security support) | Works (L2) |
| uv | 0.12 | 0.13.12 | Behind (L1) |
| FastAPI | 0.165 | 0.165.1 | Current. Requires Starlette >= 1.6 and now `opentelemetry-api`; the API package alone is not expected to send anything |
| Uvicorn | 0.55 | 0.55.0 | Current |
| Jinja2 | 3.1 | 3.1.6 | Current |
| python-multipart | 0.0.34 | 0.0.34 | Current |
| SQLAlchemy | 2.1 | 2.1.9 | Current. Needs Python >= 3.11; `greenlet` not needed for sync use |
| openpyxl | 3.1 | 3.1.5 | Current. Needs `defusedxml` (H3) |
| pytest | 9.2 | 9.2.0 | Current |
| httpx | 0.29 | 0.29.0 | Current release, deprecated for `TestClient` (M2) |
| Ruff | 0.17 | 0.17.6 | Current |

Fit smoke test in a temporary environment (Python 3.12.14, SQLite 3.53.1): the packages resolve together and a form POST through `TestClient` returns 200. pytest, Ruff and Uvicorn were not exercised.

Sources: <https://pypi.org/project/openpyxl/>, <https://pypi.org/> (JSON metadata per package), <https://docs.sqlalchemy.org/en/21/changelog/migration_21.html>, <https://github.com/astral-sh/uv/releases/tag/0.13.0>, <https://endoflife.date/api/python.json>.
