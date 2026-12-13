# .ai/repo: this repo's standards shelf

One file per kind of rule. Written by the bootstrap stage, owned and edited by people.
`install.sh` never overwrites anything here. The pipeline in `.ai/pipeline/` reads these as reference.

| File | Holds |
|---|---|
| `config.json` | Exact commands (setup/lint/typecheck/test), base branch, protected paths, loop limits, model overrides |
| `coding.md` | How code is written here |
| `testing.md` | What gets tested, where tests live, how |
| `review.md` | The checklist a change must pass |
| `conventions.md` | Branch names, commit messages, PR titles |
| `skills/` | This repo's skills; `skills/CONTEXT.md` says when to use each, and which stage loads which |

When an AI PR gets something wrong that a rule should have prevented, fix the rule here.
