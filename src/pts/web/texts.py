"""Norwegian texts for result codes and screens: the web catalogue (AD-8).

The labels of stored choice values and of yes/no (`CHOICE_LABELS`, `YES_NO_LABELS`) live
in `pts/domain/fields.py`, because the supplier file and the screens share them.
"""

from pts.domain import row_rules
from pts.domain import warnings as warnings_rules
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
from pts.domain.file_checks import (
    DIFFERING_EXPORT_IDS,
    EXPORT_ALREADY_APPROVED,
    MACRO,
    MISSING_COLUMN,
    MISSING_EXPORT_ID,
    MISSING_SHEET,
    NO_JOB_ROWS,
    NOT_XLSX,
    TOO_BIG,
    TOO_BIG_UNCOMPRESSED,
    TOO_MANY_ROWS,
    UNKNOWN_EXPORT_ID,
    UNREADABLE,
    FileProblem,
)
from pts.domain.history import CLOSE, DELIVERY, IMPORT, MANUAL_UPDATE, REOPEN
from pts.domain.jobs import FUTURE_DATE, INVALID_DATE, INVALID_VALUE, REQUIRED, UNKNOWN_SUPPLIER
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
OTHER_FIELD_LABELS = {"delivered_date": "Levert", "closed_by_hand": "Lukket"}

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


# Importer (FR-11, FR-12). One text per file-check code; the rule ID is put in front.
IMPORT_TITLE = "Importer"
UPLOAD_LABEL = "Fil fra leverandør (.xlsx)"
UPLOAD_BUTTON = "Last opp fil"
READING_FILE = "Leser fila …"
CHOOSE_FILE_FIRST = "Velg en .xlsx-fil først."
PENDING_IMPORTS_TITLE = "Importer som venter"
NO_PENDING_IMPORTS = "Ingen importer venter. Last opp en fil fra en leverandør for å starte."
UPLOADED_AT_LABEL = "Lastet opp"
FILE_NAME_LABEL = "Fil"
NO_FILE_MESSAGE = "Velg en fil å laste opp."
FILE_REJECTED_MESSAGE = "Fila «{file_name}» ble avvist:"
FILE_REJECTED_UNNAMED = "Fila ble avvist:"
NOTHING_STORED = "Ingenting er lagret."
UPLOAD_FAILED_MESSAGE = "Fila «{file_name}» kunne ikke lagres. Ingenting er lagret. Prøv igjen."
FILE_ACCEPTED = (
    "Fila «{file_name}» er lastet opp og venter på gjennomgang: {rows} fra eksport "
    "{export_id} ({supplier})."
)

# Endringsvisning, the change view of a pending import (FR-15a). Wording from the mockup.
CHANGE_VIEW_TITLE = "Endringsvisning"
SUMMARY_TITLE = "Sammendrag"
FILTER_LABEL = "Vis"
FILTER_LABELS = {
    "alle": "Alle",
    "endret": "Endret",
    "avvist": "Avvist",
    "advarsler": "Advarsler",
}
REJECTED_ROWS_TITLE = "Avviste rader"
WARNINGS_TITLE = "Advarsler"
CHANGES_TITLE = "Endringer"
UNCHANGED_TITLE = "Ingen endring"
JOB_COLUMN = "Jobb"
FIELD_COLUMN = "Felt"
PTS_VALUE_COLUMN = "I PTS nå"
FILE_VALUE_COLUMN = "I fila"
NO_REJECTED_ROWS = "Ingen avviste rader."
REJECTED_ROWS_NOTE = "Disse radene importeres ikke."
ROW_WITHOUT_JOB_ID = "Uten Jobb-ID"
ROW_NUMBER = "(rad {number})"
IGNORED_STOP_REASON = "Årsak til stopp i fila tas ikke med, fordi Stoppet er Nei."
NO_WARNINGS = "Ingen advarsler."
NO_CHANGES = "Ingen endringer."
NO_UNCHANGED_JOBS = "Alle jobbene i fila har endringer."
NO_COMPARED_JOBS = "Ingen jobber å vise."  # no job of the file could be compared
NO_UNCHANGED_BESIDE_REJECTED = "Ingen jobber uten endring."

