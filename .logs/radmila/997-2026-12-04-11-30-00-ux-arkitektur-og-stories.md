# UX, arkitektur og stories

## 2026-12-04 kl. 11:30 — Radmila

### Oppgave
Bruke et eget statusregneark og en eksempelprototype som utgangspunkt for UX, og deretter føre planleggingen frem til sprintplan, med vekt på sporbarhet og kvalitet. Ingen koding.

### Plan
- Avklare ett tegningsnummer og vekt, og oppdatere brief, PRD og mal først.
- bmad-ux (guidet) med reviewer gate, deretter bmad-architecture, epics/stories og sprintplan.
- Mens Radmila var borte: tekniske valg merkes [ASSUMPTION], produktvalg står åpne, ingen push.

### Slik kom vi frem til valgene

| Spørsmål | Radmilas valg eller innspill | Hva KI-en foreslo eller gjorde |
|---|---|---|
| To tegningsnumre i regnearket | Ett, den egne produksjonstegningen | Spurte, siden PRD bare har ett |
| Vekt | Med, «et kjempe kjekt kontroll punkt»; leverandøren fyller inn | Anbefalte først å vente; la til regel R8 |
| Jobbregisteret | Tabell med eget skjema | Anbefalte det samme |
| Oversikten | Gruppert på område og rom, med antall | Foreslo antall i overskriftene |
| Utseende | Først nøkternt; viste så en prototype og ba om mer arbeid | Første skisse var for enkel og ble gjort om |
| Tema og tekststørrelse | Ønsket det, som Extension | Frarådet i v1, av hensyn til omfanget |
| Egne kommentarer | Ikke nødvendig nå | Anbefalte å utsette |
| Mange flagg per jobb | Reagerte på det | Foreslo at Stoppet skjuler Klar for kontroll |
| Videre arbeid alene | «gjør denne ordentlig», stopp før koding | Foreslo teknologi og rammer, som ble godtatt |

### Kontroll av KI-arbeidet

| Kontroll | Fant | Rapport |
|---|---|---|
| UX, rubrikk | Motsigelser i PRD fra samme dag, manglende reiser og kolonner | `ux-designs/ux-PTS-2026-12-04/review-rubric.md` |
| UX, tilgjengelighet | Fokus, dialoger, feltkanter, tabellregler | `.../review-accessibility.md` |
| Arkitektur, rubrikk og versjoner | Usikrede XML-angrep, utgått testbibliotek, uklar nedlasting | `architecture/architecture-PTS-2026-12-04/reviews/review-rubric.md` |
| Arkitektur, motstander | Hull i datakontraktene mellom eksport, import og godkjenning | `.../reviews/review-adversarial.md` |
| Stories | «Ikke klar»: avhengighet bakover, testfiler ingen bygget, feil dekningstabell | `epics-review.md` |

Stiene er under `.docs/planning-artifacts/`. Beslutningene underveis står i `.memlog.md` i UX- og arkitekturmappene.

### Resultat
- Vekt (kg) med regel R8; FR-32 til FR-35 (tema, fremdriftsoversikt, søk, rapport). Brief v6.
- UX ferdig: DESIGN.md, EXPERIENCE.md, skisser og to gjennomganger (rubrikk, tilgjengelighet).
- Arkitektur ferdig: AD-1 til AD-16, to gjennomganger (rubrikk/versjoner, motstander).
- Epics og stories (utkast): 10 epics, 36 stories, alle 39 FR dekket. Gjennomgang sa «ikke klar»; funnene er rettet, men ikke gjennomgått på nytt.
- sprint-status.yaml, implementation-readiness.md (CONCERNS) og traceability.md.
- Ingen kode skrevet, ingen tester kjørt. Skissene er ikke kontrollert i nettleser av KI.

### Åpne punkter
- Godkjenne epics og stories (utkast).
- Svare på de fem åpne spørsmålene i PRD §10.
- Spørre studielederen om architecture/technology.md (beskriver et annet system).
- Se gjennom antakelsene i arkitekturen (AD-4, AD-10, AD-16).
- Kjøre bmad-project-context før bygging.
