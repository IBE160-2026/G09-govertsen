"""AD-8: every stored choice value, history source and field error has a Norwegian text."""

from pts.domain.fields import (
    CHOICE_LABELS,
    CONTROL_CHARACTER,
    DATE_OUT_OF_RANGE,
    FIELDS,
    FIELDS_BY_KEY,
    INVISIBLE_CHARACTER,
    TOO_LONG,
    FieldType,
)
from pts.domain.history import SOURCES
from pts.domain.jobs import INVALID_DATE, INVALID_VALUE, REQUIRED, UNKNOWN_SUPPLIER
from pts.web.texts import FIELD_ERRORS, HISTORY_SOURCES, field_error


def test_ad8_every_choice_value_has_a_label():
    choice_fields = [spec for spec in FIELDS if spec.type is FieldType.CHOICE]
    assert choice_fields
    for spec in choice_fields:
        assert set(CHOICE_LABELS[spec.key]) == set(spec.choices), spec.key
        assert all(CHOICE_LABELS[spec.key].values())


def test_ad8_every_history_source_has_a_label():
    assert set(HISTORY_SOURCES) == set(SOURCES)
    assert all(HISTORY_SOURCES.values())


def test_ad8_every_field_error_code_has_a_text():
    assert set(FIELD_ERRORS) == {
        REQUIRED,
        INVALID_DATE,
        UNKNOWN_SUPPLIER,
        INVALID_VALUE,
        DATE_OUT_OF_RANGE,
        TOO_LONG,
        CONTROL_CHARACTER,
        INVISIBLE_CHARACTER,
    }


def test_field_errors_name_the_field_and_its_limit():
    assert field_error(TOO_LONG, FIELDS_BY_KEY["revision"]) == "Revisjon kan ha høyst 10 tegn."
    assert (
        field_error(DATE_OUT_OF_RANGE, FIELDS_BY_KEY["due_date"])
        == "Datoen må være mellom 01.01.2000 og 31.12.2099."
    )
    assert field_error(CONTROL_CHARACTER, FIELDS_BY_KEY["room"]).startswith("Rom inneholder")


def test_ad8_every_file_check_code_has_a_text_with_the_rule_id():
    from pts.domain import file_checks
    from pts.domain.file_checks import F2, MISSING_COLUMN, FileProblem
    from pts.web.texts import FILE_PROBLEMS, file_problem

    codes = {
        value
        for name, value in vars(file_checks).items()
        if name.isupper() and isinstance(value, str) and not name.startswith("F")
    }
    assert set(FILE_PROBLEMS) == codes
    assert file_problem(FileProblem(F2, MISSING_COLUMN, {"column": "Sveiset"})) == (
        "F2: Kolonnen «Sveiset» mangler."
    )
