# G09 — Unemployed AI coder in 2027

Gruppeprosjekt i **IBE160 Programmering med KI** ved Høgskolen i Molde, høsten 2026 (15 studiepoeng).

Repoet inneholder gruppens applikasjon og dokumentasjon av utvikling, testing og kvalitetssikring med KI.

## Status per 2026-12-14

**PTS (Production Tracking System): alle stories, både Core og utvidelsene, er bygget og testet.** Jobber registreres (enkeltvis eller fra en jobbpakke) og vises med flagg, filtre og søk, *Oversikt* viser fremdriften, leverandørfiler lages, og returnerte filer leses inn, kontrolleres, godkjennes eller avvises, med historikk, importlogg og rapport. Manuell oppdatering, flere importer som venter og avgjørelse av konflikter er også med. Sjekk i nettleser som gjenstår står i `.docs/implementation-artifacts/browser-checklist.md`, og det som ikke er kontrollert av tilgjengelighet i `.docs/implementation-artifacts/accessibility-check.md`.

| Steg | Status | Dokument (under `.docs/`) |
|---|---|---|
| 1. Product brief | Ferdig | `planning-artifacts/briefs/PRODUCT_BRIEF.md` |
| 2. PRD | Ferdig | `planning-artifacts/prds/` |
| 3. UX | Ferdig | `planning-artifacts/ux-designs/` |
| 4. Arkitektur | Ferdig | `planning-artifacts/architecture/architecture-PTS-2026-12-04/` |
| 5. Epics og stories | Ferdig og godkjent | `planning-artifacts/epics.md` |
| 6. Sprintplan | Ferdig | `implementation-artifacts/sprint-status.yaml` |
| 7. Bygging og testing | Alle stories bygget; eierens sjekk i nettleser gjenstår | `implementation-artifacts/` |

Hele forløpet fra start til nå, med lenker til dokumenter, logger og commits, står i [PROJECT-LOG.md](PROJECT-LOG.md).

`planning-artifacts/architecture/technology.md` beskriver et annet system og er ikke en del av arkitekturen for PTS.

## Kjøre PTS lokalt

Krever [uv](https://docs.astral.sh/uv/). Kjør kommandoene fra repo-mappen (der `pyproject.toml` ligger).

```sh
uv sync          # installer
uv run pts       # start, åpne http://127.0.0.1:8000
uv run pts-reset # lag databasen på nytt med demodata (stopp appen først)
uv run pytest    # tester
uv run ruff check
uv run ruff format --check
```

Innstillinger er valgfrie: kopier `pts.example.toml` til `pts.toml` og endre den. En annen fil kan velges med miljøvariabelen `PTS_CONFIG`. Finnes ikke fila, brukes standardverdiene. Data lagres i `data/` i mappen du kjører fra.

Første gang appen starter, lages databasen `data/pts.sqlite3` med tre oppdiktede leverandører (Leverandør Alfa, Beta og Gamma), så **Ny jobb** under Jobber virker uten mer oppsett. `uv run pts-reset` sletter databasen, leverandørfilene og de opplastede filene og laster demodata: de tre leverandørene, sytten oppdiktede jobber (`PTS-0001`–`PTS-0017`) og tre leverandørfiler (to for Alfa, én for Beta); eksempelfilene i `testdata/` er laget fra Alfas siste fil (se `testdata/README.md`). Stopp appen før du kjører den.

## Medlemmer

- Radmila Govertsen

## Prøv hovedflyten

Demodataene er laget for datoen 27.11.2026. Kopier `pts.example.toml` til `pts.toml` og fjern `#` foran `demo_today = 2026-11-27`, så ser du dem slik de så ut den dagen. Kjør deretter `uv run pts-reset` og `uv run pts`, og åpne http://127.0.0.1:8000. Du starter på *Oversikt*.

### Registrer en jobb og send leverandørfila (UJ-1)

1. Velg *Jobber* og *Ny jobb*. Fyll ut skjemaet med Leverandør Alfa og lagre.
2. Velg *Leverandører* og *Lag leverandørfil* for Leverandør Alfa. En `.xlsx`-fil lastes ned med alle Alfas åpne jobber, også den nye.
3. Åpne fila: grå kolonner er låst, gule fylles ut av leverandøren. PTS sender ikke e-post; fila legges ved utenfor systemet.

Mange jobber kan også registreres samtidig: velg *Jobber* og *Importer jobbpakke*, og last opp `testdata/job-package.xlsx`.

### Les inn en returnert fil (UJ-2)

Har du gjort UJ-1, stopp appen, kjør `uv run pts-reset` og start den igjen med `uv run pts`, så får du resultatet som står i `testdata/README.md`: eksempelfilene er laget fra demodataene.

1. Velg *Importer* og last opp `testdata/valid.xlsx`.
2. Se hva leverandøren har endret, hvilke rader som avvises og hvilke som har advarsler.
3. Velg *Godkjenn import* nederst (eller *Avvis import*).
4. Se resultatet på *Oversikt*, i historikken på en av jobbene, eller i *Importlogg*.

### Avgjør en konflikt (UJ-6)

1. Kjør `uv run pts-reset` (med appen stoppet), åpne jobben `PTS-0001`, velg *Manuell oppdatering* og sett *Kontrollert* til 20.11.2026.
2. Last opp `testdata/valid.xlsx` under *Importer*. Feltet vises øverst som en konflikt.
3. Velg verdi, trykk *Lagre valgene* og deretter *Godkjenn import*. Valget står i *Importlogg*.

`testdata/README.md` beskriver de andre eksempelfilene og hva hver av dem skal gi.
