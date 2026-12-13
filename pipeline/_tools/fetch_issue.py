"""Rebuild .ai-run/issue.md and prior_questions.json from the live issue thread.

Runs at the start of every run, so a re-label always sees edits and new replies.
  python3 .ai/pipeline/_tools/fetch_issue.py <issue-number>            (uses gh)
  python3 .ai/pipeline/_tools/fetch_issue.py --from-json issue.json    (offline / tests)
"""
import json
import sys

from common import RUN, TRIAGE_MARKER, bullets, section, sh, write


def fetch(number):
    out = sh(["gh", "issue", "view", str(number), "--json",
              "number,title,body,author,url,labels,comments"]).stdout
    return json.loads(out)


def build(issue):
    comments = issue.get("comments") or []
    last_triage = max((i for i, c in enumerate(comments) if TRIAGE_MARKER in (c.get("body") or "")),
                      default=None)
    prior_questions = []
    if last_triage is not None:
        body = comments[last_triage]["body"]
        if f"{TRIAGE_MARKER}needs-info" in body:
            prior_questions = bullets(section(body, "Questions"))

    lines = [f"# Issue #{issue['number']}: {issue['title']}", "",
             f"URL: {issue.get('url', '')}  ",
             f"Opened by: @{(issue.get('author') or {}).get('login', '?')}", "",
             "## Body (current version)", "", (issue.get("body") or "_(empty)_").strip(), ""]
    if prior_questions:
        lines += ["## Questions asked by the last triage", ""] + [f"- {q}" for q in prior_questions] + [""]
    lines += ["## Thread", ""]
    if not comments:
        lines.append("_(no comments)_")
    for i, c in enumerate(comments):
        who = (c.get("author") or {}).get("login", "?")
        tag = ""
        if TRIAGE_MARKER in (c.get("body") or ""):
            tag = "  [AI TRIAGE COMMENT]"
        elif last_triage is not None and i > last_triage:
            tag = "  [NEW SINCE LAST TRIAGE]"
        lines += [f"### Comment {i + 1}: @{who}, {c.get('createdAt', '')}{tag}", "",
                  (c.get("body") or "").strip(), ""]
    return "\n".join(lines) + "\n", prior_questions


def main(argv):
    if argv[:1] == ["--from-json"]:
        issue = json.loads(open(argv[1]).read())
    else:
        issue = fetch(argv[0])
    text, questions = build(issue)
    write(RUN / "issue.md", text)
    write(RUN / "prior_questions.json", json.dumps(questions, indent=2) + "\n")
    print(f"issue.md written; {len(questions)} prior question(s)")


if __name__ == "__main__":
    main(sys.argv[1:])
