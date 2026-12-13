# G09 — Unemployed AI coder in 2027

Gruppeprosjekt i **IBE160 Programmering med KI** ved Høgskolen i Molde, høsten 2026 (15 studiepoeng).

Repoet inneholder gruppens applikasjon og dokumentasjon av utvikling, testing og kvalitetssikring med KI.

## Status per 2026-12-13

**PTS (Production Tracking System): hovedflyten virker.** Jobber kan registreres og vises med flagg, leverandørfiler kan lages, og returnerte filer kan leses inn, kontrolleres, godkjennes eller avvises, med historikk og importlogg. Resten av Core bygges nå.

| Steg | Status | Dokument (under `.docs/`) |
|---|---|---|
| 1. Product brief | Ferdig | `planning-artifacts/briefs/PRODUCT_BRIEF.md` |
| 2. PRD | Ferdig | `planning-artifacts/prds/` |
| 3. UX | Ferdig | `planning-artifacts/ux-designs/` |
| 4. Arkitektur | Ferdig | `planning-artifacts/architecture/architecture-PTS-2026-12-04/` |
| 5. Epics og stories | Ferdig og godkjent | `planning-artifacts/epics.md` |
| 6. Sprintplan | Ferdig | `implementation-artifacts/sprint-status.yaml` |
| 7. Bygging og testing | Pågår, se sprintstatus | `implementation-artifacts/` |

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
```

Innstillinger er valgfrie: kopier `pts.example.toml` til `pts.toml` og endre den. En annen fil kan velges med miljøvariabelen `PTS_CONFIG`. Finnes ikke fila, brukes standardverdiene. Data lagres i `data/` i mappen du kjører fra.

Første gang appen starter, lages databasen `data/pts.sqlite3` med tre oppdiktede leverandører (Leverandør Alfa, Beta og Gamma), så **Ny jobb** under Jobber virker uten mer oppsett. `uv run pts-reset` sletter databasen, leverandørfilene og de opplastede filene og laster demodata: de tre leverandørene, sytten oppdiktede jobber (`PTS-0001`–`PTS-0017`) og tre leverandørfiler (to for Alfa, én for Beta); eksempelfilene i `testdata/` er laget fra Alfas siste fil (se `testdata/README.md`). Stopp appen før du kjører den.

## Medlemmer

- Radmila Govertsen

## Prøv hovedflyten

Demodataene er laget for datoen 27.11.2026. Sett `demo_today = 2026-11-27` i `pts.toml` før du starter, så ser du dem slik de så ut den dagen.

1. Kjør `uv run pts-reset`, deretter `uv run pts`, og åpne http://127.0.0.1:8000.
2. **Se jobbene:** *Jobber* viser jobbene gruppert etter område og rom, med flagg.
3. **Les inn en returnert fil:** velg *Importer* og last opp `testdata/valid.xlsx`.
4. **Kontroller og godkjenn:** se endringene og velg *Godkjenn import* nederst.
5. **Spor endringen:** åpne en av jobbene og se historikken, eller velg *Importlogg*.
