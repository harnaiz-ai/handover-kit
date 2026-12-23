# Handover kit for Claude Code and Codex

Use Claude Code and Codex on the same repository without explaining the project again at each switch.

The kit is a few text files and two small Python scripts. Both tools read the same instructions, start from the same handover, and refuse the same destructive git commands.

## What you get

| File | Role |
|---|---|
| `AGENTS.md` | Shared instructions. Codex reads it directly. |
| `CLAUDE.md` | One line that imports `AGENTS.md`, so there is one version to maintain. |
| `.handover/HANDOVER.md` | Mission, accepted state, next step, boundaries. |
| `.handover/DECISIONS.md` | What you decided or refused, with your reasons. |
| `.handover/show_handover.py` | Shows both files to each new session, with the number of commits made since they changed. |
| `.handover/guard.py` | Refuses git commands that lose work, such as `git reset --hard` or `git push --force`. |
| `.claude/settings.json`, `.codex/hooks.json` | Connect the two scripts to each tool. |

## Install

You need Python 3 and a git repository. From a clone of this kit:

```sh
cp -Rn template/. /path/to/your/project/
```

`-n` keeps your existing files (recent Linux versions print a warning about it, the copy still works). If you already have an `AGENTS.md`, a `CLAUDE.md` or hook settings, merge those by hand.

Then:

1. Fill in the `<placeholders>` in `AGENTS.md` and `HANDOVER.md`.
2. Commit the files.
3. In Codex, trust the project, then run `/hooks` to review and trust the two hooks. Codex skips them until you do. If your company only allows managed hooks, Codex ignores them.

## Try it

Start a new session in either tool and ask:

> What is the next step here, and what have I already refused?

The answer should come from your handover files, without you explaining anything.

## Limits

- The agent updates the handover because the instructions ask it to. Nothing forces it. The commit count tells you when the file may be out of date.
- The guard prevents accidents. It is not a security boundary: a script, an alias, backticks or `bash -c "…"` can still run the same commands.
- `git checkout a.txt` is allowed, because the guard cannot tell a file from a branch name.
- A command whose quotes the guard cannot parse is not checked. It runs, with a warning.
- Tested in a real Claude Code session on Linux. Not tested in a real Codex session yet, nor on Windows.

Run the tests with `python3 -m unittest discover tests`.

## Where this comes from

I use both tools on the same projects, and the switch is where I lose time. This kit does the simple part by hand.

I am also building [Harnaiz](https://harnaiz.com/join-harnaiz), an open-source layer planned to run the official Claude Code and Codex with the same memory, rules and decisions. It is not released yet. The link lets you leave an email to hear when its repository opens.

MIT licence. Not affiliated with Anthropic or OpenAI.
