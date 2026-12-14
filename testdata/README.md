# Example supplier files

Example files for trying the import and for the automated tests (PRD FR-27a). They match the
seed data that `uv run pts-reset` loads: every Job ID and Export ID in them exists after a
reset. All data is fictional.

After a reset, the next new job gets Job ID `PTS-0018` and the next supplier file gets export
number `0004` (for example `EXP-20261127-0004`). The seed data is made for the demo date
27.11.2026 (`DEMO_TODAY` in `src/pts/services/seed.py`); set `demo_today = 2026-11-27` in
`pts.toml` to see it as on that day.

Each file below states the result shown when it is uploaded after `uv run pts-reset`: a
rejected file stays on the Importer screen with its alert, and an accepted file opens its
change view (Endringsvisning), where rows that break a rule are listed under «Avviste rader». A
rejected file is never stored. Warnings are listed under «Advarsler» and never stop a row.

An accepted file becomes a pending import. The upload opens its change view, with the status
«Fila … er lastet opp og venter på gjennomgang …» at the top, and the import is listed under
«Importer som venter» with a link back to that view and its number of unresolved conflicts.
Several imports can be pending, also for the same supplier; each view shows the current values.
Run `uv run pts-reset` (with the app stopped) to start again; it deletes the pending imports
and their files.

## Seed data

Seventeen jobs for three suppliers. `PTS-0001` to `PTS-0011` exist when the three seeded
supplier files are made; `PTS-0012` to `PTS-0017` come after them and show the remaining
stages and flags. Two are delivered. Progress figures on the demo date (PRD FR-33):

| Jobs counted | Welded | Surface treated (blasted and painted) | Delivered |
|---|---|---|---|
| 17 | 8 | 4 | 2 |

Shares of the 17: welded 47 %, surface treated 24 %, delivered 12 %.

| Material | Sveiset | Kontrollert | Sandblåst | Malt | Sluttkontroll |
|---|---|---|---|---|---|
| 12 (71 %) | 8 (47 %) | 6 (35 %) | 5 (29 %) | 4 (24 %) | 3 (18 %) |

| Room | 0101 | 0102 | 0205 | 0310 | 0311 | 0412 |
|---|---|---|---|---|---|---|
| Progress | 17 % | 44 % | 44 % | 39 % | 42 % | 50 % |

Open jobs per action filter: stopped 2, ready for inspection 3, delayed 1, new revision or revision mismatch 2. Pending imports after a reset: 0.

`PTS-0012` to `PTS-0017` hold stage dates, and `PTS-0013` a revision mismatch flag, although
none of them is in a seeded export. The app could not produce this state itself: the seed
writes these values directly, and these jobs have no history.

## `valid.xlsx`

| | |
|---|---|
| Made from | Leverandør Alfa's latest seeded export, `EXP-20261120-0003` (export date 20.11.2026), written by the production writer |
| Rows | The six open Alfa jobs, `PTS-0001` to `PTS-0006` |
| Expected result | All rows accepted, changes shown |
| After upload | The change view opens with the status «Fila «valid.xlsx» er lastet opp og venter på gjennomgang: 6 jobbrader fra eksport EXP-20261120-0003 (Leverandør Alfa).» It shows 4 changed jobs, 2 unchanged, 0 rejected rows and 0 warnings. The import is listed under «Importer som venter», and the file is kept in `data/uploads` under a generated name |

Supplier updates in the file. The other cells are as exported, so `PTS-0005` and `PTS-0006`
have no changes.

| Job | Column | Exported | In the file |
|---|---|---|---|
| `PTS-0001` | Kontrollert | empty | 23.11.2026 |
| `PTS-0002` | Sveiset | empty | 24.11.2026 |
| `PTS-0002` | Vekt (kg) | empty | 64.5 |
| `PTS-0003` | Material | empty | 21.11.2026 |
| `PTS-0003` | Forventet dato levert | empty | 16.12.2026 |
| `PTS-0004` | Malt | empty | 25.11.2026 |
| `PTS-0004` | Kommentar / avviksbeskrivelse | empty | Klar for sluttkontroll i uke 49. |

The updates break no rule: stage dates follow the stage order and lie after the export date and
not after the demo date 27.11.2026, and the expected delivery date is not after the due date
(18.12.2026).
No locked cell is changed. No row has a new-revision note: the seeded job with a new revision
(`PTS-0008`) belongs to Leverandør Beta.

## `not-xlsx.csv`

| | |
|---|---|
| Made from | The header and the six job rows of `EXP-20261120-0003`, as semicolon-separated text (UTF-8, dates `dd.mm.yyyy`, decimal comma) |
| Expected result | F1, the whole file rejected |
| On Importer | Alert «F1: Fila er ikke en Excel-fil (.xlsx).» and «Ingenting er lagret.» |

