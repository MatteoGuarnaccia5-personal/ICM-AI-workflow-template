"""Run the issue → PR pipeline for one issue. Run from the repo root.

  python3 .ai/pipeline/_tools/run.py --issue 12 --labeler alice
  python3 .ai/pipeline/_tools/run.py --issue 12 --labeler alice --local [--issue-json issue.json]

--local makes no GitHub writes (no comments, labels, branch push or PR). It still calls Claude and
edits the working tree, then leaves the PR description at .ai-run/pr-body.md.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_issue  # noqa: E402
import guard  # noqa: E402
import pr_body  # noqa: E402
import transcripts  # noqa: E402
from common import (PIPELINE, ROOT, RUN, TRIAGE_MARKER, StageError, bullets, env_without_empty,  # noqa: E402
                    frontmatter, load_json, matches, repo_config, section, sh, write)

READ_ONLY = ["Read", "Glob", "Grep"]
SKILLS = ROOT / ".ai" / "repo" / "skills"
STAGES = {"01_triage", "02_plan", "03_implement", "04_fix", "05_review", "06_pr"}
DEFAULT_BASH = ["git diff:*", "git status:*", "git log:*", "ls:*"]


class Pipeline:
    def __init__(self, args):
        self.n, self.labeler, self.local = str(args.issue), args.labeler, args.local
        self.issue_json = args.issue_json
        self.cfg = repo_config()
        self.models = load_json(PIPELINE / "_shared" / "models.json")
        self.models.update(self.cfg.get("models", {}))
        self.cmds = self.cfg.get("commands", {})
        self.fix_n = 0
        self.calls = 0
        self.skills = {}
        version = ROOT / ".ai" / "VERSION"
        self.meta = {
            "issue": self.n, "labeler": self.labeler, "draft": False,
            "auth": "api" if os.environ.get("ANTHROPIC_API_KEY") else "subscription",
            "base": self.cfg.get("base_branch", "main"),
            "version": version.read_text().strip() if version.exists() else "?",
        }

    # ---------- skills ----------
    @staticmethod
    def skill_path(name):
        p = SKILLS / name / "SKILL.md"
        return str(p.relative_to(ROOT)) if p.exists() else None

    @staticmethod
    def read_stage_map():
        """Parse the 'Stage map' table in .ai/repo/skills/CONTEXT.md → {stage: [skill, ...]}."""
        cat = SKILLS / "CONTEXT.md"
        if not cat.exists():
            return {}
        out = {}
        for line in section(cat.read_text(), "Stage map (automated runs)").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2 or not re.fullmatch(r"\d\d_\w+", cells[0].strip("`")):
                continue
            links = re.findall(r"\[([^\]]+)\]\([^)]*\)", cells[1])
            names = links or [n.strip().strip("`") for n in cells[1].split(",")]
            out[cells[0].strip("`")] = [n for n in names if n and n != "-"]
        return out

    def check_skills(self):
        """Every stage and skill in the map must exist before any model is called."""
        self.skills = self.read_stage_map()
        bad_stages = sorted(set(self.skills) - STAGES)
        missing = sorted({n for names in self.skills.values() for n in names if not self.skill_path(n)})
        if bad_stages or missing:
            raise StageError("setup", "`.ai/repo/skills/CONTEXT.md` stage map: " + "; ".join(
                ([f"unknown stage(s) {', '.join(bad_stages)}"] if bad_stages else []) +
                ([f"no `.ai/repo/skills/<name>/SKILL.md` for {', '.join(missing)}"] if missing else [])))
        self.meta["skills"] = {k: v for k, v in self.skills.items() if v}

    def skills_prompt(self, stage):
        paths = [self.skill_path(n) for n in self.skills.get(stage, [])]
        if not paths:
            return ""
        return ("Skills for this stage (from `.ai/repo/skills/CONTEXT.md`): read each before you start and "
                "apply it. Where a skill and `.ai/repo/*.md` disagree, the repo file wins. A skill may point "
                "to reference files in its own folder; read those only if needed.\n" +
                "\n".join(f"- `{p}`" for p in paths) + "\n")

    # ---------- GitHub ----------
    def gh(self, *args, check=True):
        if self.local:
            print("[local] gh " + " ".join(args)[:200])
            return None
        return sh(["gh", *args], check=check)

    def comment(self, text):
        self.gh("issue", "comment", self.n, "--body", text)

    def label(self, add=(), remove=()):
        for l in add:
            self.gh("issue", "edit", self.n, "--add-label", l, check=False)
        for l in remove:
            self.gh("issue", "edit", self.n, "--remove-label", l, check=False)

    # ---------- Claude ----------
    def settings(self):
        """Deny rules: no .env reads or writes, no writes to protected paths."""
        deny = ["Read(**/.env)", "Read(**/.env.*)", "Edit(**/.env)", "Edit(**/.env.*)"]
        deny += [f"Edit({p})" for p in self.cfg.get("protected", [])]
        path = RUN / "claude-settings.json"
        write(path, json.dumps({"permissions": {"deny": deny}}, indent=2))
        return path

    def edit_tools(self):
        bash = [c for c in self.cmds.values() if c] + self.cfg.get("allowed_bash", DEFAULT_BASH)
        rules = []
        for b in bash:
            rules.append(f"Bash({b})")
            if not b.endswith(":*"):
                rules.append(f"Bash({b}:*)")
        return READ_ONLY + ["Edit", "Write", "MultiEdit"] + rules

    def model(self, stage, variant=None):
        m = self.models[stage]
        return m[variant] if isinstance(m, dict) else m

    def claude(self, stage, out_rel, model, tools, extra="", edits=False, usage_stage=None):
        """One stage call. The final reply is the stage's output file; we save it."""
        prompt = (
            f"You are running stage `{stage}` of the ai-workflow pipeline on issue #{self.n} in this repository.\n"
            f"First read `.ai/pipeline/stages/{stage}/CONTEXT.md` and follow it exactly. It names your inputs "
            f"and the shape of your output. Read only the files it names, plus the code you need.\n"
            f"{self.skills_prompt(usage_stage or stage)}"
            f"{extra}\n"
            f"Your FINAL reply must be exactly the content of the output file, nothing before or after it: "
            f"the script saves it to `.ai-run/{out_rel}`. "
            + ("Make code changes with your edit tools; do not commit, push or switch branches."
               if edits else "Do not create or edit any files.")
        )
        perm = "acceptEdits" if edits else "default"
        cmd = ["claude", "-p", "--model", model, "--output-format", "json",
               "--permission-mode", perm, "--max-turns", str(self.models["max_turns"][usage_stage or stage]),
               "--settings", str(self.settings()), "--allowedTools", *tools]
        print(f"→ {usage_stage or stage} on {model}", flush=True)
        res = subprocess.run(cmd, input=prompt, text=True, capture_output=True, env=env_without_empty())
        try:
            data = json.loads(res.stdout)
        except ValueError:
            raise StageError(stage, f"Claude returned no JSON (exit {res.returncode}): "
                                    f"{(res.stderr or res.stdout)[-600:]}")
        data["stage"], data["model"] = usage_stage or stage, model
        self.calls += 1
        transcripts.save(f"{self.calls:02d}-{usage_stage or stage}", data.get("session_id"))
        with open(RUN / "usage.jsonl", "a") as f:
            f.write(json.dumps({k: data.get(k) for k in ("stage", "model", "subtype", "is_error", "num_turns",
                                                         "duration_ms", "total_cost_usd", "usage",
                                                         "modelUsage", "session_id")}) + "\n")
        text = (data.get("result") or "").strip()
        if data.get("is_error") or data.get("subtype") != "success" or not text:
            reason = text or data.get("subtype") or "unknown error"
            if model != self.models["fallback"] and "model" in reason.lower():
                print(f"  {model} unavailable, retrying on {self.models['fallback']}")
                return self.claude(stage, out_rel, self.models["fallback"], tools, extra, edits, usage_stage)
            raise StageError(usage_stage or stage, reason[:600])
        text = re.sub(r"^```[a-z]*\n(.*)\n```$", r"\1", text, flags=re.S)  # tolerate a fenced reply
        write(RUN / out_rel, text + "\n")
        return text

    # ---------- stages ----------
    def triage(self):
        prior = load_json(RUN / "prior_questions.json", [])
        out = self.claude("01_triage", "01_triage/output.md", self.model("01_triage"), READ_ONLY)
        meta, body = frontmatter(out)
        verdict, cx = meta.get("verdict", ""), meta.get("complexity", "")
        if verdict not in ("go", "needs-info", "not-viable") or cx not in ("simple", "complex"):
            raise StageError("01_triage", f"bad frontmatter: verdict={verdict!r} complexity={cx!r}")
        if prior and len(bullets(section(body, "Earlier questions"))) < len(prior):
            raise StageError("01_triage", f"addressed fewer than the {len(prior)} earlier questions")
        if verdict == "needs-info" and not bullets(section(body, "Questions")):
            raise StageError("01_triage", "needs-info without questions")
        self.meta["complexity"] = cx
        return verdict, section(body, "Comment")

    def plan(self):
        out = self.claude("02_plan", "02_plan/output.md", self.model("02_plan", self.meta["complexity"]),
                          READ_ONLY)
        files = [re.split(r"[:\s]", b.replace("`", ""), 1)[0] for b in bullets(section(out, "Files"))]
        files = [f for f in files if f]
        if not files:
            raise StageError("02_plan", "plan lists no files")
        bad = [f for f in files if matches(f, guard.ALWAYS + self.cfg.get("protected", []))]
        if bad:
            raise StageError("02_plan", f"plan touches protected paths: {', '.join(bad)}")

    def implement(self):
        self.claude("03_implement", "03_implement/output.md", self.model("03_implement"),
                    self.edit_tools(), edits=True)

    def run_checks(self, rnd):
        names = [k for k in ("lint", "typecheck", "test") if self.cmds.get(k)]
        log, ok = [], True
        for k in names:
            r = sh(self.cmds[k], shell=True, check=False)
            log.append(f"$ {self.cmds[k]}\n{r.stdout}\n[exit {r.returncode}]\n")
            ok = ok and r.returncode == 0
        full = "\n".join(log)
        write(RUN / "04_test" / f"round-{rnd}.full.log", full)
        write(RUN / "04_test" / f"round-{rnd}.log", "\n".join(full.splitlines()[-300:]))
        print(f"  checks round {rnd}: {'pass' if ok else 'FAIL'}", flush=True)
        return ok, [self.cmds[k] for k in names]

    def fix(self, variant, extra):
        self.fix_n += 1
        self.claude("04_test", f"04_test/fix-{self.fix_n}.md", self.model("04_fix", variant), self.edit_tools(),
                    extra=f"This is fix round {self.fix_n}. {extra}", edits=True, usage_stage="04_fix")

    def test_loop(self):
        max_rounds = int(self.cfg.get("max_test_rounds", 4))
        escalate = int(self.cfg.get("escalate_after", 2))
        rnd = self.meta.get("tests", {}).get("rounds", 0) + 1
        start = rnd
        ok, cmds = self.run_checks(rnd)
        while not ok:
            if rnd - start + 1 >= max_rounds:
                raise StageError("04_test", f"checks still failing after {rnd - start + 1} rounds "
                                            f"(see `.ai-run/04_test/round-{rnd}.log` in the run artifact)")
            variant = "escalated" if rnd - start + 1 >= escalate else "normal"
            self.fix(variant, f"Failing output: `.ai-run/04_test/round-{rnd}.log`.")
            rnd += 1
            ok, cmds = self.run_checks(rnd)
        self.meta["tests"] = {"result": "pass", "rounds": rnd, "commands": cmds}

    def snapshot_diff(self, name):
        sh(["git", "add", "--intent-to-add", "."], check=False)  # make new files show in the diff
        write(RUN / name, sh(["git", "diff", "HEAD"]).stdout)

    def review_loop(self):
        for attempt in (1, 2):
            bad = guard.violations(guard.changed_files(), self.cfg.get("protected", []))
            if bad:
                raise StageError("05_review", "changes touch protected paths: " +
                                 ", ".join(f"`{f}`" for f, _ in bad))
            self.snapshot_diff("05_review/diff.patch")
            out = self.claude("05_review", "05_review/output.md", self.model("05_review"), READ_ONLY)
            check = frontmatter(out)[0].get("check", "fail: no check line")
            write(RUN / "05_review" / "check.md", check + "\n")
            if check.strip() == "pass":
                return
            if attempt == 1:
                shutil.copy(RUN / "05_review" / "output.md", RUN / "05_review" / "output-1.md")
                self.fix("normal", "Called back by a failed review: fix the [blocking] findings in "
                                   "`.ai-run/05_review/output.md`.")
                self.test_loop()
        self.meta["draft"] = True

    def open_pr(self):
        self.snapshot_diff("06_pr/full.diff")
        write(RUN / "06_pr" / "diffstat.txt", sh(["git", "diff", "--stat", "HEAD"]).stdout)
        meta, _ = frontmatter(self.claude("06_pr", "06_pr/output.md", self.model("06_pr"), READ_ONLY))
        if not all(meta.get(k) for k in ("branch", "title", "commit")):
            raise StageError("06_pr", "output missing branch/title/commit")
        branch = re.sub(r"[^A-Za-z0-9._/-]+", "-", meta["branch"]).strip("-/") or "ai/issue"
        if self.n not in branch:
            branch += f"-{self.n}"
        write(RUN / "meta.json", json.dumps(self.meta, indent=2))
        body = pr_body.build()
        write(RUN / "pr-body.md", body)
        if self.local:
            print(f"[local] would push {branch} and open PR {meta['title']!r}; body at .ai-run/pr-body.md")
            return
        sh(["git", "checkout", "-B", branch])
        sh(["git", "add", "-A"])
        sh(["git", "commit", "-m", meta["commit"], "-m", f"Refs #{self.n}"])
        sh(["git", "push", "--force-with-lease", "-u", "origin", branch])
        existing = json.loads(sh(["gh", "pr", "list", "--head", branch, "--json", "url"]).stdout)
        if existing:
            url = existing[0]["url"]
            sh(["gh", "pr", "edit", url, "--title", meta["title"], "--body-file", str(RUN / "pr-body.md")])
        else:
            args = ["gh", "pr", "create", "--base", self.meta["base"], "--head", branch,
                    "--title", meta["title"], "--body-file", str(RUN / "pr-body.md")]
            url = sh(args + (["--draft"] if self.meta["draft"] else [])).stdout.strip().splitlines()[-1]
        r = sh(["gh", "pr", "edit", url, "--add-reviewer", self.labeler], check=False)
        if r.returncode:
            print(f"  couldn't request @{self.labeler} as reviewer (GitHub won't request the PR's own author)")
        print(f"PR: {url}")

    # ---------- main ----------
    def run(self):
        RUN.mkdir(exist_ok=True)
        write(RUN / "meta.json", json.dumps(self.meta, indent=2))
        self.label(add=["ai-in-progress"], remove=["ai-todo", "ai-needs-info", "ai-failed"])
        if self.issue_json:
            fetch_issue.main(["--from-json", self.issue_json])
        else:
            fetch_issue.main([self.n])
        self.check_skills()
        if self.cmds.get("setup"):
            r = sh(self.cmds["setup"], shell=True, check=False)
            if r.returncode:
                raise StageError("setup", f"`{self.cmds['setup']}` failed:\n{r.stdout[-600:]}")

        verdict, text = self.triage()
        if verdict != "go":
            how = ("Reply in this thread (or edit the issue), then add the `ai-todo` label again. "
                   "The next run reads the whole thread, including your replies."
                   if verdict == "needs-info" else "")
            intro = ("I need more information before I can work on this."
                     if verdict == "needs-info" else "I can't do this one automatically.")
            self.comment(f"{TRIAGE_MARKER}{verdict} -->\n@{self.labeler} {intro}\n\n{text}\n\n{how}".strip())
            if verdict == "needs-info":
                self.label(add=["ai-needs-info"])
            return
        self.plan()
        self.implement()
        self.test_loop()
        self.review_loop()
        self.open_pr()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", required=True)
    ap.add_argument("--labeler", required=True)
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--issue-json")
    args = ap.parse_args()
    p = Pipeline(args)
    code = 0
    try:
        p.run()
    except StageError as e:
        code = 1
        p.label(add=["ai-failed"])
        p.comment(f"@{p.labeler} The AI run stopped at **{e.stage}**: {e.reason}{run_link()}")
    except Exception as e:  # noqa: BLE001 — always report back on the issue
        code = 1
        p.label(add=["ai-failed"])
        p.comment(f"@{p.labeler} The AI run crashed: `{type(e).__name__}: {str(e)[:400]}`{run_link()}")
        raise
    finally:
        p.label(remove=["ai-in-progress"])
    sys.exit(code)


def run_link():
    s, r, i = (os.environ.get(k) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    return f"\n\n[Run log and artifacts]({s}/{r}/actions/runs/{i})" if s and r and i else ""


if __name__ == "__main__":
    main()
