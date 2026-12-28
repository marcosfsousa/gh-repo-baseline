"""The branch ruleset requires exactly the checks that CI reports.

GitHub matches a required check by string and never verifies that it exists. A
renamed job leaves pull requests pending, not red. This reads the committed
record: after a change in GitHub's settings, update the file as well.
"""

import json
from pathlib import Path

import yaml

GITHUB = Path(__file__).resolve().parents[1] / ".github"
WORKFLOW = yaml.safe_load((GITHUB / "workflows" / "ci.yml").read_text(encoding="utf-8"))
RULESET = json.loads((GITHUB / "rulesets" / "main.json").read_text(encoding="utf-8"))
JOBS = WORKFLOW["jobs"]
# YAML 1.1 reads a bare `on` as the boolean true.
TRIGGERS = WORKFLOW.get("on", WORKFLOW.get(True))
RULES = {rule["type"]: rule.get("parameters", {}) for rule in RULESET["rules"]}


def test_required_checks_and_jobs_are_the_same_set():
    required = RULES["required_status_checks"]["required_status_checks"]
    jobs = {job.get("name") or job_id for job_id, job in JOBS.items()}
    assert {check["context"] for check in required} == jobs


def test_every_job_reports_one_check_under_its_own_name():
    # A matrix or a reusable workflow reports under other names; `if:` can skip the job.
    unsafe = {i for i, job in JOBS.items() if {"strategy", "uses", "if"} & job.keys()}
    assert not unsafe


def test_ci_reports_on_every_pull_request():
    # A path filter on a required check leaves some pull requests pending forever.
    assert TRIGGERS["pull_request"] in (None, {"branches": ["main"]})


def test_the_ruleset_protects_main():
    assert (RULESET["target"], RULESET["enforcement"]) == ("branch", "active")
    assert RULESET["conditions"]["ref_name"] == {"include": ["refs/heads/main"], "exclude": []}
    assert {"deletion", "non_fast_forward", "pull_request"} <= RULES.keys()
    assert RULES["required_status_checks"]["strict_required_status_checks_policy"] is True
