import json
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest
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

This test gives us confidence that bump_version_helper correctly bumps the correct package given a commit message and modified file
"""


def _dummy_commit_file(base_dir: Path) -> CommitFile:
    """Return a CommitFile that lives inside <root_dir>/packages/foo/."""
    file_path = base_dir / "packages" / "foo" / "file.py"
    file_path.parent.mkdir(
        parents=True, exist_ok=True
    )  # ensure tmp path directory is created
    file_path.write_text("# dummy")  # file content irrelevant

    return CommitFile(
        sha="abc123",
        filename=file_path,
        status="modified",
        additions=1,
        deletions=0,
        changes=1,
        blob_url=URL("https://host/blob"),
        raw_url=URL("https://host/raw"),
        contents_url=URL("https://host/contents"),
        patch="@@",
    )


@pytest.fixture
def event_json(tmp_path, monkeypatch):
    """Fake GitHub event payload and $GITHUB_EVENT_PATH for read_github_event_payload()"""
    payload = {
        "commits": [
            {
                "id": "abc123",
                "distinct": True,
                "message": "feat!: initial release",
                "timestamp": "2025‑04‑16T12:00:00Z",
                "author": {"name": "A", "email": "a@b.com", "username": "a"},
                "committer": {
                    "name": "A",
                    "email": "a@b.com",
                    "username": "a",
                },
                "tree_id": "tree1",
                "url": "https://example/commit/abc123",
            }
        ]
    }
    path = tmp_path / "event.json"
    path.write_text(json.dumps(payload))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(path))
    monkeypatch.setenv("GITHUB_TOKEN", "ghs_fake")

    # clear cache from lru cache from previous integration tests
    read_github_event_payload.cache_clear()
    get_commits.cache_clear()

    return path


def test_cli_bump(tmp_path, event_json, monkeypatch):
    """Tests the full pipeline GitHub event → parse commits → detect packages → decide bump type → call pdm → commit & push."""
    packages_root = (
        tmp_path / "packages"
    )  # tmp_path creates a temp directory on disk for remainder of test
    package_dir = packages_root / "foo"

    dummy_commit_file = _dummy_commit_file(tmp_path)

    monkeypatch.setattr(  # replaces get_changed_files() call with dummy commit file
        "workflow_helpers.bump_version_helper.get_changed_files",
        lambda sha: [dummy_commit_file],
    )
    monkeypatch.setattr(  # mocks get_project_version() and returns ["0.1.0", "0.2.0"]
        "workflow_helpers.bump_version_helper.get_project_version",
        MagicMock(side_effect=["0.1.0", "0.2.0"]),
    )

    (
        package_dir / "pyproject.toml"
    ).write_text(  # initializes temp pyproject.toml file with version 0.1.0
        '[project]\nversion = "0.1.0"\n'
    )

    monkeypatch.setattr(  # set root project path to tmp_path
        "workflow_helpers.bump_version_helper.root_project_path", tmp_path
    )
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.sub_project_root_path",
        packages_root,
    )

    with patch(  # runs real click cli and calls ebtry point to bump version helper with bump arg
        "workflow_helpers.bump_version_helper.subprocess.run"
    ) as mock_run:
        result = CliRunner().invoke(main, ["bump"])

    assert result.exit_code == 0  # cli runs without fail

    expected_calls = [
        call(["pdm", "bump", "major"], cwd=package_dir),
        call(
            [
                "git",
                "commit",
                "-a",
                "-m",
                "chore(release): bump foo version from 0.1.0 to 0.2.0",
            ]
        ),
        call(["git", "push"]),
    ]
    assert mock_run.call_args_list == expected_calls
