# Refleksjonsrapport – Programmering med KI

## 1. Gruppeinformasjon

**Gruppenavn:** G09-govertsen / In Wiseflow gruppenummer 35

**Gruppemedlemmer:**
- Radmila Govertsen – [261453]

Gruppen har ett medlem. Alt arbeid, alle beslutninger og all godkjenning er gjort av meg, med Claude Code som verktøy.

**Dato:** [15.12.2026]

---

## 2. Utviklingsprosessen

### 2.1 Oversikt over prosjektet

PTS (Production Tracking System) er en intern webapplikasjon for oppfølging av produksjonsoppdrag hos eksterne leverandører, som sveising og overflatebehandling av stålkonstruksjoner.

Løsningen springer ut av en reell utfordring: status er spredt over ulike Excel-filer og e-poster, noe som gjør det vanskelig å vite hvilken versjon som gjelder, hvor i prosessen produktet befinner seg, og om leverandøren jobber etter riktig tegningsrevisjon.

Som prosjektingeniør og -leder har jeg et todelt ansvar:

Sikre riktig tegnings- og produksjonsunderlag med korrekte revisjoner.
Holde leveringsfrister og prioritere ressurser på tvers av mange prosjekter samtidig.
Hovedmålet er pålitelige data og god fremdriftsoppfølging for å planlegge eget og leverandørenes arbeid bedre.

Leverandørene har ikke direkte tilgang til systemet. I stedet genererer PTS en kontrollert Excel-fil per leverandør med aktive oppdrag. Leverandøren fyller inn datoer for hvert trinn og returnerer filen. PTS validerer endringene, viser dem i ett samlet skjermbilde, og ingenting oppdateres i databasen før produksjonsplanleggeren har godkjent importen.

Alle data i repoet er fiktive (f.eks. «Leverandør Alfa» og DEMO-…). Reelle filer oppbevares eksternt og inkluderes aldri i kildekoden.

### 2.2 Arbeidsmetodikk

**Oppgavefordeling.** Gruppen har ett medlem, så det har ikke vært oppgavefordeling mellom personer. Arbeidet er likevel fordelt på en annen måte: Jeg eier produktet og tar alle beslutninger, mens KI-agenter skriver utkast, kode og gjennomganger. Rollene er skrevet ned i `AGENTS.md`, som alle agenter leser:

- Brief og PRD styrer. Når et krav endres, endres PRD-en først, så arkitektur, stories og kode, aldri koden først.
- Alt som ikke står i brief eller PRD, skal spørres om. Antakelser merkes `[ASSUMPTION]` til de er bekreftet.
- Én branch og én pull request per story. Merge skjer først når jeg har sjekket storyen i nettleseren og sagt «merge».

**Verktøy for samarbeid.** Git og GitHub er ryggraden. Hver story har sin egen branch og pull request, og PR-beskrivelsen sier hva som er bygget, hva jeg må sjekke, og hvilke avvik fra spesifikasjonen som finnes. I tillegg finnes tre logger:

- `PROJECT-LOG.md` – alle faser fra start til i dag, med lenker til dokumenter og commits.
- `.logs/radmila/` – én sesjonslogg per arbeidsøkt med oppgave, plan, valg, resultat og åpne punkter, laget med skillen `sesjonslogg`, som faglærer la inn i repoet.
- `issues.md` – åpne og løste punkter på tvers av økter.

**Bruk av KI.** KI ble brukt i alle faser, men på en styrt måte (se 2.4). Kort sagt: KI skriver, uavhengige KI-agenter kontrollerer, og jeg bestemmer.

### 2.3 Teknologi og verktøy

- **Frontend:** server-renderte HTML-sider med Jinja2-maler og egen CSS, og litt JavaScript (blant annet til bekreftelsesdialoger og import).
- **Backend:** Python 3.12 med FastAPI og Uvicorn.
- **Database:** SQLite gjennom SQLAlchemy 2.1, lokal fil.
- **Excel:** openpyxl for å lage leverandørfiler, defusedxml for trygg lesing.
- **Testing og kodekvalitet:** pytest (1297 tester) og Ruff.
- **KI-verktøy:** Claude Code med modellene Claude Sonnet 5, Claude Sonnet 5.5 og Claude Opus 5.5. Hver KI-assistert commit har en `Co-Authored-By`-linje som viser hvilken modell som var med.
- **Andre verktøy:** BMAD Method v6.12.4 for planlegging og bygging, uv for pakker og kjøring, Git og GitHub, VS Code.

Teknologien ble valgt for å være så enkel som appen trenger: én lokal app uten eksterne tjenester, betalte kontoer eller nøkler, slik at sensor kan kjøre den etter README-en. Begrunnelsene står i `architecture-PTS-2026-12-04/rationale.md`.

