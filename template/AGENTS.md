# Project instructions

These rules apply to every coding agent working in this repository.
Claude Code reads them through `CLAUDE.md`; Codex reads this file directly.

## Before you start

1. Read `.handover/HANDOVER.md`. It says what is done, what is next and what is off limits.
2. Read `.handover/DECISIONS.md`. Do not reopen a decision marked `decided` or `refused` until its `Reopen when` condition is met. Then ask me: a reopened question is not an approval.
3. Check the handover against the repository. If they disagree, trust the repository and say so.

## While you work

- Keep plans separate from finished work. "Done" needs a file, a commit or a test result.
- When I choose or refuse something, add it to `DECISIONS.md` with my reason and when to reopen it. If I gave no condition, write `unspecified`. Do not invent one.
- When you need a decision from me, add it as `waiting` and continue with work that does not depend on it.

## Before you stop

Update `.handover/HANDOVER.md` so that another agent can continue without asking me to explain again.
Replace old content instead of adding to it. Never write secrets or personal data in these files.

## About this project

- Purpose: <one sentence>
- Run the tests: `<command>`
- Do not touch: <paths or systems>
