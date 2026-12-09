from pathlib import Path

import pytest

import parse_files
from parse_files import file_parser


def test_parser_returns_documents_from_the_selected_repository(tmp_path: Path):
    first_repo = tmp_path / "first"
    second_repo = tmp_path / "second"
    first_repo.mkdir()
    second_repo.mkdir()
    (first_repo / "notes.txt").write_text("first repo", encoding="utf-8")
    (second_repo / "notes.txt").write_text("second repo", encoding="utf-8")

    first_documents = file_parser(first_repo)
    second_documents = file_parser(second_repo)

    assert [document.page_content for document in first_documents] == ["first repo"]
    assert [document.page_content for document in second_documents] == ["second repo"]
    assert first_documents is not second_documents


def test_parser_skips_generated_and_sensitive_files(tmp_path: Path):
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "README.md").write_text("project docs", encoding="utf-8")
    (repo_path / ".env").write_text("TOKEN=secret", encoding="utf-8")
    (repo_path / ".env.example").write_text("TOKEN=", encoding="utf-8")
    (repo_path / "credentials.json").write_text("secret", encoding="utf-8")
    (repo_path / ".npmrc").write_text(
        "//registry.example/:_authToken=secret",
        encoding="utf-8",
    )
    (repo_path / "id_rsa").write_text("private key", encoding="utf-8")
    (repo_path / "bundle.min.js").write_text("generated", encoding="utf-8")
    (repo_path / "module.generated.py").write_text("generated", encoding="utf-8")
    (repo_path / "module_pb2.py").write_text("generated", encoding="utf-8")
    generated_dir = repo_path / "dist"
    generated_dir.mkdir()
    (generated_dir / "output.txt").write_text("generated", encoding="utf-8")

    documents = file_parser(repo_path)

    assert {document.page_content for document in documents} == {
        "project docs",
        "TOKEN=",
    }


def test_parser_enforces_per_file_and_total_size_limits(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "a.txt").write_text("12345", encoding="utf-8")
    (repo_path / "b.txt").write_text("123456", encoding="utf-8")
    (repo_path / "c.txt").write_text("1234", encoding="utf-8")
    monkeypatch.setattr(parse_files, "MAX_FILE_SIZE_BYTES", 5)
    monkeypatch.setattr(parse_files, "MAX_TOTAL_SIZE_BYTES", 8)

    documents = file_parser(repo_path)

    assert [document.page_content for document in documents] == ["12345"]
