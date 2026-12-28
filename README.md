# gh-repo-baseline

Repository configuration worth having on every repo, in a form that can be
applied to one that already exists.

What lives here, and the split between settings and files is the point:

| | |
|---|---|
| `scripts/bootstrap-repo.py` + `rulesets/main.json` | Config that is **not a file** — branch protection, Dependabot toggles, repo settings. Applied through the API. |
| `templates/core/` | A small Python project to start from: agent rules, guards, CI, tests, decision log. |
| `templates/llm/` | Optional, copied over the core when the project calls a model. |
| the rest of `templates/` | Single files to copy into a repo that already exists, then edit. |

## Why not a template repository

A template repository copies files and carries no settings. A repo created from
one arrives with the workflows and none of the enforcement — which is the exact
failure worth preventing, because an unprotected branch with a green tick looks
identical to a protected one.

It also only works at creation time. Most repos that need this already exist.

## Usage

```bash
# See what would change. Writes nothing.
python scripts/bootstrap-repo.py OWNER/REPO --dry-run

# Apply, deriving the required checks from the target repo's CI workflow.
python scripts/bootstrap-repo.py OWNER/REPO \
    --checks-from ../OWNER-REPO/.github/workflows/ci.yml

# Or name them directly.
python scripts/bootstrap-repo.py OWNER/REPO --check "Backend tests (pytest)"

# A repo with no CI yet: wire the branch protection now, add checks later.
python scripts/bootstrap-repo.py OWNER/REPO
```

Needs `gh` authenticated with admin rights on the target — reading a ruleset
needs them, not just writing one.

Every step is idempotent and reports `[ok]` or `[set]`, so re-running is how you
correct drift rather than something to avoid. There is no bootstrap window this
has to land inside.

### Rulesets need a public repo or a paid plan

The hard constraint, found the first time this was pointed at a private repo:
**on a free personal account, a private repository can have no branch protection
at all** — not a ruleset, not a classic protected branch. Both are gated by plan
*and* visibility. The API answers:

```
403  Upgrade to GitHub Pro or make this repository public to enable this feature.
```

This is not a token or scope problem, and adding scopes will not fix it. Three
ways forward: make the repo public, upgrade the plan, or pass `--no-ruleset` to
say out loud that the branch is unprotected.

The tool relays this as a `[skip]` with the explanation, applies everything else,
and **exits 2** — a bootstrap tool that exits 0 on an unprotected branch is how a
repo ends up looking configured while anyone can push to its default branch.

Worth knowing before you plan a rollout: this splits your repos into two classes,
and it is visibility, not importance, that decides which.

### What it sets

- `delete_branch_on_merge`
- Dependabot **alerts** and **security updates** — two separate toggles, neither
  expressible in `dependabot.yml`
- the `main` ruleset from `rulesets/main.json`, with the required-check contexts
  injected per repo

Not per-repo secrets, variables, or the Actions policy. Those are project
decisions, not baseline.

## Starting a project

`templates/core/` assumes Python, uv, pytest and Ruff. From an empty clone of the
new repository, with this repo beside it (Git Bash on Windows):

```bash
cp -R ../gh-repo-baseline/templates/core/. .
cp -R ../gh-repo-baseline/templates/llm/. .   # only if the project calls a model

# Your names, in the folder and in every file that uses them.
mv src/project_name src/my_project
grep -rlE --exclude-dir=.git 'project[_-]name' . \
    | xargs sed -i 's/project_name/my_project/g; s/project-name/my-project/g'

uv add jsonschema && uv add --dev import-linter   # only with templates/llm
uv lock && uv sync
git config core.hooksPath .githooks           # once per clone
git add . && git add --chmod=+x .githooks/pre-commit
uv run pytest
git commit -m "Start from gh-repo-baseline" && git push -u origin main

python ../gh-repo-baseline/scripts/bootstrap-repo.py OWNER/REPO \
    --checks-from .github/workflows/ci.yml
```

Then fill in `CLAUDE.md` and `docs/spec.md`, and put this repo's commit into the
first entry of `docs/decisions.md`. That commit is what a later comparison starts
from. Nothing is updated automatically.

When you copy a single file whose comments say `see D2`, take that decision along
and give it the next free number.

| File | What it holds |
|---|---|
| `CLAUDE.md` | Agent rules and pointers, no status. `tests/test_agent_file.py` limits its size. |
| `.claude/settings.json` | Denies force-push, `--no-verify` and `.env` access, except `.env.example`. |
| `scripts/check_data_files.py`, `.githooks/` | Blocks data files outside the allowed folders, at commit and in CI. |
| `.github/` | Two jobs, and the record of the ruleset that requires them. |
| `tests/test_required_checks.py` | Holds the two equal. |
| `tests/test_comments.py` | Keeps comments to one line, checks that `see D2` names a real decision and that a TODO names an issue. |
| `docs/` | A spec stub, and a decision log that holds the reasons the code points to. |

### The LLM part

| File | What it holds |
|---|---|
| `src/project_name/llm.py` | The one module that talks to the model. You write `send()`, the provider call. |
| `scripts/record_llm.py`, `tests/fixtures/llm/` | Records real answers for the tests to replay, and refuses to save the key. The one shipped is written by hand and says so. |
| `.importlinter`, `tests/test_import_boundary.py` | Fails when any other module imports the model side. |
| `eval/` | Exact match against `ground_truth/cases.csv`, which ships empty. An eval without cases fails. |
| `docs/eval-baseline.md` | The table the results go into. |

The tests check the code around the model and run in CI. The eval measures the
model, needs a key and stays manual. After writing `send()` and setting the model,
run the recording script once: the tests fail until the recording matches.

