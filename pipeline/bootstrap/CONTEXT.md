# Bootstrap: draft this repo's standards layer from what already exists

Run **locally and interactively**, once per repo after `install.sh`:
`claude --model claude-opus-5-5`, then say: "Follow `.ai/pipeline/bootstrap/CONTEXT.md`".
A person reviews every file before it's merged. That review is the check.

## Inputs

Read only what exists:
- `README*`, `CONTRIBUTING*`, `docs/` index pages, `.github/PULL_REQUEST_TEMPLATE*`
- Manifests and tool config: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`,
  linter/formatter/test configs (`.eslintrc*`, `ruff.toml`, `jest.config*`, …)
- CI: `.github/workflows/*.yml`. This is the truth for how tests and lint actually run.
- Existing `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, other agent instruction files
- Existing skills anywhere (`.claude/skills/`, `.agents/skills/`, other `SKILL.md` files)
- History: `git log -50 --format='%s'`, `gh pr list --state merged -L 20 --json title,body,headRefName`

## Process

1. Fill `.ai/repo/config.json`:
   - `commands`: the exact setup/lint/typecheck/test commands CI uses. **Run each one locally to prove it works.**
   - `base_branch`
   - `branches`: `protected` (the default branch plus any long-lived ones like `develop`, from
     `git branch -r`), `format` and `allowed_prefixes` (from recent branch names in merged PRs). Ask if unclear.
   - `protected`: keep the defaults, add any repo-specific paths (deploy configs, infra)
2. Fill `.ai/repo/coding.md`, `review.md`, `testing.md`, `conventions.md` from evidence. Each rule
   should come from a config, a doc or a visible pattern. Mark guesses `(inferred)`. Keep each file under ~80 lines.
3. Fill the root `AGENTS.md` (install.sh placed it from `.ai/pipeline/bootstrap/AGENTS.template.md` if none existed); if one already existed,
   restructure it into that shape: identity, map, routing table. Move content into the `.ai/repo/` files and leave links.
4. Make `CLAUDE.md` a single line, `@AGENTS.md`, after moving any content it had into `AGENTS.md` or `.ai/repo/`.
5. Skills: propose moving any existing skills into `.ai/repo/skills/<name>/` (ask first: other tools may
   read the old location). Fill both tables in `.ai/repo/skills/CONTEXT.md`: "Use when" for each
   skill, and the stage map. Don't write new skills; list ideas for them in your report.
6. Report: what you inferred rather than found, and any command that failed.

## Output

Edited files in the working tree, uncommitted. The person reviews them, then commits through a normal PR.
