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

from pts.domain.cells import RawCell, raw_from_text, raw_to_text
from pts.domain.comparison import (
    Conflict,
    ConflictValue,
    ImportEvaluation,
    Match,
    RowEvaluation,
    Write,
)
from pts.domain.fields import FIELDS_BY_KEY, canonical_from_text, canonical_to_text
from pts.domain.row_rules import RuleResult

SNAPSHOT_VERSION = 1


def fingerprint(evaluation: ImportEvaluation) -> str:
    """A hash that changes when anything the planner was shown would change."""
    rows = [_row(row) for row in evaluation.rows]
    if evaluation.missing:
        rows.append({"missing": list(evaluation.missing)})
    if evaluation.file_warnings:
        rows.append({"file_warnings": [_result(r) for r in evaluation.file_warnings]})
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
        "missing": list(evaluation.missing),
        "file_warnings": [_result(r) for r in evaluation.file_warnings],
        "rows": [
            {**_row(row), "labels": dict(labels.get(row.job_id or "", {}))}
            for row in evaluation.rows
        ],
    }


def _row(row: RowEvaluation) -> dict[str, object]:
    kept = _row_values(row)
    if row.conflicts:
        kept["conflicts"] = [
            {
                "key": conflict.key,
                "fields": [
                    {
                        "field": value.field,
                        "current": canonical_to_text(value.current),
                        "file": canonical_to_text(value.file),
                    }
                    for value in conflict.fields
                ],
                "seen": conflict.seen,
                "use_file": conflict.use_file,
            }
            for conflict in row.conflicts
        ]
    return kept


def _row_values(row: RowEvaluation) -> dict[str, object]:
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
        "revision_cell": _plain(row.revision_cell),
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
        return {"decimal": str(value)}
    if isinstance(value, tuple):
        return list(value)
    return value


def evaluation_from_snapshot(kept: Mapping[str, object]) -> ImportEvaluation:
    """The stored rows as an evaluation again, so a decided import is shown by the same
    code as a pending one (AD-3). The field comparisons are not stored: the change view
    does not use them."""
    rows = tuple(_row_from(row) for row in kept["rows"])
    file_warnings = tuple(_result_from(r) for r in kept.get("file_warnings", ()))
    return ImportEvaluation(rows, tuple(kept.get("missing", ())), file_warnings)


def _row_from(row: Mapping) -> RowEvaluation:
    return RowEvaluation(
        row_number=row["row_number"],
        job_id=row["job_id"],
        match=Match(row["match"]),
        writes=tuple(
            Write(
                write["field"],
                _canonical(write["field"], write["old"]),
                _canonical(write["field"], write["new"]),
            )
            for write in row["writes"]
        ),
        rejections=tuple(_result_from(result) for result in row["rejections"]),
        warnings=tuple(_result_from(result) for result in row["warnings"]),
        ignored_stop_reason=row["ignored_stop_reason"],
        closed=row["closed"],
        reported_revision=row["reported_revision"],
        revision_cell=_from_plain(row.get("revision_cell")),
        conflicts=tuple(_conflict_from(item) for item in row.get("conflicts", ())),
    )


def _conflict_from(item: Mapping) -> Conflict:
    values = tuple(
        ConflictValue(
            value["field"],
            _canonical(value["field"], value["current"]),
            _canonical(value["field"], value["file"]),
        )
        for value in item["fields"]
    )
    return Conflict(item["key"], values, item["seen"], item["use_file"])


def _canonical(key: str, text: str | None) -> object:
    return canonical_from_text(FIELDS_BY_KEY[key].type, text)


def _result_from(result: Mapping) -> RuleResult:
    values = {key: _from_plain(value) for key, value in result["values"].items()}
    return RuleResult(result["rule"], result["code"], values)


def _from_plain(value: object) -> object:
    if isinstance(value, dict):
        if "kind" in value:
            return raw_from_text(value["kind"], value["value"])
        if "date" in value:
            return date.fromisoformat(value["date"])
        return Decimal(value["decimal"])
    if isinstance(value, list):
        return tuple(value)
    return value
