# PR description: shape (built by `_tools/pr_body.py`; edit both together)

Short on purpose: a reviewer sees the summary, everything else is collapsed.

1. `> [!WARNING]` block, only if review failed twice (draft PR): the blocking findings
2. `Closes #<issue>`
3. "Want to see how this was done? View the logs [here](run link)."
4. **Summary**: 1-3 bullets from `06_pr/output.md`
5. Collapsed: **Proposed ICM updates** (only if any)
6. Collapsed: **Usage & cost: $X**: per stage and model tokens, USD, turns, time; cost by model; skills loaded
7. Collapsed: **Stage outputs**: one nested block per stage that produced output
8. Footer: package version

No issue comment when the PR opens: the PR links the issue (`Closes #n`) and the labeler is requested as reviewer.
