#!/usr/bin/env bash
# Copy-install ai-workflow into a repo.   ./install.sh /path/to/repo [--labels]
#   .ai/pipeline/           replaced every time (package-owned factory)
#   .ai/repo/               created once from templates, never overwritten (repo-owned; includes skills/)
#   .github/workflows/ai-issue.yml   created once; if yours differs, the new one lands as .new
#   AGENTS.md, CLAUDE.md    created only if missing
#   .gitignore              gets .ai-run/
#   --labels                create the ai-* labels with gh
set -euo pipefail
PKG="$(cd "$(dirname "$0")" && pwd)"
REPO="${1:?usage: install.sh /path/to/repo [--labels]}"
REPO="$(cd "$REPO" && pwd)"
[ -d "$REPO/.git" ] || { echo "not a git repo: $REPO" >&2; exit 1; }

mkdir -p "$REPO/.ai" "$REPO/.github/workflows"
rm -rf "$REPO/.ai/pipeline"
cp -R "$PKG/pipeline" "$REPO/.ai/pipeline"
find "$REPO/.ai/pipeline" -name '__pycache__' -prune -exec rm -rf {} +
cp "$PKG/VERSION" "$REPO/.ai/VERSION"
echo "✓ .ai/pipeline (v$(cat "$PKG/VERSION"))"

if [ -d "$REPO/.ai/repo" ]; then echo "• .ai/repo exists, left alone"
else cp -R "$PKG/templates/repo" "$REPO/.ai/repo"; echo "✓ .ai/repo from template (run bootstrap next)"; fi
[ -d "$REPO/.ai/repo/skills" ] || { cp -R "$PKG/templates/repo/skills" "$REPO/.ai/repo/skills"; echo "✓ .ai/repo/skills (empty shelf + catalog)"; }

WF="$REPO/.github/workflows/ai-issue.yml"
if [ ! -f "$WF" ]; then cp "$PKG/templates/ai-issue.yml" "$WF"; echo "✓ $(basename "$WF")"
elif ! cmp -s "$PKG/templates/ai-issue.yml" "$WF"; then
  cp "$PKG/templates/ai-issue.yml" "$WF.new"; echo "• workflow differs from package: compare with ai-issue.yml.new and merge by hand"
fi

if [ ! -f "$REPO/AGENTS.md" ]; then cp "$PKG/pipeline/bootstrap/AGENTS.template.md" "$REPO/AGENTS.md"; echo "✓ AGENTS.md from template"
else echo "• AGENTS.md exists; bootstrap will restructure it"; fi

if [ ! -f "$REPO/CLAUDE.md" ]; then echo "@AGENTS.md" > "$REPO/CLAUDE.md"; echo "✓ CLAUDE.md → @AGENTS.md"
elif ! grep -q "AGENTS.md" "$REPO/CLAUDE.md"; then echo "• CLAUDE.md has its own content; bootstrap will move it into AGENTS.md"; fi

touch "$REPO/.gitignore"
grep -qxF ".ai-run/" "$REPO/.gitignore" || { printf '\n# ai-workflow run outputs\n.ai-run/\n' >> "$REPO/.gitignore"; echo "✓ .gitignore += .ai-run/"; }

if [ "${2:-}" = "--labels" ]; then
  ( cd "$REPO"
    gh label create ai-todo        --color 5319e7 --description "Hand this issue to the AI pipeline" --force
    gh label create ai-in-progress --color fbca04 --description "AI pipeline running" --force
    gh label create ai-needs-info  --color d93f0b --description "AI needs answers; reply then re-add ai-todo" --force
    gh label create ai-failed      --color b60205 --description "AI run stopped; see comment" --force )
  echo "✓ labels"
fi
echo "Next: run bootstrap (see README step 3)."
