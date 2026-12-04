# UX, arkitektur og stories

## 2026-12-04 kl. 11:30 — Radmila

### Oppgave
Føre planleggingen fra ferdig PRD til sprintplan, uten koding.

### Plan
- Oppdatere kravene etter gjennomgang av eksempler.
- UX, arkitektur, epics og stories, sprintplan, med kontroll av hvert steg.

### Valg og begrunnelser

| Valg | Hvorfor |
|---|---|
| Ett tegningsnummer: egen produksjonstegning | Det er den leverandøren produserer etter |
| Vekt (kg) fylles ut av leverandøren | Kontrollpunkt for jobben |
| Tabell med eget skjema for redigering | Hindrer utilsiktede endringer og er enklere å teste |
| Fremdriftsoversikt og jobbliste med søk | Fremdrift og oppfølging må synes raskt |
| Jobbene grupperes på område og rom | Leverandørene produserer rom for rom |
| Stoppet skjuler Klar for kontroll | En stoppet jobb kan ikke kontrolleres |
| Rapport og temavalg er Extension | Kjerneflyten bygges først |
| Egne kommentarer utsettes | Begrenser omfanget i versjon 1 |
| Python, FastAPI, SQLite og openpyxl | Én app og én lokal database, uten eksterne tjenester |

### Resultat
- Brief v6 og PRD oppdatert (vekt med regel R8, FR-32 til FR-35).
- UX og arkitektur ferdig, begge kontrollert med KI-agenter og rettet.
- Epics og stories (utkast): 10 epics, 36 stories. Kontrollert og rettet, ikke kontrollert på nytt.
- Sprintplan og sporbarhetstabell laget. Ingen kode skrevet.
- Kontrollrapportene ligger i `.docs/planning-artifacts/`.

### Åpne punkter
- Godkjenne epics og stories (utkast).
- Svare på de fem åpne spørsmålene i PRD §10.
- Spørre studielederen om architecture/technology.md.
- Se gjennom antakelsene i arkitekturen (AD-4, AD-10, AD-16).
- Kjøre bmad-project-context før bygging.
