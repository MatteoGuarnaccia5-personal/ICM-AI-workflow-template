# .ai/repo/skills: this repo's skills shelf and catalog

One folder per skill: `<name>/SKILL.md` (Agent Skills format: frontmatter `name` and `description`,
then the instructions), plus any reference files the skill needs inside its own folder.
Owned by this repo; `install.sh` never touches it.

## Skills on this shelf

Read this table before any coding, planning, testing or review task, whether in an automated run or a
normal conversation. Load the `SKILL.md` of every skill whose "Use when" fits the task, and only those.

| Skill | Use when | Source |
|---|---|---|
| _(none yet)_ | | |

## Stage map (automated runs)

`.ai/pipeline/_tools/run.py` reads this table and lists the matching `SKILL.md` paths in each stage's
prompt. Skills are comma-separated folder names; `-` means none. An unknown name or stage stops the run
before any model is called.

| Stage | Skills | Why |
|---|---|---|
| 01_triage | - | |
| 02_plan | - | |
| 03_implement | - | |
| 04_fix | - | |
| 05_review | - | |
| 06_pr | - | |

## Rules

- Where a skill disagrees with `.ai/repo/*.md`, the repo file wins.
- A skill costs tokens on every call of a stage that lists it: map it only where it changes the work.

## Adding or changing a skill (when someone asks)

When asked to "add skill X" (a name, a URL, a pasted file, or "write one for Y"):

1. **Get the skill.** Fetch or copy it into `.ai/repo/skills/<name>/SKILL.md` (lowercase-hyphen name), plus
   any reference files it ships with, inside that folder. If it's from the web, show its source and
   licence. If it's new, draft it in the Agent Skills format: frontmatter `name` and `description`, then the
   instructions.
2. **Read it**, then propose, with a one-line reason each:
   - the "Use when" line for the first table;
   - which stages should load it (`01_triage` … `06_pr`, `04_fix`), and which shouldn't. Fewer is better:
     every stage that lists it pays for it in tokens on every run.
   - any conflict with `.ai/repo/*.md` (the repo files win; say what the skill will be overridden on).
3. **Ask the person to confirm or adjust** the stages before editing the tables.
4. **Update both tables**, then work on a feature branch and open a PR, per the hard rules in `AGENTS.md`.

Removing a skill: delete its folder and its rows in both tables. A stage-map row naming a missing folder
stops every run.
