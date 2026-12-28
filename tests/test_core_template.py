# tests/test_core_template.py

"""
``templates/core/``, copied out and run as the project it is meant to become.

Same method as ``test_guard.py``: assemble a fresh copy, check its suite passes,
then break it and check that exactly the intended test fails. Offline, so it
runs the copy's tests and lint with this repo's own pytest and Ruff. The uv half
(locking, syncing, the package build) needs the network and is a step in
``ci.yml``.
"""

import json
import shutil
import subprocess
import sys

import pytest

from conftest import REPO_ROOT, TEMPLATES


CORE = TEMPLATES / "core"


@pytest.fixture
def copy(tmp_path):
    root = tmp_path / "project"
    shutil.copytree(
        CORE, root,
        ignore=shutil.ignore_patterns("__pycache__", ".venv", "uv.lock", ".*_cache"),
    )
    return root


def _run(root, *args):
    return subprocess.run(
        [sys.executable, "-m", *args], cwd=root, capture_output=True, text=True,
    )


def _failed(root) -> set[str]:
    result = _run(root, "pytest", "-q", "-rf", "--color=no", "-p", "no:cacheprovider")
    assert result.returncode in (0, 1), result.stdout + result.stderr
    return {
        line.split("::")[-1].split()[0]
        for line in result.stdout.splitlines()
        if line.startswith("FAILED")
    }


class TestAFreshCopyIsGreen:

    def test_its_suite_passes(self, copy):
        assert _failed(copy) == set()

    @pytest.mark.parametrize("args", [("check", "."), ("format", "--check", ".")])
    def test_its_lint_passes(self, copy, args):
        result = _run(copy, "ruff", *args)
        assert result.returncode == 0, result.stdout + result.stderr


def _replace(root, path, old, new):
    text = (root / path).read_text(encoding="utf-8")
    assert old in text, f"the mutation found nothing to replace: {old!r}"
    (root / path).write_text(text.replace(old, new), encoding="utf-8", newline="\n")


CI = ".github/workflows/ci.yml"
RULESET = ".github/rulesets/main.json"
SAME_SET = "test_required_checks_and_jobs_are_the_same_set"
ONE_CHECK = "test_every_job_reports_one_check_under_its_own_name"
EVERY_PR = "test_ci_reports_on_every_pull_request"
PROTECTED = "test_the_ruleset_protects_main"
SHORT = "test_the_agent_file_stays_short"
SCRIPT = "scripts/check_data_files.py"
EDIT_THESE = "# Edit these two for the project.\n"
MAIN = "def main() -> int:\n"
ONE_LINE = "test_a_comment_is_one_line"
PR_TRIGGER = "  pull_request:\n    branches: [main]\n"

MUTATIONS = {
    "job-renamed": ((CI, "name: Lint", "name: Style"), SAME_SET),
    "job-not-required": ((CI, "jobs:\n", "jobs:\n  extra:\n    name: Extra\n"), SAME_SET),
    "job-is-a-matrix": ((CI, "    name: Tests\n", "    name: Tests\n    strategy: {}\n"), ONE_CHECK),
    "job-can-be-skipped": ((CI, "    name: Tests\n", "    name: Tests\n    if: false\n"), ONE_CHECK),
    "path-filter": ((CI, PR_TRIGGER, PR_TRIGGER + "    paths: [src]\n"), EVERY_PR),
    "wrong-branch": ((CI, PR_TRIGGER, "  pull_request:\n    branches: [dev]\n"), EVERY_PR),
    "not-enforced": ((RULESET, '"active"', '"evaluate"'), PROTECTED),
    "force-push-allowed": ((RULESET, '"non_fast_forward"', '"creation"'), PROTECTED),
    "strict-mode-off": (
        (RULESET, '"strict_required_status_checks_policy": true',
         '"strict_required_status_checks_policy": false'),
        PROTECTED,
    ),
    "agent-file-gains-lines": (("CLAUDE.md", "## Commands", "\n" * 40 + "## Commands"), SHORT),
    "agent-file-gains-long-lines": (("CLAUDE.md", "## Commands", "x" * 4000), SHORT),
    "comment-grows-a-second-line": (
        (SCRIPT, EDIT_THESE, EDIT_THESE + "# They came from an earlier project.\n"), ONE_LINE),
    "docstring-turns-into-prose": (
        (SCRIPT, MAIN, MAIN + '    """Report files.\n\n    Because of this.\n    """\n'),
        "test_a_docstring_is_one_line_and_a_module_may_add_usage"),
    "pointer-to-no-decision": (
        (SCRIPT, EDIT_THESE, "# Edit these two, see D99.\n"),
        "test_a_pointer_names_a_decision_that_exists"),
    "todo-without-an-issue": (
        (SCRIPT, EDIT_THESE, "# TODO: edit these two.\n"), "test_a_todo_names_an_issue"),
}


@pytest.mark.parametrize("edit, must_fail", MUTATIONS.values(), ids=MUTATIONS.keys())
def test_a_broken_copy_fails_on_the_intended_test(copy, edit, must_fail):
    _replace(copy, *edit)
    assert _failed(copy) == {must_fail}


def test_its_ruleset_is_the_one_the_script_applies(boot):
    # The committed record and the live ruleset both start from rulesets/main.json.
    # An edit there that skipped this copy would leave new projects with a record
    # of something other than what bootstrap-repo.py had just applied.
    contexts = boot._job_contexts(CORE / CI)
    record = json.loads((CORE / RULESET).read_text(encoding="utf-8"))
    assert record == boot._ruleset_body("main", contexts)


def test_its_deny_list_has_no_rule_that_never_matches():
    # Claude Code checks file rules against Read and Edit only, so a Write(path)
    # entry looks like protection and does nothing.
    settings = json.loads((CORE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    dead = [rule for rule in settings["permissions"]["deny"] if rule.startswith("Write(")]
    assert not dead


def test_git_tracks_every_file_a_copy_needs():
    # This repo's own .gitignore once matched templates/core/.claude/ too, which
    # drops the deny list from a clone and says nothing.
    paths = [".claude/settings.json", ".githooks/pre-commit", ".gitattributes", ".gitignore"]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", *(f"templates/core/{p}" for p in paths)],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 1, f"ignored by git: {result.stdout}{result.stderr}"
