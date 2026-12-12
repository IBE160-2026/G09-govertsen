# Story 1.1 prosjektoppsett

## 2026-12-04 kl. 12:03 — Radmila

### Oppgave
Starte byggingen med det første steget: et prosjekt som starter lokalt og kan testes.

### Plan
- Spesifikasjon: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
- Lagdelt prosjekt, nettside med meny, innstillinger, sikring av forespørsler og tester.

### Valg og begrunnelser

| Valg | Hvorfor |
|---|---|
| Starte med Story 1.1 før de åpne spørsmålene er besvart | Den avhenger ikke av svarene |
| Jobber er startside foreløpig | Oversikten bygges i Story 6.5 |

### Resultat
- Commit 4b680b3. 22 tester bestått, ruff uten funn.
- Appen startet på 127.0.0.1; /docs og fremmed vertsnavn ble avvist.
- Ikke gjort: uavhengig kodegjennomgang, kontroll i nettleser, test fra ren klone.

### Åpne punkter
- Kodegjennomgang av Story 1.1 (status: review).
- Se på appen i nettleser.

## 2026-12-12 kl. 22:07 — Radmila

### Oppgave
Fullføre Story 1.1: kontroll i nettleser, uavhengig kodegjennomgang, push. Lage en samlet logg over hele prosjektet.

### Plan
- Hentet fra GitHub før arbeidet (ingen endringer der).
- Gjennomgang etter BMAD bmad-build steg 4 med tre agenter (Blind Hunter, Edge Case Hunter, Verification Gap).

### Valg og begrunnelser

| Valg | Hvorfor |
|---|---|
| 8 funn rettet, 4 utsatt, resten avvist | Hvert funn ble sjekket mot koden; begrunnelse per funn i spec-ens triage-logg |
| Norsk feilside for ugyldig input og vern mot innramming utsettes til Story 1.2 | Det første skjemaet kommer der |
| Samlet logg som tidslinje per fase, på engelsk, i rotmappen, uten arbeidsdatoer | Sensor skal kunne følge veien fra plan til app |

### Resultat
- Appen kontrollert i nettleser (meny, Jobber som startside).
- Gjennomgang: 28 ulike funn i `spec-1-1-set-up-the-project.md` (Review Triage Log). Rettelser i `1089231`: ødelagt Host gir 400, feilsidetittel etter statuskode, tester låst til repo-mappen, nye tester for logging, 404-side og binding til 127.0.0.1. Utsatt arbeid i `deferred-work.md`.
- 25 tester bestått, ruff uten funn. Test fra ren klone etter README bestått (`8e4e435`). Spec `done`.
- `PROJECT-LOG.md` laget og lenket fra README (`6133fea`, `a91057c`).

### Åpne punkter
- Story 1.2 må ta med norsk side for ugyldig skjema-input og vern mot innramming (`deferred-work.md`).
- Lagregel-testen for web, services, db og excel, og tester for demo-dato og klokke, kommer med senere stories (`deferred-work.md`).
- Holde `PROJECT-LOG.md` oppdatert etter hver ferdig story eller fase.
