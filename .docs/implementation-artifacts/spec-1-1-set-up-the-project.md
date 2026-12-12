---
title: 'Story 1.1: Set up the project so PTS starts locally'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-1-context.md']
baseline_commit: 'b8e9c34ae1884c2af12530084b48a3330c1a37e1'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** There is no application code, so no later story can be built or tried.

**Approach:** Create the layered project with a local web shell, settings, clock, request protection and tests.

## Boundaries & Constraints

**Always:** Architecture AD-1, AD-9, AD-11, AD-12; Norwegian screen text; fictional data only.

**Never:** Job features, database tables, external resources or login.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| PAGE | GET a navigation page | 200, side navigation, current page marked, skip link first | N/A |
| FOREIGN_HOST | Host other than 127.0.0.1 or localhost | Refused | 400 |
| BAD_ORIGIN | POST with missing or foreign Origin | Refused | 403 |
| API_DOCS | GET /docs, /redoc, /openapi.json | Not found | 404 |
| CRASH | Unexpected error | Plain Norwegian error page | 500, logged |
| NO_CONFIG | No configuration file | Safe defaults, user «Planlegger (demo)» | N/A |

</frozen-after-approval>

## Code Map

- No existing code. Stack and layout are in the architecture spine.

## Tasks & Acceptance

**Execution:**
- [x] `pyproject.toml` -- project, dependencies, `pts` command
- [x] `src/pts/` -- layers, settings, clock, web app, templates, styles
- [x] `pts.example.toml`, `.gitignore` -- committed defaults, ignored local data
- [x] `tests/` -- one test per matrix row, layer rule test
- [x] `README.md` -- install, start, test

**Acceptance Criteria:**
- Given a fresh clone, when the README steps are followed, then the app starts on 127.0.0.1 and the tests pass.

## Implementation Notes

- Approved by the project owner's instruction to continue (2026-12-04). Implemented in the main session without a subagent.

## Spec Change Log

## Review Triage Log

Review 2026-12-12, three layers on the diff since `b8e9c34`: Blind Hunter (BH), Edge Case Hunter (EC), Verification Gap (VG). One row per distinct claim; sources list every layer that raised it.

