"""Revision rules (PRD FR-3, FR-24, W8). Pure; the stored marks are decided here (AD-7)."""

import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from pts.domain.fields import FIELDS_BY_KEY, INVALID, normalize_text, text_error
from pts.domain.jobs import INVALID_VALUE, REQUIRED


def same_revision(current: str, other: str) -> bool:
    """Revisions are equal when they match exactly after NFC and trimming; «b» and «B» differ.

    The one comparison for a new revision (FR-3) and for W8 (Epic 3).
    """
    return _canonical(current) == _canonical(other)


def _canonical(revision: str) -> str:
    return unicodedata.normalize("NFC", revision).strip()


class FlagDecision(StrEnum):
    """What happens to the stored revision mismatch flag."""

    SET = "set"
    CLEARED = "cleared"
    LEFT = "left"


class RevisionEvent(StrEnum):
    """Events that change the stored marks outside an approval; see
    `approved_row_flag_decision` for the rows of an approved import."""

    NEW_REVISION_REGISTERED = "new_revision_registered"
    EXPORTED = "exported"  # the job was in a generated supplier file


def new_revision_mark_decision(event: RevisionEvent) -> FlagDecision:
    """The one rule for the new-revision mark (PRD FR-3, FR-10, AD-7).

    Registering a new revision sets the mark; a supplier file holding the job clears it.
    """
    if event is RevisionEvent.NEW_REVISION_REGISTERED:
        return FlagDecision.SET
    if event is RevisionEvent.EXPORTED:
        return FlagDecision.CLEARED
    raise ValueError(f"unknown revision event: {event!r}")


def mismatch_flag_decision(event: RevisionEvent) -> FlagDecision:
    """The one rule for the revision mismatch flag (PRD FR-24, AD-7).

    Registering a new revision clears the flag; the new-revision mark takes over. A
    supplier file leaves it: only an approved import reports a revision.
    """
    if event is RevisionEvent.NEW_REVISION_REGISTERED:
        return FlagDecision.CLEARED
    if event is RevisionEvent.EXPORTED:
        return FlagDecision.LEFT
    raise ValueError(f"unknown revision event: {event!r}")


def approved_row_flag_decision(
    current: str, reported: str | None, rejected: bool, closed: bool
) -> FlagDecision:
    """The mismatch flag for one row of an approved import (FR-24).

    A rejected row, a row of a closed job and a row without a revision leave the flag.
    Otherwise a revision other than the current one sets it and the current one clears it.
    """
    if rejected or closed or reported is None:
        return FlagDecision.LEFT
    return FlagDecision.CLEARED if same_revision(current, reported) else FlagDecision.SET


def apply_flag_decision(decision: FlagDecision, flag: bool) -> bool:
    """The stored flag after `decision`: SET gives True, CLEARED False, LEFT keeps `flag`."""
    if decision is FlagDecision.SET:
        return True
    if decision is FlagDecision.CLEARED:
        return False
    return flag


@dataclass(frozen=True)
class RevisionResult:
    """The outcome of saving a revision. `error` is a field error code, or None.

    When `changed`, the job gets `revision`; the new-revision mark follows `mark` and the
    mismatch flag follows `mismatch_flag`. Otherwise both are LEFT and nothing changes.
    """

    revision: str | None
    changed: bool = False
    mark: FlagDecision = FlagDecision.LEFT
    mismatch_flag: FlagDecision = FlagDecision.LEFT
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def register_revision(current_revision: str, raw_new: object) -> RevisionResult:
    """Decide what saving `raw_new` as the revision of a job does (PRD FR-3)."""
    new = normalize_text(raw_new)
    if new is INVALID:  # not text at all; never treated as empty (AD-6)
        return RevisionResult(None, error=INVALID_VALUE)
    if new is None:
        return RevisionResult(None, error=REQUIRED)
    if error := text_error(FIELDS_BY_KEY["revision"], new):
        return RevisionResult(None, error=error)
    if same_revision(current_revision, new):
        return RevisionResult(current_revision)
    return RevisionResult(
        new,
        changed=True,
        mark=new_revision_mark_decision(RevisionEvent.NEW_REVISION_REGISTERED),
        mismatch_flag=mismatch_flag_decision(RevisionEvent.NEW_REVISION_REGISTERED),
    )