### 2.4 Utviklingsfaser

**Fase 1: Planlegging**

Planleggingen fulgte BMAD-metoden: product brief → PRD → UX → arkitektur → epics og stories → sprintplan. Hvert steg ble skrevet med KI og deretter gjennomgått, rettet og godkjent av meg.

1. **Product brief v1** ble skrevet med Claude Code ut fra min egen beskrivelse av casen (`PTS.docx`).
2. **Lærerens tilbakemelding** på briefen pekte på utestbare suksesskriterier, for stort omfang og behov for en konkret Excel-mal. Briefen ble skrevet om i v2 og v3 punkt for punkt.
3. **BMAD ble installert**, og PRD-en ble skrevet med `bmad-prd`: 30 funksjonelle krav med prioritet Core eller Extension, regel-ID-er for filkontroller (F1–F5), radavvisning (R1–R8) og advarsler (W8–W15), suksessmål og brukerreiser. PRD-en ble sjekket mot briefen, mot lærerens tilbakemelding og av en uavhengig gjennomgang før den ble satt til `final`.
4. **Lærerens tilbakemelding på PRD-en** viste at konfliktregelen var definert ulikt fem steder, og at Core-omfanget var for stort. Svaret står i `response-to-prd-feedback.md`.
5. **PRD v2:** En gjennomgang av en ekte produksjonsstatusfil viste at datamodellen var feil (se 3.1). PRD-en ble skrevet om med trinnmodell, og omfanget ble delt i et Core-minimum og Extension.
6. **UX og arkitektur** ble laget med `bmad-ux` og `bmad-architecture` og kontrollert av egne gjennomgangsagenter med sjekklister for kvalitet og universell utforming. Arkitekturen har 16 bindende beslutninger (AD-1 til AD-16).
7. **Epics og stories:** 10 epics og 36 stories. En egen agent sjekket om de var klare for bygging, og manglene ble rettet før jeg godkjente dem én for én.

*Hvordan KI ble brukt:* Claude Code skrev utkast til alle dokumentene. BMAD-stegene stilte spørsmålene, og jeg svarte. Uavhengige agenter, som ikke hadde skrevet dokumentet, gjennomgikk det. Antakelser ble merket og bekreftet. Promptene og svarene ligger i Claude Code-øktene, og hver økt er oppsummert i sesjonsloggene i `.logs/radmila/`. 

**Fase 2: Utvikling**

Hver story bygges med `bmad-build` i fem steg:

1. **Spesifikasjon.** Claude skriver en spec med problem, løsning, grenser, en tabell med konkrete scenarioer og forventet resultat, og en liste over filer som skal endres. Den delen som beskriver hensikten, låses når den er godkjent.
2. **Implementering.** En egen implementeringsagent bygger storyen ut fra spec-en alene og skriver tester for hver rad i tabellen.
3. **Gjennomgang i tre lag.** Tre uavhengige agenter går gjennom koden: *Blind Hunter* ser bare endringene, *Edge Case Hunter* leter etter grensetilfeller og sjekker mot spec-en, og *Verification Gap* sjekker om testene faktisk beviser det koden påstår.
4. **Vurdering av funnene.** Hvert funn sjekkes mot koden og får en vurdering: rett nå, utsett til en senere story, eller avvis med begrunnelse. Alt står i spec-ens *Review Triage Log*.
5. **Sjekk og merge.** Jeg tester storyen i nettleseren og sier «merge».

Denne framgangsmåten ble brukt for de første 14 storiene. Mot slutten lot jeg Claude arbeide mest mulig på egen hånd, uten å spørre meg underveis og uten at jeg fulgte med på hver linje, med én gjennomgangsagent per story og merge før min sjekk i nettleseren. Jeg testet appen etterpå.

Alle 36 stories i 10 epics er bygget og testet, dekket av 1297 tester. Rapporten fokuserer på den underliggende logikken framfor en fullstendig gjennomgang av hver story.


## 3. Utfordringer og løsninger

### 3.1 Tekniske utfordringer

**Utfordring 1: Feil datamodell oppdaget sent i planleggingen**
- *Problem:* PRD v1 beskrev fremdrift som en produksjonsstatus, mengde ferdig og inspeksjonstype. Da vi så på en ekte produksjonsstatusfil, viste det seg at fremdrift i praksis følges som én dato per trinn (Material, Sveiset, Kontrollert, Sandblåst, Malt, Sluttkontroll), og at én jobb er én tegning. Delmengder gir ingen mening.
- *Løsning:* PRD-en ble skrevet om til v2 med trinnmodell. Aktivt trinn beregnes fra datoene og lagres aldri. *Stoppet* ble et eget felt, og *Levert* lukker jobben.
- *KI sin rolle:* KI skrev en logisk sammenhengende modell i v1, men den bygde på antakelser, ikke på hvordan arbeidet faktisk gjøres. Det var mitt kunnskap om arbeidet og den ekte fila som avslørte feilen. Etterpå hjalp KI med å skrive om alle dokumentene konsistent.

