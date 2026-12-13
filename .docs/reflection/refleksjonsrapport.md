# Refleksjonsrapport – Programmering med KI

> **Utkast.** Skrevet med hjelp fra Claude Code ut fra prosjektloggen, sesjonsloggene og spec-ene i repoet. Alt skal leses, rettes og godkjennes av Radmila før innlevering. `[FYLL INN]` markerer det bare Radmila kan skrive. Kapittel 5–7 fullføres når appen er ferdig bygget. Malen ligger i `reflection-report-template.md`.

## 1. Gruppeinformasjon

**Gruppenavn:** G09

**Gruppemedlemmer:**
- Radmila Govertsen – [FYLL INN: student-ID]

Gruppen har ett medlem. Alt arbeid, alle beslutninger og all godkjenning er gjort av Radmila, med Claude Code som verktøy.

**Dato:** [FYLL INN ved innlevering]

---

## 2. Utviklingsprosessen

### 2.1 Oversikt over prosjektet

PTS (Production Tracking System) er en intern webapplikasjon som følger produksjonsjobber hos eksterne leverandører, for eksempel sveising og overflatebehandling av stålkonstruksjoner. Utgangspunktet er en reell arbeidssituasjon: status ligger i spredte Excel-filer og e-poster, og det er vanskelig å vite hvilken versjon som gjelder, og om en leverandør jobber etter riktig tegningsrevisjon. [FYLL INN: én setning om din egen rolle og hvorfor du valgte dette problemet.]

Hovedmålet er **tillit til dataene**. Leverandørene får aldri tilgang til systemet. I stedet lager PTS en kontrollert Excel-fil per leverandør med de åpne jobbene. Leverandøren fyller inn datoer for hvert produksjonstrinn og sender fila tilbake. PTS kontrollerer fila mot det som ble sendt, viser alle endringer på én skjerm, og ingenting endres i databasen før produksjonsplanleggeren har godkjent importen.

Alle data i repoet er fiktive: leverandører som «Leverandør Alfa» og tegninger som `DEMO-…`. Ekte eksempelfiler ligger utenfor repoet og blir aldri kopiert inn.

### 2.2 Arbeidsmetodikk

**Oppgavefordeling.** Gruppen har ett medlem, så det har ikke vært oppgavefordeling mellom personer. Arbeidet er likevel fordelt på en annen måte: Radmila eier produktet og tar alle beslutninger, mens KI-agenter skriver utkast, kode og gjennomganger. Rollene er skrevet ned i `AGENTS.md`, som alle agenter leser:

- Brief og PRD styrer. Når et krav endres, endres PRD-en først, så arkitektur, stories og kode, aldri koden først.
- Alt som ikke står i brief eller PRD, skal spørres om. Antakelser merkes `[ASSUMPTION]` til de er bekreftet.
- Én branch og én pull request per story. Merge skjer først når Radmila har sjekket storyen i nettleseren og sagt «merge».

**Verktøy for samarbeid.** Git og GitHub er ryggraden. Hver story har sin egen branch og pull request, og PR-beskrivelsen sier hva som er bygget, hva Radmila må sjekke, og hvilke avvik fra spesifikasjonen som finnes. I tillegg finnes tre logger:

- `PROJECT-LOG.md` – alle faser fra start til i dag, med lenker til dokumenter og commits.
- `.logs/radmila/` – én sesjonslogg per arbeidsøkt med oppgave, plan, valg, resultat og åpne punkter, laget med skillen `sesjonslogg`, som faglærer la inn i repoet.
- `issues.md` – åpne og løste punkter på tvers av økter.

**Bruk av KI.** KI ble brukt i alle faser, men på en styrt måte (se 2.4). Kort sagt: KI skriver, uavhengige KI-agenter kontrollerer, og Radmila bestemmer.

### 2.3 Teknologi og verktøy

