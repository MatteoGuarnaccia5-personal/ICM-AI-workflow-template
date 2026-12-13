# ai-workflow: the package (source of the issue → PR pipeline)

This repo is the **source** of a pipeline that is copy-installed into other repos.
It is not run from here. `install.sh` copies `pipeline/` into a target repo's `.ai/pipeline/`.

## Where things live

| Path | What it is |
|---|---|
| `pipeline/CONTEXT.md` | How a run works: stages, run folder, labels, failure handling |
| `pipeline/stages/NN_*/CONTEXT.md` | One contract per stage (inputs, process, output, check) |
| `pipeline/bootstrap/CONTEXT.md` | Drafts a repo's standards layer from its README and code |
| `pipeline/_shared/` | Factory material for every run: models, PR body template |
| `pipeline/_tools/` | Scripts: orchestrator (`run.py`), issue fetch, path guard, PR body |
| `templates/` | Copied once into a target repo, then owned by that repo |
| `install.sh` | The copy-installer |
| `README.md` | Steps for one-time setup and for any new repo |

## Routing

| Task | Go to |
|---|---|
| Change what a stage does | its `pipeline/stages/NN_*/CONTEXT.md` |
| Change which model runs a stage | `pipeline/_shared/models.json` |
| Change the skills catalog every repo starts with | `templates/repo/skills/CONTEXT.md` (skills themselves are per repo) |
| Change the PR description | `pipeline/_shared/pr-body.md` + `pipeline/_tools/pr_body.py` |
| Change what every repo starts with | `templates/` |
| Release a change | bump `VERSION`, re-run `install.sh` in each repo |