**Utfordring 2: Excel-fila – det som ser riktig ut i koden, er ikke alltid riktig i Excel**
- *Problem:* Leverandørfila skal ha låste kolonner, nedtrekkslister, datokontroll og fargemarkering. Flere feil var usynlige i testene: Malutkastet fra planleggingen satte feilstilen på en måte biblioteket ignorerte. De røde markeringene brukte en fargeegenskap som Excel ikke leser for betinget formatering. Et innlimt kontrolltegn kunne gjøre at hele fila ikke ble laget. Og tekst som begynner med «=» kunne blitt tolket som en formel.
- *Løsning:* Gjennomgangsagentene fant de fleste av disse. Koden skriver nå alltid tekst som tekst, setter begge fargene, og inntasting avviser tegn som Excel ikke kan lagre. Til slutt åpnet jeg fila i ekte Excel og sjekket at alt virket.
- *KI sin rolle:* KI-genererte tester leste fila tilbake med samme bibliotek som skrev den, og kunne derfor ikke se hvordan Excel viser den. Lærdommen er at noen ting må sjekkes av et menneske i det ekte programmet.

**Utfordring 3: Siden så feil ut, selv om koden var riktig**
- *Problem:* Da jeg testet skjemaet «Ny jobb», var feltene ustylet og knappen en vanlig lenke, også etter Ctrl+F5. Testene passerte, og serveren sendte riktig stilark.
- *Løsning:* Nettleseren hadde lagret det gamle stilarket. Lenken til stilarket fikk et versjonsnummer som endres når fila endres.
- *KI sin rolle:* KI fant årsaken ved å sjekke hva serveren faktisk sendte, men det var min test i nettleseren som oppdaget problemet. Ingen automatisk test fanget det.

**Utfordring 4: Forståelse og praktisk anvendelse av pensum**
- *Problem:* Pensum var omfattende, og det var utfordrende å vurdere hva som faktisk var relevant for prosjektet mitt, samt unngå å overkomplisere løsningen med unødvendige elementer.
- *Løsning:* Jeg brukte Claude som sparringspartner for arkitekturvalg, funksjonalitet og stegvise prosesser. I tillegg brukte jeg ChatGPT til å avklare faglige begreper og forstå når de ulike metodene bør anvendes.
- *KI sin rolle:* Rådgivende sparringspartner for å prioritere og tilpasse pensumteorien til mitt konkrete case.
  
### 3.2 Samarbeidsutfordringer

Prosjektet har ett gruppemedlem, så de vanlige samarbeidsutfordringene mellom personer har ikke vært der. Samarbeidet har vært mellom meg og KI-agentene, og det har hatt egne utfordringer:

- **Hvem bestemmer?** KI kan ta mange små valg selv. Vi landet på at KI tar valg som kan utledes fra PRD-en, og spør om alt annet, ett spørsmål om gangen. Det er lett å skrive at jeg som produkteier har det siste ordet. Hvor mye er det ordet verdt hvis jeg får 22 ferdige oppgaver å ta stilling til på en gang? Jeg fikk stor framdrift, men det ble vanskeligere å huske hvilke små valg som var gjort underveis. S
- **Hvem merger?** Først var regelen at bare jeg merger. Jeg visste ikke hvordan man merger på GitHub, og ba Claude gjøre det. Da Claude prøvde å endre regelen i `AGENTS.md`, ble endringen stoppet av en sikkerhetssjekk i Claude Code, fordi en agent ikke skal svekke en regel eieren har satt. Jeg tok beslutningen eksplisitt, og regelen ble: «Merge bare når eieren har sjekket storyen og sier merge.» Kontrollen ligger i godkjenningen, ikke i hvem som trykker på knappen.
- **Å holde oversikt.** Med mange agenter og mye tekst er det lett å miste tråden mellom økter. Sesjonsloggene, `issues.md` og prosjektloggen løste dette.
- Jeg har god erfaring med gruppearbeid fra tidligere studier, og som yrkesaktiv har jeg stor forståelse for verdien av samarbeid. Likevel valgte jeg å gjennomføre oppgaven individuelt på grunn av begrenset tid og en krevende timeplan som var vanskelig å samkjøre med en gruppe. I tillegg ønsket jeg å utfordre meg selv til å mestre KI-assistert koding på egen hånd, som en nyttig erfaring for fremtidige prosjekter.