- **Frontend:** server-renderte HTML-sider med Jinja2-maler og egen CSS. Ingen JavaScript.
- **Backend:** Python 3.12 med FastAPI og Uvicorn.
- **Database:** SQLite gjennom SQLAlchemy 2.1, lokal fil.
- **Excel:** openpyxl for å lage leverandørfiler, defusedxml for trygg lesing.
- **Testing og kodekvalitet:** pytest (414 tester så langt) og Ruff.
- **KI-verktøy:** Claude Code med modellene Claude Sonnet 5, Claude Sonnet 5.5 og Claude Opus 5.5. Hver KI-assistert commit har en `Co-Authored-By`-linje som viser hvilken modell som var med.
- **Andre verktøy:** BMAD Method v6.12.4 for planlegging og bygging, uv for pakker og kjøring, Git og GitHub, VS Code.

Teknologien ble valgt for å være så enkel som appen trenger: én lokal app uten eksterne tjenester, betalte kontoer eller nøkler, slik at sensor kan kjøre den etter README-en. Begrunnelsene står i `architecture-PTS-2026-12-04/rationale.md`.

### 2.4 Utviklingsfaser

**Fase 1: Planlegging**

Planleggingen fulgte BMAD-metoden: product brief → PRD → UX → arkitektur → epics og stories → sprintplan. Hvert steg ble skrevet med KI og deretter gjennomgått, rettet og godkjent av Radmila.

1. **Product brief v1** ble skrevet med Claude Code ut fra Radmilas egen beskrivelse av saken (`PTS.docx`).
2. **Lærerens tilbakemelding** på briefen pekte på utestbare suksesskriterier, for stort omfang og behov for en konkret Excel-mal. Briefen ble skrevet om i v2 og v3 punkt for punkt.
3. **BMAD ble installert**, og PRD-en ble skrevet med `bmad-prd`: 30 funksjonelle krav med prioritet Core eller Extension, regel-ID-er for filkontroller (F1–F5), radavvisning (R1–R8) og advarsler (W8–W15), suksessmål og brukerreiser. PRD-en ble sjekket mot briefen, mot lærerens tilbakemelding og av en uavhengig gjennomgang før den ble satt til `final`.
4. **Lærerens tilbakemelding på PRD-en** viste at konfliktregelen var definert ulikt fem steder, og at Core-omfanget var for stort. Svaret står i `response-to-prd-feedback.md`.
5. **PRD v2:** En gjennomgang av en ekte produksjonsstatusfil viste at datamodellen var feil (se 3.1). PRD-en ble skrevet om med trinnmodell, og omfanget ble delt i et Core-minimum og Extension.
6. **UX og arkitektur** ble laget med `bmad-ux` og `bmad-architecture` og kontrollert av egne gjennomgangsagenter med sjekklister for kvalitet og universell utforming. Arkitekturen har 16 bindende beslutninger (AD-1 til AD-16).
7. **Epics og stories:** 10 epics og 36 stories. En egen agent sjekket om de var klare for bygging, og manglene ble rettet før Radmila godkjente dem én for én.

*Hvordan KI ble brukt:* Claude Code skrev utkast til alle dokumentene. BMAD-stegene stilte spørsmålene, og Radmila svarte. Uavhengige agenter, som ikke hadde skrevet dokumentet, gjennomgikk det. Antakelser ble merket og bekreftet. Promptene og svarene ligger i Claude Code-øktene, og hver økt er oppsummert i sesjonsloggene i `.logs/radmila/`. [FYLL INN: avklar om promptene skal legges ved, se 8.]

**Fase 2: Utvikling**

Hver story bygges med `bmad-build` i fem steg:

1. **Spesifikasjon.** Claude skriver en spec med problem, løsning, grenser, en tabell med konkrete scenarioer og forventet resultat, og en liste over filer som skal endres. Den delen som beskriver hensikten, låses når den er godkjent.
2. **Implementering.** En egen implementeringsagent bygger storyen ut fra spec-en alene og skriver tester for hver rad i tabellen.
3. **Gjennomgang i tre lag.** Tre uavhengige agenter går gjennom koden: *Blind Hunter* ser bare endringene, *Edge Case Hunter* leter etter grensetilfeller og sjekker mot spec-en, og *Verification Gap* sjekker om testene faktisk beviser det koden påstår.
4. **Vurdering av funnene.** Hvert funn sjekkes mot koden og får en vurdering: rett nå, utsett til en senere story, eller avvis med begrunnelse. Alt står i spec-ens *Review Triage Log*.
5. **Sjekk og merge.** Radmila tester storyen i nettleseren og sier «merge».