## `wrong-template.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003` as exported, with column «Sveiset» renamed to «Sveist» and every Eksport-ID cell cleared |
| Expected result | F2 + F3, reported together, the whole file rejected |
| On Importer | Alert «F2: Kolonnen «Sveiset» mangler.», «F3: Eksport-ID mangler.» and «Ingenting er lagret.» |

## `empty.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003` as exported, with every job row deleted; only the header row is left |
| Expected result | F4, the whole file rejected |
| On Importer | Alert «F4: Fila har ingen jobbrader.» and «Ingenting er lagret.» |

## `older-export.xlsx`

| | |
|---|---|
| Made from | Leverandør Alfa's first seeded export, `EXP-20261106-0001` (export date 06.11.2026), which is not its latest export, written by the production writer |
| Rows | The six Alfa jobs in that export, `PTS-0001` to `PTS-0006` |
| Supplier update | `PTS-0002`, Sveiset: empty in the export, 10.11.2026 in the file |
| Expected result | Accepted with W9. PTS has newer values for some jobs, which are kept (W15) |
| After upload | The change view opens with the status «Fila «older-export.xlsx» er lastet opp og venter på gjennomgang: 6 jobbrader fra eksport EXP-20261106-0001 (Leverandør Alfa).» |
| In the change view | 1 changed, 5 unchanged, 4 warnings: W9, «Fila er fra eksport EXP-20261106-0001, men siste eksport til Leverandør Alfa er EXP-20261120-0003.», and W15 twice on `PTS-0004` and once on `PTS-0006` |

## `outdated-export.xlsx`

| | |
|---|---|
| Made from | Leverandør Alfa's first seeded export, `EXP-20261106-0001`, written by the production writer |
| In the file | `PTS-0001`, Kontrollert 10.11.2026. `PTS-0004`, Kontrollert 09.11.2026, while PTS has 10.11.2026 |
| Expected result | W9. `PTS-0001` changed. `PTS-0004`: one conflict to decide (W15), and Sandblåst kept (W15). `PTS-0006`: the expected delivery date is kept (W15) |
| In the change view | 1 changed, 4 unchanged, 1 unresolved conflict, 4 warnings. *Godkjenn* is locked until the conflict is decided |

## `reused-export.xlsx`

| | |
|---|---|
| Made from | Leverandør Beta's seeded export, `EXP-20261113-0002` (export date 13.11.2026), its latest export, written by the production writer |
| Rows | The three Beta jobs in that export, `PTS-0007` to `PTS-0009` |
| Supplier update | `PTS-0007`, Kontrollert: empty in the export, 18.11.2026 in the file |
| Expected result | F5 when an import from `EXP-20261113-0002` has already been approved |
| After upload after `uv run pts-reset` | Accepted: the change view opens with the status «Fila «reused-export.xlsx» er lastet opp og venter på gjennomgang: 3 jobbrader fra eksport EXP-20261113-0002 (Leverandør Beta).» It shows one W8 warning on `PTS-0008`, which got a new revision after the export. The seed has no approved import, so approve one import from this export first to see it |
| On Importer with an approved import | Alert «F5: Eksport EXP-20261113-0002 har allerede en godkjent import.» and «Ingenting er lagret.» The tests set up the approved import in their own test data |

## `invalid-stopped.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0001`, Stoppet: «Kanskje». `PTS-0002`, Stoppet: «Ja» without a stop reason |
| Expected result | `PTS-0001` rejected (R1), `PTS-0002` rejected (R2) |
| In the change view | 0 changed, 4 unchanged, 2 rejected rows. «R1: Stoppet har verdien «Kanskje». …» and «R2: Stoppet er Ja, men årsak til stopp mangler.» |

## `invalid-date.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0001`, Kontrollert: «neste uke». `PTS-0002`, Sveiset: the text «24.11.2026» |
| Expected result | `PTS-0001` rejected (R5), `PTS-0002` accepted |
| In the change view | 1 changed, 4 unchanged, 1 rejected row. «R5: Kontrollert har verdien «neste uke», som ikke er en gyldig dato. …» |

## `invalid-weight.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | Vekt (kg): `PTS-0002` the text «64,5», `PTS-0003` 0, `PTS-0004` -5, `PTS-0006` 42.5 |
| Expected result | `PTS-0002`, `PTS-0003` and `PTS-0004` rejected (R8), `PTS-0006` accepted |
| In the change view | 1 changed, 2 unchanged, 3 rejected rows |

## `invalid-comment.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | Kommentar: `PTS-0001` a text of 1007 characters, `PTS-0002` «Sveising starter i uke 48.» |
| Expected result | `PTS-0001` rejected (R9), `PTS-0002` accepted |
| In the change view | 1 changed, 4 unchanged, 1 rejected row. «R9: Kommentaren har 1007 tegn. Maks er 1000.» |

