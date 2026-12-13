# Conventions

<!-- Bootstrap infers these from recent merged PRs and commits. -->

- Branch: the convention is set in `config.json` → `branches`, which is the one place it's defined:
  - `format`: how to name a new branch (`{issue}` = issue number, `{slug}` = short kebab-case summary)
  - `allowed_prefixes`: the only prefixes a branch may start with
  - `protected`: branches nobody pushes to directly; changes reach them only through PRs
- Commit subject: `<type>: <imperative summary>` (types: feat, fix, refactor, docs, test, chore) (inferred)
- PR title: same as the commit subject