# Row rules (FR-13) and warnings (FR-14a) by code; the rule ID is shown beside it (AD-8).
ROW_PROBLEMS = {
    row_rules.UNKNOWN_STOPPED: "Stoppet har verdien «{value}». Bruk Ja, Nei eller tom celle.",
    row_rules.UNKNOWN_STOP_REASON: (
        "Årsak til stopp har verdien «{value}». Tillatte verdier er {allowed}."
    ),
    row_rules.MISSING_STOP_REASON: "Stoppet er Ja, men årsak til stopp mangler.",
    row_rules.MISSING_OTHER_COMMENT: "Årsak til stopp er Annet, men kommentaren mangler.",
    row_rules.INVALID_STAGE_DATE: (
        "{label} har verdien «{value}», som ikke er en gyldig dato. Bruk dd.mm.åååå, år 2000–2099."
    ),
    row_rules.NO_JOB_ID: "Raden har ingen lesbar Jobb-ID.",
    row_rules.UNKNOWN_JOB: "Jobben finnes ikke i PTS.",
    row_rules.OTHER_SUPPLIER: "Jobben tilhører ikke {supplier}.",
    row_rules.NOT_IN_EXPORT: "Jobben var ikke med i eksporten som fila kommer fra.",
    row_rules.DUPLICATE_JOB_ID: "Jobb-ID står på flere rader (rad {rows}).",
    row_rules.WEIGHT_NOT_POSITIVE: "Vekt (kg) er {value}. Den må være større enn 0.",
    row_rules.WEIGHT_IS_TEXT: (
        "Vekt (kg) «{value}» er lagret som tekst. Skriv et tall større enn 0."
    ),
    row_rules.WEIGHT_NOT_A_NUMBER: (
        "Vekt (kg) har verdien «{value}», som ikke er et tall. Skriv et tall større enn 0."
    ),
    row_rules.COMMENT_TOO_LONG: "Kommentaren har {length} tegn. Maks er {max_length}.",
    row_rules.COMMENT_CONTROL_CHARACTER: "Kommentaren inneholder ulovlige styretegn.",
    row_rules.COMMENT_NOT_TEXT: "Kommentaren er ikke tekst («{value}»).",
    warnings_rules.REVISION_MISMATCH: (
        "Fila har revisjon «{value}», men gjeldende revisjon er «{current}»."
    ),
    warnings_rules.LOCKED_CHANGED: (
        "{label} er endret fra «{exported}» til «{value}». Den nye verdien tas ikke inn."
    ),
    warnings_rules.DELAYED: "Forventet dato levert {expected} er etter fristen {due}.",
    warnings_rules.STAGE_WITHOUT_EARLIER: "{label} har dato, men {earlier_label} mangler.",
    warnings_rules.STAGE_BEFORE_EARLIER: ("{label} {date} er før {earlier_label} {earlier_date}."),
    warnings_rules.STAGE_IN_FUTURE: "{label} {date} er fram i tid.",
    warnings_rules.STAGE_REMOVED: "{label} {current} blir fjernet av fila.",
    warnings_rules.OUTDATED_FILE: (
        "Fila er fra eksport {export_id}, men siste eksport til {supplier} er {latest_export_id}."
    ),
    warnings_rules.CHANGED_IN_PTS: (
        "{label}: PTS har «{current}» (endret i PTS etter eksporten), fila har «{value}»."
    ),
    warnings_rules.KEPT_IN_PTS: (
        "{label}: PTS-verdien «{current}» beholdes (endret i PTS etter eksporten)."
    ),
    warnings_rules.MISSING_JOB: "Jobben mangler i fila. Den endres ikke.",
    warnings_rules.KEPT_AFTER_IMPORT: (
        "{label}: PTS-verdien «{current}» beholdes (import {time}, {user})."
    ),
    warnings_rules.KEPT_AFTER_HAND: (
        "{label}: PTS-verdien «{current}» beholdes (manuell oppdatering {time}, {user})."
    ),
    warnings_rules.CHANGED_BY_IMPORT: (
        "{label}: PTS har «{current}» (import {time}, {user}), fila har «{value}»."
    ),
    warnings_rules.CHANGED_BY_HAND: (
        "{label}: PTS har «{current}» (manuell oppdatering {time}, {user}), fila har «{value}»."
    ),
}


def and_list(items: list[str]) -> str:
    """«a, b og c»."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " og " + items[-1]


def _counted(count: int, one: str, many: str) -> tuple[int, str]:
    return count, one if count == 1 else many


def changed_jobs(count: int) -> tuple[int, str]:
    """The summary's number and label: (3, «endrede jobber»), (1, «endret jobb»)."""
    return _counted(count, "endret jobb", "endrede jobber")


