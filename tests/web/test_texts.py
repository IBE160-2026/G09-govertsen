"""AD-8: every stored choice value and every history source has a Norwegian label."""

from pts.domain.fields import FIELDS, FieldType
from pts.domain.history import SOURCES
from pts.web.texts import CHOICE_LABELS, HISTORY_SOURCES


def test_ad8_every_choice_value_has_a_label():
    choice_fields = [spec for spec in FIELDS if spec.type is FieldType.CHOICE]
    assert choice_fields
    for spec in choice_fields:
        assert set(CHOICE_LABELS[spec.key]) == set(spec.choices), spec.key
        assert all(CHOICE_LABELS[spec.key].values())


def test_ad8_every_history_source_has_a_label():
    assert set(HISTORY_SOURCES) == set(SOURCES)
    assert all(HISTORY_SOURCES.values())
