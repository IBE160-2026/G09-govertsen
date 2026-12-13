"""AD-3: a change view rebuilt from a snapshot equals the one it was taken from."""

import json
from datetime import date
from decimal import Decimal

from pts.domain.approval import evaluation_from_snapshot, snapshot
from pts.domain.cells import CellKind, RawCell
from pts.domain.change_view import build_change_view
from pts.domain.comparison import ImportEvaluation, Match, RowEvaluation, Write
from pts.domain.row_rules import RuleResult


def test_ad3_every_kind_of_value_survives_the_snapshot():
    evaluation = ImportEvaluation(
        (
            RowEvaluation(
                2,
                "PTS-0001",
                Match.MATCHED,
                writes=(
                    Write("inspected", None, date(2026, 11, 23)),
                    Write("weight", Decimal("1.5"), Decimal("64.5")),
                    Write("stopped", True, False),
                    Write("stop_reason", "drawing_error", None),
                    Write("comment", None, "=1+1"),
                ),
                warnings=(
                    RuleResult(
                        "W10",
                        "locked_changed",
                        {
                            "field": "weight",
                            "exported": Decimal("2"),
                            "value": RawCell(CellKind.NUMBER, Decimal("3")),
                        },
                    ),
                    RuleResult("W11", "delayed", {"due": date(2026, 12, 18)}),
                ),
                ignored_stop_reason=True,
                reported_revision="B",
            ),
            RowEvaluation(
                3,
                None,
                Match.UNKNOWN_JOB,
                rejections=(RuleResult("R7", "duplicate_job_id", {"rows": (3, 4)}),),
            ),
        )
    )
    kept = json.loads(json.dumps(snapshot(evaluation, {}, {})))
    rebuilt = evaluation_from_snapshot(kept)
    assert rebuilt == evaluation
    assert build_change_view(rebuilt) == build_change_view(evaluation)
