---
title: 'Story 4.3: Reject an import'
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

**Problem:** A pending import that must not be applied blocks its supplier.

**Approach:** *Avvis import* beside *Godkjenn import*, with the same kind of confirmation; rejection stores the decision, snapshot, time and user, and changes no job (FR-18, FR-21, FR-22).

## Boundaries & Constraints

**Always:** One write transaction: still pending, evaluate, snapshot, log, state. No F5 and no fingerprint check, so an older export can be rejected (AD-4). A rejected import cannot be decided again. Failure and success are shown as for approval.

**Never:** No job, history or flag change.

`[ASSUMPTION]` The log counts 0 changed jobs for a rejected import; the snapshot keeps the counts of the view.

## I/O & Edge-Case Matrix

| Scenario | Expected |
|----------|----------|
| Confirm rejection | Jobs unchanged, state Rejected, one log entry, decision page |
| Older export | Can be rejected |
| Already decided | The stored decision |
| Failure | Alert «ingenting er lagret», still pending |
| Unknown | 404 |
| Upload again after rejection | Accepted |

</frozen-after-approval>

## Tasks & Acceptance

- [x] `reject_import`, route, button and dialog, texts, tests

## Review Triage Log

One reviewer: no product defects; three test gaps, all closed (one transaction, the dialog's form action, the stored counts).

## Verification

- `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`; browser checklist
