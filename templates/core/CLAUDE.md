# Project name

One or two sentences: what this does, for whom, and what it must never get wrong.

## Rules

1. Replace this with the project's first hard rule. A rule that matters gets a test, a hook or a deny entry; name it here.
2. No secrets and no data files in the repository. `scripts/check_data_files.py` blocks data files at commit and in CI.
3. Tests check deterministic behaviour and never touch the network.
4. If the code shows that `docs/spec.md` is wrong, change the spec first, in its own commit.

## Working here

- Branch from `main` and open a pull request. The owner merges.
- Record a decision in `docs/decisions.md` when it had a real alternative.

## Commands

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format .
```

## Pointers

- What it should do: `docs/spec.md`
- Why it is the way it is: `docs/decisions.md`
- What comes next: `gh issue list`

## Changing this file

Rules and pointers only. Never write status here (what runs, what is live, counts, results): give the command that shows it. `tests/test_agent_file.py` limits the size, so a new line usually means removing an old one.
