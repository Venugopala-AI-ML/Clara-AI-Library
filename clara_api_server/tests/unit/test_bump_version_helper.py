from dataclasses import replace
from pathlib import Path

import pytest
from workflow_helpers.bump_version_helper import (
    BumpVersionType,
    determine_bump_type,
    get_affected_packages,
    get_affected_packages_with_bump_types_for_commits,
    get_commits,
    handle_bumps_for_package,
    root_project_path,
    strongest,
    sub_project_root_path,
)


@pytest.mark.parametrize(
    "message,expected",
    [
        ("feat!: new feature", BumpVersionType.MAJOR),
        ("feat: new feature", BumpVersionType.MINOR),
        ("fix: new fix", BumpVersionType.PATCH),
        ("pre: pre-release!", BumpVersionType.PRE_RELEASE),
        ("new feature", BumpVersionType.NONE),
    ],
)
def test_bump_type(fake_commit, message, expected):
    """Asserts the correct bump type given a commit message"""
    commit = replace(fake_commit, message=message)
    bump_type = determine_bump_type(commit)
    assert bump_type == expected


@pytest.mark.parametrize(
    "file_path,expected_packages",
    [
        ("clara_api_server/README.md", {""}),
        ("clara_api_server/tests/test_api.py", {""}),
        (
            "clara_api_server/packages/clara_ai_rag_app/file.py",
            {"clara_ai_rag_app"},
        ),
        ("clara_api_server/packages/foo/bar/src/x.py", {"foo"}),
    ],
)
def test_affected_packages(
    fake_commit, commit_file_factory, file_path, expected_packages, mock_paths
):
    """Asserts that the correct path to package is bumped given a file_path"""
    modified_file = commit_file_factory(file_path)
    commit_with_test_file = replace(fake_commit, modified=[modified_file])
    affected_packages: set[str] = get_affected_packages(commit_with_test_file)
    assert affected_packages == expected_packages


@pytest.mark.parametrize(
    "affected_package,bump_type,expected_bump_command",
    [
        (
            "clara_ai_rag_app",
            [BumpVersionType.MAJOR],
            ["pdm", "bump", "major"],
        ),
        (
            "clara_ai_rag_app",
            [BumpVersionType.MINOR],
            ["pdm", "bump", "minor"],
        ),
        (
            "clara_ai_rag_app",
            [BumpVersionType.PATCH],
            ["pdm", "bump", "patch"],
        ),
        (
            "clara_ai_rag_app",
            [BumpVersionType.PRE_RELEASE],
            ["pdm", "bump", "pre-release"],
        ),
        ("", [BumpVersionType.NONE], ["pdm", "bump", ""]),
    ],
)
def test_bump_handler_recieves_correct_args(
    monkeypatch,
    affected_package,
    bump_type,
    expected_bump_command,
):
    """Asserts that handle_bumps_for_package constructs the correct subprocess call per bump type and project path"""
    calls = {}

    def fake_subprocess_run(*args, **kwargs):
        # list of subprocess commands i.e (['pdm', 'bump', 'major'])
        calls["cmd"] = args[0]

        # path of affected package to bump i.e (cwd="packages/rag_api")
        calls["cwd"] = kwargs["cwd"]

    def fake_get_project_version(*args, **kwargs):
        return "0.1.0"

    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.subprocess.run",
        fake_subprocess_run,
    )
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_project_version",
        fake_get_project_version,
    )

    handle_bumps_for_package(affected_package, bump_type)

    assert calls["cmd"] == expected_bump_command

    if not affected_package:
        assert calls["cwd"] == root_project_path
    else:
        assert calls["cwd"] == Path(sub_project_root_path, affected_package)


@pytest.mark.parametrize(
    "commit_messages,expected",
    [
        (["feat!: breaking", "feat: small"], BumpVersionType.MAJOR),
        (["feat: small", "fix: bug"], BumpVersionType.MINOR),
        (["fix: bug", "feat!: breaking"], BumpVersionType.MAJOR),
        (["feat!: feat", "fix: fix"], BumpVersionType.MAJOR),
        (
            ["build: build", "perf+: perf", "fix: fix"],
            BumpVersionType.MINOR,
        ),
        (["revert: feat", "build: build"], BumpVersionType.PATCH),
    ],
)
def test_strongest_bump_wins_any_order(
    commit_messages,
    expected,
    commit_file_factory,
    fake_commit,
    monkeypatch,
    mock_paths,
):
    """Asserts that multiple commits correctly bump with the strongest bump i.e (minor, major, patch) => major bump."""  # noqa: E501
    commits = [
        replace(
            fake_commit,
            id=f"id{i}",
            message=msg,
            modified=[
                commit_file_factory("clara_api_server/packages/foo/x.py")
            ],
        )
        for i, msg in enumerate(commit_messages)
    ]
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_commits", lambda: commits
    )
    get_commits.cache_clear()  # clear @lru_cache from previous tests

    result = get_affected_packages_with_bump_types_for_commits()
    strongest_seen = strongest(result["foo"])
    assert strongest_seen == expected


@pytest.mark.parametrize(
    "commit_message,file_paths,expected_bump",
    [
        (
            "feat!: major change in package 1, major change in package 2",
            (Path(root_project_path), Path(sub_project_root_path, "foo")),
            BumpVersionType.MAJOR,
        ),
        (
            "patch: patch change in package 1, patch change in package 2",
            (Path(root_project_path), Path(sub_project_root_path, "bar")),
            BumpVersionType.PATCH,
        ),
    ],
)
def test_multi_packages_changed_within_single_commit(
    commit_message,
    file_paths,
    expected_bump,
    fake_commit,
    commit_file_factory,
    monkeypatch,
    mock_paths,
):
    """Asserts that if a single commit with multiple packages are modified, we equally bump affected packages"""
    modified_files = [commit_file_factory(path) for path in file_paths]
    commit = replace(
        fake_commit,
        id=f"id{1}",
        message=commit_message,
        modified=modified_files,
    )
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_commits",
        lambda: [commit],  # get_commits returns a list of commits
    )
    get_commits.cache_clear()  # clear @lru_cache from previous tests

    res = get_affected_packages_with_bump_types_for_commits()
    for bump_type in res.values():
        assert bump_type == [
            expected_bump
        ]  # bump type for affected packages are all the same