def closed_jobs(count: int) -> tuple[int, str]:
    return _counted(count, "lukket jobb", "lukkede jobber")


def unchanged_jobs(count: int) -> tuple[int, str]:
    return _counted(count, "uendret jobb", "uendrede jobber")


def rejected_rows(count: int) -> tuple[int, str]:
    return _counted(count, "avvist rad", "avviste rader")


def warnings(count: int) -> tuple[int, str]:
    return _counted(count, "advarsel", "advarsler")


FILE_PROBLEMS = {
    NOT_XLSX: "Fila er ikke en Excel-fil (.xlsx).",
    UNREADABLE: "Fila kan ikke leses som en Excel-fil.",
    TOO_BIG: "Fila er større enn {limit_mb} MB.",
    TOO_BIG_UNCOMPRESSED: "Fila er større enn {limit_mb} MB når den pakkes ut.",
    MACRO: "Fila inneholder makroer.",
    TOO_MANY_ROWS: "Fila har mer enn {limit} jobbrader.",
    MISSING_SHEET: "Arket «{sheet}» mangler.",
    MISSING_COLUMN: "Kolonnen «{column}» mangler.",
    NO_JOB_ROWS: "Fila har ingen jobbrader.",
    MISSING_EXPORT_ID: "Eksport-ID mangler.",
    DIFFERING_EXPORT_IDS: "Fila har flere eksport-ID-er: {export_ids}.",
    UNKNOWN_EXPORT_ID: "Eksport-ID «{export_id}» er ikke laget av PTS.",
    EXPORT_ALREADY_APPROVED: "Eksport {export_id} har allerede en godkjent import.",
}


def job_row_count(count: int) -> str:
    return "1 jobbrad" if count == 1 else f"{count} jobbrader"


def file_problem(problem: FileProblem) -> str:
    """«F2: Kolonnen «Sveiset» mangler.»: the rule ID, then the text with its values."""
    values = dict(problem.values)
    if "export_ids" in values:
        values["export_ids"] = _listed(values["export_ids"])
    return f"{problem.rule}: " + FILE_PROBLEMS[problem.code].format(**values)


def _listed(values) -> str:
    """«a», «b» og «c»."""
    quoted = [f"«{value}»" for value in values]
    return quoted[0] if len(quoted) == 1 else ", ".join(quoted[:-1]) + " og " + quoted[-1]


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
    "Databasen, leverandørfilene og de opplastede filene er slettet, så ingen brukbar database "
    "ble laget. "
    "Stopp appen og kjør «uv run pts-reset» på nytt."
)


def delivery_error(code: str, spec) -> str:
    return FUTURE_DATE_ERROR if code == FUTURE_DATE else field_error(code, spec)


def field_error(code: str, spec: Field) -> str:
    """The Norwegian field error for `code` on the registry field `spec`."""
    return FIELD_ERRORS[code].format(label=spec.label, max_length=spec.max_length)


# Approval (Story 4.2)
APPROVE_BUTTON = "Godkjenn import"
APPROVE_QUESTION = "Godkjenne importen?"
APPROVE_CONFIRM = "Ja, godkjenn"
APPROVE_EFFECT = "{jobs} endres. {rows} importeres ikke."
APPROVED_TITLE = "Importen er godkjent"
APPROVED_STATUS = (
    "«{file_name}» fra {supplier} er godkjent. {jobs} ble endret. {rows} ble ikke importert."
)
BACK_TO_IMPORTER = "Til Importer"
APPROVAL_CHANGED = (
    "Importen ble ikke godkjent fordi dataene i PTS er endret siden du så visningen. "
    "Ingenting er lagret. Se over visningen og godkjenn på nytt."
)
APPROVAL_REFUSED = "Importen ble ikke godkjent. Ingenting er lagret."
APPROVAL_FAILED = "Godkjenningen mislyktes. Ingenting er lagret. Prøv igjen."


def rows_text(count: int) -> str:
    return "1 rad" if count == 1 else f"{count} rader"


NEEDS_SCRIPT = "Godkjenning og avvisning krever at JavaScript er slått på."

# Rejection (Story 4.3)
REJECT_BUTTON = "Avvis import"
REJECT_QUESTION = "Avvise importen?"
REJECT_EFFECT = "Ingen jobber endres. Importen kan ikke godkjennes etterpå."
REJECT_CONFIRM = "Ja, avvis"
REJECTED_TITLE = "Importen er avvist"
REJECTED_STATUS = "«{file_name}» fra {supplier} er avvist. Ingenting er endret i PTS."
REJECTION_FAILED = "Avvisningen mislyktes. Ingenting er lagret. Prøv igjen."

