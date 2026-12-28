"""CLAUDE.md stays short. This catches accumulation, not a false statement."""

from pathlib import Path

AGENT_FILE = Path(__file__).resolve().parents[1] / "CLAUDE.md"
MAX_LINES = 50
MAX_CHARACTERS = 4000  # a line limit alone lets the lines grow instead


def test_the_agent_file_stays_short():
    text = AGENT_FILE.read_text(encoding="utf-8")
    lines, characters = len(text.splitlines()), len(text)
    assert lines <= MAX_LINES and characters <= MAX_CHARACTERS, (
        f"CLAUDE.md has {lines} lines and {characters} characters. "
        "Move detail to docs/ and remove status, rather than raising the limit."
    )
