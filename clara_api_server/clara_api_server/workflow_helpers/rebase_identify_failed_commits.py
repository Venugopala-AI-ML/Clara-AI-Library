#!/usr/bin/env python3

import os
import re
import sys
from pathlib import Path

from commitizen.config import read_cfg
from commitizen.config.base_config import BaseConfig
from commitizen.cz import registry
from commitizen.cz.base import BaseCommitizen

comment_line_pattern: re.Pattern = re.compile(r"^(?:\s*#.*)?$")
todo_line_pattern: re.Pattern = re.compile(r"^([^\s#]+)\s+(\S+)\s+(.+)$")


def main() -> None:
    """Check commit messages in the current interactive rebase."""
    git_todo_file = Path(".git/rebase-merge/git-rebase-todo")

    if not os.path.exists(git_todo_file):
        print("❌ Not in an interactive rebase (or todo file missing).")
        exit(1)

    config: BaseConfig
    config = read_cfg()
    cz: BaseCommitizen
    cz = registry[config.settings['name']]
    schema_pattern: re.Pattern
    schema_pattern = re.compile(cz.schema_pattern)
    allowed_prefixes = config.settings.get('allowed_prefixes', [])
    failures = []

    def is_valid(msg: str) -> bool:
        """Check if the commit message is valid."""
        first_line = msg.splitlines()[0].split("#", 1)[0].strip()
        if cz.config.settings.get("allow_abort", False) and first_line == "":
            return True
        # allowed-prefix shortcut
        for prefix in allowed_prefixes:
            if first_line.startswith(prefix):
                return True
        # regex match
        return bool(schema_pattern.match(first_line))
        
    with open(git_todo_file, "r") as f:
        for line in f:
            line = line.strip()
            comment_mo = comment_line_pattern.match(line)
            if comment_mo:
                print(line)
                continue
            todo_mo: re.Match
            todo_mo = todo_line_pattern.match(line)
            if comment_mo:
                action = todo_mo.group(1)
                commit_hash = todo_mo.group(2)
                commit_msg = todo_mo.group(3)
            else:
                import warnings
                warnings.warn(f"Invalid line format: {line}", stacklevel=0)
                continue

            # Check commit message format
            if is_valid(commit_msg):
                print(f"✅ OK: {commit_hash} - \"{commit_msg}\"", file=sys.stderr)
                print(f"{action} {commit_hash} {commit_msg}")
            else:
                print(f"❌ INVALID: {commit_hash} - \"{commit_msg}\"", file=sys.stderr)
                print(f"reword {commit_hash} {commit_msg}")
                failures.append((commit_hash, commit_msg))

    print()
    if failures:
        print(f"❗ {len(failures)} commit(s) failed commitizen check.", file=sys.stderr)
        exit(1)
    else:
        print("✅ All commit messages pass commitizen rules.")
        exit(0)


if __name__ == "__main__":
    main()