# Import log (Story 4.4)
LOG_TITLE = "Importlogg"
LOG_ENTRY_TITLE = "Avgjort import"
NO_LOG_ENTRIES = "Ingen importer er avgjort ennå."
LOG_COLUMNS = (
    "Avgjort",
    "Fil",
    "Eksport-ID",
    "Leverandør",
    "Bruker",
    "Resultat",
    "Endrede jobber",
    "Avviste rader",
    "Advarsler",
)
RESULT_LABELS = {"approved": "Godkjent", "rejected": "Avvist"}
RESULT_LABEL = "Resultat"
USER_LABEL = "Bruker"
DECIDED_AT_LABEL = "Avgjort"
REVISIONS_TITLE = "Rapportert revisjon"
REVISION_COLUMNS = ("Rad", "Jobb", "I fila", "I PTS da importen ble avgjort")
SEE_LOG_ENTRY = "Se importen i loggen"
LOG_REJECTED_NOTE = "Importen ble avvist. Visningen viser hva en godkjenning ville ha endret."

# Job list (Story 5.1)
NO_JOBS = "Ingen jobber ennå."
NO_MATCHING_JOBS = "Ingen jobber passer filteret."
CLEAR_FILTER = "Nullstill"
APPLY_FILTER = "Filtrer"
NEW_JOB = "Ny jobb"
ALL_CHOICES = "Alle"
NO_AREA = "Uten område"
AREA_FILTER = "Område"
ROOM_FILTER = "Rom"
SUPPLIER_FILTER = "Leverandør"
GROUP_HEADING = "{area} · Rom {room} ({jobs})"

# Flags (FR-24)
FLAGS_LABEL = "Flagg"
FLAG_LABELS = {
    "stopped": "Stoppet",
    "ready_for_inspection": "Klar for kontroll",
    "delayed": "Forsinket",
    "new_revision": "Ny revisjon – send oppdatert fil til leverandøren",
    "revision_mismatch": "Revisjonsavvik",
}
STOPPED_WITH_REASON = "Stoppet: {reason}"

# Edit a job (FR-2)
EDIT_BUTTON = "Rediger"
EDIT_TITLE = "Rediger {job_id}"
JOB_UPDATED = "Jobben er oppdatert."
SAVE_CHANGES = "Lagre endringer"
SAVE_JOB = "Lagre jobb"
NOT_SAVED_FIELDS = "Jobben ble ikke lagret. Rett feltene som er merket."

# Delivery (FR-29a)
DELIVER_BUTTON = "Registrer levert"
DELIVER_QUESTION = "Registrere {job_id} som levert?"
DELIVER_DATE_LABEL = "Levert dato"
DELIVER_CONFIRM = "Ja, registrer"
DELIVER_MISSING = "Disse stadiene mangler dato: {stages}."
DELIVERED_STATUS = "Jobb {job_id} er registrert som levert."
DELIVERED_SHOWN = "Levert {date}"
NOT_DELIVERED = "Leveringen ble ikke lagret. {error}"
ALREADY_CLOSED = "Jobben er allerede lukket. Ingenting er lagret."
FUTURE_DATE_ERROR = "Levert dato kan ikke være frem i tid."
CLOSED_TITLE = "Lukkede jobber"
CLOSED_NOTE = "Jobben er lukket. Endringene i fila tas ikke inn."

# Action filters (FR-25)
ACTION_FILTER = "Flagg"
ACTION_LABELS = {
    "stopped": "Stoppet",
    "ready": "Klar for kontroll",
    "delayed": "Forsinket",
    "revision": "Ny revisjon / avvik",
}
SHOW_CLOSED = "Vis lukkede jobber"
NO_OPEN_JOBS_LISTED = "Ingen åpne jobber. Kryss av «Vis lukkede jobber» for å se de lukkede."
SEARCH_LABEL = "Søk i Jobb-ID, tegning, rom og kommentar"

