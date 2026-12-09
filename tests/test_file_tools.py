from pathlib import Path

from tools.find_file import find_file_tool
from tools.list_files import list_files
from tools.read_file import read_file


def test_file_tools_use_the_configured_repository(tmp_path: Path):
    first_repo = tmp_path / "first"
    second_repo = tmp_path / "second"
    first_repo.mkdir()
    second_repo.mkdir()
    (first_repo / "README.md").write_text("first repo", encoding="utf-8")
    (first_repo / "module.py").write_text("print('first')", encoding="utf-8")
    (second_repo / "README.md").write_text("second repo", encoding="utf-8")

    first_config = {"configurable": {"repo_path": str(first_repo)}}
    second_config = {"configurable": {"repo_path": str(second_repo)}}

    assert read_file.invoke({"file_name": "README.md"}, config=first_config) == "first repo"
    assert read_file.invoke({"file_name": "README.md"}, config=second_config) == "second repo"
    assert find_file_tool.invoke(
        {"file_name": "README.md"},
        config=second_config,
    ) == str(second_repo / "README.md")
    assert list_files.invoke(
        {"extension": "py"},
        config=first_config,
    ) == [str(first_repo / "module.py")]


def test_read_file_rejects_paths_outside_repository(tmp_path: Path):
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (tmp_path / "outside.txt").write_text("outside", encoding="utf-8")
    config = {"configurable": {"repo_path": str(repo_path)}}

    result = read_file.invoke({"file_name": "../outside.txt"}, config=config)

    assert result == "The requested path must be inside the repository."


def test_read_file_requires_a_path_when_a_name_is_ambiguous(tmp_path: Path):
    repo_path = tmp_path / "repo"
    (repo_path / "one").mkdir(parents=True)
    (repo_path / "two").mkdir()
    (repo_path / "one" / "config.py").write_text("one", encoding="utf-8")
    (repo_path / "two" / "config.py").write_text("two", encoding="utf-8")
    config = {"configurable": {"repo_path": str(repo_path)}}

    result = read_file.invoke({"file_name": "config.py"}, config=config)

    assert "Multiple files named 'config.py' were found" in result
    assert str(repo_path / "one" / "config.py") in result
    assert str(repo_path / "two" / "config.py") in result
