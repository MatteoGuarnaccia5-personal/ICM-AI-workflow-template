# 02 Plan: the smallest change that fully solves the issue

Model: `02_plan` in `.ai/pipeline/_shared/models.json` (Opus when triage said `complex`).
Read-only: you may Read, Glob, Grep. Never edit files.

## Inputs

Working:
- `.ai-run/issue.md`
- `.ai-run/01_triage/output.md`: understanding, acceptance criteria, likely files

Reference:
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any. Apply them while planning.
- `.ai/repo/coding.md`, `.ai/repo/testing.md`
- `.ai/repo/config.json`: `protected` paths

## Process

1. Read the likely files and their direct callers. Verify triage's file list; correct it if it's wrong.
2. List every place the change must reach (call sites, types, docs, config).
3. Prefer the smallest change: reuse what's in the codebase, then the standard library, then installed
   dependencies. Don't add dependencies unless the issue requires it. Your skills may refine this.
4. Decide the tests per `testing.md`: which to add or update, and how to run them.

## Output

Your **final reply**, saved by the script to `.ai-run/02_plan/output.md`:

```
# Plan

## Approach
3-6 sentences.

## Files
- path: change (one line each; new files marked NEW)

## Tests
- test file: what it proves

## Risks / out of scope
- ...
```

## Check (script)

`## Files` lists at least one path, and none matches `protected`. A fail stops the run.
