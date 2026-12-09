import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from clone_url import clone_url


def test_clone_replaces_only_the_requested_repository(tmp_path: Path):
    target_path = tmp_path / "session-one" / "repo"
    target_path.mkdir(parents=True)
    (target_path / "old.txt").write_text("old", encoding="utf-8")

    def run_git(command, **kwargs):
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, "git version", "")

        clone_path = Path(command[-1])
        clone_path.mkdir()
        (clone_path / "new.txt").write_text("new", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, "", "")

    with patch("clone_url.subprocess.run", side_effect=run_git) as run:
        assert clone_url("https://example.com/repo.git", target_path)

    assert not (target_path / "old.txt").exists()
    assert (target_path / "new.txt").read_text(encoding="utf-8") == "new"
    assert all(call.args[0][0] == "git" for call in run.call_args_list)


def test_failed_clone_preserves_existing_repository(tmp_path: Path):
    target_path = tmp_path / "session-one" / "repo"
    target_path.mkdir(parents=True)
    (target_path / "existing.txt").write_text("keep", encoding="utf-8")

    def fail_clone(command, **kwargs):
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, "git version", "")
        return subprocess.CompletedProcess(command, 128, "", "clone failed")

    with patch("clone_url.subprocess.run", side_effect=fail_clone):
        with pytest.raises(RuntimeError, match="clone failed"):
            clone_url("https://example.com/repo.git", target_path)

    assert (target_path / "existing.txt").read_text(encoding="utf-8") == "keep"
