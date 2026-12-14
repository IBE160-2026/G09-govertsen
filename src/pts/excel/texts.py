"""Norwegian texts of the supplier file (PRD FR-7, FR-9, §3.1, NFR-10): the one place.

Column labels and allowed values come from the field registry; this module holds the
sheet names, the header comments, the cell check messages and the instructions.
"""

from pts.domain.fields import FIELDS_BY_KEY, MAX_DATE, MIN_DATE, NEW_REVISION_NOTE, STAGE_KEYS

JOBS_SHEET = "Jobber"
INSTRUCTIONS_SHEET = "Instruksjoner"
LISTS_SHEET = "Lister"

COMMENT_AUTHOR = "PTS"

_DATE_RANGE = f"mellom {MIN_DATE:%d.%m.%Y} og {MAX_DATE:%d.%m.%Y}"
STAGE_ORDER = ", ".join(FIELDS_BY_KEY[key].label for key in STAGE_KEYS)

# Header comments, keyed by registry key.
HEADER_COMMENTS = {
    "revision_note": (
        f"{NEW_REVISION_NOTE} = tegningsrevisjonen er endret siden forrige fil til denne "
        "leverandøren. Bruk den nye tegningen."
    ),
    "material": "Dato for når materialet er på plass. Tomt = ikke klart.",
    "welded": (
        "Fyll inn dato når trinnet er ferdig. Trinnene tas i rekkefølge: " + STAGE_ORDER + "."
    ),
    "stopped": "Velg Ja eller Nei. Ja krever årsak til stopp.",
    "stop_reason": "Påkrevd når Stoppet er Ja. Annet krever kommentar.",
}

# Cell checks (FR-9): (title, message) of the stop-style error.
DATE_ERROR = ("Ugyldig dato", f"Skriv en gyldig dato {_DATE_RANGE} (dd.mm.åååå).")
WEIGHT_ERROR = ("Ugyldig vekt", "Skriv vekten i kg som et tall større enn 0.")
STOPPED_ERROR = ("Ugyldig verdi", "Velg Ja eller Nei fra listen.")
STOP_REASON_ERROR = ("Ugyldig årsak", "Velg en årsak fra listen.")
COMMENT_ERROR = (
    "For lang kommentar",
    f"Kommentaren kan ha høyst {FIELDS_BY_KEY['comment'].max_length} tegn.",
)


def instructions(
    export_id: str, export_date: str, supplier: str, stopped: str, stop_reasons: str
) -> list[tuple[str, bool]]:
    """The lines of the instructions sheet as (text, bold). Values come in as shown text."""
    return [
        ("PTS oppdateringsfil for leverandør", True),
        (f"Eksport-ID: {export_id}   Eksportdato: {export_date}   Leverandør: {supplier}", False),
        ("", False),
        ("Slik fyller du ut fila", True),
        (
            "1. Åpne arket «Jobber». Grå kolonner er låst. Ikke endre dem. "
            "Jobbene er sortert etter rom.",
            False,
        ),
        ("2. Fyll ut de gule kolonnene for hver jobb.", False),
        ("3. Ikke legg til, slett eller flytt rader, og ikke endre kolonnenavn.", False),
        (
            "4. Ikke endre Eksport-ID. Den viser hvilken fil dere svarer på. "
            "Bare svar på den nyeste fila dere har fått fra oss.",
            False,
        ),
        (
            "5. Lagre fila som .xlsx og send den tilbake til oss på e-post "
            "eller i den delte mappa.",
            False,
        ),
        ("", False),
        ("Trinn og datoer", True),
        (
            f"- Trinnene er: {STAGE_ORDER}. Fyll inn datoen når trinnet er ferdig. "
            "Tomt betyr ikke ferdig.",
            False,
        ),
        (
            "- Ta trinnene i rekkefølge. En dato på et trinn uten at forrige trinn er ferdig "
            "(oransje celle) gir en advarsel hos oss.",
            False,
        ),
        (f"- Datoer skrives som dd.mm.åååå og må være {_DATE_RANGE}.", False),
        (
            "- Forventet dato levert er datoen dere forventer å levere jobben. Den kan stå tom.",
            False,
        ),
        ("- Levert registrerer vi selv når jobben er mottatt. Den er ikke i fila.", False),
        (
            "- Vekt (kg) er vekten av ferdig jobb, som et tall større enn 0. Den kan stå tom.",
            False,
        ),
        ("", False),
        ("Stopp og kommentar", True),
        (f"- Stoppet kan være {stopped}. Tomt betyr Nei.", False),
        (
            "- Velg Ja i kolonnen Stoppet hvis jobben ikke kan fortsette. Da må dere velge "
            "årsak til stopp (rød celle hvis den mangler).",
            False,
        ),
        (f"- Årsak til stopp kan være {stop_reasons}.", False),
        ("- Årsaken «Annet» krever en kommentar (rød celle hvis den mangler).", False),
        (
            f"- Rader merket {NEW_REVISION_NOTE} (rødt) har en ny tegningsrevisjon. "
            "Bruk den nye tegningen i den delte mappa.",
            False,
        ),
        ("", False),
        ("Kontroll hos oss", True),
        (
            "- Kontrollene i fila er bare en hjelp. Vi kontrollerer alle regler på nytt "
            "når fila leses inn.",
            False,
        ),
        (
            "- En fil der kolonner mangler eller har nytt navn, eller der Eksport-ID mangler "
            "eller er endret, blir avvist i sin helhet.",
            False,
        ),
        (
            "- En rad med ugyldige verdier blir avvist, for eksempel Stoppet Ja uten årsak, "
            "en ugyldig dato eller en vekt som ikke er et tall større enn 0.",
            False,
        ),
        (
            "- Endringer i låste kolonner blir aldri tatt inn. De gir en advarsel hos oss.",
            False,
        ),
    ]


# The job package (FR-31): its sheet and the headers of its columns, by registry key.
PACKAGE_SHEET = "Jobbpakke"
PACKAGE_COLUMNS = {
    "room": "Rom",
    "area": "Område",
    "drawing_number": "Tegningsnummer",
    "revision": "Revisjon",
    "due_date": "Frist",
}
