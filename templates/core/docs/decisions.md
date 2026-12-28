# Decisions

One entry per decision that had a real alternative. Code points here by number, as in `see D2`, so never renumber. To change one, add a dated amendment under it instead of rewriting it.

**D1. Start from the gh-repo-baseline core template.** (YYYY-MM-DD)
Copied at commit `REPLACE-WITH-COMMIT`. Later template changes are not picked up automatically; compare against this commit to see what changed.
Alternative: set up checks and agent rules by hand.
Reason: the same setup, already tested.

**D2. A test holds the CI job names and the branch ruleset equal.** (YYYY-MM-DD)
Renaming a job means changing `.github/rulesets/main.json` and the live ruleset with it. The test reads the committed file, so a change made in GitHub's settings has to be copied into it.
Alternative: keep the two in step by hand.
Reason: GitHub matches a required check by its name and never verifies that it exists. After a rename, pull requests wait forever instead of failing.
