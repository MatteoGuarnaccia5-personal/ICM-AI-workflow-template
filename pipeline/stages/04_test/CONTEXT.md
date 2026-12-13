# 04 Test: run the repo's checks, fix until green

The **script** runs the commands in `.ai/repo/config.json` → `commands` (`lint`, `typecheck`, `test`,
whichever are set) and writes `.ai-run/04_test/round-N.log`. Exit 0 on all of them = pass, and no
model is called. On failure, a fix agent is called with this contract.

Fix model: `04_fix.normal`, then `04_fix.escalated` after `escalate_after` failed rounds. The run stops
after `max_test_rounds` (both in `.ai/repo/config.json`).

## Inputs (fix agent)

Working:
- `.ai-run/04_test/round-N.log`: the failing output (tail only)
- `.ai-run/02_plan/output.md`, `.ai-run/03_implement/output.md`
- `.ai-run/04_test/fix-*.md`: what earlier rounds tried. Don't repeat a failed approach.
- `.ai-run/05_review/output.md`: only when called back by a failed review.

Reference:
- `.ai/repo/testing.md`, `.ai/repo/coding.md`
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any. (stage key `04_fix`)

## Process

1. Find the root cause from the log. Fix the code, not the test, unless the test is wrong for the
   new behaviour the issue asks for. Say so if you change a test's expectation.
2. Never delete, skip or weaken a test to make it pass.
3. If a failure is unrelated to this change (flaky, pre-existing), say so and don't touch it.

## Output

Your **final reply** (after the edits), saved by the script to `.ai-run/04_test/fix-N.md`:

```
# Fix round N
## Cause
## Change
## Unrelated failures
- none | test: why it's unrelated
```

## Check (script)

Re-run the commands. Pass → stage 05. After `max_test_rounds` failures the run stops and comments.