### 3.3 KI-spesifikke utfordringer

- **KI finner feil i KI.** De første 14 storiene fikk 13–28 funn hver fra gjennomgangsagentene. Mange var ekte feil, for eksempel en side som manglet sikkerhetshoder ved serverfeil, en dato som kunne vises feil når en jobb bytter leverandør, og en regel som avviste linjeskift i kommentarer. Men omtrent halvparten var falske eller ikke verdt å rette. Én agent påsto for eksempel i nesten hver gjennomgang at statusen i to filer ikke stemte, selv om det var arbeidsflyten som bestemte det. Løsningen var å sjekke hvert funn mot koden og skrive vurderingen ned.
- **Feil i spesifikasjonen.** KI skrev også spec-ene, og de kunne ha feil. I Story 1.4 sa spec-en svarkode 400 for et tomt felt, mens det tilsvarende skjemaet brukte 200. Feilen ble oppdaget før gjennomgangen, rettet og meldt åpent til meg i pull requesten.
- **Antakelser som ser ut som fakta.** KI fyller hull med rimelige valg, for eksempel norske navn på historikk-kilder eller grenser for tekstlengde. Alle slike valg ble merket `[ASSUMPTION]` og bekreftet av meg før de ble låst.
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
- Jeg har fått godt utbytte innen kravspesifikasjon, testing, Git og branch-håndtering. For å være helt ærlig ville jeg nok aldri ha kodet med KI på denne måten dersom det ikke var et krav i oppgaven; da hadde det nok blitt en langt mer 'ville vesten'-tilnærming av typen 'skyt fra hofta og se hva som skjer'. Prosessen her tvang derimot frem struktur, versjonskontroll og systematisk feilsøking, noe som har gitt meg en mer metodisk tilnærming til programmering. Hvorvidt jeg vil jobbe like rigid i fremtiden, er jeg usikker på. Det blir nok heller en pragmatisk mellomting, ettersom jeg i praksis er mer opptatt av at resultatet fungerer enn at koden ser plettfri ut.
- Jeg hadde aldri hørt om BMAD før dette prosjektet. Selv om prosessen krevde mange spørsmål og mye frem og tilbake, ga det stor verdi: Det lærte meg hva jeg faktisk må definere og forklare for Claude, og tvang meg til å tenke mer systematisk rundt samspillet med KI. Å svare på BMAD-spørsmålene tvang frem presise beslutninger om produktet tidlig – som for eksempel hvordan systemet skal håndtere situasjoner der både leverandøren og planleggeren har endret samme felt.

**Kvalitet på koden:**
- Strenge regler fra arkitekturen, for eksempel at bare tjenestelaget skriver til databasen, at domenelaget ikke kjenner web eller database, og at én brukerhandling er én transaksjon, ble fulgt konsekvent og er sjekket av tester.
- Gjennomgangsagentene foreslo forbedringer som sikker håndtering av feil, norske feilmeldinger overalt og tester for grensetilfeller.

### 4.2 Begrensninger og ulemper

**Kvalitet og pålitelighet:**
- KI skrev en datamodell som ikke stemte med virkeligheten (3.1).
- KI-tester kan bekrefte feil antakelser, for eksempel Excel-fargene, og kan passere uten å sjekke noe.
- KI rapporterer med stor selvsikkerhet. Både riktige og gale funn ble presentert like overbevisende, så alt måtte sjekkes.

**Avhengighet og forståelse:**
- KI-assistert koding åpner dører, selv for folk som meg som egentlig ikke ønsker å sitte foran en skjerm hele dagen. Min styrke ligger i å definere produktet og hva systemet skal gjøre, snarere enn å skrive selve koden. KI-verktøy gir meg likevel muligheten til å realisere løsningene jeg faktisk trenger.
- Blir jeg en fullblods programmerer av dette? Neppe – til det er jeg altfor glad i den analoge og fysiske verdenen. Men teknologien gir meg en gyllen middelvei der jeg i jobbsammenheng kan bygge skreddersydde verktøy der standardprogrammer kommer til kort. Med de store informasjonsmengdene jeg håndterer i rollen som document manager, ser jeg et enormt potensial i å ta i bruk KI til å løse konkrete oppgaver.
- Videre syns jeg at mengden av tekst og kode er stor, og det er en risiko for å godkjenne ting som ikke er forstått. Sjekken i nettleseren og «Hva du skal sjekke» i hver pull request var tiltak mot dette.
- En viktig lærdom fra selve rapportskrivingen er hvor lett det er å gå seg vill i kontinuerlige forbedringer. Når man mater tekst frem og tilbake mellom ulike språkmodeller og vurderer forslag etter forslag, risikerer man fort å miste både fokus og det man opprinnelig ønsket å formidle. Jakten på det perfekte er en reell fallgruve i møte med KI. På et tidspunkt må man tørre å sette strek, beholde sin egen stemme og si at godt nok er godt nok.

