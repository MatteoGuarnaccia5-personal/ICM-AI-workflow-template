"""Build the PR description from .ai-run/. Shape documented in _shared/pr-body.md.

  python3 .ai/pipeline/_tools/pr_body.py > body.md
Reads .ai-run/meta.json, .ai-run/usage.jsonl and each stage's output.md.
"""
import json
import os
import re
from collections import OrderedDict

from common import RUN, load_json, section, strip_frontmatter

MAX_BODY = 60000          # GitHub's limit is 65,536 characters
MAX_DETAILS = 8000        # per stage block
STAGES = [("01_triage", "Triage"), ("02_plan", "Plan"), ("03_implement", "Implementation"),
          ("04_test", "Test & fix rounds"), ("05_review", "Review"), ("06_pr", "PR")]


def read(rel):
    p = RUN / rel
    return p.read_text() if p.exists() else ""


def usage_rows():
    """Aggregate usage.jsonl by (stage, model). Each line is one claude -p call."""
    rows = OrderedDict()
    path = RUN / "usage.jsonl"
    if not path.exists():
        return rows
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        call = json.loads(line)
        per_model = call.get("modelUsage") or {
            call.get("model", "?"): {
                "inputTokens": call.get("usage", {}).get("input_tokens", 0),
                "outputTokens": call.get("usage", {}).get("output_tokens", 0),
                "cacheReadInputTokens": call.get("usage", {}).get("cache_read_input_tokens", 0),
                "cacheCreationInputTokens": call.get("usage", {}).get("cache_creation_input_tokens", 0),
                "costUSD": call.get("total_cost_usd", 0)}}
        first = True
        for model, u in per_model.items():
            r = rows.setdefault((call["stage"], model), dict(calls=0, inp=0, out=0, cr=0, cw=0,
                                                           cost=0.0, turns=0, ms=0))
            r["inp"] += u.get("inputTokens", 0)
            r["out"] += u.get("outputTokens", 0)
            r["cr"] += u.get("cacheReadInputTokens", 0)
            r["cw"] += u.get("cacheCreationInputTokens", 0)
            r["cost"] += float(u.get("costUSD", 0) or 0)
            if first:  # turns, time and call count belong to the call, not to each model in it
                r["calls"] += 1
                r["turns"] += call.get("num_turns", 0) or 0
                r["ms"] += call.get("duration_ms", 0) or 0
                first = False
    return rows


def usage_table(subscription):
    rows = usage_rows()
    if not rows:
        return "_No usage recorded._"
    cost_head = "USD"
    out = [f"| Stage | Model | Calls | Input | Output | Cache read | Cache write | {cost_head} | Turns | Time |",
           "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|"]
    tot = dict(calls=0, inp=0, out=0, cr=0, cw=0, cost=0.0, turns=0, ms=0)
    by_model = OrderedDict()
    for (stage, model), r in rows.items():
        out.append(f"| {stage} | `{model}` | {r['calls']} | {r['inp']:,} | {r['out']:,} | {r['cr']:,} | "
                   f"{r['cw']:,} | {r['cost']:.4f} | {r['turns']} | {r['ms'] / 1000:.0f}s |")
        for k in tot:
            tot[k] += r[k]
        by_model[model] = by_model.get(model, 0.0) + r["cost"]
    out.append(f"| **Total** | | {tot['calls']} | {tot['inp']:,} | {tot['out']:,} | {tot['cr']:,} | "
               f"{tot['cw']:,} | **{tot['cost']:.4f}** | {tot['turns']} | {tot['ms'] / 1000:.0f}s |")
    out += ["", "Cost by model: " + ", ".join(f"`{m}` ${c:.4f}" for m, c in by_model.items())]
    return "\n".join(out)


def details(title, text):
    text = text.strip() or "_(no output)_"
    if len(text) > MAX_DETAILS:
        text = text[:MAX_DETAILS] + "\n\n_…truncated; full file in the Actions run artifact._"
    return f"<details><summary>{title}</summary>\n\n{text}\n\n</details>"


def test_outputs():
    d = RUN / "04_test"
    if not d.exists():
        return ""
    return "\n\n".join(f"#### {p.name}\n\n{p.read_text().strip()}" for p in sorted(d.glob("fix-*.md")))


def build():
    meta = load_json(RUN / "meta.json", {})
    pr = strip_frontmatter(read("06_pr/output.md"))
    review = read("05_review/output.md")
    review_check = read("05_review/check.md").strip().splitlines()[:1] or ["(not run)"]
    parts = []
    if meta.get("draft"):
        parts.append("> [!WARNING]\n> Review failed twice; opened as draft. Blocking findings:\n>\n" +
                     "\n".join("> " + l for l in section(review, "Findings").splitlines()))
    parts.append(f"Closes #{meta.get('issue', '?')}")
    srv, repo, run_id = (os.environ.get(k) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    if srv and repo and run_id:
        parts.append(f"Want to see how this was done? View the logs [here]({srv}/{repo}/actions/runs/{run_id}).")
    # "Closes #n" is already at the top; drop any copy the PR stage put in the summary.
    summary = "\n".join(l for l in section(pr, "Summary").splitlines()
                        if not re.search(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+", l, re.I))
    parts.append("## Summary\n\n" + (summary.strip() or "_(none)_"))
    learnings = section(pr, "Learnings")
    if learnings:
        parts.append(details("Proposed ICM updates", learnings))
    subscription = meta.get("auth") == "subscription"
    total = sum(r["cost"] for r in usage_rows().values())
    skills = meta.get("skills") or {}
    skills_line = ("\n\nSkills loaded: " + "; ".join(f"`{s}` {', '.join(n)}" for s, n in skills.items())
                   if skills else "")
    parts.append(details(f"Usage & cost: ${total:.2f}" + (" (API-equivalent, not billed)" if subscription else ""),
                         usage_table(subscription) + skills_line))
    blocks = []
    for stage, title in STAGES:
        body = test_outputs() if stage == "04_test" else strip_frontmatter(read(f"{stage}/output.md"))
        if stage == "05_review" and body:
            body += f"\n\n`check.md`: {review_check[0]}"
        if body.strip():
            blocks.append(details(f"{stage}: {title}", body))
    parts.append(details("Stage outputs", "\n\n".join(blocks)))
    parts.append("<sub>Generated by ai-workflow v%s</sub>" % meta.get("version", "?"))
    body = "\n\n".join(parts)
    return body if len(body) <= MAX_BODY else body[:MAX_BODY] + "\n\n_…truncated._"


if __name__ == "__main__":
    print(build())
