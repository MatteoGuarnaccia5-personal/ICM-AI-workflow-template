# 06 PR: title, commit message and summary in the repo's conventions

Model: `06_pr` in `.ai/pipeline/_shared/models.json`. Read-only. Your final reply is the output;
the script creates the branch, commits, pushes, builds the PR description and opens the PR.

## Inputs

Working:
- `.ai-run/issue.md` (title only needed), `.ai-run/03_implement/output.md`, `.ai-run/05_review/output.md`
- `.ai-run/06_pr/diffstat.txt`

Reference:
- `.ai/repo/conventions.md`: commit message style, PR title style
- `.ai/repo/config.json` → `branches`: the branch `format` and `allowed_prefixes`
- Skills listed in your prompt: this stage's row in `.ai/repo/skills/CONTEXT.md` → Stage map, if any.

## Output

Your **final reply**, saved by the script to `.ai-run/06_pr/output.md`:

```
---
branch: <per config.json → branches.format; never a branches.protected name>
title: <PR title per conventions.md>
commit: <one-line commit subject per conventions.md>
---
## Summary
1-3 short bullets: what changed and why, in plain words. Nothing else: no line or file counts, no
testing or review details, no verification steps (those are in the collapsed stage outputs), no
`Closes #` line (the script adds it at the top).

## Learnings
(optional) Facts this run discovered that belong in the repo's ICM (`AGENTS.md` or `.ai/repo/*.md`),
as proposed edits: `file: proposed line`. Leave empty if none.
```

## Check (script)

Frontmatter has `branch`, `title` and `commit`. The PR is created with `Closes #<issue>` and the labeler requested as reviewer; no issue comment.
