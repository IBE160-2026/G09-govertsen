# Epic 2 Context: Send a supplier file (Core minimum)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

The planner picks one supplier and generates the controlled Excel file holding all of that supplier's open jobs, with current values filled in, then downloads it to send outside PTS. Each generation is stored as an immutable export that records every value it sent. Epic 3 compares returned files against these exports, so they underpin every later import check (F3, F5, W10, the E/D/F comparison). The file follows one fixed Norwegian template that guides the supplier: locked and editable columns, dropdowns and date and number validation. Jobs with a new revision stand out in the file, and their mark is cleared once the file is generated. The epic also adds the seeded exports and the first example file, `testdata/valid.xlsx`.

## Stories

- Story 2.1: Generate and download a supplier file
- Story 2.2: Apply the fixed Norwegian template
- Story 2.3: Mark new revisions in the file

## Requirements & Constraints

- **Content:** one row for each open job of the chosen supplier and no other supplier's jobs. Rows are sorted by room, then drawing number, then Job ID. Every row has the same Export ID, unique to this export, and the same export date. Editable cells hold the job's current values; for example, Material and Sveiset show their dates and later stages stay empty. An empty *Stoppet* means *Nei*.
- **No open jobs, or any failure while building, saving or committing:** no export and no file exist, and a message says why.
- **After success:** a confirmation, the download starts, and the supplier's and its jobs' last sent date (*Sist sendt*) updates.
- **Leverandører screen:** each supplier has one «Lag leverandørfil» button and its last sent date.
- **Template:** sheets `Instruksjoner` (shown first, protected), `Jobber` and `Lister` (hidden, protected).
  - Locked columns A–I are grey: Eksport-ID, Eksportdato, Jobb-ID, Rom, Tegningsnummer, Revisjon, Revisjonsmerknad, Leverandør, Frist.
  - Editable columns J–T are yellow: Material, Sveiset, Kontrollert, Sandblåst, Malt, Sluttkontroll, Vekt (kg), Stoppet, Årsak til stopp, Forventet dato levert, Kommentar / avviksbeskrivelse.
  - Sheet protection has no password. Only data rows are unlocked, so the supplier cannot add rows. The header row and columns A–E are frozen. Rom is stored as text so leading zeros are kept. Dates are shown as `dd.mm.yyyy`.
  - Area, delivered date and active stage are not in the file.
