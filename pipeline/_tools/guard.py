"""Fail if the working tree changes any protected path or .env file.

  python3 .ai/pipeline/_tools/guard.py        exit 0 = clean, 1 = violation (paths printed)
"""
import sys

from common import matches, repo_config, sh

ALWAYS = [".env", ".env.*", "*.env"]


def changed_files():
    tracked = sh(["git", "diff", "--name-only", "HEAD"]).stdout.split()
    untracked = sh(["git", "ls-files", "--others", "--exclude-standard"]).stdout.split()
    return sorted(set(tracked + untracked))


def violations(files, protected):
    pats = ALWAYS + list(protected)
    return [(f, m) for f in files for m in [matches(f, pats)] if m]


def main():
    bad = violations(changed_files(), repo_config().get("protected", []))
    for f, pat in bad:
        print(f"PROTECTED: {f} (matches {pat})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
