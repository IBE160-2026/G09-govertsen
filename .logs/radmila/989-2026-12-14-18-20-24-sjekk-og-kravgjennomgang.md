# Sjekk av ferdig app og gjennomgang mot lærerens krav

## 2026-12-14 kl. 18:20 — Radmila

### Oppgave
Sjekke at den ferdige appen virker, lagre og pushe alt, og kontrollere repoet mot det læreren har gitt av krav.

### Plan
- Claude går gjennom sjekklista automatisk i en ren kopi, deretter tester eieren for hånd.
- Sammenligne repoet og rapporten med rapportmalen og de to tilbakemeldingene fra faglæreren.

### Resultat
- Automatisk nettlesertest, axe, Tab-kjøring og 200 % zoom: ingen feil i appen. Tre punkter i sjekklista var utdaterte og er rettet.
- Eieren har sjekket leverandørfila i Excel, jobbpakkemalen og skjermene, og godkjent de merkede valgene.
- Funnet og rettet: testkolonnen i `traceability.md` var tom («not written yet»), og README sa at nettlesersjekken gjensto.
- 1297 tester består, Ruff uten funn.
- Refleksjonsrapporten er ikke endret; eieren retter den selv.
- 186 av eierens prompter er kopiert til en mappe utenfor repoet (`pts-prompter-backup`), ikke commitet: de er ikke gjennomgått, og noen inneholder ekte firmanavn.

### Åpne punkter
- Rapporten: utdaterte tall, «Ingen JavaScript» i 2.3 er feil, og 5.1, 5.2, 5.3 og 5.5 svarer ikke på alle spørsmålene i malen.
- Rapportmalen ber om at promptene lagres. Avgjøre om en gjennomgått utgave skal legges ved.
- Leveringskravene er ikke funnet.

Senere samme økt: eieren har bestemt at promptene ikke legges ved.
