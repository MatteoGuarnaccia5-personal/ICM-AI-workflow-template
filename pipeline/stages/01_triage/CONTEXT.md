# 01 Triage: can this issue be done, and what exactly is it?

Model: `01_triage` in `.ai/pipeline/_shared/models.json`. Read-only: you may Read, Glob, Grep. Never edit files.

## Inputs

Working (this run):
- `.ai-run/issue.md`: the whole issue, current body and every comment. Comments after the last
  triage comment are marked `NEW SINCE LAST TRIAGE`.
- `.ai-run/prior_questions.json`: questions the last triage asked (`[]` on a first run).

Reference (every run):
- `AGENTS.md`: map of the repo. Use it to find code; Grep/Glob for specifics. Don't read whole directories.
- `.ai/repo/config.json`: the `protected` paths.
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any.

## Process

1. Read the issue body and **every** comment. Treat the newest comments as clarifications that
   override older text where they conflict.
2. If `prior_questions.json` is not empty: for **each** question, find the answer in the thread
   (name the commenter and quote ≤ 15 words) or record it as unanswered. Don't skip any.
3. Find the code the issue touches: the smallest set of files, by search, not by reading everything.
4. Decide:
   - `go`: you can state what done looks like and how to test it.
   - `needs-info`: a decision only a person can make is missing. Ask the **fewest** specific
     questions that unblock the work, at most 5. Don't ask what the code already answers.
   - `not-viable`: it needs `.env` changes, database migrations, production access, a protected
     path, or it is outside this repo. Say why.
5. Set `complexity: complex` if the change spans several modules, needs a design choice, or touches
   concurrency, security or data integrity. Otherwise `simple`.

## Output

Your **final reply** is the output; the script saves it to `.ai-run/01_triage/output.md`. Exactly this shape:

```
---
verdict: go | needs-info | not-viable
complexity: simple | complex
---
# Triage

## Understanding
2-4 sentences: what is asked and why.

## Earlier questions
(only if prior_questions.json is not empty; one line per question)
- <question> → answered by @user: "<quote>" | UNANSWERED

## Acceptance criteria
- testable statements of done

## Likely files
- path: why

## Comment
(only for needs-info / not-viable: the text to post on the issue. No @-mentions, the script adds them.
 For needs-info, put the questions under a `### Questions` heading as `- ` bullets.)
```

## Check (script, in `run.py`)

- Frontmatter has a valid `verdict` and `complexity`.
- If there were earlier questions, `## Earlier questions` has a line for each one.
- `needs-info` has at least one question under `### Questions`.
A fail stops the run and comments on the issue.