# Overview (FR-33)
OVERVIEW_TITLE = "Oversikt"
RING_LABELS = ("Sveiset", "Overflatebehandlet", "Levert")
OF_TOTAL = "{count} av {total}"
STAGE_PROGRESS_TITLE = "Fremdrift per stadium"
ROOM_PROGRESS_TITLE = "Fremdrift per rom"
ROOM_NAME = "Rom {room}"
ACTIONS_TITLE = "Trenger handling"
PENDING_CARD = "Importer som venter"
CARD_NEXT = {
    "ready": "Se jobbene som kan kontrolleres",
    "stopped": "Se årsakene",
    "delayed": "Se de forsinkede jobbene",
    "revision": "Send oppdatert fil eller følg opp avviket",
    "pending": "Gå til Importer",
}
BACK_TO_OVERVIEW = "Til Oversikt"
DATES_OF_TOTAL = "{count} av {total} datoer"

# Suppliers (FR-4)
NEW_SUPPLIER_TITLE = "Ny leverandør"
SUPPLIER_NAME_LABEL = "Navn"
ADD_SUPPLIER = "Legg til leverandør"
RENAME_SUPPLIER = "Endre navn"
RENAME_SUPPLIER_FOR = "Endre navn på {supplier}"
RENAME_SUPPLIER_TITLE = "Endre navn på {supplier}"
SUPPLIER_CREATED = "Leverandøren er lagt til."
SUPPLIER_RENAMED = "Navnet er endret."
SUPPLIER_NOT_SAVED = "Leverandøren ble ikke lagret."
SUPPLIER_NAME_ERRORS = {
    "required": "Navn må fylles ut.",
    "too_long": "Navnet kan ha høyst 100 tegn.",
    "bad_characters": "Navnet har tegn som ikke kan brukes. Skriv det på én linje.",
    "duplicate": "Det finnes allerede en leverandør med dette navnet.",
}

# Display settings (FR-32)
DISPLAY_TITLE = "Visningsvalg"
THEME_LABEL = "Tema"
THEMES = {"light": "Lyst", "dark": "Mørkt"}
TEXT_SIZE_LABEL = "Tekststørrelse"
TEXT_SIZES = {"small": "Liten", "normal": "Normal", "large": "Stor"}
DISPLAY_SAVED = "Visningsvalget er lagret."

# Progress report (FR-35)
REPORT_TITLE = "Rapport"
REPORT_DATE = "Rapportdato: {date}"
REPORT_LIMITS = "Utvalg: {limits}"
REPORT_ALL_JOBS = "alle jobber"
SHOW_REPORT = "Vis rapport"
PRINT_REPORT = "Skriv ut"
FIGURES_TITLE = "Hovedtall"
AREA_TABLE_TITLE = "Per område"
ROOM_TABLE_TITLE = "Per rom"
FIGURE_COLUMNS = ("Tall", "Antall", "Andel")
REPORT_COLUMNS = ("Jobber", "Levert", "Fremdrift")
NO_REPORT_JOBS = "Ingen jobber i utvalget."

# Close and reopen by hand (FR-29b)
CLOSE_BUTTON = "Lukk jobb"
CLOSE_QUESTION = "Lukke {job_id} uten levering?"
CLOSE_EFFECT = "Jobben tas ut av leverandørfiler og fremdrift. Den kan gjenåpnes senere."
CLOSE_CONFIRM = "Ja, lukk jobben"
REOPEN_BUTTON = "Gjenåpne jobb"
REOPEN_QUESTION = "Gjenåpne {job_id}?"
REOPEN_EFFECT = "Stadiedatoene beholdes."
REOPEN_EFFECT_DELIVERED = "Stadiedatoene beholdes. Levert dato fjernes."
REOPEN_CONFIRM = "Ja, gjenåpne jobben"
JOB_CLOSED_STATUS = "Jobb {job_id} er lukket."
JOB_REOPENED_STATUS = "Jobb {job_id} er gjenåpnet."
NOT_CLOSED = "Jobben ble ikke lukket. Den er allerede lukket."
NOT_REOPENED = "Jobben ble ikke gjenåpnet. Den er allerede åpen."
CLOSED_SHOWN = "Lukket"
CLOSED_BY_HAND = "Lukket uten levering"
STATUS_LABEL = "Status"

