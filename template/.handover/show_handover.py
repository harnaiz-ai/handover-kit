#!/usr/bin/env python3
"""SessionStart hook for Claude Code and Codex: print the handover files.

Both tools add this script's standard output to the new session's context.
"""
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 4000  # characters per file, to keep the start of a session light


def commits_since_update(path):
    """Commits made since the file last changed, or None if unknown."""
    def git(*args):
        return subprocess.run(["git", "-C", str(HERE), *args], capture_output=True,
                              text=True, timeout=10, check=True).stdout.strip()
    try:
        last = git("log", "-1", "--format=%H", "--", str(path))
        return int(git("rev-list", "--count", f"{last}..HEAD")) if last else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


for name in ("HANDOVER.md", "DECISIONS.md"):
    path = HERE / name
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        print(f"[handover] {name} is missing. Ask before assuming the project state.\n")
        continue
    age = commits_since_update(path)
    print(f"[handover] {name}, " + ("age unknown (not committed yet)" if age is None
                                    else f"{age} commit(s) made since its last update"))
    print(text[:LIMIT])
    if len(text) > LIMIT:
        print(f"[handover] Cut at {LIMIT} characters. Read the full file: .handover/{name}")
    print()
