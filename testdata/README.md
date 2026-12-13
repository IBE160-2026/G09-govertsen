# Example supplier files

Example files for trying the import and for the automated tests (PRD FR-27a). They match the
seed data that `uv run pts-reset` loads: every Job ID and Export ID in them exists after a
reset. All data is fictional.

After a reset, the next new job gets Job ID `PTS-0012` and the next supplier file gets export
number `0004` (for example `EXP-20261127-0004`). The seed data is made for the demo date
27.11.2026 (`DEMO_TODAY` in `src/pts/services/seed.py`); set `demo_today = 2026-11-27` in
`pts.toml` to see it as on that day.

Each file below states the result shown when it is uploaded after `uv run pts-reset`: a
rejected file stays on the Importer screen with its alert, and an accepted file opens its
change view (Endringsvisning). A rejected file is never stored. The other files of FR-27a are added with
the import rule they test (Epic 3).

An accepted file becomes a pending import. The upload opens its change view, with the status
«Fila … er lastet opp og venter på gjennomgang …» at the top, and the import is listed under
«Importer som venter» with a link back to that view. A supplier can
have only one pending import, and approving or rejecting it comes with Epic 4. Until then a
manual trial leaves that supplier blocked: a second accepted file for the same supplier is
refused with «Leverandør Alfa har allerede en import som venter. Godkjenn eller avvis den
først.» and a link to the pending import's change view. Run `uv run pts-reset` (with the app stopped) to
start again; it deletes the pending imports and their files.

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
| Rows | The six Alfa jobs, `PTS-0001` to `PTS-0006` |
| Supplier update | `PTS-0002`, Sveiset: empty in the export, 10.11.2026 in the file |
| Expected result | F5, the whole file rejected |
| On Importer | Alert «F5: Fila er fra eksport EXP-20261106-0001, men siste eksport til Leverandør Alfa er EXP-20261120-0003.» and «Ingenting er lagret.» |

## `reused-export.xlsx`

| | |
|---|---|
| Made from | Leverandør Beta's seeded export, `EXP-20261113-0002` (export date 13.11.2026), its latest export, written by the production writer |
| Rows | The three Beta jobs, `PTS-0007` to `PTS-0009` |
| Supplier update | `PTS-0007`, Kontrollert: empty in the export, 18.11.2026 in the file |
| Expected result | F5 when an import from `EXP-20261113-0002` has already been approved |
| After upload after `uv run pts-reset` | Accepted: the change view opens with the status «Fila «reused-export.xlsx» er lastet opp og venter på gjennomgang: 3 jobbrader fra eksport EXP-20261113-0002 (Leverandør Beta).» The seed has no approved import, because approval does not exist yet (Epic 4) |
| On Importer with an approved import | Alert «F5: Eksport EXP-20261113-0002 har allerede en godkjent import.» and «Ingenting er lagret.» The tests set up the approved import in their own test data |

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
