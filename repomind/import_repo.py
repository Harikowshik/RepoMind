"""Fetch a GitHub project into a new checkout without running project code."""
import argparse
import os
import re
import subprocess
from pathlib import Path


def clone_command(repo, destination):
    slug = repo.removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}", slug):
        raise ValueError("Expected GitHub owner/repository")
    path = Path(destination).resolve()
    if path.exists():
        raise ValueError("Choose a new directory")
    return ["git", "-c", "credential.interactive=false", "clone", "--depth=50",
            "--single-branch", "--no-tags", "--no-recurse-submodules", "--",
            f"https://github.com/{slug}.git", str(path)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        command = clone_command(args.repo, args.destination)
        subprocess.run(command, check=True, env={**os.environ, "GIT_TERMINAL_PROMPT":"0",
                                                "GIT_LFS_SKIP_SMUDGE":"1"})
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f'Inspect with: python -m repomind "{args.destination}"')


if __name__ == "__main__":
    main()
