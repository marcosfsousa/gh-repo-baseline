"""Comments and docstrings in Python files keep to the rules in CLAUDE.md."""

import ast
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("src", "scripts", "tests", "eval")
MAX_MODULE_DOCSTRING_LINES = 6
SOURCES = {
    path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
    for folder in FOLDERS
    for path in sorted((ROOT / folder).rglob("*.py"))
}
DECISIONS = set(
    re.findall(r"^\*\*(D\d+)\.", (ROOT / "docs/decisions.md").read_text(encoding="utf-8"), re.M)
)


def comments(source):
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return [token for token in tokens if token.type == tokenize.COMMENT]


def docstrings(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            if text := ast.get_docstring(node):
                yield node, text


def test_a_comment_is_one_line():
    long = []
    for name, source in SOURCES.items():
        rows = {t.start[0] for t in comments(source) if t.line.lstrip().startswith("#")}
        long += [f"{name}:{row}" for row in sorted(rows) if row - 1 in rows]
    assert not long, f"Move the reason to docs/decisions.md and point to it: {long}"


def test_a_docstring_is_one_line_and_a_module_may_add_usage():
    long = []
    for name, source in SOURCES.items():
        for node, text in docstrings(source):
            limit = MAX_MODULE_DOCSTRING_LINES if isinstance(node, ast.Module) else 1
            if len(text.splitlines()) > limit:
                long.append(f"{name}:{getattr(node, 'lineno', 1)}")
    assert not long, f"Move the reason to docs/decisions.md and point to it: {long}"


def test_a_pointer_names_a_decision_that_exists():
    missing = []
    for name, source in SOURCES.items():
        texts = [t.string for t in comments(source)] + [text for _, text in docstrings(source)]
        for number in re.findall(r"\bsee (D\d+)\b", " ".join(texts)):
            if number not in DECISIONS:
                missing.append(f"{name}: {number}")
    assert not missing


def test_a_todo_names_an_issue():
    open_ended = [
        f"{name}:{token.start[0]}"
        for name, source in SOURCES.items()
        for token in comments(source)
        if re.search(r"\b(TODO|FIXME)\b", token.string) and not re.search(r"#\d+", token.string)
    ]
    assert not open_ended