**Kreativitet og problemløsning:**
- Jeg valgte å utvikle en applikasjon basert på et reelt behov fra arbeidshverdagen. Fra start hadde jeg en klar visjon om hva løsningen skulle gjøre, hvordan den burde se ut, og hvilke oppgaver den skulle løse. Samtidig vet jeg av erfaring at krav og funksjonalitet sjelden er statiske; de utvikler og endrer seg underveis i prosessen, og det må det være rom for.
- I den kreative prosessen opplever jeg KI litt som en personlig designer: en partner som lytter til innspillene mine og omsetter ideene til praksis, bare langt raskere og helt uten fordyrende mellomledd. I tillegg kan jeg justere kursen fortløpende, helt uten at samarbeidspartneren blir sliten eller frustrert over stadige endringer.

### 4.3 Sammenligning: Med og uten KI

- Jeg valgte dette emnet fremfor et tradisjonelt programmeringsfag fordi interessen min ikke ligger i manuell koding. Jeg sitter allerede over 40 timer i uken foran en PC i full jobb, og tanken på å bruke kveldene på ren syntaks var lite fristende. Samtidig har jeg i jobbsammenheng fått et økende systemansvar for bedriftens dokumenthåndteringssystemer – helt opp på administratornivå, og til dels med berøring av kode.
- Jeg motiveres av reelle, praktiske utfordringer fra arbeidslivet, men finner lite glede i å kode fiktive øvingsoppgaver eller spill. Tradisjonell programmering ville derfor ha vært en for høy terskel, og jeg hadde ikke fullført slikt kurs. KI-assistert koding ga meg derimot muligheten til å spille på mine fremste styrker: språk, presise beskrivelser og tydelig kommunikasjon. Ved at jeg spesifiserer behovene og Claude står for kodingen, bygger teknologien en uvurderlig bro mellom min forretningsmessige forståelse og den tekniske realiseringen.

### 4.4 Samlet vurdering
- Som nevnt tidligere, ville det i min livssituasjon rett og slett ikke vært mulig å gjennomføre studiet uten KI. Denne koblingen mellom fagkunnskap og teknologi har vært uunnværlig. Jeg har blitt langt flinkere til å formulere og spisse problemstillinger, og har fått lett tilgjengelige verktøy for å løse praktiske utfordringer.
- Samtidig var prosessen mer krevende enn jeg hadde sett for meg; det handler overhodet ikke om å 'bare be KI om noe, så fikser den resten'. Rammene og arbeidsmetodikken var strengt definert av faglærer, noe som tvang meg til å lære alt fra token-økonomisering og systemarkitektur til praktisk bruk av agenter. Hvorvidt jeg vil ta i bruk hele dette apparatet i fremtiden, gjenstår å se. Men jeg har i det minste fått verktøyene inn i verktøykassen, og det gir meg en gyllen middelvei jeg kan velge å bygge videre på når behovet melder seg.


## 5. Etiske implikasjoner

### 5.1 Ansvar og eierskap
- Jeg er ansvarlig for koden, selv om KI har skrevet den. Derfor har jeg kontrollert resultatet i nettleseren, for de første storiene før merge og for resten etterpå. Kvaliteten sikres med tester, uavhengig gjennomgang og arkitekturregler. 
- Når det gjelder etikk, opphav og KI-generert kode, ser jeg først og fremst på teknologien som et verktøy – det avgjørende er hvordan vi velger å bruke det. Dersom denne oppgaven var løst i et team, måtte jeg uansett ha stolt på andres arbeid og verifisert det mot kravene. For min del spiller det derfor liten rolle om koden er skrevet av et menneske eller generert av en algoritme, så lenge sluttresultatet møter mine spesifikasjoner og fungerer som tiltenkt.
- Tidsmessig leverer KI på et nivå som rett og slett ikke er mulig for et menneske å matche alene. Samtidig gir det fantastiske kreative muligheter: Mine ideer kombineres med forslag fra modellen, og sammen former vi produktet jeg ønsker meg. I stedet for å henge meg opp i feil og mangler, lar jeg meg heller fascinere av hvor raskt og overbevisende teknologien faktisk leverer. Den fungerer som en sparringspartner med en tilnærmet uendelig portefølje av ideer – så hvorfor ikke dra nytte av det?