Så langt er Epic 1 (registrere jobber) ferdig, og Epic 2 (lage leverandørfil) er nesten ferdig: 6 av 36 stories, 414 tester. [OPPDATERES ved slutten av prosjektet.]

---

## 3. Utfordringer og løsninger

### 3.1 Tekniske utfordringer

**Utfordring 1: Feil datamodell oppdaget sent i planleggingen**
- *Problem:* PRD v1 beskrev fremdrift som en produksjonsstatus, mengde ferdig og inspeksjonstype. Da vi så på en ekte produksjonsstatusfil, viste det seg at fremdrift i praksis følges som én dato per trinn (Material, Sveiset, Kontrollert, Sandblåst, Malt, Sluttkontroll), og at én jobb er én tegning. Delmengder gir ingen mening.
- *Løsning:* PRD-en ble skrevet om til v2 med trinnmodell. Aktivt trinn beregnes fra datoene og lagres aldri. *Stoppet* ble et eget felt, og *Levert* lukker jobben.
- *KI sin rolle:* KI skrev en logisk sammenhengende modell i v1, men den bygde på antakelser, ikke på hvordan arbeidet faktisk gjøres. Det var Radmilas kunnskap om arbeidet og den ekte fila som avslørte feilen. Etterpå hjalp KI med å skrive om alle dokumentene konsistent.

**Utfordring 2: Excel-fila – det som ser riktig ut i koden, er ikke alltid riktig i Excel**
- *Problem:* Leverandørfila skal ha låste kolonner, nedtrekkslister, datokontroll og fargemarkering. Flere feil var usynlige i testene: Malutkastet fra planleggingen satte feilstilen på en måte biblioteket ignorerte. De røde markeringene brukte en fargeegenskap som Excel ikke leser for betinget formatering. Et innlimt kontrolltegn kunne gjøre at hele fila ikke ble laget. Og tekst som begynner med «=» kunne blitt tolket som en formel.
- *Løsning:* Gjennomgangsagentene fant de fleste av disse. Koden skriver nå alltid tekst som tekst, setter begge fargene, og inntasting avviser tegn som Excel ikke kan lagre. Til slutt åpnet Radmila fila i ekte Excel og sjekket at alt virket.
- *KI sin rolle:* KI-genererte tester leste fila tilbake med samme bibliotek som skrev den, og kunne derfor ikke se hvordan Excel viser den. Lærdommen er at noen ting må sjekkes av et menneske i det ekte programmet.

**Utfordring 3: Siden så feil ut, selv om koden var riktig**
- *Problem:* Da Radmila testet skjemaet «Ny jobb», var feltene ustylet og knappen en vanlig lenke, også etter Ctrl+F5. Testene passerte, og serveren sendte riktig stilark.
- *Løsning:* Nettleseren hadde lagret det gamle stilarket. Lenken til stilarket fikk et versjonsnummer som endres når fila endres.
- *KI sin rolle:* KI fant årsaken ved å sjekke hva serveren faktisk sendte, men det var Radmilas test i nettleseren som oppdaget problemet. Ingen automatisk test fanget det.

### 3.2 Samarbeidsutfordringer

Prosjektet har ett gruppemedlem, så de vanlige samarbeidsutfordringene mellom personer har ikke vært der. Samarbeidet har vært mellom Radmila og KI-agentene, og det har hatt egne utfordringer:

- **Hvem bestemmer?** KI kan ta mange små valg selv. Vi landet på at KI tar valg som kan utledes fra PRD-en, og spør om alt annet, ett spørsmål om gangen.
- **Hvem merger?** Først var regelen at bare Radmila merger. Hun visste ikke hvordan man merger på GitHub, og ba Claude gjøre det. Da Claude prøvde å endre regelen i `AGENTS.md`, ble endringen stoppet av en sikkerhetssjekk i Claude Code, fordi en agent ikke skal svekke en regel eieren har satt. Radmila tok beslutningen eksplisitt, og regelen ble: «Merge bare når eieren har sjekket storyen og sier merge.» Kontrollen ligger i godkjenningen, ikke i hvem som trykker på knappen.
- **Å holde oversikt.** Med mange agenter og mye tekst er det lett å miste tråden mellom økter. Sesjonsloggene, `issues.md` og prosjektloggen løste dette.

### 3.3 KI-spesifikke utfordringer

- **KI finner feil i KI.** Hver story fikk 14–28 funn fra gjennomgangsagentene. Mange var ekte feil, for eksempel en side som manglet sikkerhetshoder ved serverfeil, en dato som kunne vises feil når en jobb bytter leverandør, og en regel som avviste linjeskift i kommentarer. Men omtrent halvparten var falske eller ikke verdt å rette. Én agent påsto for eksempel i nesten hver gjennomgang at statusen i to filer ikke stemte, selv om det var arbeidsflyten som bestemte det. Løsningen var å sjekke hvert funn mot koden og skrive vurderingen ned.
- **Feil i spesifikasjonen.** KI skrev også spec-ene, og de kunne ha feil. I Story 1.4 sa spec-en svarkode 400 for et tomt felt, mens det tilsvarende skjemaet brukte 200. Feilen ble oppdaget før gjennomgangen, rettet og meldt åpent til Radmila i pull requesten.
- **Antakelser som ser ut som fakta.** KI fyller hull med rimelige valg, for eksempel norske navn på historikk-kilder eller grenser for tekstlengde. Alle slike valg ble merket `[ASSUMPTION]` og bekreftet av Radmila før de ble låst.
- **Tester som tester ingenting.** I Story 1.1 fant gjennomgangen tester som passerte uten å sjekke noe, fordi de brukte relative filstier. Det ble en fast regel i `AGENTS.md`.
- **En fil som ikke skulle vært med.** En Excel-låsefil ble ved en feil med i en commit. Den ble fjernet, lagt til i `.gitignore`, og det ble en fast regel å sjekke `git status` før commit.

---

## 4. Kritisk vurdering av KI sin påvirkning

### 4.1 Fordeler med KI-assistanse

**Effektivitet og produktivitet:**
- Planleggingsdokumentene (brief, PRD, UX, arkitektur, 36 stories) ville tatt mange uker å skrive alene. Med KI tok hver fase én til to økter, og tiden gikk til å tenke og bestemme i stedet for å formulere.
- I utviklingen ble tre stories bygget, gjennomgått og merget på én kveld, hver med fullt testsett.
- Gjennomgang med tre uavhengige agenter er noe én student ellers ikke ville hatt råd til.

**Læring og forståelse:**
- [FYLL INN: hva du selv har lært, for eksempel om kravspesifikasjon, testing, Git og branches, eller hvordan en webapp er bygget opp i lag.]
- Å svare på BMAD-spørsmålene tvang fram presise beslutninger om produktet, for eksempel hva som skjer når leverandøren og planleggeren har endret samme felt.

**Kvalitet på koden:**
- Strenge regler fra arkitekturen, for eksempel at bare tjenestelaget skriver til databasen, at domenelaget ikke kjenner web eller database, og at én brukerhandling er én transaksjon, ble fulgt konsekvent og er sjekket av tester.
- Gjennomgangsagentene foreslo forbedringer som sikker håndtering av feil, norske feilmeldinger overalt og tester for grensetilfeller.

### 4.2 Begrensninger og ulemper

**Kvalitet og pålitelighet:**
- KI skrev en datamodell som ikke stemte med virkeligheten (3.1).
- KI-tester kan bekrefte feil antakelser, for eksempel Excel-fargene, og kan passere uten å sjekke noe.
- KI rapporterer med stor selvsikkerhet. Både riktige og gale funn ble presentert like overbevisende, så alt måtte sjekkes.

