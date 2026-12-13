"""FR-3, FR-24, AD-7: registering a revision and the revision mismatch flag rule."""

import pytest

from pts.domain.fields import CONTROL_CHARACTER, INVALID, INVISIBLE_CHARACTER, TOO_LONG
from pts.domain.jobs import INVALID_VALUE, REQUIRED
from pts.domain.revisions import (
    FlagDecision,
    RevisionEvent,
    apply_flag_decision,
    mismatch_flag_decision,
    new_revision_mark_decision,
    register_revision,
    same_revision,
)


def test_fr3_new_revision_is_a_change_that_clears_the_mismatch_flag():
    result = register_revision("B", "C")
    assert result.ok
    assert result.changed
    assert result.revision == "C"
    assert result.mark is FlagDecision.SET
    assert result.mismatch_flag is FlagDecision.CLEARED


def test_fr3_new_revision_is_trimmed():
    result = register_revision("B", "  C  ")
    assert (result.changed, result.revision) == (True, "C")


@pytest.mark.parametrize("raw", ["B", " B ", "\tB\n"])
def test_fr3_same_revision_changes_nothing(raw):
    result = register_revision("B", raw)
    assert result.ok
    assert not result.changed
    assert result.revision == "B"
    assert result.mark is FlagDecision.LEFT
    assert result.mismatch_flag is FlagDecision.LEFT


def test_fr3_revisions_differ_by_case():
    result = register_revision("B", "b")
    assert (result.changed, result.revision) == (True, "b")


@pytest.mark.parametrize("raw", ["", "   ", None])
def test_fr3_empty_revision_is_required(raw):
    result = register_revision("B", raw)
    assert not result.ok
    assert result.error == REQUIRED
    assert not result.changed


@pytest.mark.parametrize("raw", [3, INVALID, ["C"]])
def test_ad6_non_text_revision_is_invalid_not_empty(raw):
    result = register_revision("B", raw)
    assert result.error == INVALID_VALUE
    assert not result.changed


def test_w8_same_revision_compares_exactly_after_trimming():
    assert same_revision("B", " B ")
    assert not same_revision("B", "b")
    assert not same_revision("B", "C")


def test_fr24_registering_a_new_revision_clears_the_flag():
    decision = mismatch_flag_decision(RevisionEvent.NEW_REVISION_REGISTERED)
    assert decision is FlagDecision.CLEARED
    assert apply_flag_decision(decision, True) is False
    assert apply_flag_decision(decision, False) is False


def test_fr10_new_revision_sets_the_mark_and_a_supplier_file_clears_it():
    registered = new_revision_mark_decision(RevisionEvent.NEW_REVISION_REGISTERED)
    exported = new_revision_mark_decision(RevisionEvent.EXPORTED)
    assert (registered, exported) == (FlagDecision.SET, FlagDecision.CLEARED)
    assert register_revision("B", "C").mark is registered


def test_fr24_a_supplier_file_leaves_the_mismatch_flag():
    assert mismatch_flag_decision(RevisionEvent.EXPORTED) is FlagDecision.LEFT


@pytest.mark.parametrize("event", list(RevisionEvent))
def test_ad7_every_event_has_a_decision_for_both_marks(event):
    assert new_revision_mark_decision(event) in FlagDecision
    assert mismatch_flag_decision(event) in FlagDecision


@pytest.mark.parametrize("flag", [True, False])
def test_ad7_flag_decisions_apply_to_the_stored_flag(flag):
    assert apply_flag_decision(FlagDecision.SET, flag) is True
    assert apply_flag_decision(FlagDecision.CLEARED, flag) is False
    assert apply_flag_decision(FlagDecision.LEFT, flag) is flag


@pytest.mark.parametrize(
    ("raw", "error"),
    [
        ("C\u200b", INVISIBLE_CHARACTER),
        ("\u200bB", INVISIBLE_CHARACTER),
        ("C\u034f", INVISIBLE_CHARACTER),
        ("C\ufe0f", INVISIBLE_CHARACTER),
        ("C\u3164", INVISIBLE_CHARACTER),
        ("C\u2800", INVISIBLE_CHARACTER),
        ("C\x0bD", CONTROL_CHARACTER),
        ("X" * 11, TOO_LONG),
    ],
)
def test_revision_input_rules_refuse_and_change_nothing(raw, error):
    result = register_revision("B", raw)
    assert result.error == error
    assert (result.changed, result.mark, result.mismatch_flag) == (
        False,
        FlagDecision.LEFT,
        FlagDecision.LEFT,
    )


def test_revision_of_ten_characters_is_accepted():
    assert register_revision("B", "X" * 10).changed


def test_only_invisible_revision_is_required():
    assert register_revision("B", "\u200b ").error == REQUIRED


def test_revisions_are_compared_and_stored_after_nfc():
    composed, decomposed = "\u00c5", "A\u030a"
    assert same_revision(composed, decomposed)
    assert not register_revision(composed, decomposed).changed
    result = register_revision("B", decomposed)
    assert (result.changed, result.revision) == (True, composed)
