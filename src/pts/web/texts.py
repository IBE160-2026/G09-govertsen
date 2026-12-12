"""Norwegian texts for result codes and stored values: the one catalogue (AD-8)."""

from pts.domain.fields import FIELDS_BY_KEY, STAGE_KEYS
from pts.domain.history import CLOSE, DELIVERY, IMPORT, MANUAL_UPDATE, REOPEN
from pts.domain.jobs import INVALID_DATE, INVALID_VALUE, REQUIRED, UNKNOWN_SUPPLIER
from pts.domain.stages import PREPARATION_AND_SHIPPING

FIELD_ERRORS = {
    REQUIRED: "{label} må fylles ut.",
    INVALID_DATE: "{label} må være en gyldig dato, for eksempel 27.11.2026.",
    UNKNOWN_SUPPLIER: "Velg en leverandør fra listen.",
    INVALID_VALUE: "{label} har en ugyldig verdi.",
}

DATE_HINT = "dd.mm.åååå"

EMPTY = "–"
YES_NO = {True: "Ja", False: "Nei"}

ACTIVE_STAGE_LABEL = "Aktivt trinn"
LAST_EXPORT_LABEL = "Sist sendt"

# Every active stage: the six stages (labels from the registry) and the one after them.
ACTIVE_STAGES = {
    **{key: FIELDS_BY_KEY[key].label for key in STAGE_KEYS},
    PREPARATION_AND_SHIPPING: "Klargjøring og forsendelse",
}

# Allowed values of CHOICE fields, per field key (PRD §3.1).
CHOICE_LABELS = {
    "stop_reason": {
        "drawing_issue": "Tegningsfeil",
        "missing_material": "Mangler materiale",
        "check_requested": "Ønsker kontroll",
        "other": "Annet",
    },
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

_RESET_HINT = (
    "Ingenting ble endret. Kjør «uv run pts-reset» for å lage den på nytt med demodata; "
    "da slettes alle data i den."
)
OLD_SCHEMA_MESSAGE = (
    "Databasen {path} er laget av en annen versjon av PTS og kan ikke brukes. " + _RESET_HINT
)
NOT_A_DATABASE_MESSAGE = "Filen {path} er ikke en PTS-database. " + _RESET_HINT


def field_error(code: str, label: str) -> str:
    return FIELD_ERRORS[code].format(label=label)
