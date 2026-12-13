"""Story 6.6 (NFR-7): every Core rule has a test that names it."""

import re
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
NAMES = [
    name
    for path in TESTS.rglob("test_*.py")
    if path != Path(__file__).resolve()
    for name in re.findall(r"^def (test_\w+)", path.read_text(encoding="utf-8"), re.MULTILINE)
]
CORE_RULES = "f1 f2 f3 f4 f5 r1 r2 r5 r6 r7 r8 r9 w8 w10 w11 fr17 fr18 fr24_scenario".split()


@pytest.mark.parametrize("rule", CORE_RULES)
def test_every_core_rule_has_a_test_naming_it(rule):
    assert [name for name in NAMES if re.search(rf"_{rule}(_|$)", name)], rule
