"""Measure the LLM step against hand-made ground truth. Manual, never part of CI.

uv run --env-file .env python eval/run.py

A person writes ground_truth/cases.csv. A model or this code must not supply an
expected value, or the eval measures the system against itself.
"""

import csv
import hashlib
import io
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from project_name.llm import MODEL, PROMPT_VERSION

GROUND_TRUTH = Path(__file__).parent / "ground_truth" / "cases.csv"
THRESHOLD = 1.0


def predict(text: str) -> str:
    raise NotImplementedError("call the step under test here")


def misses(cases: list[dict], predict: Callable[[str], str]) -> list[str]:
    """Ids of the cases whose answer is not exactly the expected one."""
    return [case["id"] for case in cases if predict(case["input"]) != case["expected"]]


def passed(total: int, missed: int, threshold: float = THRESHOLD) -> bool:
    """An eval without cases has measured nothing, so it fails."""
    return total > 0 and (total - missed) / total >= threshold


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def main() -> int:
    data = GROUND_TRUTH.read_bytes()
    cases = list(csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")))
    missed = misses(cases, predict)
    changes = " with uncommitted changes" if git("status", "--porcelain") else ""
    print(f"commit        {git('rev-parse', '--short', 'HEAD')}{changes}")
    print(f"model         {MODEL}, prompt version {PROMPT_VERSION}")
    print(f"ground truth  {len(cases)} cases, SHA-256 {hashlib.sha256(data).hexdigest()}")
    print(f"exact match   {len(cases) - len(missed)}/{len(cases)}, missed: {missed or 'none'}")
    return 0 if passed(len(cases), len(missed)) else 1


if __name__ == "__main__":
    sys.exit(main())
