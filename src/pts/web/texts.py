"""Norwegian texts for result codes and screens: the web catalogue (AD-8).

The labels of stored choice values and of yes/no (`CHOICE_LABELS`, `YES_NO_LABELS`) live
in `pts/domain/fields.py`, because the supplier file and the screens share them.
"""

from pts.domain.fields import (
    CONTROL_CHARACTER,
    DATE_OUT_OF_RANGE,
    FIELDS_BY_KEY,
    INVISIBLE_CHARACTER,
    MAX_DATE,
    MIN_DATE,
    STAGE_KEYS,
    TOO_LONG,
    Field,
)
from pts.domain.history import CLOSE, DELIVERY, IMPORT, MANUAL_UPDATE, REOPEN
from pts.domain.jobs import INVALID_DATE, INVALID_VALUE, REQUIRED, UNKNOWN_SUPPLIER
from pts.domain.stages import PREPARATION_AND_SHIPPING

FIELD_ERRORS = {
    REQUIRED: "{label} må fylles ut.",
    INVALID_DATE: "{label} må være en gyldig dato, for eksempel 27.11.2026.",
    UNKNOWN_SUPPLIER: "Velg en leverandør fra listen.",
    INVALID_VALUE: "{label} har en ugyldig verdi.",
    DATE_OUT_OF_RANGE: (f"Datoen må være mellom {MIN_DATE:%d.%m.%Y} og {MAX_DATE:%d.%m.%Y}."),
    TOO_LONG: "{label} kan ha høyst {max_length} tegn.",
    CONTROL_CHARACTER: (
        "{label} inneholder et tegn som ikke kan lagres, for eksempel et kontrolltegn. "
        "Fjern det og prøv igjen."
    ),
    INVISIBLE_CHARACTER: (
        "{label} inneholder et usynlig tegn. Skriv verdien inn på nytt i stedet for å lime den inn."
    ),
}

DATE_HINT = "dd.mm.åååå"

EMPTY = "–"

ACTIVE_STAGE_LABEL = "Aktivt trinn"
LAST_EXPORT_LABEL = "Sist sendt"

# Every active stage: the six stages (labels from the registry) and the one after them.
ACTIVE_STAGES = {
    **{key: FIELDS_BY_KEY[key].label for key in STAGE_KEYS},
    PREPARATION_AND_SHIPPING: "Klargjøring og forsendelse",
}

# History sources (AD-15); Norwegian labels from PRD §3.1.
HISTORY_SOURCES = {
    IMPORT: "Import",
    MANUAL_UPDATE: "Manuell oppdatering",
    DELIVERY: "Levering",
    CLOSE: "Lukket",
    REOPEN: "Gjenåpnet",
}

# Fields that can appear in history but are not in the registry.
OTHER_FIELD_LABELS = {"delivered_date": "Levert"}

JOB_CREATED = "Jobb {job_id} er opprettet"

# Register a new revision (FR-3).
NEW_REVISION_TITLE = "Ny revisjon · {job_id} · {drawing_number}"
NEW_REVISION_LABEL = "Ny revisjon"
CURRENT_REVISION_LABEL = "Nåværende revisjon"
SAVE_REVISION = "Lagre revisjon"
CANCEL = "Avbryt"
REVISION_NOT_SAVED = "Revisjonen ble ikke lagret. Rett feltet som er merket."
REVISION_REGISTERED = "Revisjon {revision} er registrert. Jobben merkes for ny leverandørfil."
REVISION_UNCHANGED = "Revisjonen er uendret ({revision})."
NO_HISTORY = "Ingen historikk ennå."

# Leverandører and the supplier file (FR-6).
SUPPLIERS_TITLE = "Leverandører"
SUPPLIER_COLUMN = "Leverandør"
SUPPLIER_FILE_COLUMN = "Leverandørfil"
MAKE_SUPPLIER_FILE = "Lag leverandørfil"
MAKE_SUPPLIER_FILE_FOR = "Lag leverandørfil for {supplier}"
NO_OPEN_JOBS_MESSAGE = "{supplier} har ingen åpne jobber. Ingen leverandørfil ble laget."
ERROR_TITLE = "Noe gikk galt"
EXPORT_NOT_CREATED = "Leverandørfilen ble ikke laget. Ingenting ble lagret. Prøv igjen."
EXPORT_FAILED_MESSAGE = (
    "Leverandørfilen for {supplier} ble ikke laget. Ingenting ble lagret. Prøv igjen."
)
EXPORT_DONE_TITLE = "Leverandørfil laget"
EXPORT_DONE = "Leverandørfil {export_id} for {supplier} er laget med {jobs}."
DOWNLOAD_STARTS = "Nedlastingen starter."
EXPORT_FILE_MISSING = (
    "Filen {file_name} finnes ikke lenger i datamappen, så den kan ikke lastes ned. "
    "Eksporten er lagret."
)
EXPORT_ID_LABEL = "Eksport-ID"
EXPORT_DATE_LABEL = "Eksportdato"
JOB_COUNT_LABEL = "Antall jobber"
DOWNLOAD_FILE = "Last ned {file_name}"
BACK_TO_SUPPLIERS = "Tilbake til Leverandører"


def job_count(count: int) -> str:
    return "1 jobb" if count == 1 else f"{count} jobber"


_RESET_HINT = (
    "Ingenting ble endret. Kjør «uv run pts-reset» for å lage den på nytt med demodata; "
    "da slettes alle data i den."
)
OLD_SCHEMA_MESSAGE = (
    "Databasen {path} er laget av en annen versjon av PTS og kan ikke brukes. " + _RESET_HINT
)
NOT_A_DATABASE_MESSAGE = "Filen {path} er ikke en PTS-database. " + _RESET_HINT
RESET_FAILED_MESSAGE = (
    "Kunne ikke lage databasen {path} på nytt med demodata. "
    "Databasen og leverandørfilene er slettet, så ingen brukbar database ble laget. "
    "Stopp appen og kjør «uv run pts-reset» på nytt."
)


def field_error(code: str, spec: Field) -> str:
    """The Norwegian field error for `code` on the registry field `spec`."""
    return FIELD_ERRORS[code].format(label=spec.label, max_length=spec.max_length)
