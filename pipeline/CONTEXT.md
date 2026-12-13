# Pipeline: issue labelled `ai-todo` → tested PR

Installed at `.ai/pipeline/` in a repo. Driven by `_tools/run.py`, which runs each stage as a
separate `claude -p` call with the model named in `_shared/models.json`. Stages hand off
through files only, so each call loads its own contract and inputs, nothing more.

## Stages

| # | Stage | Who does the work | Check |
|---|---|---|---|
| 01 | `stages/01_triage/` | model (read-only) | script: verdict valid, every earlier question addressed |
| 02 | `stages/02_plan/` | model (read-only) | script: plan names files, none protected |
| 03 | `stages/03_implement/` | model (edits) | → stage 04 |
| 04 | `stages/04_test/` | script runs repo commands; model fixes failures | script: commands exit 0 |
| 05 | `stages/05_review/` | script guard, then model review | `check.md` first line `pass` |
| 06 | `stages/06_pr/` | model writes title/commit/summary; script opens PR | script: PR created |

## Run folder (product, never committed)

`.ai-run/` at the repo root (git-ignored). The pipeline (factory) lives in `.ai/pipeline/`;
everything a run produces lives here. This deliberately breaks the ICM default of
`output/` inside each stage folder, so the installed factory stays read-only and the PR diff
never contains run artifacts.

```
.ai-run/
  meta.json            issue number, labeler, auth mode, base branch
  issue.md             full issue: current body + every comment (rebuilt each run)
  prior_questions.json questions from the last needs-info triage comment, if any
  NN_<stage>/          output.md, check.md, test logs
  usage.jsonl          tokens and cost, one line per Claude call
  transcripts/         every Claude call in full: NN-<stage>.md (readable) + .jsonl (raw)
```

All of it ends up in the PR description; none of it is committed, unless the issue asks
for those artifacts.

## Skills

Skills live in the repo's ICM at `.ai/repo/skills/<name>/SKILL.md`. Its `CONTEXT.md` is the catalog:
a "Use when" table for any task (the root `AGENTS.md` routes every session there) and a **Stage map**
for runs. `run.py` reads the stage map, checks every name resolves, and lists the `SKILL.md` paths in
that stage's prompt (stage keys `01_triage` … `06_pr`, plus `04_fix` for the fix agent). Claude Code's
own skill discovery isn't used: what a stage reads is decided by the map, never guessed. The package
ships no skills.

## Labels

- `ai-todo`: a person adds it → the run starts. The run removes it at once so it can be added again.
- `ai-in-progress`: set while running.
- `ai-needs-info`: triage could not proceed. The person replies, then adds `ai-todo` again.
  The next run rebuilds `issue.md` from the live thread and marks everything new since the last
  triage comment.
- `ai-failed`: a stage errored. The comment says which stage and why.

The **most recent labeler** is @-mentioned in every comment and requested as PR reviewer.

## Hard rules

The full list lives in the repo's root `AGENTS.md` → Hard rules, which every Claude session loads
(through `CLAUDE.md`). They apply to runs too:

- Never read or write `.env` files.
- Never push to `branches.protected` in `.ai/repo/config.json`; the PR branch follows `branches.format`.
- Never write paths listed in `.ai/repo/config.json` → `protected`
  (migrations by default).
- No production credentials exist in the workflow environment, and none should be added.
- Repo standards (`.ai/repo/*.md`) override any skill where they disagree.