### 5.2 Transparens
- KI-bruken er dokumentert åpent: `PROJECT-LOG.md` har et eget kapittel om hvordan KI ble brukt, hver KI-assistert commit sier hvilken modell som var med, og sesjonsloggene viser hva som ble spurt og bestemt. 
- Hvis jeg bare hadde levert programmet og sagt at jeg hadde laget det alene, ville det gitt et ganske misvisende bilde av hva jeg kan gjøre uten hjelp. På den andre siden sier «Claude skrev koden» veldig lite om hvem som oppdaget at vi holdt på å bygge feil løsning.
- Prosjektloggen, sesjonsloggene og Git-historikken viser hvordan arbeidet foregikk. Det er også viktig å være åpen om at kontrollen endret seg underveis. Den som skal sjekke løsningen, bør vite hvilke funksjoner jeg selv har prøvd, hvilke som er kontrollert automatisk, og hvor det fortsatt er usikkerhet. 


### 5.3 Påvirkning på læring og kompetanse
- For min del var KI selve grunnsteinen for å kunne gjennomføre kurset; uten dette verktøyet hadde det rett og slett ikke vært mulig å ta dette studiet ved siden av full jobb og uten superinteresse for koding. Jeg opplever derfor ikke at KI gjør meg til en svakere koder – tvert imot har det muliggjort at jeg kan fungere som en koder i utgangspunktet.
- Gevinsten i tidsbruk og fremdrift var enorm, men krevde samtidig aktiv læring: For å unngå blind tillit til Claude måtte jeg tvinge meg selv til å forstå arkitekturen, stille oppfølgingsspørsmål og bygge et solid sikkerhetsnett med over 1200 automatiserte tester. Balansen ligger i å bruke KI som en læremester og sparringspartner, ikke en passiv snarvei.

### 5.4 Arbeidsmarkedet
- I mange år har jeg forsøkt å forklare bedrifter hvor mye arbeidsprosesser, rutiner og menneskene som bruker systemene, betyr når vi innfører dokumenthåndtering, ERP eller PDM.
- Det hjelper lite å kjenne systemene teknisk dersom man ikke forstår hvilke reelle problemer de skal løse, og ingen applikasjon er god hvis den ikke er enkel og intuitiv i praktisk bruk.
- Min fremste styrke har alltid vært nettopp dette: å forstå de faktiske utfordringene i driften og finne løsninger som fungerer i hverdagen. Med KI på plass har jeg fått det verktøyet jeg alltid har manglet og som blir stadig viktigere på arbeidsmarkedet generelt:
- Jeg kan nå underbygge prosesskunnskapen min med direkte teknisk gjennomføringskraft. I stedet for å vente på IT-avdelinger eller kjempe mot begrensninger i tungrodde standardsystemer, kan jeg selv prototype og bygge skreddersydde mikroløsninger (som PTS) som treffer brukernes behov nøyaktig.
- Fokus på praktisk verdiskaping: Jeg har ingen ambisjon om å bli en tradisjonell koder. Jeg vil være i den operative hverdagen, men med KI som min tekniske forsterker kan jeg løfte virksomhetens prosesser fra idé til fungerende programvare på en brøkdel av tiden.
- I en KI-drevet fremtid er det ikke nødvendigvis de som skriver mest kode som skaper mest verdi, men de som forstår arbeidsflyten, menneskene og prosessene godt nok til å be KI-en løse de riktige problemene.


### 5.5 Datasikkerhet og personvern

- Caset bygger på en ekte arbeidssituasjon med gradert dokumentasjon. Derfor er alle data i repoet fiktive, og ekte firmanavn skal aldri skrives i repoet. Det er en fast regel for alle agenter.
- Den ekte eksempelfila ligger utenfor repoet. 


## 6. Teknologiske implikasjoner

### 6.1 Kodekvalitet og vedlikehold
- Kvalitet og forståelighet: Koden Claude leverer fremstår på overflaten som ren, ryddig og veldokumentert. Utfordringen ligger i at KI ofte velger unødvendig komplekse omveier for enkle oppgaver. Uten dyp programmeringsbakgrunn risikerer man å sitte igjen med en «sort boks» man ikke fullt ut forstår.
- Vedlikehold og debugging: Den største fellen var feilsøking i dialog med KI-en; ofte løste modellen et isolert problem, men introduserte samtidig en ny sideeffekt et annet sted. For meg ble de over 1200 automatiserte testene og bruk av Git-branches redningen. Testene fungerte som et sikkerhetsnett som gjorde det trygt å vedlikeholde og bygge videre på løsningen.

