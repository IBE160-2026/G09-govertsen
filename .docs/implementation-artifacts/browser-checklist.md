# Browser checklist

Stories merged without a browser check (owner's permission for the evening of 2026-12-13). Start with `uv run pts-reset`, then `uv run pts`, and open http://127.0.0.1:8000. Example files are in `testdata/`.

## Result

The check was done in two steps, after the stories were merged.

1. **Claude, automated:** a clean clone, demo data, headless Chromium with scripts running. The flows below passed. No fault was found in the app; three items in this list were out of date and are corrected.
2. **The owner, by hand:** the supplier file in Excel (locked cells, date check, red and orange marking), a job package filled in from the template and imported, and a look through the screens. All passed.

One limitation was found: Excel reads a typed date with the PC's own settings. With British settings `12.12.2026` is refused and `12/12/2026` is accepted, while the error message asks for `dd.mm.åååå`.

The boxes below are left unticked: they were not all repeated by hand. The owner has approved the choices under «Choices marked for your approval».

## Short of time? Do these first

Set `demo_today = 2026-11-27` in `pts.toml`, then run `uv run pts-reset` and `uv run pts`.

- [ ] *Oversikt* and *Jobber*: figures, flags, filters, search.
- [ ] README «Prøv hovedflyten»: register a job and make a supplier file (UJ-1), open the file in Excel.
- [ ] Reset, then upload `testdata/valid.xlsx`, approve, and look in the job history and *Importlogg* (UJ-2).
- [ ] Reset, then the conflict flow in README (UJ-6).

## Story 4.2: approve

- [ ] Upload `valid.xlsx`. *Godkjenn import* is at the bottom and has no focus when the page opens.
- [ ] Click it: the dialog says «4 jobber endres. 0 rader importeres ikke.» and the focus is on *Avbryt*.
- [ ] Press Esc: the dialog closes and the focus is back on *Godkjenn import*.
- [ ] Open it again and confirm: «… er godkjent», with a link *Til Oversikt*; the import is gone from the list under *Importer*.
- [ ] Press the browser's back button: no open dialog, the decision is shown.
- [ ] Open a job that changed: the history shows the import with old and new value.
- [ ] Reset, upload `valid.xlsx`, make a new supplier file for Leverandør Alfa, then open the import: warning W9 is shown and it can still be approved.

## Story 4.3: reject

- [ ] *Avvis import* stands beside *Godkjenn import*; its dialog opens with focus on *Avbryt*.
- [ ] Confirm: «… er avvist»; no job has changed; the same file can be uploaded again.

## Story 4.4: import log

- [ ] *Importlogg* lists the decided imports, newest first, with counts.
- [ ] Open one: the change view as decided, the reported revisions, and no buttons to change anything.

## Story 5.1: job list

- [ ] *Jobber* shows the groups; scroll sideways and down: the header and the first three columns stay.
- [ ] Click a group heading: the group closes and opens. Click anywhere on a row: the job opens.
- [ ] Filter by supplier, press back and reload: the filter stays. *Nullstill* clears it.

## Story 5.2: flags

- [ ] The list and each job show the same flags as text labels (try PTS-0005 and PTS-0008).

## Story 5.3: demo data

- [ ] After `uv run pts-reset`, *Jobber* shows 15 jobs, and 17 with *Vis lukkede jobber*; follow «Prøv hovedflyten» in `README.md`.

## Story 6.1: edit a job

- [ ] Open a job, choose *Rediger*, change the room and save: «Jobben er oppdatert», no new history line.

## Story 6.2: delivery

- [ ] Open an open job, *Registrer levert*: today is suggested, missing stages are named, focus on *Avbryt*, Esc closes and focus returns.
- [ ] Confirm: status shown, the job says «Levert» in the list, a history line, no button any more.
- [ ] Try a date next year: refused.

## Story 6.3: action filters

- [ ] The *Flagg* choices show counts; each shows that many jobs; delivered jobs appear only with *Vis lukkede jobber*; *Nullstill* clears.

## Story 6.4: search

- [ ] Search for part of a drawing number or a word in a comment, with and without a filter; *Nullstill* clears both.

## Story 6.5: overview

- [ ] The app starts on *Oversikt*: three rings, five action cards, bars per stage and room. Each card opens the right list. Check it looks right at 200 % zoom.

## Story 6.6: accessibility

- [ ] Keyboard only: go through each screen and both dialogs.
- [ ] F12, Lighthouse, Accessibility on each screen; note findings. See `accessibility-check.md`.

## Story 9.2: suppliers

- [ ] On *Leverandører*: add a supplier, rename one, try a name that exists.

## Story 10.2: theme and text size

- [ ] *Visningsvalg*: choose dark and large, restart the browser, check the choice stays and every screen is readable.

## Story 10.1: report

- [ ] *Rapport*: limit to an area and a room; *Skriv ut* (or Ctrl+P) shows no menu or buttons, and the tables fit the page.

## Story 9.1: close and reopen

- [ ] On a job: *Lukk jobb* (confirm), find it with *Vis lukkede jobber*, *Gjenåpne jobb*; check the history.

## Story 8.1: preview a job package

- [ ] *Jobber* → *Importer jobbpakke*: choose a supplier and `testdata/job-package.xlsx`; three jobs, one skipped row, one duplicate warning. Also try a file made from the template in Excel.

## Story 8.2: create from the preview

- [ ] After the preview, press *Opprett*; check the jobs in *Jobber*; go back and press again (nothing more is created).

## Story 7.1: manual update

- [ ] On a job: *Manuell oppdatering*; change a date and the weight; try *Stoppet* Ja without a reason; check the history.

## Story 7.2: warnings W12 to W15

- [ ] After a reset, upload `testdata/stage-out-of-order.xlsx`, then (after reject) `missing-job.xlsx`.
- [ ] Update a job by hand so a stage is out of order; the job page shows W12.

## Story 7.3: conflict fields

- [ ] Reset, set *Kontrollert* 20.11.2026 by hand on PTS-0001, upload `testdata/valid.xlsx`: choose, save, approve, and look in the import log.

## Story 7.4: several pending imports

- [ ] Reset, upload `testdata/valid.xlsx` and `testdata/outdated-export.xlsx`; look at the list, decide the conflict, approve one and look at the other.

## Choices marked for your approval

**Approved by the owner, all of them.**

- Story 7.4: a value changed in PTS without a history entry is shown as W15 «endret i PTS etter eksporten».

- Story 7.3: choices are saved with *Lagre valgene* before approval; in the joint decision on *Stoppet*, reason and comment, *Bruk verdien fra fila* takes the values the supplier changed, and all three only when keeping a hand change would break R2 or FR-30. Approve is locked while a radio differs from what is saved.

- Story 7.2: W12 is one warning per stage, and not given for rejected or closed rows.

- Story 7.1: only open jobs can be updated by hand, and a form opened before another change is not saved.

- Story 8.2: nothing is created if PTS has changed for those drawing numbers since the preview.

- Story 8.1: drawing numbers are compared ignoring case.

- Story 10.1: the report's figures are the three main figures and the six stages, not the action counts.

- Story 10.2: the choice is kept in two cookies, so it is per browser.

- Story 9.2: supplier names are unique ignoring case, one line, at most 100 characters.

- Story 6.3: the counts follow the other filters.

- Story 5.3: delivered demo jobs and their dates are written directly by the seed, without history entries.

- Story 5.2: «Forsinket» is only shown for open jobs (the PRD glossary; the FR-24 bullet could be read wider).
- Story 6.2: a delivered job has no active stage and is never «Klar for kontroll» (PRD glossary).
- Story 6.2: a delivered job cannot get a new revision (the PRD does not say; its mark could never clear).

- Story 4.3: the import log counts 0 changed jobs for a rejected import.
