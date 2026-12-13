"""Keep each Claude call's full transcript in the run folder, so the run artifact shows how the change was made.

Claude Code writes every session to <config dir>/projects/<encoded cwd>/<session_id>.jsonl on the machine it
runs on. In GitHub Actions that machine is deleted after the run, so we copy the file into
.ai-run/transcripts/ (raw .jsonl) and render a readable .md next to it.
"""
import glob
import json
import os
import shutil

from common import RUN, write

MAX_RESULT = 2000   # characters of each tool result kept in the .md (the .jsonl keeps everything)


def find(session_id):
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    hits = glob.glob(os.path.join(base, "projects", "*", f"{session_id}.jsonl"))
    return hits[0] if hits else None


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(_text(c.get("text") or c.get("content") or "") if isinstance(c, dict) else str(c)
                         for c in content)
    return str(content or "")


def _clip(s, n=MAX_RESULT):
    s = s.strip()
    return s if len(s) <= n else s[:n] + f"\n… ({len(s) - n} more characters in the .jsonl)"


def render(jsonl_path, title):
    out = [f"# {title}", "", "Readable transcript of one Claude call. The raw file is the `.jsonl` beside this one.", ""]
    with open(jsonl_path) as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            msg = entry.get("message") or {}
            role = msg.get("role") or entry.get("type")
            content = msg.get("content")
            blocks = content if isinstance(content, list) else [{"type": "text", "text": content}] if content else []
            for b in blocks:
                if not isinstance(b, dict):
                    continue
                kind = b.get("type")
                if kind == "text" and (b.get("text") or "").strip():
                    who = "Claude" if role == "assistant" else "Prompt"
                    out += [f"### {who}", "", _clip(b["text"], 6000), ""]
                elif kind == "tool_use":
                    args = json.dumps(b.get("input") or {}, indent=2)
                    out += [f"### Tool: `{b.get('name')}`", "", "```json", _clip(args), "```", ""]
                elif kind == "tool_result":
                    label = "Tool error" if b.get("is_error") else "Result"
                    out += [f"<details><summary>{label}</summary>", "", "```", _clip(_text(b.get("content"))),
                            "```", "", "</details>", ""]
    return "\n".join(out)


def save(label, session_id):
    """Copy and render the transcript for one call. Never fails the run: a missing transcript is noted instead."""
    if not session_id:
        return
    dest = RUN / "transcripts"
    src = find(session_id)
    if not src:
        write(dest / f"{label}.missing.txt", f"No transcript found for session {session_id}.\n")
        return
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dest / f"{label}.jsonl")
    try:
        write(dest / f"{label}.md", render(src, label))
    except Exception as e:  # noqa: BLE001  rendering is a convenience; the raw copy is what matters
        write(dest / f"{label}.md", f"# {label}\n\nCouldn't render ({e}); see {label}.jsonl.\n")
