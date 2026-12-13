# Deferred Work

- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Add a handler for FastAPI `RequestValidationError` so invalid form or path input shows the Norwegian error page, not English JSON 422.
  evidence: medium, unverified. No route takes parameters in Story 1.1; first reachable with the form in Story 1.2. Settled by posting invalid input to the first form.
  closed_by: `.docs/implementation-artifacts/spec-1-2-create-a-job.md`
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Send `Content-Security-Policy` (`default-src 'self'; frame-ancestors 'none'`) and `X-Frame-Options: DENY` so another site cannot frame PTS (clickjacking).
  evidence: medium, unverified. No state-changing action exists yet; should be in place before the first POST form (Story 1.2).
  closed_by: `.docs/implementation-artifacts/spec-1-2-create-a-job.md`
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Extend the AD-1 layer test to web, services, db and excel (web must not import db/excel; db/excel must not import services/web).
  evidence: medium, unverified. Only the domain rule is tested; the other layers are empty packages until later stories.
  closed_by: `.docs/implementation-artifacts/spec-1-2-create-a-job.md`
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Test that `PTS_CONFIG` and `demo_today` reach `Clock`, and decide whether `Clock.now()` should follow the demo date.
  evidence: medium, unverified. Nothing reads the clock yet; `now()` ignores `fixed_today`. Settle with the first date-dependent story.
- source_spec: `.docs/implementation-artifacts/spec-1-2-create-a-job.md`
  summary: Limit due and stage dates to a plausible range (Excel cannot show dates before 1900) and set a length limit for text fields.
  evidence: medium, unverified. Any four-digit year and any text length are accepted; matters when the supplier file is written (Epic 2).
  closed_by: `.docs/implementation-artifacts/spec-2-2-apply-the-fixed-norwegian-template.md`
- source_spec: `.docs/implementation-artifacts/spec-1-2-create-a-job.md`
  summary: Detect a database from an older schema at startup and tell the planner to run `uv run pts-reset`, instead of SQL errors.
  evidence: medium, unverified. `create_all` never changes an existing table; first reachable when Story 1.3 adds job columns.
  closed_by: `.docs/implementation-artifacts/spec-1-3-open-a-job.md`
- source_spec: `.docs/implementation-artifacts/spec-1-3-open-a-job.md`
  summary: Decide the active stage of a delivered job (the glossary says «Klargjøring og forsendelse» lasts until delivery) and test it.
  evidence: medium, unverified. `active_stage` ignores `delivered_date`; nothing sets it until Story 6.2.
- source_spec: `.docs/implementation-artifacts/spec-1-3-open-a-job.md`
  summary: Test history rows without a field (delivery, close, reopen) and `delivered_date` rows on the job detail page.
  evidence: medium, unverified. The display branches exist but nothing writes such rows until Stories 6.2 and 9.1.
- source_spec: `.docs/implementation-artifacts/spec-1-4-register-a-new-drawing-revision.md`
  summary: Limit revision length and reject invisible characters, together with the Epic 2 text-length rule.
  evidence: low. A revision with a zero-width character counts as new and sets the mark.
  closed_by: `.docs/implementation-artifacts/spec-2-2-apply-the-fixed-norwegian-template.md`
- source_spec: `.docs/implementation-artifacts/spec-2-1-generate-and-download-a-supplier-file.md`
  summary: Reject or remove control characters in job text (openpyxl refuses them), together with the Story 2.2 text rules.
  evidence: medium. A pasted `\x0b` in a comment makes every export for that supplier fail with nothing stored.
  closed_by: `.docs/implementation-artifacts/spec-2-2-apply-the-fixed-norwegian-template.md`
  closure_note: Only new input is checked («Ny jobb», «Ny revisjon», and the comment rule ready for when comments are stored). Jobs stored before Story 2.2 are not cleaned: such a database needs `uv run pts-reset`, and until then an export of a job holding such a character fails with nothing stored.
- source_spec: `.docs/implementation-artifacts/spec-3-1-read-a-file-safely-and-run-f1-to-f4.md`
  summary: Bound the rows the reader walks, so a sheet with very many styled blank rows (within 50 MB unpacked) cannot keep an upload busy far beyond NFR-5.
  evidence: medium, unverified. `_read_rows` skips blank rows without counting them after `reset_dimensions()`. Time a file with about a million styled empty rows to settle it; settle with the NFR-5 timing in Story 3.4.
- source_spec: `.docs/implementation-artifacts/spec-3-2-check-the-export-f5-and-keep-a-pending-import.md`
  summary: Test the Importer upload button script (`static/importer.js`) in a browser or DOM harness: disabled until a file is chosen, progress on submit, reset on `pageshow`.
  evidence: medium. Only source-text assertions exist; flipping the disabled condition passes all tests. Checked manually in the browser for now.
- source_spec: `.docs/implementation-artifacts/spec-3-6-warn-about-revision-locked-columns-and-delay.md`
  summary: When conflict fields are built, decide the FR-15a case of the stop reason when FR-30 clears it, so the planner is not offered a choice on a value that is cleared anyway.
  evidence: maybe-false, would be medium. `_clear_stop_reason` adds the write while the field's case can be CONFLICT; this needs a change after the export, which Core cannot make.
- source_spec: `.docs/implementation-artifacts/spec-4-1-apply-an-approved-import-safely.md`
  summary: Story 4.2: any failure while approving, a locked database included, must show one alert saying nothing was applied, and be logged.
  evidence: low. `approve_import` rolls back but lets the raw error through; there is no screen yet.
  closed_by: `.docs/implementation-artifacts/spec-4-2-approve-from-the-change-view.md`
- source_spec: `.docs/implementation-artifacts/spec-4-1-apply-an-approved-import-safely.md`
  summary: Story 4.4: rebuild the change view from the stored snapshot and test the round trip against `build_change_view`.
  evidence: low. The snapshot stores evaluation rows and has no reader yet.
  closed_by: `.docs/implementation-artifacts/spec-4-4-read-the-import-log.md`
- source_spec: `.docs/implementation-artifacts/spec-4-1-apply-an-approved-import-safely.md`
  summary: Story 6.2: show closed jobs' rows with their own note, not as «Ingen endring».
  evidence: low. `build_change_view` ignores `row.closed`; no job can be closed before delivery exists.
  closed_by: `.docs/implementation-artifacts/spec-6-2-register-delivery.md`
- source_spec: `.docs/implementation-artifacts/spec-5-3-load-and-reset-seed-data.md`
  summary: Story 6.2: show the delivered date in the job list and detail; seeded delivered jobs look open today.
  evidence: low. `delivered_date` is not a registry field, so no screen shows it.
  closed_by: `.docs/implementation-artifacts/spec-6-2-register-delivery.md`
- source_spec: `.docs/implementation-artifacts/spec-6-1-edit-a-job.md`
  summary: A job moved to another supplier, changed there and moved back can make the old supplier's file hit the conflict case, which Core neither writes nor shows. Settle with Story 7.3.
  evidence: low, traced not reproduced. Breaks the Core assumption that conflicts cannot occur.