## `unknown-job.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | The Jobb-ID of `PTS-0006`'s row replaced with `PTS-9999` |
| Expected result | The `PTS-9999` row rejected (R6); W13 on `PTS-0006` |
| In the change view | 0 changed, 5 unchanged, 1 rejected row, 1 warning. «R6: Jobben finnes ikke i PTS.» |

## `duplicate-job-id.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0005`'s row written over `PTS-0006`'s, so `PTS-0005` is on rows 6 and 7 |
| Expected result | Both rows rejected (R7); W13 on `PTS-0006` |
| In the change view | 0 changed, 4 unchanged, 2 rejected rows, each with its row number, 1 warning. «R7: Jobb-ID står på flere rader (rad 6 og 7).» |

## `revision-mismatch.xlsx`

| | |
|---|---|
| Made from | `EXP-20261113-0002`, Leverandør Beta's latest seeded export, written by the production writer |
| In the file | The export as it is. `PTS-0008` got revision C after it, so the file still says B |
| Expected result | W8 on `PTS-0008`, nothing rejected |
| In the change view | 0 changed, 3 unchanged, 1 warning. «W8: Fila har revisjon «B», men gjeldende revisjon er «C».» |

## `locked-field-changed.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0001`, Rom changed from 0101 to 0102 and Frist from 04.12.2026 to 18.12.2026 |
| Expected result | Two W10 warnings on `PTS-0001`; neither value is applied |
| In the change view | 0 changed, 6 unchanged, 2 warnings. «W10: Rom er endret fra «0101» til «0102». Den nye verdien tas ikke inn.» and «W10: Frist er endret fra «04.12.2026» til «18.12.2026». Den nye verdien tas ikke inn.» |

## `delay.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0003`, Forventet dato levert 22.12.2026, after the due date 18.12.2026 |
| Expected result | W11 on `PTS-0003`; the date is applied |
| In the change view | 1 changed, 5 unchanged, 1 warning. «W11: Forventet dato levert 22.12.2026 er etter fristen 18.12.2026.» |

## `stage-out-of-order.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | `PTS-0001`, Sandblåst 25.11.2026 without Kontrollert. `PTS-0003`, Sveiset 01.12.2026, after the demo date. `PTS-0004`, Sandblåst removed. `PTS-0005`, Sveiset 02.11.2026, before Material |
| Expected result | W12 on each of the four jobs; all values are applied on approval |
| In the change view | 4 changed, 2 unchanged, 4 warnings |

## `missing-job.xlsx`

| | |
|---|---|
| Made from | `EXP-20261120-0003`, Leverandør Alfa's latest seeded export, written by the production writer |
| In the file | The row of `PTS-0005` is deleted |
| Expected result | W13 on `PTS-0005`; the job is not changed |
| In the change view | 0 changed, 5 unchanged, 1 warning. «W13: Jobben mangler i fila. Den endres ikke.» |

Run `uv run pts-reset` between these files to get the results stated.

## Building the files again

`build_examples.py` loads the seed into a temporary folder through the production code, takes
the saved file of the seeded export named above (`EXP-20261120-0003` for the first four) and
makes each file from it:

```sh
uv run python testdata/build_examples.py
```

The `.xlsx` files are saved with fixed timestamps (the export's time), so building again
changes no byte and `git status testdata` stays clean.

`tests/test_testdata.py` builds the files the same way and checks that every cell value equals
the committed files, and that the CSV text is the same. It also checks that `valid.xlsx` keeps
the structure of the seeded export file: sheet visibility and protection, the locked workbook
structure, the number of cell checks, highlighting rules and header comments, and each cell's
lock, fill colour and bold. For `older-export.xlsx` and `reused-export.xlsx` it checks that
each is its export with only the stated update. Finally it uploads each file and checks the
result stated above. So the examples cannot drift from the seed or lose the template.
Rebuild and commit the files when the seed or the template changes.

## `job-package.xlsx` and `job-package-template.xlsx`

For *Importer jobbpakke* (Extension, PRD FR-31), not for the import of supplier files. The
template is the empty-to-fill file with fictional example rows (PRD addendum A1.2); the
example package is made from it. Upload it from *Jobber* after `uv run pts-reset`, for any
supplier.

| Row | Rom | Tegningsnummer | Expected in the preview |
|---|---|---|---|
| 2 | 0101 | `DEMO-5001` | Created |
| 3 | 0102 | `DEMO-5002` | Created |
| 4 | 0205 | (empty) | Skipped: the drawing number is missing |
| 5 | 0310 | `DEMO-1001` | Created, with a warning: the drawing number exists (`PTS-0001`) |
