# Example supplier files

Example files for trying the import and for the automated tests (PRD FR-27a). They match the
seed data that `uv run pts-reset` loads: every Job ID and Export ID in them exists after a
reset. All data is fictional.

After a reset, the next new job gets Job ID `PTS-0012` and the next supplier file gets export
number `0004` (for example `EXP-20261127-0004`). The seed data is made for the demo date
27.11.2026 (`DEMO_TODAY` in `src/pts/services/seed.py`); set `demo_today = 2026-11-27` in
`pts.toml` to see it as on that day.

The other files of FR-27a are added with the import rule they test (Epic 3).

## `valid.xlsx`

| | |
|---|---|
| Made from | Leverandør Alfa's latest seeded export, `EXP-20261120-0003` (export date 20.11.2026), written by the production writer |
| Rows | The six open Alfa jobs, `PTS-0001` to `PTS-0006` |
| Expected result | All rows accepted, changes shown |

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

## Building the file again

`build_valid.py` loads the seed into a temporary folder through the production code, takes
the saved file of `EXP-20261120-0003` and writes the updates above into it:

```sh
uv run python testdata/build_valid.py
```

`tests/test_testdata.py` builds the file the same way and checks that every cell value equals
the committed `valid.xlsx`. It also checks that `valid.xlsx` keeps the structure of the seeded
export file: sheet visibility and protection, the locked workbook structure, the number of cell
checks, highlighting rules and header comments, and each cell's lock, fill colour and bold. So
the example cannot drift from the seed or lose its template. Rebuild and commit the file
when the seed or the template changes.
