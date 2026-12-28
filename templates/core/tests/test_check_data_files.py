import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_data_files import is_blocked  # noqa: E402


@pytest.mark.parametrize(
    "path",
    ["prices.csv", "input/PRICES.XLSX", "a/b.csv.gz", "tests/data.csv", "tests/fixtures_old/x.csv"],
)
def test_blocked(path):
    assert is_blocked(path)


@pytest.mark.parametrize("path", ["config.json", "tests/fixtures/x.csv", "Makefile"])
def test_allowed(path):
    assert not is_blocked(path)


def git(repo, *args):
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    return subprocess.run(["git", *identity, *args], cwd=repo, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    shutil.copytree(ROOT / "scripts", tmp_path / "scripts")
    shutil.copytree(ROOT / ".githooks", tmp_path / ".githooks")
    (tmp_path / ".githooks" / "pre-commit").chmod(0o755)
    git(tmp_path, "config", "core.hooksPath", ".githooks")
    return tmp_path


@pytest.mark.parametrize("path, accepted", [("a.csv", False), ("tests/fixtures/a.csv", True)])
def test_the_hook_decides_a_real_commit(repo, path, accepted):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text("x\n", encoding="utf-8")
    git(repo, "add", path)
    result = git(repo, "commit", "-m", "add data")
    assert (result.returncode == 0) is accepted, result.stderr
    assert accepted or path in result.stderr
