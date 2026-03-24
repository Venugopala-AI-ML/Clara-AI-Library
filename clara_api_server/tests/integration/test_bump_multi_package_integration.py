import json
from pathlib import Path
from unittest.mock import call, patch

from click.testing import CliRunner
from urlpath import URL
from workflow_helpers.bump_version_helper import (
    CommitFile,
    get_commits,
    main,
    read_github_event_payload,
)

"""This Integration test attempts to simulate the entire Bump Version flow while mocking each dependency with pytests monkey patch. 
Pytest also provides a tmp_path object to create a temporary directory on disk that cleans up as soon as the tests are done running

The Flow: 
GitHub event → parse commits → detect packages → decide bump type → call pdm → commit & push.

This test gives us confidence that bump_version_helper correctly bumps multiple packages given multiple commits
"""


def _commit_file(pkg_root: Path, pkg_name: str) -> CommitFile:
    """Creates a dummy package with a file.py"""
    path = pkg_root / pkg_name / "file.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# dummy")
    return CommitFile(
        sha="deadbeef",
        filename=path,
        status="modified",
        additions=1,
        deletions=0,
        changes=1,
        blob_url=URL("x"),
        raw_url=URL("x"),
        contents_url=URL("x"),
        patch="@@",
    )


def test_bump_two_packages(tmp_path, monkeypatch):
    """Tests the full pipeline
    GitHub event → parse commits → detect package
    → decide bump type → call pdm → commit & push.
    With two commits.
    """  # noqa: D205, E501
    # create two packages
    packages_root = tmp_path / "packages"
    foo = _commit_file(packages_root, "foo")
    bar = _commit_file(packages_root, "bar")

    # pyproject files so helper won't skip
    for pkg in ("foo", "bar"):
        (packages_root / pkg / "pyproject.toml").write_text(
            '[project]\nversion = "0.1.0"\n'
        )

    # fake GitHub event
    payload = {
        "commits": [
            {
                "id": "foo-sha",
                "distinct": True,
                "message": "fix: bump foo",
                "timestamp": "2025‑04‑16T12:00:00Z",
                "author": {"name": "A", "email": "a@b.com", "username": "a"},
                "committer": {
                    "name": "A",
                    "email": "a@b.com",
                    "username": "a",
                },
                "tree_id": "tree‑foo",
                "url": "https://example/commit/foo‑sha",
            },
            {
                "id": "bar-sha",
                "distinct": True,
                "message": "feat!: bump bar",
                "timestamp": "2025‑04‑16T12:05:00Z",
                "author": {"name": "B", "email": "b@b.com", "username": "b"},
                "committer": {
                    "name": "B",
                    "email": "b@b.com",
                    "username": "b",
                },
                "tree_id": "tree‑bar",
                "url": "https://example/commit/bar‑sha",
            },
        ]
    }
    event_json = tmp_path / "event.json"
    event_json.write_text(json.dumps(payload))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_json))
    monkeypatch.setenv("GITHUB_TOKEN", "fake")
    # clear cache from lru cache from previous integration tests
    read_github_event_payload.cache_clear()
    get_commits.cache_clear()

    # maps the sha passed to get_changed_files() to the lambda and returns mocked commit file
    sha_to_files = {"foo-sha": [foo], "bar-sha": [bar]}
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_changed_files",
        lambda sha: sha_to_files[sha],
    )

    # 4 sequential version reads: before‑foo, after‑foo, before‑bar, after‑bar
    versions = iter(["0.1.0", "0.1.1", "0.1.0", "1.0.0"])
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_project_version",
        lambda *args, **kwargs: next(versions),
    )

    # point path globals at tmp dir
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.root_project_path", tmp_path
    )
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.sub_project_root_path",
        packages_root,
    )

    # runs real click cli and calls ebtry point to bump version helper with bump arg
    with patch(
        "workflow_helpers.bump_version_helper.subprocess.run"
    ) as mock_run:
        res = CliRunner().invoke(main, ["bump"])
    assert res.exit_code == 0  # cli runs without fail

    expected_calls = [
        call(["pdm", "bump", "patch"], cwd=packages_root / "foo"),
        call(["pdm", "bump", "major"], cwd=packages_root / "bar"),
        call(
            [
                "git",
                "commit",
                "-a",
                "-m",
                (
                    "chore(release): "
                    "bump foo version from 0.1.0 to 0.1.1; "
                    "bump bar version from 0.1.0 to 1.0.0"
                ),
            ]
        ),
        call(["git", "push"]),
    ]

    assert mock_run.call_args_list == expected_calls
