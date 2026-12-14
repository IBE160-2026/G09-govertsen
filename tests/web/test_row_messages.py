"""NFR-6: the message of every broken row rule, and how a file value is shown in it."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from pts.domain import row_rules, warnings
from pts.domain.cells import EMPTY_CELL, CellKind, RawCell
from pts.domain.row_rules import RuleResult
from pts.web.display import row_problem, show_cell, show_file_text
from pts.web.texts import ROW_PROBLEMS

TEXT = RawCell(CellKind.TEXT, "x")
NUMBER = RawCell(CellKind.NUMBER, Decimal("-1.5"))

# One result per code, with the values the rules give it.
MESSAGES = [
    (
        row_rules.UNKNOWN_STOPPED,
        {"value": TEXT},
        "Stoppet har verdien «x». Bruk Ja, Nei eller tom celle.",
    ),
    (
        row_rules.UNKNOWN_STOP_REASON,
        {"value": TEXT},
        "Årsak til stopp har verdien «x». Tillatte verdier er Tegningsfeil, Mangler materiale, "
        "Ønsker kontroll og Annet.",
    ),
    (row_rules.MISSING_STOP_REASON, {}, "Stoppet er Ja, men årsak til stopp mangler."),
    (row_rules.MISSING_OTHER_COMMENT, {}, "Årsak til stopp er Annet, men kommentaren mangler."),
    (
        row_rules.INVALID_STAGE_DATE,
        {"field": "welded", "value": TEXT},
        "Sveiset har verdien «x», som ikke er en gyldig dato. Bruk dd.mm.åååå, år 2000–2099.",
    ),
    (row_rules.NO_JOB_ID, {}, "Raden har ingen lesbar Jobb-ID."),
    (row_rules.UNKNOWN_JOB, {}, "Jobben finnes ikke i PTS."),
    (
        row_rules.OTHER_SUPPLIER,
        {"supplier": "Leverandør Alfa"},
        "Jobben tilhører ikke Leverandør Alfa.",
    ),
    (row_rules.NOT_IN_EXPORT, {}, "Jobben var ikke med i eksporten som fila kommer fra."),
    (
        row_rules.DUPLICATE_JOB_ID,
        {"rows": (2, 4, 5)},
        "Jobb-ID står på flere rader (rad 2, 4 og 5).",
    ),
    (
        row_rules.WEIGHT_NOT_POSITIVE,
        {"value": NUMBER},
        "Vekt (kg) er -1,5. Den må være større enn 0.",
    ),
    (
        row_rules.WEIGHT_IS_TEXT,
        {"value": TEXT},
        "Vekt (kg) «x» er lagret som tekst. Skriv et tall større enn 0.",
    ),
    (
        row_rules.WEIGHT_NOT_A_NUMBER,
        {"value": RawCell(CellKind.FORMULA, "=1+1")},
        "Vekt (kg) har verdien «=1+1», som ikke er et tall. Skriv et tall større enn 0.",
    ),
    (
        row_rules.COMMENT_TOO_LONG,
        {"length": 1001, "max_length": 1000},
        "Kommentaren har 1001 tegn. Maks er 1000.",
    ),
    (row_rules.COMMENT_CONTROL_CHARACTER, {}, "Kommentaren inneholder ulovlige styretegn."),
    (
        row_rules.COMMENT_NOT_TEXT,
        {"value": RawCell(CellKind.ERROR, "#REF!")},
        "Kommentaren er ikke tekst («#REF!»).",
    ),
    (
        warnings.REVISION_MISMATCH,
        {"value": TEXT, "current": "C"},
        "Fila har revisjon «x», men gjeldende revisjon er «C».",
    ),
    (
        warnings.LOCKED_CHANGED,
        {"field": "due_date", "exported": date(2026, 12, 4), "value": TEXT},
        "Frist er endret fra «04.12.2026» til «x». Den nye verdien tas ikke inn.",
    ),
    (
        warnings.LOCKED_CHANGED,
        {"field": "revision_note", "exported": None, "value": TEXT},
        "Revisjonsmerknad er endret fra «–» til «x». Den nye verdien tas ikke inn.",
    ),
    (
        warnings.DELAYED,
        {"expected": date(2026, 12, 9), "due": date(2026, 11, 27)},
        "Forventet dato levert 09.12.2026 er etter fristen 27.11.2026.",
    ),
]

# W12 to W15, and canonical values as they are shown.
MESSAGES += [
    (
        warnings.STAGE_WITHOUT_EARLIER,
        {"field": "blasted", "earlier": "inspected"},
        "Sandblåst har dato, men Kontrollert mangler.",
    ),
    (
        warnings.STAGE_BEFORE_EARLIER,
        {
            "field": "welded",
            "date": date(2026, 11, 2),
            "earlier": "material",
            "earlier_date": date(2026, 11, 4),
        },
        "Sveiset 02.11.2026 er før Material 04.11.2026.",
    ),
    (
        warnings.STAGE_IN_FUTURE,
        {"field": "welded", "date": date(2026, 12, 1)},
        "Sveiset 01.12.2026 er fram i tid.",
    ),
    (
        warnings.STAGE_REMOVED,
        {"field": "blasted", "current": date(2026, 11, 12)},
        "Sandblåst 12.11.2026 blir fjernet av fila.",
    ),
    (warnings.MISSING_JOB, {}, "Jobben mangler i fila. Den endres ikke."),
    (
        warnings.OUTDATED_FILE,
        {"export_id": "A", "latest_export_id": "B", "supplier": "S"},
        "Fila er fra eksport A, men siste eksport til S er B.",
    ),
    (
        warnings.CHANGED_IN_PTS,
        {"field": "weight", "current": Decimal("5"), "value": Decimal("6")},
        "Vekt (kg): PTS har «5» (endret i PTS etter eksporten), fila har «6».",
    ),
    (
        warnings.KEPT_IN_PTS,
        {"field": "weight", "current": Decimal("5"), "value": None},
        "Vekt (kg): PTS-verdien «5» beholdes (endret i PTS etter eksporten).",
    ),
    (
        warnings.KEPT_AFTER_IMPORT,
        {"field": "weight", "current": Decimal("5"), "value": None, "time": None, "user": "I"},
        "Vekt (kg): PTS-verdien «5» beholdes (import ukjent dato, I).",
    ),
    (
        warnings.KEPT_AFTER_HAND,
        {"field": "stopped", "current": True, "value": True, "time": None, "user": "I"},
        "Stoppet: PTS-verdien «Ja» beholdes (manuell oppdatering ukjent dato, I).",
    ),
    (
        warnings.CHANGED_BY_IMPORT,
        {
            "field": "weight",
            "current": Decimal("64.5"),
            "value": None,
            "time": date(2026, 11, 26),
            "user": "Ingrid",
        },
        "Vekt (kg): PTS har «64,5» (import 26.11.2026, Ingrid), fila har «tom».",
    ),
    (
        warnings.CHANGED_BY_HAND,
        {"field": "stopped", "current": True, "value": False, "time": None, "user": "ukjent"},
        "Stoppet: PTS har «Ja» (manuell oppdatering ukjent dato, ukjent), fila har «Nei».",
    ),
]


@pytest.mark.parametrize(("code", "values", "message"), MESSAGES, ids=[m[0] for m in MESSAGES])
def test_nfr6_message_of_a_rule(code, values, message):
    assert row_problem(RuleResult("R0", code, values)) == message


def test_every_rule_code_has_a_message():
    assert {code for code, _, _ in MESSAGES} == set(ROW_PROBLEMS)


@pytest.mark.parametrize(
    ("cell", "shown"),
    [
        (EMPTY_CELL, "–"),
        (RawCell(CellKind.BOOL, True), "SANN"),
        (RawCell(CellKind.BOOL, False), "USANN"),
        (RawCell(CellKind.NUMBER, Decimal("64.5")), "64,5"),
        (RawCell(CellKind.DATE, date(2026, 11, 24)), "24.11.2026"),
        (RawCell(CellKind.DATE, datetime(2026, 11, 24)), "24.11.2026"),
        (RawCell(CellKind.DATE, datetime(2026, 11, 24, 8, 30)), "24.11.2026 08:30"),
        (RawCell(CellKind.TEXT, "  neste uke "), "neste uke"),
        (RawCell(CellKind.TEXT, "x" * 60), "x" * 60),
        (RawCell(CellKind.TEXT, "x" * 61), "x" * 60 + "…"),
        (RawCell(CellKind.TEXT, "   "), "–"),
        (RawCell(CellKind.TEXT, "Ja\u200b"), "Ja[U+200B]"),
    ],
    ids=lambda value: repr(value)[:40],
)
def test_a_file_value_as_shown_in_a_message(cell, shown):
    assert show_cell(cell) == shown


def test_a_job_id_from_the_file_is_shortened_and_shows_invisible_characters():
    assert show_file_text("PTS-0001\u200b") == "PTS-0001[U+200B]"
    assert show_file_text("P" * 500) == "P" * 60 + "…"