| # | Source | Location | Claim | Verdict | Route | Evidence |
|---|--------|----------|-------|---------|-------|----------|
| 1 | BH, EC | `web/security.py:14` | Malformed Host (`[::1`) gives 500, not 400 | low | patch | Probe: `Host: [::1` → `ValueError`, status 500. Matrix FOREIGN_HOST says 400. |
| 2 | BH, EC | `web/security.py:14` | Userinfo Host (`evil.com@127.0.0.1`) passes | low | reject | Probe confirms 200, but browsers never send userinfo in Host, so DNS rebinding is still blocked. |
| 3 | BH, EC | `web/security.py:17` | Origin compared as raw string; case differences refused | false | reject | Browsers lowercase both Host and Origin; only a hand-made request hits this, and it is refused (safe side). |
| 4 | BH | `__main__.py:13` | Uvicorn trusts `X-Forwarded-Proto` from 127.0.0.1 | low | reject | Only a local process can send it, and it can already reach the app directly. |
| 5 | BH, EC, VG | `web/app.py:58-66` | Every HTTP error titled «Siden finnes ikke»; `Allow` header dropped | low | patch | Probe: POST `/jobber` → 405, body «Siden finnes ikke», no `Allow`. |
| 6 | EC | `web/app.py:56-57` | HEAD on pages gives 405 | low | reject | Browsers do not send HEAD for page loads. |
| 7 | BH, EC | `web/app.py:58` | No handler for `RequestValidationError` (English JSON 422) | medium (unverified) | defer | No route takes parameters yet; first reachable in Story 1.2. |
| 8 | EC | `web/app.py:68-77` | Error handler itself can fail if a template breaks | low | reject | Needs a broken base template; fix adds a fallback branch. |
| 9 | BH | `web/app.py:70` | Crash logged twice; `pts` logger not configured | low | reject | Python's last-resort handler prints the error to stderr; a second Uvicorn line is noise, not loss. |
| 10 | BH | (none) | No CSP / X-Frame-Options; page can be framed | medium (unverified) | defer | No state-changing action exists yet; matters from the first POST form (Story 1.2). |
| 11 | BH, EC | `settings.py:50-53` | Unknown keys, wrong types or bad TOML crash or slip through | low | reject | File is written by the operator from the example; a typo gives a traceback naming the key. Fix adds validation code. |
| 12 | EC, BH | `settings.py:47-49` | Explicit `PTS_CONFIG` to a missing file is silently ignored; undocumented | low | patch | Code confirms. Patch: document `PTS_CONFIG` and run-from-repo-root in README only. |
| 13 | EC | `settings.py:50` | TOML datetime for `demo_today` becomes a datetime | low | reject | Example file shows a date; unlikely. |
| 14 | BH | `settings.py:32` | Relative `data` and `pts.toml` depend on current folder | low | patch | Same patch as #12 (README says run from repo root). |
| 15 | BH, EC | `clock.py:14-15` | `now()` ignores `fixed_today` | maybe-false | defer | Nothing calls `now()` yet; whether timestamps should follow the demo date is not decided. |
| 16 | VG, BH | `settings.py`, `clock.py` | `PTS_CONFIG` and `demo_today` → `Clock` never tested | medium (unverified) | defer | No feature reads the clock yet; test with the first date-dependent story. |
| 17 | VG, BH, EC | `tests/test_layers.py:19`, `tests/web/test_shell.py:82` | Tests use cwd-relative paths and pass vacuously from another folder | medium | patch | VG ran pytest from `tests/`: 22 passed with nothing scanned. |
| 18 | BH, EC | `tests/test_layers.py:13-14` | Relative imports not checked | low | reject | Domain is empty; fix needs import resolution logic. |
| 19 | BH, EC | `tests/test_layers.py` | Only the domain rule of AD-1 is tested | medium (unverified) | defer | `services`, `db`, `excel` are empty packages; extend the test when they get code. |
| 20 | VG, BH | `tests/web/test_shell.py:62-72` | CRASH row says "logged", test does not check the log | medium | patch | grep: no `caplog` in tests. |
| 21 | VG, BH | `tests/web/test_shell.py:57-59` | 404 page content never checked (JSON could return unnoticed) | medium | patch | Tests assert status only. |
| 22 | VG | `__main__.py:8,13` | Nothing tests binding to 127.0.0.1 (AD-12, acceptance) | medium | patch | grep: no test imports `pts.__main__`. |
| 23 | BH | `pyproject.toml` | Starlette imported but not declared | low | reject | Always installed by FastAPI, which is pinned to one minor version. |
| 24 | BH | `pyproject.toml` | `python-multipart` has no upper bound | low | patch | Every other dependency is pinned to a minor range. |
| 25 | BH | `tests/web/test_shell.py:78` | User «Planlegger (demo)» not shown on screen | false | reject | Matrix asks for a safe default, not that it is shown; no story before login/user display needs it. |
| 26 | BH | `tests/web/test_shell.py` | Page tests brittle (exact HTML, one `aria-current`, redirect code) | low | reject | Style of test; no wrong behaviour reaches users. |
| 27 | BH, EC | spec, README | Acceptance "fresh clone + README" not verified | medium | patch | Done 2026-12-12: fresh clone, `uv sync`, 25 tests pass, ruff clean, `uv run pts` listens on 127.0.0.1 (port 8001 via `pts.toml`, as 8000 was in use) and serves /jobber. |
| 28 | BH | `README.md` | «Story 1.1 av 36» may go stale | low | reject | README status is updated per story by design. |

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` -- expected: no findings
- Fresh clone, README steps (`uv sync`, `uv run pts`) -- expected: app on 127.0.0.1 serves `/jobber`; checked 2026-12-12
