"""What an approval rests on and what it keeps (PRD FR-18, FR-21; AD-3, AD-4). Pure.

The fingerprint covers everything of an evaluation that the change view shows and that
depends on current data. The snapshot is the evaluation as plain JSON values, with the job
labels, so a decided import can be shown later without any current data.
"""

import hashlib
import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal

from pts.domain.cells import RawCell, raw_to_text
from pts.domain.comparison import ImportEvaluation, RowEvaluation
from pts.domain.fields import canonical_to_text
from pts.domain.row_rules import RuleResult

SNAPSHOT_VERSION = 1


def fingerprint(evaluation: ImportEvaluation) -> str:
    """A hash that changes when anything the planner was shown would change."""
    rows = [_row(row) for row in evaluation.rows]
    text = json.dumps(rows, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def snapshot(
    evaluation: ImportEvaluation,
    labels: Mapping[str, Mapping[str, str]],
    counts: Mapping[str, int],
) -> dict[str, object]:
    """The evaluation as JSON values. `labels` maps a Job ID to the job's labels; `counts`
    are the change view's summary."""
    return {
        "version": SNAPSHOT_VERSION,
        "counts": dict(counts),
        "rows": [
            {**_row(row), "labels": dict(labels.get(row.job_id or "", {}))}
            for row in evaluation.rows
        ],
    }


def _row(row: RowEvaluation) -> dict[str, object]:
    return {
        "row_number": row.row_number,
        "job_id": row.job_id,
        "match": row.match.value,
        "writes": [
            {
                "field": write.field,
                "old": canonical_to_text(write.old),
                "new": canonical_to_text(write.new),
            }
            for write in row.writes
        ],
        "rejections": [_result(result) for result in row.rejections],
        "warnings": [_result(result) for result in row.warnings],
        "ignored_stop_reason": row.ignored_stop_reason,
        "closed": row.closed,
        "reported_revision": row.reported_revision,
    }


def _result(result: RuleResult) -> dict[str, object]:
    values = {key: _plain(value) for key, value in result.values.items()}
    return {"rule": result.rule, "code": result.code, "values": values}


def _plain(value: object) -> object:
    """A rule value as JSON: a raw cell keeps its kind, so it can be rebuilt."""
    if isinstance(value, RawCell):
        return {"kind": value.kind.value, "value": raw_to_text(value)}
    if isinstance(value, date):
        return {"date": value.isoformat()}
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple):
        return list(value)
    return value
