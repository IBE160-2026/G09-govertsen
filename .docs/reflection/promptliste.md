# Promptliste – de viktigste instruksene til Claude Code

Stikkord, ikke ordrett gjengivelse. Listen er et utvalg av det som styrte produktet og arbeidsmåten. Korte svar som «ja», «fortsett» og «merge» er utelatt.

## Product brief og PRD

*Gjengitt etter sesjonsloggene; promptene fra denne fasen er ikke bevart.*

- Excel-nedtrekk, detaljerte valideringsregler, tydelig revisjonsmerking, flere ventende importer
- Lag PRD ut fra brief og lærerens tilbakemelding, med Excel-mal; kravene skal kunne spores til kode
- Én leverandørfil per leverandør, forhåndsutfylte kolonner, manuell oppdatering mulig, alt på skjerm på norsk

## Datamodell og PRD v2

- Én linje i eksempelfila er én tegning = én jobb; status er trinn med dato
- Trinnene: material, sveiset, kontrollert, sandblåst, malt, sluttkontroll, levert
- Rom og område for å produsere rom for rom; frist per jobb; forventet levert; revisjon = tegningsrevisjon
- Ved konflikt: planleggeren får tydelig varsel og velger per felt
- Sammenlign lærerens vurdering med vår
- Lag egen testfil med fiktive data; aldri ekte firmanavn i prosjektet
- Hold oss til planen mot læreren; andre kunder senere

## UX, arkitektur og stories

- Hva er UX, forklart enkelt?
- Vekt som kontrollpunkt
- Valg av tema og tekststørrelse
- Mer innsats på utseendet fra starten
- Er det for mange flagg?
- Prosjektlogg: kort, hva som er valgt og hvorfor
- Sjekk at ingen firmanavn er med før push
- Gå gjennom epics, spørsmål og svar ett om gangen; svar selv der tidligere valg gir svaret
- Vis hvilke agenter som er brukt, uten nye regler for dem

## Bygging

- Ta én story om gangen; hent siste fra GitHub først
- Feilmelding fra nettleseren: får ikke lagret jobb, jobbene vises ikke
- Feilmelding fra terminalen: databasen er fra en annen versjon
- Filvelgeren viser «Choose file»: akseptert, følger systemspråket
- Bygg videre, også utvidelsene, og push underveis så jeg kan følge med

## Kontroll og avslutning

- Sjekk nettlesersjekklista automatisk først, deretter gjør jeg den manuelt
- Test av Excel-fila: låste felt, datokontroll, fargemarkering
- Brukerveiledning i appen: vurdert og droppet
- Er alt i henhold til det læreren krevde?
- Ikke endre refleksjonsrapporten uten beskjed
