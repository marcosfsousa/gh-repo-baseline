"""Block data files from being committed outside the allowed folders.

python scripts/check_data_files.py           # every tracked file (CI)
python scripts/check_data_files.py --staged  # files about to be committed (hook)
"""

import subprocess
import sys
from pathlib import PurePosixPath

# Edit these two for the project.
BLOCKED_EXTENSIONS = set(
    ".csv .tsv .xlsx .xls .xlsm .xlsb .ods .parquet .xml "
    ".db .sqlite .sqlite3 .zip .gz .tar .7z".split()
)
ALLOWED_DIRS = ("tests/fixtures/", "eval/ground_truth/")


def is_blocked(path: str) -> bool:
    if PurePosixPath(path).suffix.lower() not in BLOCKED_EXTENSIONS:
        return False
    return not path.startswith(ALLOWED_DIRS)


def git_paths(staged: bool) -> list[str]:
    command = ["git", "ls-files", "-z"]
    if staged:
        command = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
    output = subprocess.run(command, capture_output=True, check=True).stdout
    return [path for path in output.decode("utf-8").split("\0") if path]


def main() -> int:
    blocked = [path for path in git_paths("--staged" in sys.argv[1:]) if is_blocked(path)]
    if blocked:
        print(f"Data files are allowed only in {', '.join(ALLOWED_DIRS)}:", file=sys.stderr)
        print("\n".join(f"  {path}" for path in blocked), file=sys.stderr)
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
