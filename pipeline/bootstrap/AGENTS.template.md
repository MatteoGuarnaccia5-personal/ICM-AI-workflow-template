# <repo name>: <one line: what this project is>

<2-3 sentences: who uses it, main tech stack.>

## Map

| Path | What lives there |
|---|---|
| `src/…` | … |
| `tests/…` | … |

## Routing

| Task | Read |
|---|---|
| **Any coding, planning, testing or review task**: check for a skill first | `.ai/repo/skills/CONTEXT.md` |
| Add, change or remove a skill | `.ai/repo/skills/CONTEXT.md` → Adding or changing a skill |
| Writing code | `.ai/repo/coding.md` |
| Writing or running tests | `.ai/repo/testing.md` (commands in `.ai/repo/config.json`) |
| Reviewing a change | `.ai/repo/review.md` |
| Branches, commits, PRs | `.ai/repo/conventions.md` |
| Automated issue → PR runs | `.ai/pipeline/CONTEXT.md` |

## Hard rules (apply to every task, automated or not)

- **Never read or write `.env` files**: no opening, editing, `cat`, `source` or grepping them.
  `.env.example` and similar templates are fine to read.
- **Never push to protected branches** (`.ai/repo/config.json` → `branches.protected`, e.g. `main`,
  `develop`). No direct commits on them either: work only on a feature branch and open a PR.
- **Name branches by the convention** in `.ai/repo/config.json` → `branches` (`format`, `allowed_prefixes`).
- **Never write database migrations**, or anything under `protected` in `.ai/repo/config.json`.
- **Never touch production** systems, data or credentials.

If a task seems to need any of these, stop and ask the person instead.