**Avhengighet og forståelse:**
- [FYLL INN: Ble du for avhengig? Er det deler av koden du ikke forstår? Vær ærlig – sensor ser etter refleksjon, ikke etter at alt gikk bra.]
- Mengden tekst og kode er stor, og det er en risiko for å godkjenne ting som ikke er forstått. Sjekken i nettleseren og «Hva du skal sjekke» i hver pull request var tiltak mot dette.

**Kreativitet og problemløsning:**
- [FYLL INN: Påvirket KI dine egne ideer? Var det forslag du godtok fordi de virket ferdige?]

### 4.3 Sammenligning: Med og uten KI

[FYLL INN / fullføres ved slutten. Forslag til momenter: Uten KI ville omfanget måttet vært mye mindre, kanskje bare jobbregister og eksport. Planleggingen ville vært tynnere, og det ville ikke vært uavhengig kodegjennomgang. Samtidig ville du kanskje forstått hver kodelinje bedre.]

### 4.4 Samlet vurdering

[Fullføres ved slutten av prosjektet.]

---

## 5. Etiske implikasjoner

### 5.1 Ansvar og eierskap

Radmila er ansvarlig for koden, selv om KI har skrevet den. Derfor har hvert steg en menneskelig godkjenning: spec, sjekk i nettleser og merge. Kvaliteten sikres med tester, uavhengig gjennomgang og arkitekturregler. [FYLL INN: dine tanker om opphavsrett og eierskap til KI-generert kode.]

### 5.2 Transparens

KI-bruken er dokumentert åpent: `PROJECT-LOG.md` har et eget kapittel om hvordan KI ble brukt, hver KI-assistert commit sier hvilken modell som var med, og sesjonsloggene viser hva som ble spurt og bestemt. [Utdypes ved slutten.]

### 5.3 Påvirkning på læring og kompetanse

[Fullføres ved slutten.]

### 5.4 Arbeidsmarkedet

[Fullføres ved slutten.]

### 5.5 Datasikkerhet og personvern

- Saken bygger på en ekte arbeidssituasjon med gradert dokumentasjon. Derfor er alle data i repoet fiktive, og ekte firmanavn skal aldri skrives i repoet. Det er en fast regel for alle agenter.
- Den ekte eksempelfila ligger utenfor repoet. [FYLL INN / bekreft: Claude Code leste innholdet i den ekte fila lokalt da datamodellen ble endret. Det betyr at innholdet ble sendt til KI-tjenesten. Vurder og beskriv om det var greit, og hva du ville gjort annerledes.]
- [Utdypes ved slutten.]

---

## 6. Teknologiske implikasjoner

[Fullføres ved slutten. Momenter fra prosjektet: KI-kode er lesbar når den følger klare regler; KI foreslo løsninger biblioteket ikke støttet (Excel-feilstil); verdien av å validere KI-forslag med tester og ekte programmer.]

---

## 7. Konklusjon og læring

[Fullføres ved slutten av prosjektet. Kandidater til lærdommer:
1. Skriv kravene før koden, og la kravene styre.
2. La en annen KI kontrollere KI, men la et menneske bestemme.
3. Test i det ekte programmet; automatiske tester ser ikke alt.]

### 7.4 Personlig refleksjon (individuelt)

**Radmila Govertsen:**
[FYLL INN – skrives av Radmila selv.]

---

## 8. Vedlegg

- GitHub-repository: https://github.com/IBE160-2026/G09-govertsen
- Prosjektlogg: `PROJECT-LOG.md`
- Sesjonslogger: `.logs/radmila/`
- Planleggingsdokumenter: `.docs/planning-artifacts/`
- Spesifikasjoner med gjennomgang: `.docs/implementation-artifacts/spec-*.md`
- Skjermbilder: [FYLL INN]
- Prompter: [AVKLARES – se 2.4]

---

**Ordantall:** [telles ved innlevering]