### 6.2 Standarder og beste praksis
- Modellen velger gjerne minste motstands vei og det mest vanlige mønsteret fra treningsdataene, ikke nødvendigvis den mest robuste industristandarden.
- Praktiske eksempler: Claude foreslo tidvis overflødige tredjepartsbiblioteker, og undervurderte kompleksiteten i fil- og datohåndtering i Excel. Modellen tok for eksempel ikke automatisk høyde for reelle kanttilfeller – som hva som skal skje hvis både planlegger og leverandør har redigert samme felt i et excel-ark.
- Mennesket som «gatekeeper»: Dette gjorde det tydelig at validering er avgjørende. BMAD-rammeverket tvang meg til å ta bevisste designvalg og sette absolutte krav, fremfor å stole blindt på at KI-ens første forslag var godt nok.

### 6.3 Fremtidig utvikling
KI flytter tyngdepunktet i IT-bransjen. Terskelen for å bygge programvare senkes, slik at fagpersoner med dyp prosess- og domenekunnskap selv kan realisere skreddersydde verktøy når standardløsninger kommer til kort.
Fremtidens kjernekompetanse: Det viktigste blir ikke å huske syntaks, men å kunne:
- Forstå reelle arbeidsprosesser og definere krystallklare krav.
- Ha overordnet arkitekturforståelse og kritisk sans.
- Designe gode testsuiter som verifiserer at løsningen faktisk holder mål.


## 7. Konklusjon og læring

### 7.1 Viktigste lærdommer
1. Velg et case du kjenner fra før (domenekunnskap):

Å utvikle en applikasjon basert på en reell problemstilling fra egen arbeidshverdag gir et enormt fortrinn. Eierskap til domenet gjør det mulig å vurdere om KI-ens løsninger faktisk holder mål i praksis, og sikrer at du løser et ekte behov fremfor en teoretisk øvelse. Et eksempel kan avsløre mer enn en lang beskrivelse.

2. Tilpass arbeidsformen etter egen livssituasjon:

Både individuelt arbeid og teamarbeid har sine klare fordeler og ulemper. Det avgjørende er å ta et ærlig og realistisk valg basert på egen tid, timeplan og kapasitet. Å jobbe selvstendig ga meg den nødvendige fleksibiliteten til å kombinere studiet med full jobb, samtidig som jeg fikk testet egne ferdigheter fullt ut.

3. Følg progresjonen trinn for trinn:

Ikke forhast deg eller prøv å «løpe foran» pensum. Den mest effektive læringen oppnås ved å følge forelesningenes struktur: Forstå konseptene og metodikken først, for deretter å omsette teorien direkte til praktisk koding umiddelbart etterpå.

### 7.2 Hva ville dere gjort annerledes
- Når jeg ser tilbake på prosessen, mener jeg at jeg tok de riktige valgene for mitt prosjekt og min egen læringskurve. Målet mitt var todelt: å mestre KI-assistert koding i praksis, og å utvikle en løsning for et reelt fagområde jeg kjenner godt. Å jobbe individuelt var det riktige valget ut fra min livs- og arbeidssituasjon.
- Neste gang ville jeg satt meg ned med en fiktiv jobb før jeg ba Claude skrive en omfattende kravspesifikasjon. Jeg ville sendt ut tegningen, fått en telefon, endret revisjonen og latt den gamle fila komme i retur. Da tror jeg vi hadde kommet fram til trinnmodellen tidligere, og jeg hadde sluppet å lese gjennom en hel del dokumentasjon to ganger.
- Jeg ville også gitt Claude lov til å jobbe selvstendig igjen. Men før en endring som kan overskrive en opplysning, ville jeg bedt om å få se ett konkret eksempel på hva som står i systemet før og etter. Det er en kontroll jeg kan gjøre selv.
- I etterpåklokskapens lys kan man alltids peke på detaljer og metodikk som kunne vært optimalisert. Likevel velger jeg en mer pragmatisk tilnærming: Jeg handlet ut fra de forutsetningene og den tiden jeg hadde til rådighet, og feilskjærene underveis var en helt nødvendig del av læringsprosessen. Det oppstod aldri noen kritiske 'showstoppere' eller røde lamper underveis, og jeg ville i bunn og grunn ikke ha gjort prosessen annerledes. Valgene jeg tok, førte meg i mål med både et fungerende produkt og verdifull kompetanse.