- **Cell guidance:**
  - Stage columns and Forventet dato levert accept dates only, later than 2000-01-01, with stop-style errors. Vekt accepts decimals greater than 0.
  - Stoppet (*Ja*/*Nei*) and Årsak til stopp (*Tegningsfeil*, *Mangler materiale*, *Ønsker kontroll*, *Annet*) are dropdowns fed from `Lister`.
  - Conditional formatting marks in red Årsak when Stoppet = *Ja* and it is empty, and Kommentar when Årsak = *Annet* and it is empty. It marks in orange a stage date whose earlier stage is empty (a W12 hint).
  - Header comments explain the stage order, *Stoppet* and the revision note.
  - The instructions sheet explains in Norwegian how to fill in the file and the import rules. The file's checks are only a guide, and every rule is checked again on import.
- **Formulas:** text starting with «=» is written as a string, never as a formula.
- **New revision:** for a marked job, Revisjon and Revisjonsmerknad have a light red fill and bold dark-red text, and Revisjonsmerknad reads `NY REVISJON`. Otherwise Revisjonsmerknad is empty. The export clears the mark on every job in the file. A file for another supplier leaves the mark alone.
- **Seed:** fixed fictional jobs and exports with fixed IDs, including one supplier with two exports and one job whose revision changed after export. `testdata/valid.xlsx` is produced by the production writer from a seeded export and committed, with its expected result documented: all rows accepted, changes shown.
- **Deferred from Epic 1:** limit dates to a plausible range (Excel cannot show dates before 1900). Limit text and revision length, and reject invisible characters in a revision.
- Fictional data only. Everything the supplier sees is Norwegian.

## Technical Decisions

- **Export transaction:** one transaction reads the jobs, allocates the Export ID, builds the file and saves it in the data folder. It then stores the export rows from the same in-memory values, clears the marks and commits. If any step fails, nothing remains: no export row and no file. The POST redirects to a confirmation page, which starts a read-only GET download of the saved file.
- **Immutable exports:** an export stores every cell value of every row, normalized to canonical values keyed by registry key. It has a per-supplier sequence number, so "latest export" means the highest number. It also records the last history sequence number, so "after the export" means a higher `seq`, never a time comparison. An export is never updated or deleted. Export ID format: `EXP-yyyymmdd-nnnn`.
- **Registry and texts:** the writer is driven by the field registry: column order, labels, and locked or editable. Supplier-file texts come from the registry and one module in `pts/excel`. Stored stop reasons are English; one mapping serves export, import and the UI.
- **Layering:** `pts/excel` imports only the domain, and services call it. Web must not import db or excel; the layer test checks this.
- **Open or closed** is one domain function over `delivered_date` and `closed_by_hand`.
- Load jobs in bulk; files hold up to 500 rows.
- **Template draft:** `pts-supplier-template.xlsx`, built by `make_template.py` in the PRD folder, is the reference for styling, validation and the instructions. It is a draft, not production code.
- **Seed and dates:** seeding runs through the same service and writer, with fixed Job and Export IDs, and advances the sequences. Tests always fix the demo date. Export date and Export ID come from the clock.

**Already built in Epic 1 that this epic builds on:**

- **`pts/domain/fields.py`:** `FIELDS` registry with `FileColumn.LOCKED`, `EDITABLE` and `NONE` (area is `NONE`), `STAGE_KEYS`, `STOP_REASONS`, `INVALID`, `normalize_text`, `normalize_date`, and `canonical_to_text` / `canonical_from_text`.
  - Not in the registry yet: Export ID, Export date and Revision note.
  - Not written yet: decimal, yes/no and choice normalizers.
- **`pts/db/tables.py`:**
  - `Supplier` has fixed seed IDs 1–3: Leverandør Alfa, Beta and Gamma.
  - `Job` has one column per field, plus `new_revision_mark`, `revision_mismatch_flag`, `delivered_date` and `closed_by_hand`. Weight is stored through `DecimalText`.
  - `HistoryEntry` is append-only, with an autoincrement `seq`.
  - `Sequence` holds named counters, and `_next_value` in `services/jobs.py` allocates the next number.
  - There are no export tables yet, and `_check_schema` asks for `pts-reset` when columns change.
- **`pts/services/jobs.py`:** `create_job`, `register_new_revision`, which sets the mark through `domain/revisions.py`, and `get_job_detail`, whose `last_export_date` is still `None` and waits for this epic. The service error type is `AppError(code)`.
- **`pts/services/seed.py`:** `seed()` loads the suppliers and the Job ID sequence, with init and reset built on it. Story 2.3 extends it.
- **`pts/web/texts.py`:** the one Norwegian catalogue. It already has `CHOICE_LABELS` for stop reasons, `YES_NO`, `LAST_EXPORT_LABEL = "Sist sendt"` and the "Jobben merkes for ny leverandørfil" confirmation.
- **Clock and settings:** `pts/clock.py` provides `Clock.today()`, using `demo_today` when it is set, and `now()`. `pts/settings.py` provides `data_dir`, `database_path`, `upload_dir` and `user_name`. Nothing else reads the environment.
- **Web:** `/leverandorer` is still a placeholder page. openpyxl and defusedxml are already dependencies.

## UX & Interaction Patterns

- Leverandører lists the suppliers. Each row has a **Lag leverandørfil** button and the last sent date. At most one primary button per screen.
- States:
  - A supplier with no open jobs gets a message and no file.
  - A generated file gets a confirmation, and the last sent date updates.
  - A failure says nothing was changed.
- Confirmations are announced as status messages and failures as alerts. Voice is short, factual Norwegian.

## Cross-Story Dependencies

- Story 2.1 creates the export tables, the writer and the Leverandører screen. Story 2.2 adds the full template styling, validation and instructions to that writer. Story 2.3 adds the revision highlight and mark clearing, the seeded exports and `valid.xlsx`.
- The new-revision mark set in Story 1.4 is consumed here. The job detail's *Sist sendt* (Story 1.3) gets its value from exports.
- **Epic 3 depends on this format:** the parser reads sheet `Jobber` and finds columns by header name. F3 and F5 use the Export ID and the per-supplier sequence. W10 and FR-8 compare against stored export values. The remaining example files are built with their rules in Epic 3 and must match the seeded exports.
- Story 5.1 shows the last export date in the job list. Story 5.3 extends the seed to the full demo data set.
