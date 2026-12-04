---
title: 'Story 1.1: Set up the project so PTS starts locally'
type: 'feature'
created: '2026-12-04'
status: 'in-review'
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

## Verification

**Commands:**
- `uv run pytest` -- expected: all pass
- `uv run ruff check` -- expected: no findings
