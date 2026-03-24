import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Any

import click
import toml
from urlpath import URL


class BumpVersionType(StrEnum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    PRE_RELEASE = "pre-release"
    NONE = ""


@dataclass
class CommitFile:
    sha: str
    filename: Path
    status: str
    additions: int
    deletions: int
    changes: int
    blob_url: URL
    raw_url: URL
    contents_url: URL
    patch: str


@dataclass
class GitCommitAuthor:
    name: str = field(default="Unknown")
    email: str = field(default="Unknown")
    username: str = field(default="Unknown")


@dataclass
class GitCommit:
    id: str
    distinct: bool
    message: str
    timestamp: str
    author: GitCommitAuthor
    committer: GitCommitAuthor
    tree_id: str
    url: URL
    modified: list[CommitFile]


@lru_cache(maxsize=1)
def get_repo_root() -> Path:
    """Finds the root directory of the git repository."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
            cwd=Path.cwd(),  # Run git command from current dir
        )
        return Path(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"Error finding git repository root: {e}", file=sys.stderr)
        return Path.cwd()


repo_root = get_repo_root()
root_project_path = (
    repo_root / "clara_api_server"
)  # Path to the dir containing the root pyproject.toml
sub_project_root_path = (
    root_project_path / "packages"
)  # Path to the packages dir

recognized_bump_prefixes = [
    "feat",
    "fix",
    "perf",
    "build",
    "revert",
    "pre",
]
symbol_combinations = [
    "(?:[!][+])",
    "(?:[+][!])",
    "(?:[+])",
    "(?:[!])",
]
commit_message_pattern = f"^(?P<type>{'|'.join(recognized_bump_prefixes)})(?:[(](?P<scope>[^)]*)[)])?(?P<symbol>{'|'.join(symbol_combinations)})?[:](?P<message>.+)$"
commit_message_re = re.compile(commit_message_pattern)

bump_weight = {
    BumpVersionType.PATCH: 1,
    BumpVersionType.PRE_RELEASE: 1,
    BumpVersionType.MINOR: 2,
    BumpVersionType.MAJOR: 3,
    BumpVersionType.NONE: 0,
}


def strongest(bumps: list[BumpVersionType]) -> BumpVersionType:
    """Calculates the strongest bump from a list of bumps"""
    if len(bumps) < 1:
        return []
    return max(bumps, key=lambda b: bump_weight[b])


@lru_cache(maxsize=1)
def read_github_event_payload() -> dict[str, Any]:
    gh_event_json = Path(os.environ["GITHUB_EVENT_PATH"])
    with gh_event_json.open("rt", encoding="utf-8") as f:
        return json.load(fp=f)


def get_changed_files(commit_sha: str) -> list[CommitFile]:
    owner = "kpmg-global-audit-emu"
    repo = "Clara-AI-Library"
    github_token = os.environ.get("GITHUB_TOKEN")
    headers = {
        "Authorization": f"Bearer {github_token}",
        "Accept": "application/vnd.github.v3+json",
    }
    url = URL(
        f"https://api.github.com/repos/{owner}/{repo}/commits/{commit_sha}"
    )
    r = url.get(headers=headers)
    commit_data = json.loads(r.content)
    files = commit_data["files"]
    commit_files = []
    for file in files:
        try:
            args = dict()
            fields_to_type = {
                "sha": str,
                "filename": Path,
                "status": str,
                "additions": int,
                "deletions": int,
                "changes": int,
                "blob_url": URL,
                "raw_url": URL,
                "contents_url": URL,
                "patch": str,
            }
            for field_name, type_class in fields_to_type.items():
                if field_name == "patch" and "patch" not in file:
                    args["patch"] = ""
                else:
                    args[field_name] = type_class(file[field_name])
        except KeyError:
            print(
                f"Error reading changes for commit {commit_sha} : field not found {field_name}",
                file=sys.stderr,
            )
            continue
        commit_files.append(CommitFile(**args))
    return commit_files


@lru_cache(maxsize=1)
def get_commits() -> list[GitCommit]:
    gh_event = read_github_event_payload()
    commits: list[GitCommit] = []
    for commit in gh_event["commits"]:
        commit_obj = GitCommit(
            id=commit["id"],
            distinct=bool(commit["distinct"]),
            message=commit["message"],
            timestamp=commit["timestamp"],
            author=GitCommitAuthor(**commit["author"]),
            committer=GitCommitAuthor(**commit["committer"]),
            tree_id=commit["tree_id"],
            url=URL(commit["url"]),
            modified=get_changed_files(commit["id"]),
        )
        commits.append(commit_obj)
    return commits


def determine_bump_type_from_message(message: str) -> BumpVersionType:
    match_obj = commit_message_re.match(message)
    if not match_obj:
        bump_type = BumpVersionType.NONE
        print(  # this runs when theres multiple commits and one is not a standard message and one is as well
            "::warning::⚠️ No valid bump prefix found in the commit message. Skipping version bump.",
            file=sys.stderr,
        )
    else:
        commit_type = match_obj.group("type")
        commit_symbols = match_obj.group("symbol")
        if commit_symbols is None:
            commit_symbols = ""
        if commit_type == "pre":
            bump_type = BumpVersionType.PRE_RELEASE
        elif "!" in commit_symbols:
            bump_type = BumpVersionType.MAJOR
        elif commit_type == "perf":
            if "+" in commit_symbols:
                bump_type = BumpVersionType.MINOR
            else:
                bump_type = BumpVersionType.PATCH
        else:
            bump_lookup = {
                "feat": BumpVersionType.MINOR,
                "fix": BumpVersionType.PATCH,
                "build": BumpVersionType.PATCH,
                "revert": BumpVersionType.PATCH,
            }
            bump_type = bump_lookup.get(commit_type, BumpVersionType.NONE)
    return bump_type


def determine_bump_type(commit: GitCommit) -> BumpVersionType:
    return determine_bump_type_from_message(commit.message)


def get_affected_packages(
    commit: GitCommit,
) -> set[str]:
    affected_packages = set()
    for file in commit.modified:
        file_absolute_path = (
            repo_root / file.filename
        )  # creates absolute path for each file name
        print(file_absolute_path.is_relative_to(sub_project_root_path))
        if file_absolute_path.is_relative_to(sub_project_root_path):
            relative_parts = file_absolute_path.relative_to(
                sub_project_root_path
            ).parts
            if len(relative_parts) > 0:
                proj_dir = relative_parts[0]
                affected_packages.add(proj_dir)
        elif file_absolute_path.is_relative_to(root_project_path):
            # this should only take effect if path is inside root project, but not inside packages dir
            affected_packages.add(
                ""
            )  # empty string refers to the root project
        else:
            print(
                "⚠️ WARNING: Modified File Outside Clara_API_Server",
                file=sys.stderr,
            )
    if len(affected_packages) > 1:
        print(
            "⚠️ WARNING: Multiple Packages Affected by single commit. Equally applying version bump to all",
            file=sys.stderr,
        )
    return affected_packages


def get_affected_packages_with_bump_types_for_commits() -> (
    defaultdict[str, list[BumpVersionType]]
):
    commits = get_commits()
    print(commits)
    affected_packages_with_bumps: defaultdict[str, list[BumpVersionType]] = (
        defaultdict(list)
    )
    for commit in commits:
        affected_packages: set[str]
        bump_type: BumpVersionType
        affected_packages = get_affected_packages(commit=commit)
        bump_type = determine_bump_type(commit=commit)
        if bump_type != BumpVersionType.NONE:
            for affected_package in affected_packages:
                affected_packages_with_bumps[affected_package].append(
                    bump_type
                )
    return affected_packages_with_bumps


def get_project_version(toml_file: Path) -> str:
    try:
        # Load the TOML file
        with toml_file.open("r") as file:
            config = toml.load(file)

        # Access the version from the [project] section
        version = config.get("project", {}).get("version", None)

        if version:
            return version
        else:
            raise ValueError("Version not found in pyproject.toml")

    except Exception as e:
        print(f"Error reading {toml_file}: {e}", file=sys.stderr)
        return None


def handle_bumps_for_package(
    proj_name: str, bumps: list[BumpVersionType]
) -> str:
    """Performs a single Pdm bump with the strongest bump of the list"""
    if proj_name == "":
        project_path = root_project_path
    else:
        project_path = sub_project_root_path / proj_name
    toml_file = project_path / "pyproject.toml"
    version_before_bumps = get_project_version(toml_file=toml_file)
    strongest_bump = strongest(bumps)  # gets the strongest bump
    command_args = ["pdm", "bump", str(strongest_bump)]
    print(f"Executing command: {' '.join(command_args)} in {project_path}")
    subprocess.run(command_args, cwd=project_path)
    version_after_bumps = get_project_version(toml_file=toml_file)
    return f"bump {project_path.name} version from {version_before_bumps} to {version_after_bumps}"


@click.group()
def main():
    # rich.pretty.pprint(commit_message_pattern)
    ...


@main.command()
def bump():
    affected_packages_with_bumps = (
        get_affected_packages_with_bump_types_for_commits()
    )
    proj_name: str
    bumps: list[BumpVersionType]
    messages_for_bumps = []
    for proj_name, bumps in affected_packages_with_bumps.items():
        if proj_name == "":
            project_path = root_project_path
        else:
            project_path = sub_project_root_path / proj_name
        toml_file = project_path / "pyproject.toml"
        print(f"Checking pyproject.toml at: {toml_file}")
        if not toml_file.exists():
            print(
                "⚠️ WARNING: No pyproject.toml found in $proj. This directory should not be present in your mono-repo.",
                file=sys.stderr,
            )
            continue
        message_for_bump = handle_bumps_for_package(
            proj_name=proj_name, bumps=bumps
        )
        messages_for_bumps.append(message_for_bump)
    if len(messages_for_bumps) > 0:
        commit_message = f"chore(bump): {'; '.join(messages_for_bumps)}"
        commands = [
            [
                "uv", "run", "python", "-m", 
                "clara_api_server.workflow_helpers.build_version_files",
            ]
            ["git", "commit", "-a", "-m", commit_message],
            ["git", "push"],
        ]
        for command in commands:
            print(f"Executing command: {' '.join(command)}")
            subprocess.run(command)


@main.command()
@click.argument("message", type=click.types.STRING)
def message(message):
    print(determine_bump_type_from_message(message))


@main.command()
@click.argument("project", type=click.types.STRING, default="")
def project_version(project):
    print(f"Project Name: {project}")
    if project == "":
        toml_file = root_project_path / "pyproject.toml"
    else:
        toml_file = sub_project_root_path / project / "pyproject.toml"
    version_str = get_project_version(toml_file=toml_file)
    print(version_str)


if __name__ == "__main__":
    main()