# Job package (FR-31)
PACKAGE_TITLE = "Importer jobbpakke"
PACKAGE_SUPPLIER_LABEL = "Leverandør"
PACKAGE_CHOOSE_SUPPLIER = "Velg leverandør"
PACKAGE_FILE_LABEL = "Jobbpakke (.xlsx)"
PACKAGE_PREVIEW_BUTTON = "Forhåndsvis"
PACKAGE_NO_SUPPLIER = "Velg en leverandør."
PACKAGE_REJECTED = "Fila «{file_name}» ble ikke lest."
PACKAGE_SUMMARY = "{file_name} · {supplier}: {jobs} kan opprettes, {skipped} hoppes over."
PACKAGE_CREATE_TITLE = "Jobber som opprettes"
PACKAGE_SKIPPED_TITLE = "Rader som hoppes over"
PACKAGE_ROW = "Rad"
PACKAGE_WARNING_COLUMN = "Merknad"
PACKAGE_EXISTS = "Tegningsnummeret finnes fra før i PTS."
PACKAGE_REPEATED = "Samme tegningsnummer står også på rad {rows}."
PACKAGE_NOTHING_YET = "Ingenting er opprettet ennå."
PACKAGE_NO_ROWS = "Ingen rader kan opprettes."
PACKAGE_TEMPLATE_HINT = (
    "Fila må ha arket «Jobbpakke» med kolonnene Rom, Område, Tegningsnummer, Revisjon og Frist."
)
PACKAGE_FORMULA = "{label} inneholder en formel. Skriv inn verdien, eller lim den inn som verdi."
PACKAGE_CELL_VALUE = "{reason} Fila har «{value}»."
PACKAGE_CREATE_BUTTON = "Opprett {jobs}"
PACKAGE_CREATED = "{jobs} er opprettet. {skipped} ble hoppet over."
PACKAGE_SEE_JOBS = "Til Jobber"
PACKAGE_NOT_CREATED = "Ingen jobber ble opprettet. Last opp fila på nytt."
PACKAGE_CHANGED_MESSAGE = (
    "Denne forhåndsvisningen kan ikke brukes, fordi PTS er endret siden den ble laget. Se i "
    "Jobber om de allerede er opprettet, eller last opp fila på nytt."
)

# Manual update (FR-28)
UPDATE_BUTTON = "Manuell oppdatering"
UPDATE_TITLE = "Manuell oppdatering · {job_id} · {drawing_number}"
UPDATE_SAVE = "Lagre oppdateringen"
UPDATE_REFUSED_MESSAGE = "Oppdateringen ble ikke lagret."
UPDATE_CHANGED = (
    "Oppdateringen ble ikke lagret, fordi jobben er endret siden du åpnet skjemaet. "
    "Skjemaet viser verdiene slik de er nå."
)
UPDATE_CLOSED = "Jobben er lukket og kan ikke oppdateres."
UPDATE_SAVED = "Jobben er oppdatert: {fields}."
UPDATE_NOTHING = "Ingenting var endret."
NOT_CHOSEN = "Ikke valgt"
UPDATE_REASON_IGNORED = "Årsak til stopp ble ikke lagret, fordi Stoppet er Nei."

# Extension warnings (FR-14b)
CONFLICTS_BLOCK = (
    "Importen har felt som er endret både i PTS og i fila. Den kan ikke godkjennes før "
    "hvert av dem er avgjort."
)
STAGE_WARNINGS_HEADING = "Stadiene er ikke i rekkefølge:"

# Conflict fields (FR-15b)
CONFLICTS_TITLE = "Konflikter"
CONFLICTS_NOTE = "Disse feltene er endret både i PTS og i fila. Velg hva som skal gjelde."
CONFLICT_STOP_LABEL = "Stoppet, årsak til stopp og kommentar"
CONFLICT_VALUES = "{label}: i PTS «{current}», i fila «{file}»."
USE_FILE_VALUE = "Bruk verdien fra fila"
KEEP_PTS_VALUE = "Behold verdien i PTS"
CHOSEN_USE_FILE = "Valgt: verdien fra fila."
CHOSEN_KEEP = "Valgt: verdien i PTS."
NOT_DECIDED = "Ikke avgjort."
SAVE_CHOICES = "Lagre valgene"
CHOICES_SAVED = "Valgene er lagret."
CHOICES_STALE = "PTS-verdier er endret siden du så dem. Velg på nytt for feltene uten valg."
APPROVE_REMAINING = "{button} ({count} igjen å avgjøre)"


def unresolved_conflicts(count: int) -> tuple[int, str]:
    return _counted(count, "uavklart konflikt", "uavklarte konflikter")


CHOICES_UNSAVED = "Valgene er endret. Trykk «Lagre valgene» før du godkjenner."

# Several pending imports (FR-19)
WHOLE_FILE = "Hele fila"
UNRESOLVED_COLUMN = "Uavklarte konflikter"
ONLY_REJECT = "Kan bare avvises"