### 7.3 Anbefalinger
- Velg et prosjekt du har et reelt forhold til: Mitt viktigste råd er å velge et domene du kjenner godt fra før. Det er i dette skjæringspunktet magien skjer: når din egen fag- og bransjekunnskap møter KI-ens teknologiske gjennomføringskraft, får du det beste fra to verdener. Uten domenekunnskap blir det nesten umulig å vurdere om forretningslogikken KI-en foreslår faktisk gir mening.
- Følg progresjonen trinn for trinn: Følg forelesningene tett og gjør det praktiske arbeidet fortløpende etter hver modul. Ikke hopp direkte til kodingen: Få først en grundig forklaring på konseptene, og begynn implementeringen først når du faktisk har forstått hensikten bak hvert steg.
- Fallgruver å unngå
«Ville vesten»-fellen: Å be KI-en kode før kravspesifikasjonen er klar, fører bare til bortkastet tid og en uoversiktlig kodebase.
Blind tillit og «feilsøkings-sirkelen»: Ikke anta at koden fungerer bare fordi KI-en påstår det. Den største fellen er å ukritisk mate feilmeldinger tilbake til modellen; ofte fikser den det umiddelbare symptomet, men introduserer samtidig nye, skjulte feil andre steder.
Å velge et fiktivt eller ukjent case: Uten eierskap til problemstillingen blir det vanskelig å oppdage når KI-en foreslår naive eller ubrukelige løsninger for sluttbrukeren.

### 7.4 Personlig refleksjon (individuelt)

**Radmila Govertsen:**

Dette prosjektet har vært en lærerik reise som startet med et helt reelt problem fra min egen arbeidshverdag: behovet for å få kontroll på leverandøroppfølging og tegningsrevisjoner gjennom webapplikasjonen PTS.

Hvorfor jeg valgte å stå alene:
Med over 40 timer i uken i full jobb og en travel hverdag, innså jeg tidlig at det ville bli for krevende å samkjøre kalendere og tempo i et studentteam. Selv om jeg har god erfaring med teamarbeid fra før, valgte jeg derfor å gjennomføre oppgaven alene. Dette ga meg nødvendig fleksibilitet, men viktigst av alt: Det ga meg muligheten til å teste ut og virkelig lære KI-assistert koding på mine egne premisser.

Hva som fungerte bra:
Spille på egne styrker. Min styrke ligger i produktdefinisjon, kravspesifikasjon og presise beskrivelser, ikke i å skrive rå kodesyntaks. Samarbeidet med Claude fungerte optimalt fordi jeg kunne innta rollen som «arkitekt og bestiller», mens KI-en tok seg av implementeringen.
Det å ha en partner som aldri blir sliten, og som kan kaste frem forslag eller endre retning umiddelbart, ga en enorm fremdrift.

Struktur og trygghet: Kravet om testing og versjonskontroll med Git ga en orden jeg ellers ikke ville hatt. Med over 1200 tester vet jeg nå at kjernelogikken faktisk holder mål.

Hva som fungerte mindre bra (og var utfordrende): Prosjektet var mer krevende enn antatt. Jeg trodde i utgangspunktet prosessen skulle være enklere – en slags «fortell hva du vil ha, så fikser KI-en resten». Det viste seg raskt å ikke stemme.

Bratt læringskurve med BMAD og tokens: Å tilpasse seg BMAD-rammeverket, fornuftig bruk av tokens og kravene stilt av studieveileder var mest utfordrende.  Det ble mange runder med oppklarende spørsmål frem og tilbake før Claude og jeg «snakket samme språk».

Avgrensning av pensum: Med et omfattende pensum og begrenset tid var det krevende å ikke overkomplisere løsningen, men tørre å luke vekk ting som ikke var strengt nødvendige for mitt case.

Veien videre: Blir det en koder ut av meg etter dette? Tvilsomt – til det trives jeg altfor godt i den fysiske og praktiske prosjektverdenen. Men faget har gitt meg en uvurderlig mellomvei. I rollen som dokumentasjon og systemansvarlig har jeg nå fått verktøyene og tryggheten til å bygge skreddersydde løsninger selv når standardprogrammene svikter. For meg har KI vist seg som en fantastisk brobygger mellom forretningslogikk og ferdig programvare.

## 8. Vedlegg

Alt av underlaget finnes i Git Hub.
- GitHub-repository: https://github.com/IBE160-2026/G09-govertsen
- Prosjektlogg: `PROJECT-LOG.md`
- Sesjonslogger: `.logs/radmila/`
- Planleggingsdokumenter: `.docs/planning-artifacts/`
- Spesifikasjoner med gjennomgang: `.docs/implementation-artifacts/spec-*.md`
- Utvalgte instrukser til Claude Code i `.docs/reflection/promptliste.md`
- Svar på faglærerens spørsmål i `.docs/planning-artifacts/prds/prd-PTS-2026-11-08/response-to-prd-feedback.md`
- Nettleser- og tilgjengelighetskontroll i `.docs/implementation-artifacts/browser-checklist.md` og `accessibility-check.md`
Omfang · Omtrent 5000 ord før vedlegg.
