#!/usr/bin/env python3
"""PreToolUse hook for Claude Code and Codex: refuse git commands that lose work.

Exit code 2 refuses the command and sends the reason back to the agent.
This is a guardrail against accidents, not a security boundary: a script or an
alias can still run these commands.
"""
import json
import re
import shlex
import sys

# git options placed before the subcommand that take a separate value
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
# commands that run another command, with their options that take a value
PREFIXES = {"sudo": {"-u", "-g"}, "env": {"-u", "-C"}, "command": set(), "nohup": set(),
            "time": set()}


def simple_commands(line):
    """Split a shell line into simple commands, respecting quotes."""
    lexer = shlex.shlex(line.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    current = []
    for token in lexer:
        if token and set(token) <= set("();<>|&"):
            yield current
            current = []
        else:
            current.append(token)
    yield current


def short(args, letter):
    return any(re.fullmatch(r"-[A-Za-z]+", a) and letter in a for a in args)


def git_arguments(words):
    """Return what follows git when the command runs git, else None."""
    words = list(words)
    while words:
        name = words[0].rsplit("/", 1)[-1]
        if name == "git":
            return words[1:]
        if re.match(r"[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        elif name in PREFIXES:
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[2:] if words[0] in PREFIXES[name] else words[1:]
        else:
            return None
    return None


def reason_to_refuse(words):
    args = git_arguments(words)
    while args and args[0].startswith("-"):
        args = args[2:] if args[0] in GIT_VALUE_OPTIONS else args[1:]
    if not args:
        return None
    sub, args = args[0], args[1:]
    force = "--force" in args or short(args, "f")
    names = [a for a in args if not a.startswith("-")]
    if sub == "reset" and "--hard" in args:
        return "git reset --hard discards uncommitted work"
    if sub == "clean" and force and not ("--dry-run" in args or short(args, "n")):
        return "git clean -f deletes untracked files"
    if sub == "push":
        if force or any(a.startswith("+") for a in args):
            return "a forced push can erase commits on the remote"
        if "--mirror" in args or "--delete" in args or short(args, "d") \
                or any(a.startswith(":") and len(a) > 1 for a in args):
            return "this push can delete branches on the remote"
    if sub == "checkout":
        creates = "--orphan" in args or short(args, "b") or short(args, "B")
        if force or "--" in args or "." in args or (len(names) > 1 and not creates):
            return "this git checkout discards uncommitted work"
    if sub == "switch" and (force or "--discard-changes" in args):
        return "this git switch discards uncommitted work"
    if sub == "restore":
        staged = "--staged" in args or short(args, "S")
        if not staged or "--worktree" in args or short(args, "W"):
            return "git restore discards uncommitted work"
    if sub == "stash" and args[:1] and args[0] in ("drop", "clear"):
        return "this deletes stashed work"
    if sub == "branch" and (short(args, "D") or
                            (force and ("--delete" in args or short(args, "d")))):
        return "this can delete a branch that was never merged"
    if sub == "worktree" and args[:1] == ["remove"] and force:
        return "this deletes a worktree with its uncommitted work"
    return None


def main():
    try:
        command = json.load(sys.stdin)["tool_input"]["command"]
        found = [r for r in map(reason_to_refuse, simple_commands(command)) if r]
    except (ValueError, KeyError, TypeError) as error:
        # Do not pretend the command was checked.
        print(f"[guard] command not checked: {error}", file=sys.stderr)
        return 1
    if found:
        print(f"Refused: {found[0]}. Ask the user to run it, or commit the work first.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
