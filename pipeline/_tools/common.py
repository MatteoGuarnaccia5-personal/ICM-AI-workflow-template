"""Shared helpers for the pipeline scripts. Standard library only; Python 3.9+."""
import fnmatch
import json
import os
import subprocess
from pathlib import Path

ROOT = Path.cwd()                      # scripts run from the repo root
PIPELINE = ROOT / ".ai" / "pipeline"
RUN = ROOT / ".ai-run"
REPO_CONFIG = ROOT / ".ai" / "repo" / "config.json"
TRIAGE_MARKER = "<!-- ai-triage:"      # every triage comment starts with this


class StageError(Exception):
    """A stage or its check failed; message is posted on the issue."""

    def __init__(self, stage, reason):
        super().__init__(f"{stage}: {reason}")
        self.stage, self.reason = stage, reason


def sh(cmd, check=True, input=None, env=None, shell=False):
    """Run a command, return CompletedProcess with text output."""
    return subprocess.run(cmd, check=check, input=input, text=True, env=env, shell=shell,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT if shell else subprocess.PIPE)


def load_json(path, default=None):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else default


def write(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def frontmatter(text):
    """Parse a leading '---' block of 'key: value' lines. Returns (dict, body)."""
    lines = text.lstrip().splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta = {}
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return meta, "\n".join(lines[i + 1:]).lstrip("\n")
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return {}, text


def strip_frontmatter(text):
    return frontmatter(text)[1]


def section(text, heading):
    """Return the body under '## heading' (or '### heading') up to the next heading of same/higher level."""
    out, level, grab = [], None, False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#"):
            hashes = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[hashes:].strip()
            if grab and hashes <= level:
                break
            if title.lower() == heading.lower():
                grab, level = True, hashes
                continue
        if grab:
            out.append(line)
    return "\n".join(out).strip()


def bullets(text):
    return [l.strip()[2:].strip() for l in text.splitlines() if l.strip().startswith(("- ", "* "))]


def matches(path, patterns):
    """gitignore-ish: a pattern without '/' matches the basename anywhere; '**/' may match zero dirs."""
    name = path.rsplit("/", 1)[-1]
    for pat in patterns:
        cands = [pat]
        if pat.startswith("**/"):
            cands.append(pat[3:])
        for c in cands:
            if "/" not in c and fnmatch.fnmatch(name, c):
                return pat
            if fnmatch.fnmatch(path, c):
                return pat
    return None


def repo_config():
    cfg = load_json(REPO_CONFIG)
    if cfg is None:
        raise StageError("setup", f"missing {REPO_CONFIG.relative_to(ROOT)}; run install.sh and bootstrap")
    return cfg


def env_without_empty():
    """Drop empty auth vars so Claude Code doesn't treat an empty ANTHROPIC_API_KEY as set."""
    env = dict(os.environ)
    for k in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
        if not env.get(k):
            env.pop(k, None)
    return env
