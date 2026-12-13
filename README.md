# ICM-AI-workflow-template

Label a GitHub issue `ai-todo` and get back a tested PR, written to the repo's own standards, with
you as reviewer and a per-model cost table in the description. Built on ICM: the repo's folders and
markdown files are the agent's instructions. Claude Code only. Runs only on **your own self-hosted runner**
(installed natively on your Mac, or on a work machine), never on GitHub-hosted machines.

```
issue + ai-todo → 01 triage → 02 plan → 03 implement → 04 test⟲fix → 05 review → 06 PR
                    │ Haiku     Sonnet/Opus  Sonnet       script+Sonnet  guard+Sonnet  Haiku+script
                    └─ needs-info / not-viable → comment @labeler, stop
```

How a run works: [`pipeline/CONTEXT.md`](pipeline/CONTEXT.md). Map of this package: [`AGENTS.md`](AGENTS.md).

## One-time setup (this package)

1. Push this folder to a repo of yours (private is fine: it's copied, never called remotely).
2. Get your auth token(s):
   - **Personal (Claude Pro/Max subscription):** run `claude setup-token` locally and keep the token.
   - **Work (API):** an Anthropic API key from the console.
3. Set up a runner on the machine that will do the work: see **Runner** below.
4. **Create a GitHub App as the bot** (recommended, about 10 minutes, once for all your repos). PRs, labels
   and comments then come from `<app-name>[bot]` instead of you, so you can be requested as reviewer and
   your CI runs on its PRs.
   1. github.com → your avatar → Settings → Developer settings → GitHub Apps → **New GitHub App**
      (for an org: org Settings → Developer settings instead).
   2. Name it (e.g. `yourname-ai`; it shows as `yourname-ai[bot]`). Homepage URL: any, e.g. this repo.
      **Webhook: untick Active.**
   3. Repository permissions: **Contents**, **Issues**, **Pull requests**: Read and write. Leave the rest
      (Metadata read-only is automatic). Don't grant Workflows: then the bot can't push changes to
      `.github/workflows/`, which is what you want.
   4. Where can it be installed: **Only on this account**. Create.
   5. On the app's page: note the **App ID**, then **Generate a private key** (downloads a `.pem`; keep it
      somewhere safe, it's the bot's password).
   6. **Install App** (left menu) → your account → **Only select repositories**. Add each repo you install
      ai-workflow in (you can come back and add more).

## Steps for any repo

0. **Make sure it has a test command that works.** The test loop is only as good as this. If there's none, add one first.
1. **Install:**
   `/path/to/ai-workflow/install.sh /path/to/repo --labels`
   (`--labels` creates the `ai-*` labels; needs `gh` logged in.)
2. **Runner:** make sure a runner labelled `ai-workflow` serves this repo (see **Runner**: one per personal
   repo, or one org runner for every repo in that org), and that the machine has the repo's test toolchain
   installed (or add install steps in the marked block of `.github/workflows/ai-issue.yml`).
   With no runner online, a labelled issue just queues until one is.
3. **Bootstrap the standards** (in the repo, locally):
   `claude --model claude-opus-5-5`, then say "Follow `.ai/pipeline/bootstrap/CONTEXT.md`".
   It fills `.ai/repo/*` and `AGENTS.md` from the README, configs, CI and recent PRs, and runs the commands.
4. **Review the bootstrap output.** This is the most valuable 20 minutes of the setup: every rule
   there steers every future PR. Fix anything marked `(inferred)` that's wrong. Commit through a normal PR.
5. **Secrets** (repo → Settings → Secrets and variables → Actions):
   - `CLAUDE_CODE_OAUTH_TOKEN` (personal) **or** `ANTHROPIC_API_KEY` (work). If both are set, the API key wins.
   - The bot (one-time setup step 4): `AI_APP_ID` = the App ID (a variable or a secret, either works), and secret
     `AI_APP_PRIVATE_KEY` = the whole `.pem` file's contents. Check the App is installed on this repo.
     No App? A secret `AI_GH_TOKEN` (a PAT, e.g. of a second "machine user" account) works too. With
     neither, PRs are opened by `GITHUB_TOKEN`: **your CI won't run on them**, and if you labelled the
     issue you can't be requested as reviewer (you'd be the PR's author).
6. **Only with neither App nor `AI_GH_TOKEN`:** repo Settings → Actions → General → Workflow permissions:
   allow GitHub Actions to create pull requests.
7. **Smoke test with three issues:**
   - trivial (e.g. fix a typo in an error message) → expect a PR;
   - deliberately vague → expect a triage comment with questions. Reply, re-add `ai-todo`, and check the
     new run's `issue.md` (run artifact) shows your reply as `NEW SINCE LAST TRIAGE`;
   - medium, with a test → check the test loop and the cost table.
8. **Skills (any time).** Put a skill at `.ai/repo/skills/<name>/SKILL.md` (e.g. ponytail, or your own),
   then add it to both tables in `.ai/repo/skills/CONTEXT.md`: "Use when" (any conversation in this repo
   finds it there via `AGENTS.md`) and the stage map (which pipeline stages load it).
