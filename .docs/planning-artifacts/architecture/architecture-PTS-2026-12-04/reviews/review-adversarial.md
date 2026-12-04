# Adversarial review: PTS architecture spine

- Date: 2026-12-04
- Reviewed: `../ARCHITECTURE-SPINE.md` against `../../../prds/prd-PTS-2026-11-08/prd.md` (UX `EXPERIENCE.md` and PRD addendum consulted). `technology.md` ignored.
- Method: for each finding, two stories built separately, each obeying every AD as written, that do not fit together.

## Verdict

The paradigm and the AD set are sound and proportionate. The gaps are in the **data contracts between export, upload, evaluation, approval and log**. Fix findings 1-8 before stories are written. Findings 9-13 are one-line tightenings.

Severity: **High** = wrong job data or a flow that does not connect. **Medium** = rework or inconsistent behaviour between screens or stories.

## Findings

### 1. High: stored cell values have no defined shape (AD-3, AD-5, AD-6, AD-10)

- **Story A (upload):** stores each cell "as read" as a string in JSON.
- **Story B (evaluation):** expects types, because R8 accepts only numeric cells and AD-10 treats a formula cell differently from text.
- A stored `"12.5"` no longer says whether it was a number or text, and `"=A1"` no longer says whether it was a formula or text. Likewise, A (export) stores E as Norwegian file texts, dd.mm.yyyy strings or floats, while B (comparison, seed) expects English enums, `date` and `Decimal`. Both are "normalized". Every cell can then look supplier-changed.
- **New AD:** "One snapshot codec in `pts/domain`, used by export rows, import rows, history values and change-view snapshots. All are keyed by registry key. A raw cell is `{kind: empty|text|number|date|bool|formula, value}`. A canonical value is: ISO date, decimal string, English enum, boolean, or text, or null. Canonicalization also fixes text trimming, line endings, empty string = null, empty *Stoppet* = no, and float to `Decimal` via its shortest string form (and how weight is stored in SQLite)."

### 2. High: the apply set is not fixed, and row rules have no defined input (AD-3, AD-4, AD-6; FR-8, FR-13, FR-30)

- **Pair 1:** the Core change-view story applies cells where F differs from D (in Core D = E, so all tests pass). The Extension conflict story assumes F differs from E. An untouched old cell now overwrites a manual update.
- **Pair 2:** the rules story checks R2 on the file row. The approval story applies only supplier-changed cells to D. With D ≠ E the result can be *Stoppet* = Ja with no stop reason, or a reason with *Stoppet* = Nei, although every rule passed. Per-field conflict choices can split the pair the same way.
- **Pair 3:** FR-30 clearing is done in the comparison (shown in the view) by one story and in the shared write function (not shown, so "approval applies what was shown" is broken) by another.
- **New AD:** "One domain function returns, per row, the FR-15a case per field and the exact list of `(field, old, new)` to be written, including FR-30 effects. All five cases are implemented from the first version. The view, fingerprint, apply step, history and counts use only this list. Row rules R1, R2, R5 and R8 are evaluated on the file row." The PRD should also say what happens when the **merged** result would break R2 (Extension), for example treat *Stoppet*, reason and comment as one decision, or refuse approval.

### 3. High: a job in the file but not in the export has no E (AD-3, AD-5; R6)

- A job created, or moved to this supplier, after the export (or typed into a row by the supplier) passes R6: it exists and belongs to the supplier. One story treats E as empty and applies every filled cell. Another looks up the export row and fails, or rejects the row.
- **New AD (PRD change first):** "A row whose Job ID is not among the export's rows is rejected and never applied." Reusing R6 with an extended definition is the simplest choice. `[ASSUMPTION]`, needs the project owner's decision.

### 4. High: approval can run twice, and the decision sequence is open (AD-2, AD-4; FR-18, FR-21, F5)

- AD-4 checks the fingerprint and F5, but not the import state. A story that builds approval from AD-4 alone lets a stale tab or double click decide a rejected import. The reject story, built separately, does not know the approval checks.
- The log story may build the snapshot after apply (the "PTS now" column then equals the file values), the approval story before.
- The fingerprint is undefined. If one story hashes only applied values and another the whole view, a new W8 or a closed job may or may not block approval.
- **Tighten AD-4:** "Approve and reject run in one transaction in this order: state is `Pending`; evaluate; (approve only) F5 and fingerprint; build the snapshot from this evaluation; apply; set flags; write history; set state. The fingerprint is computed by the domain over everything shown that depends on current data: apply list, rejected rows, warnings with their values, closed rows. The one-pending-import-per-supplier check (FR-11) is made inside the upload transaction."

### 5. High: export ID, file and stored E can diverge, and the download has no defined flow (AD-2, AD-5, AD-11)

- The ID must be in the file before the export is stored. Story A reads jobs, builds the file, then opens the transaction and re-reads, so E can differ from the file.
- `nnnn` may be numbered per day or per supplier. Per supplier gives duplicate IDs.
- "POST followed by redirect" (AD-11) conflicts with a download. Story A returns the file from the POST, so the *last sent* date on screen does not update. Story B redirects to a GET download, which needs a stored file that nobody saves.
- **Tighten AD-5:** "One transaction: read jobs, allocate the Export ID (`nnnn` is unique per day across all suppliers; the ID has a unique constraint), build and save the file in the data folder, store the export rows from the same in-memory values, clear marks, commit. POST redirects to a confirmation page that links to (and may auto-start) a GET download of the saved file. A failed commit leaves no downloadable file."

