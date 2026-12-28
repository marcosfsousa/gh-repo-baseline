"""Runs the contract in .importlinter. It cannot see imports made by name at run time."""

from pathlib import Path

from importlinter.cli import lint_imports

CONFIG = Path(__file__).resolve().parents[1] / ".importlinter"


def test_only_the_llm_side_reaches_the_model():
    assert lint_imports(config_filename=str(CONFIG), no_cache=True) == 0