To add this part to a project later, copy `templates/llm/`, rename in the copied
files, and run the two `uv add` commands.

### Limits

Each core file also works alone in an older repo. Two limits worth knowing: the deny
list matches command text, so a script that opens `.env` itself gets past it, and
its git rules cover the Bash tool, not PowerShell.

**Two guards, on purpose.** The core's `test_required_checks.py` is about 40 lines
because it reads the workflow with PyYAML. The one in `templates/tests/` parses by
hand, for a repo whose CI installs only its deploy manifest. Take the short one
unless that is your case.

## It is applied to itself

This repo runs the baseline on its own `main`: `.github/rulesets/main.json` is the
committed record, `Tests (pytest)` is the required check, and
`tests/test_required_checks.py` — the live copy of the guard template — holds the
two together. Rename the CI job and the suite fails instead of the branch quietly
unprotecting itself.

```bash
pip install -r requirements-dev.txt
pytest
```

What the suite actually asserts, since "the guard passes" is nearly worthless on
its own:

- **`tests/test_bootstrap.py`** — the parser across every shape YAML allows
  (including the quoted, null and block-scalar names it refuses to guess at, and
  the job ids GitHub itself rejects — a first character that is not a letter or
  `_` stops the run rather than becoming a required context), the
  ruleset body (retargeting, strict mode, omit-vs-empty), and that comparison is
  order-insensitive. That last one is a regression test: the API returns required
  checks in workflow-declaration order, so comparing raw made the tool report a
  phantom change and rewrite the ruleset on every run.
- **`tests/test_guard.py`** — assembles a throwaway repo out of `templates/`,
  confirms the guard passes, then breaks it **seventeen ways** and confirms the
  guard fails on *exactly* the intended tests and no others: job renamed, seam
  added but not required, rule dropped, rule emptied, strict mode off, CI trigger
  moved off the protected branch, force-push unblocked, pull request no longer
  required, CI told to skip the protected branch, its filter moved out of the
  parser's sight and its filter lent to it by a commented-out event below,
  a check required from a workflow the guard does not read,
  ruleset retargeted to another
  branch and to tags, protected branch
  excluded from its own ruleset, enforcement disabled and set to `evaluate`.

  That number is read back out of this file and asserted against the mutation
  list, so it cannot drift the way the test count it replaced did.

  "And no others" matters as much as the rest — a mutation that trips six tests
  means the message someone reads won't name what broke.
- **`tests/test_core_template.py`** — copies `templates/core/`, alone and with
  `templates/llm/`, confirms its own tests and lint pass, then breaks the copy and confirms the intended test fails.
- **Both duplications held honest** — the two copies of the guard, and the two
  copies of the workflow parser.

The suite is offline by construction, so no secrets are configured. One CI step
after it does use the network: it locks and syncs fresh copies of both templates with uv. The tradeoff is explicit — a green run proves the script would send
the right body, not that it can authenticate. `--dry-run` against a real repo is
the other half, and stays manual because it needs admin credentials CI should not
have.

## Copying single templates

```
templates/ci.yml                        -> .github/workflows/ci.yml
templates/dependabot.yml                -> .github/dependabot.yml
templates/tests/test_required_checks.py -> tests/test_required_checks.py
rulesets/main.json                      -> .github/rulesets/main.json
```

Always copy the **template**, never `tests/test_required_checks.py`. That one is
this repo's live copy and differs only in its header; the two are held identical
below it by a test, so editing the live one and not the template ships the bug
outward while keeping this repo green.

All four need editing after the copy; none is drop-in. `ci.yml` ships one
placeholder job that asserts nothing, `dependabot.yml` has `REPLACE-` package
names, and the test file has three constants to check at the top.

The ruleset copy is a **record**, not enforcement — GitHub reads repository
settings, not a path in your tree. It is committed so the config is reviewable
and so the test has something to read.

## The one invariant worth understanding

Required status checks are matched by **string** against the names jobs report,
and GitHub does not verify that a required context corresponds to anything.

A context naming a job that does not exist never reports. A rule waiting on a
check that never arrives is indistinguishable from one that has not run yet, so
the pull request sits **pending** rather than failing — which reads as "still
working" instead of "misconfigured", at the moment it matters most.

Three things follow, and they are why this repo is shaped the way it is:

1. **Job `name:` values are a contract.** Renaming one silently detaches the rule.
2. **An empty `required_status_checks` rule is worse than none.** It looks like
   protection in the settings UI and in a diff. `bootstrap-repo.py` omits the
   rule rather than writing it empty.
3. **Copy the guard test.** `templates/tests/test_required_checks.py` holds the
   job names and the required contexts equal in both directions, so a rename
   fails the suite instead of quietly unprotecting the branch. Without it,
   nothing in the repo notices.

## Provenance

Extracted 2026-07-30 from `project-ironhack-scienceq`, which is where these
decisions were made and paid for. That repo is **not** a consumer of this one and
was not modified to produce it — the ~20 lines of shared API plumbing are
duplicated rather than factored out, deliberately, so neither repo depends on the
other. See `CLAUDE.md`.

Anything specific to that project — Cloud Build deploy triggers, a Dockerfile
COPY allowlist, an imports-are-declared guard — was left behind. Those are the
most valuable checks it has and the least portable.

## If these repos are ever in an organization

Stop using the script. Org-level rulesets target many repositories at once by
name pattern or custom property, which is strictly better than a per-repo tool
and removes the drift it exists to correct. The script is the personal-account
substitute for a feature organizations already have.
