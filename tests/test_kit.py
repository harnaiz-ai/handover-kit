"""Run with: python3 -m unittest discover tests"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "template"

REFUSED = [
    "git reset --hard", "git reset --hard HEAD~1", "cd app && git reset --hard",
    "git -C app reset --hard", "git clean -fd", "git clean --force", "git push --force",
    "git push -f origin main", "git push origin +main", "git checkout -- a.txt",
    "git checkout .", "git restore a.txt", "git restore --staged --worktree a.txt",
    "git stash drop", "git stash clear", "echo ok\ngit reset --hard",
    "echo $(git reset --hard)", "git status; git clean -xdf", "sudo git reset --hard",
    "git checkout -f", "git checkout -f main", "git checkout HEAD a.txt", "git switch -f main",
    "git switch --discard-changes main", "git push --mirror", "git push --delete origin old",
    "git push -d origin old", "git push origin :old", "git branch -D old",
    "git branch --delete --force old", "git worktree remove --force ../old",
    "/usr/bin/git reset --hard", "sudo -u bob git reset --hard", "GIT_PAGER=cat git reset --hard",
    "env -u X A=1 git clean -f", "git restore -SW a.txt", "git restore -S -W a.txt",
]
ALLOWED = [
    "git status", "git reset HEAD a.txt", "git clean -n", "git clean -nfd",
    "git push origin main", "git push --force-with-lease", "git checkout main",
    "git checkout -b fix", "git restore --staged a.txt", "git stash", "git stash pop",
    'git commit -m "explain why git reset --hard is refused"', "ls -la",
    "grep -rn 'git clean -f' docs", "git restore -S a.txt", "echo git reset --hard",
    "git checkout -b fix origin/main", "git switch main", "git switch -c fix", "git branch -d old",
    "git branch", "git worktree remove ../old", "git push -u origin main", "git push origin HEAD:main",
]


class Kit(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        shutil.copytree(TEMPLATE, self.dir, dirs_exist_ok=True)
        (self.dir / "sub").mkdir()
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "start")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=self.dir, check=True, capture_output=True)

    def hook(self, tool, event, payload):
        """Run the command exactly as written in the tool's own config file."""
        config = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json"}[tool]
        entry = json.loads((self.dir / config).read_text())["hooks"][event][0]
        env = dict(os.environ)
        env.pop("CLAUDE_PROJECT_DIR", None)
        if tool == "claude":
            env["CLAUDE_PROJECT_DIR"] = str(self.dir)
        return subprocess.run(entry["hooks"][0]["command"], shell=True, cwd=self.dir / "sub",
                              env=env, input=payload, text=True, capture_output=True)

    def guard(self, tool, command):
        return self.hook(tool, "PreToolUse", json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": command}}))

    def test_refused(self):
        for command in REFUSED:
            with self.subTest(command):
                result = self.guard("claude", command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Refused", result.stderr)

    def test_allowed(self):
        for command in ALLOWED:
            with self.subTest(command):
                result = self.guard("claude", command)
                self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_codex_gets_the_same_answers(self):
        self.assertEqual(self.guard("codex", "git reset --hard").returncode, 2)
        self.assertEqual(self.guard("codex", "git status").returncode, 0)

    def test_unreadable_input_is_reported(self):
        for payload in ("not json", "{}", '{"tool_input": {"command": "echo \'open"}}'):
            with self.subTest(payload):
                result = self.hook("claude", "PreToolUse", payload)
                self.assertEqual(result.returncode, 1)
                self.assertIn("not checked", result.stderr)

    def test_session_start(self):
        self.git("commit", "-q", "--allow-empty", "-m", "later")
        for tool in ("claude", "codex"):
            with self.subTest(tool):
                out = self.hook(tool, "SessionStart", "{}").stdout
                self.assertIn("HANDOVER.md, 1 commit(s) made since", out)
                self.assertIn("## Next step", out)
                self.assertIn("# Decisions", out)

    def test_session_start_missing_and_long_files(self):
        (self.dir / ".handover/DECISIONS.md").unlink()
        (self.dir / ".handover/HANDOVER.md").write_text("x" * 5000)
        out = self.hook("claude", "SessionStart", "{}").stdout
        self.assertIn("DECISIONS.md is missing", out)
        self.assertIn("Cut at 4000 characters", out)


if __name__ == "__main__":
    unittest.main()