### 6. High: "closed" has no data shape (AD-2, AD-7; FR-29a, FR-29b, FR-33)

- The delivery story (Core) defines closed as `delivered_date is not null`, as the addendum hints. The manual-close story (Extension) needs closed without delivery and adds a `closed` column. Dashboard, supplier file, W13 and progress then disagree.
- **New AD:** "A job stores `delivered_date` and `closed_by_hand`. `is_closed` and `is_open` exist only as domain functions, and every query result is filtered through that definition. Reopen clears both."

### 7. High: the revision mismatch flag and other job columns have no single owner (AD-2, AD-7; FR-3, FR-24)

- AD-2's shared function covers supplier fields, delivery, close and reopen only. FR-1, FR-2, FR-3, FR-31, export, approval and seed all write job rows too.
- The approval story sets the flag only for jobs with applied changes. FR-24 intends any non-rejected row that reports another revision, including *No change* rows, which must also be able to clear it. Closed-job rows are undefined. An empty or reformatted revision cell may or may not count.
- **Tighten AD-7:** "One domain function takes (reported revision, current revision, row rejected, job closed) and returns set, clear or leave. Approval calls it for every row. FR-3 uses one service function that sets the new-revision mark and clears the mismatch flag. Revisions are compared with the same canonicalization as W8." State the closed-row and empty-cell outcomes in the PRD (suggested: leave). `[ASSUMPTION]`

### 8. High: F3 and F5 cannot be built where AD-1 puts them (AD-1, dependency graph)

- `pts/excel` raises F1-F4, but it may import only `domain`, and "Export ID was not generated by PTS" (F3) needs the database. One story passes a lookup into the parser, another checks it in the service, a third assumes the other did it.
- **Tighten AD-1:** "`excel` raises F1, F2, F4 and the file-internal parts of F3 (missing, differing). The upload service raises *unknown Export ID* (F3) and calls the domain for F5. Order: F1, F2, F4, F3, F5. The parser finds sheet `Jobber` and columns **by header name**, not position." (This keeps `empty.xlsx` giving F4, not "Export ID missing" under F3.)

### 9. Medium: change-view snapshot and log counts (AD-3, AD-8; FR-21)

- The change-view story returns objects with live lookups (drawing number, supplier name). The log story needs a self-contained record. Extension fields (choices, causes) break old snapshots. "Changed jobs" may or may not include closed or rejected rows; "warnings" may count rows or warnings.
- **Tighten AD-3:** "The change view is one domain data structure, rendered by one template both live and from the log. The snapshot is self-contained (codes, values, job labels, reported revision, counts). New fields are optional. Counts are computed in the domain: changed jobs = jobs with a non-empty apply list; warnings = number of warning results."

### 10. Medium: conflict choices contradict "not stored while pending" (AD-3, AD-4; FR-15b, FR-20)

- One story stores choices on the import row, another sends them only with the approve form. "Reset when the PTS value changes again" cannot be detected if only the choice is stored, and a value changed and changed back is ambiguous. W14/W15 also need to order history against the export; local timestamps (and a fixed test clock) cannot do that reliably.
- **New AD (Extension, record now):** "Planner choices are the only stored pending data: `(import row, field, choice, D seen)`. A choice is valid only while D equals D seen. Each export records the last history sequence number at creation; 'after the export' means a higher number, never a timestamp comparison. One history entry per changed field, none for unchanged values."

### 11. Medium: seed data bypasses the write path and sequences (AD-2, AD-5, AD-9)

- The seed story inserts `PTS-0001...` and `EXP-...` with explicit values. The create and export stories use their own sequences and collide on the first new record. Example files generated with other values than the seeded exports fail. Fixed seed dates versus the real clock change *Delayed* and the SM-17 figures over time.
- **New AD:** "Seed is a service use case that uses fixed IDs and advances the sequences. Example files are generated by the production writer from the seeded exports and committed. Tests and documented expected figures use one fixed `today`; the manual demo states which figures depend on the date." Note that AD-9 allows no environment reading outside the settings object, so a demo date, if wanted, belongs in settings.

### 12. Medium: duplicated job-field validation (AD-1, AD-6, AD-9)

- New-job form, job package, delivery dialog and manual update may each parse dates and weights differently (`yyyy-mm-dd` accepted in one, comma decimal in another).
- **Tighten AD-6:** "Form input goes through the same domain normalizers as file cells, with one declared variant per source (a form accepts decimal comma in weight; a file requires a numeric cell, R8). The registry lists all job fields, including non-file fields (area, delivered date), with a flag for 'in supplier file'."

### 13. Medium: change view and POST protection details (AD-11, AD-12)

- "A POST from another origin is refused" may be built as an `Origin` check by one story and a form token by another, which then misses it. A GET page on `127.0.0.1` with a foreign `Host` header is also not addressed.
- **Tighten AD-12:** "One middleware checks `Host` (and `Origin` on POST) against the local address. No per-form tokens."

## Checked and found adequate

Derived stages and flags (AD-7), text catalogue (AD-8), formula injection on write (AD-10), no client application (AD-11), layer direction apart from finding 8.

## Suggested minimum set

If only a few changes are made: the snapshot codec (1), the single apply list (2), the PRD decision on jobs not in the export (3), the decision sequence (4), the export transaction and download (5), and the `closed` shape (6).
