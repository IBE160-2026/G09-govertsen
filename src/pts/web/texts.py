"""Norwegian texts for result codes: the one catalogue (AD-8)."""

from pts.domain.jobs import INVALID_DATE, INVALID_VALUE, REQUIRED, UNKNOWN_SUPPLIER

FIELD_ERRORS = {
    REQUIRED: "{label} må fylles ut.",
    INVALID_DATE: "{label} må være en gyldig dato, for eksempel 27.11.2026.",
    UNKNOWN_SUPPLIER: "Velg en leverandør fra listen.",
    INVALID_VALUE: "{label} har en ugyldig verdi.",
}

DATE_HINT = "dd.mm.åååå"


def field_error(code: str, label: str) -> str:
    return FIELD_ERRORS[code].format(label=label)
