import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))

from run import misses, passed  # noqa: E402

CASES = [
    {"id": "1", "input": "a", "expected": "A"},
    {"id": "2", "input": "b", "expected": "x"},
]


def test_a_wrong_answer_is_a_miss():
    assert misses(CASES, str.upper) == ["2"]


def test_the_threshold_decides():
    assert passed(total=2, missed=1, threshold=0.5)
    assert not passed(total=2, missed=1, threshold=0.6)


def test_an_eval_without_cases_fails():
    assert not passed(total=0, missed=0)
