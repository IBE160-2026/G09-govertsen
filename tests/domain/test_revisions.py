"""FR-3, FR-24, AD-7: registering a revision and the revision mismatch flag rule."""

import pytest

from pts.domain.fields import INVALID
from pts.domain.jobs import INVALID_VALUE, REQUIRED
from pts.domain.revisions import (
    FlagDecision,
    RevisionEvent,
    apply_flag_decision,
    mismatch_flag_decision,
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


@pytest.mark.parametrize("flag", [True, False])
def test_ad7_flag_decisions_apply_to_the_stored_flag(flag):
    assert apply_flag_decision(FlagDecision.SET, flag) is True
    assert apply_flag_decision(FlagDecision.CLEARED, flag) is False
    assert apply_flag_decision(FlagDecision.LEFT, flag) is flag
