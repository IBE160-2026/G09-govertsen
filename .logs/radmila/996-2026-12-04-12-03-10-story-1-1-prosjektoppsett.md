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
