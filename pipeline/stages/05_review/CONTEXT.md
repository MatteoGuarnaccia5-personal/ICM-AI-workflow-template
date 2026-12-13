# 05 Review: does the diff meet the repo's review standards?

First the **script** runs `_tools/guard.py`: any changed path matching `protected` or `.env*` fails the
run immediately. Then the review model runs. Read-only: Read, Glob, Grep.

Model: `05_review` in `.ai/pipeline/_shared/models.json`.

## Inputs

Working:
- `.ai-run/05_review/diff.patch`: the full change (written by the script)
- `.ai-run/issue.md`, `.ai-run/01_triage/output.md` (acceptance criteria), `.ai-run/02_plan/output.md`

Reference:
- `.ai/repo/review.md`: the checklist. It is the authority.
- `.ai/repo/coding.md`
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any. A review skill adds checks; it never overrides `review.md`.

## Process

1. Check every acceptance criterion against the diff.
2. Walk `review.md` item by item.
3. Look for: unrelated changes, missing tests for new logic, removed validation, secrets, debug code.
4. Only `blocking` findings fail the review. Style nits are `minor`.

## Output

Your **final reply**, saved by the script to `.ai-run/05_review/output.md`:

```
---
check: pass | fail: <one-line reason>
---
# Review
## Acceptance criteria
- criterion: met | not met (why)
## Findings
- [blocking|minor] path:line: issue → suggested fix
```

`check` is `pass` only if there are no `blocking` findings.

## Check

The script copies `check` to `.ai-run/05_review/check.md`. On `fail`, the script sends findings to one fix round (stage 04), re-tests and re-reviews
once. A second fail opens the PR as a **draft** with the findings at the top.
