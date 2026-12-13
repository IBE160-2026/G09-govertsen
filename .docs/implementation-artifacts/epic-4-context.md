# Epic 4 Context: Approve or reject (Core minimum)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

The planner approves or rejects a pending import as a whole, and every decision is traceable. Approval is the only way a returned file changes job data: it applies exactly what the change view showed, or nothing.

## Stories

- Story 4.1: Apply an approved import safely
- Story 4.2: Approve from the change view
- Story 4.3: Reject an import
- Story 4.4: Read the import log

## Requirements & Constraints

- **Approve** applies all supplier-changed cells of rows that are not rejected, in one all-or-nothing operation. Rejected rows, rows of closed jobs and cells the supplier did not change are never applied. Warnings never stop approval. Individual rows cannot be decided.
- **Reject** applies nothing.
- A decided import can never be decided again.
- **F5 is checked again at approval:** an import whose export is no longer the supplier's latest, or whose export already has an approved import, cannot be approved, only rejected.
- **History:** every applied change is recorded per job and field with time, user, source `import`, the import, old and new value. History and log are append-only.
- **Log:** each decision stores time, file name, Export ID, supplier, user, result (*Godkjent* / *Avvist*), counts of changed jobs, rejected rows and warnings, and the change view as it was when decided, including the revision each row reported.
- **User name** is the configured one.
- **Stop reason:** setting *Stoppet* to *Nei* clears the reason; the comment is kept.
- **Revision mismatch flag** (per job, set only by approval): a row that is not rejected and reports a revision other than the job's current one at approval sets it; reporting the current revision clears it. A rejected row, a row of a closed job or an empty revision cell leaves it unchanged. Registering a new revision clears it.

## Technical Decisions

- Only `pts/services` writes; one decision is one function and one transaction. A change to a supplier-reported field goes through one shared function that writes the job and its history entry together.
- The change view carries a **fingerprint**, computed by the domain over everything shown that depends on current data (write list, rejected rows, warnings with values, closed rows). Approve and reject run in one write transaction in this order: the import is still pending; evaluate; for approval, check F5 and the fingerprint; build the snapshot; write jobs, flags and history; set the state. If a check fails, nothing is applied and the current view is shown.
- Approval applies only the write list the evaluation gives; view, counts, history and log use the same list.
- The snapshot is self-contained (codes, values, job labels, reported revision, counts). The log shows only the snapshot, rendered by the change-view template.
- Canonical values are stored in history as text. The schema has no migrations; a new table is created at start, a changed table needs `pts-reset`.
- Rules live in `pts/domain` as codes and values; Norwegian texts only in `pts/web`.

## UX & Interaction Patterns

- *Avvis import* and *Godkjenn import* are at the bottom of the change view, neither preselected nor pre-focused.
- Both ask for confirmation in a dialog with initial focus on *Avbryt*; Esc closes and focus returns. Approval states how many jobs change and how many rows are not imported.
- Success is announced as status with focus and a link to Importer; failure is an alert saying nothing was applied.
- An import from an older export has approval disabled with the F5 message.

## Cross-Story Dependencies

- Story 4.1 builds the approval use case and its storage; 4.2 adds buttons and dialog; 4.3 reuses the decision transaction for rejection; 4.4 reads the stored log.
- Epic 3 provides the evaluation, write list and change view. `reused-export.xlsx` must give F5 after a real approval.
- Delivery and closing (Stories 6.2, 9.1) come later; until then closed jobs exist only in test data, and the closed-row note in the view comes with them.
