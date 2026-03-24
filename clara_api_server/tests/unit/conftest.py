from pathlib import Path
from typing import Callable

import pytest
from urlpath import URL
from workflow_helpers.bump_version_helper import (
    CommitFile,
    GitCommit,
    GitCommitAuthor,
    get_repo_root,
)


@pytest.fixture
def mock_paths(tmp_path, monkeypatch):
    """Pytest fixture to mock repository paths for testing."""

    mock_repo_root = tmp_path
    monkeypatch.setattr(
        "workflow_helpers.bump_version_helper.get_repo_root",
        lambda: mock_repo_root,
    )
    # clear cache results from @lru_cache
    get_repo_root.cache_clear()
    yield mock_repo_root


@pytest.fixture
def commit_file_factory() -> Callable[[], CommitFile]:
    """Returns A function that when called with a path creates a commit file for testing"""

    def _make_commit_file(
        path, status="modified", additions=1, deletions=0
    ) -> CommitFile:
        filename = Path(path)
        base_url = "https://github.com/user/repo"
        sha = "a1b2c3d4e5"
        return CommitFile(
            sha=sha,
            filename=filename,
            status=status,
            additions=additions,
            deletions=deletions,
            changes=additions + deletions,
            blob_url=URL(f"{base_url}/blob/{sha}/{path}"),
            raw_url=URL(f"{base_url}/raw/{sha}/{path}"),
            contents_url=URL(
                f"https://api.github.com/repos/user/repo/contents/{path}?ref={sha}"
            ),
            patch=f"@@ Sample patch for {path}",
        )

    return _make_commit_file


@pytest.fixture
def fake_commit() -> GitCommit:
    """Returns a fake git commit with no modified files"""
    return GitCommit(
        id="12345",
        distinct=True,
        message="test",
        timestamp="2025-04-14T17:58:59Z",
        author=GitCommitAuthor(
            name="Clara AI Team", email="noreply@kpmg.com", username="Clara"
        ),
        committer=GitCommitAuthor(
            name="Clara AI Team", email="noreply@kpmg.com", username="Clara"
        ),
        tree_id="tree123",
        url=URL("https://github.com/org/repo/commit/12345"),
        modified=[],
    )
