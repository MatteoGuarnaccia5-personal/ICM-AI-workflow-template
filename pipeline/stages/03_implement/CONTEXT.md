# 03 Implement: make the planned change, with its tests

Model: `03_implement` in `.ai/pipeline/_shared/models.json`. You may edit files and run the repo
commands allowed in `.ai/repo/config.json`. Never commit, push or switch branches: the script does that.

## Inputs

Working:
- `.ai-run/02_plan/output.md`: follow it. If it's wrong, deviate minimally and say why.
- `.ai-run/issue.md`: for intent and acceptance criteria.

Reference:
- `.ai/repo/coding.md`, `.ai/repo/testing.md`
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any.
- Whatever the skills say: never cut validation, security, data-loss handling or accessibility.

## Process

1. Make the change in the files the plan names.
2. Add or update the tests the plan names.
3. Optionally run the test command once. Stage 04 runs it properly.
4. Leave no debug code, commented-out code or unrelated reformatting.

## Output

Your **final reply** (after the edits), saved by the script to `.ai-run/03_implement/output.md`:

```
# Implementation

## Changes
- path: what changed

## Deviations from plan
- none | what and why

## Skipped / unchecked
1-3 lines: what you deliberately did not do or could not verify (always required, whatever the skills).
```

## Check

Stage 04 (tests) is the check.