9. **Tune.** When a PR misses, fix the `.ai/repo/` rule that should have prevented it, not the pipeline.

**Updating** a repo to a new package version: bump `VERSION` here, re-run step 1. `.ai/repo/` and an
edited workflow file are never overwritten.

**Dry run locally** (no GitHub writes; still calls Claude and edits your working tree):
`python3 .ai/pipeline/_tools/run.py --issue 12 --labeler you --local`

## Runner

The workflow runs only on self-hosted runners labelled `ai-workflow`. That costs no GitHub Actions minutes, and
the code, the checkout and Claude's work never touch a GitHub-hosted machine.

**Security, briefly:** your code and secrets stay on your hardware, but the job (an AI agent plus your repo's
test code) runs *on* your machine as the user the runner runs as. Only people who can label issues
(write/triage access) can start a run. **Never attach a self-hosted runner to a public repo**: anyone's
PR could run code on your machine.

### Your Mac (native)

1. **Tools** (once): the runner uses whatever is on your PATH.
   ```bash
   brew install gh node python git
   npm install -g @anthropic-ai/claude-code
   ```
   Plus whatever your repos' tests need (e.g. `brew install go`).
2. **Download and register** (once per repo): repo → Settings → Actions → Runners → **New self-hosted
   runner** → macOS, ARM64. Run GitHub's commands, in a folder named for the repo, e.g.
   `~/actions-runners/<repo>/` (not inside your project folder). When you run `./config.sh`, add the label:
   ```bash
   ./config.sh --url https://github.com/<you>/<repo> --token <token-from-that-page> --labels ai-workflow
   ```
3. **Run it as a background service**, so it starts at login and survives restarts:
   ```bash
   ./svc.sh install && ./svc.sh start
   ```
   (`./svc.sh stop` / `./svc.sh uninstall` to stop or remove it. Or just `./run.sh` in a terminal while testing.)
4. **Check:** repo → Settings → Actions → Runners shows it **Idle**.

If a run fails at "Check runner tools" with a missing `claude` or `gh`: the runner saves your PATH when
`./config.sh` runs (in the runner folder's `.path` file). Run `./config.sh` from a terminal where
`claude --version` works, or add the missing folder (e.g. `/opt/homebrew/bin`) to `.path` and restart the service.

Notes:
- **One runner per personal repo.** Personal accounts can't share a runner across repos: repeat steps 2–4
  with a separate folder per repo. (Or move personal repos into a free GitHub org and register one runner
  on the org URL to cover them all.)
- **Isolation:** each runner checks out the repo into its own `_work/` folder, so your own working copy is
  never touched. Jobs run as your macOS user, so they can read what you can. For more separation, create a
  separate standard macOS user and install the runner under that account.
- **Resources:** idle, a runner uses almost nothing. During a run it uses about what you'd see running
  the tests yourself, plus Claude Code.

### Work machine or server

Check your organisation's policy first: many companies restrict self-hosted runners. Then the same steps,
registered on the **org URL** so one runner serves all the org's repos, with `--labels ai-workflow`. Run it
as a dedicated low-privilege user, as a service (`./svc.sh install`).

## Where it runs and what it keeps

Runs happen on your runner. Each AI PR links to its run ("View the logs here"):
- **Run log** (on the page): which stage ran on which model, test results, errors.
- **`ai-run` artifact** (download on the page, 14 days): every stage's output, full test logs, usage, and
  `transcripts/`, one readable `.md` (plus raw `.jsonl`) per Claude call showing each file read, edit and
  command, in order.

## Guarantees and their mechanism

| Rule | Enforced by |
|---|---|
| Never reads or writes `.env` | Hard rules in `AGENTS.md` (every session) + deny rules in runs (`run.py` → settings) + `guard.py` before review |
| No pushes to `main`/`develop`; feature branches only, named by convention | Hard rules in `AGENTS.md`; convention in `.ai/repo/config.json` → `branches`. For a server-side guarantee, also add GitHub branch protection on those branches |
| No migrations / protected paths | deny rules + plan check + `guard.py`; list in `.ai/repo/config.json` → `protected` |
| No production access | no production secrets in the workflow. **Never add any.** |
| Re-label picks up new context | `issue.md` rebuilt from the live thread each run; triage must answer each earlier question (script-checked) |
| Run artifacts not committed | `.ai-run/` git-ignored; contents go into the PR description and the Actions artifact |

## Known limits

- Claude Pro usage limits can stop a long run mid-way; the run then comments `ai-failed` with the reason.
  Re-add `ai-todo` later.
- A run only starts when a runner is online; queued jobs expire after 24 hours.
- On a subscription run, the cost column is the API-equivalent Claude Code reports, not a bill.
- If Opus isn't available on your plan, escalation falls back to `fallback` in `pipeline/_shared/models.json`.
