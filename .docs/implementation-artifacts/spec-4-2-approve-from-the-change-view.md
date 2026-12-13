---
title: 'Story 4.2: Approve from the change view'
type: 'feature'
created: '2026-12-13'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
context: ['{project-root}/.docs/implementation-artifacts/epic-4-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

Approved by Claude on the owner's behalf (her standing permission for the evening of 2026-12-13).

## Intent

**Problem:** A pending import can be approved by code only.

**Approach:** *Godkjenn import* at the bottom of the change view opens a confirmation dialog; confirming posts the fingerprint to the approval use case of Story 4.1 and shows the outcome.

## Boundaries & Constraints

**Always:**
- The dialog states how many jobs change and how many rows are not imported; initial focus on *Avbryt*; Esc closes and focus returns to the button. No button is pre-focused on the page.
- An import that fails F5 shows the F5 message and a disabled button.
- Success: a page with a focused status and a link to Importer. Any failure: a focused alert saying nothing was saved, on the current view. A failure is logged.
- An import already decided shows its stored decision, never a claim that nothing is saved.
- Scripts are files (the content security policy forbids inline ones).

**Never:** No *Avvis import* (4.3), no import log page (4.4).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior |
|----------|--------------|----------------------------|
| APPROVE | Confirm on a pending import | 303 to the decision page |
| CHANGED | A job changed after the view was shown | Alert, the new view, nothing saved |
| OLDER | A newer export exists | F5 message, button disabled; a direct post is refused |
| DECIDED | Posted twice | The decision page |
| FAILURE | Any unexpected error | Alert «ingenting er lagret», status 500 |
| UNKNOWN | No such import | 404 |

</frozen-after-approval>

## Code Map

- `services/imports.py` -- F5 problems on `ImportChangeView`, `get_decision`.
- `web/app.py`, `templates/change_view.html`, `templates/decision.html`, `static/decision.js`, `web/texts.py`.

## Tasks & Acceptance

- [x] Service, routes, templates, script, texts
- [x] Web tests for every matrix row

## Implementation Notes

## Review Triage Log

One reviewer (owner's permission). All seven findings were fixed:

| Finding | Verdict | Route |
|---|---|---|
| Back button could restore an open dialog | medium | patch: reload on a restored page |
| A decided import's change view was a 404 | medium | patch: redirect to the decision |
| «Ingenting er lagret» could be shown for an approved import | medium | patch: decision checked first |
| The decision page ignored the result | low | patch |
| Failure and alert behaviour was untested | medium | patch: tests |
| The browser checklist did not exist | low | patch: written |
| The button did nothing without the script | low | patch: disabled until the script runs |

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`
- In a browser: the dialog, focus, Esc (see `browser-checklist.md`)
