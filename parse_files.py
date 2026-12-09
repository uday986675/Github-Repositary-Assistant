import fnmatch
import os
from pathlib import Path
from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    CSVLoader,
    NotebookLoader,
)

IGNORE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".zip",
    ".exe",
    ".dll",
    ".so",
    ".pyc",
    ".keras",
    ".h5",
    ".pkl",
    ".pickle",
    ".bin",
    ".dat",
    ".npy",
    ".npz",
    ".pt",
    ".pth",
    ".onnx",
    ".pb",
    ".hdf5"
}
IGNORE_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    "venv",
    ".venv",
    "dist",
    "build",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "coverage",
    "htmlcov",
    "target",
    "out",
    ".next",
    ".nuxt",
}
IGNORE_FILE_PATTERNS = {
    "*.min.js",
    "*.min.css",
    "*.map",
    "*.generated.*",
    "*_pb2.py",
    "*.pb.go",
}
SENSITIVE_FILE_PATTERNS = {
    ".env",
    ".env.*",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.crt",
    "*.cer",
    "*.der",
    "*.asc",
    "*.gpg",
    "id_rsa*",
    "id_ed25519*",
    "credentials",
    "credentials.*",
    "*service-account*.json",
    "serviceaccount*.json",
    "secrets",
    "secrets.*",
    "authorized_keys",
    "*.tfstate",
    "*.tfstate.*",
}
SAFE_ENV_FILE_NAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
}
MAX_FILE_SIZE_BYTES = 1_000_000
MAX_TOTAL_SIZE_BYTES = 100_000_000
LOADERS = {
    ".pdf": PyPDFLoader,
    ".csv": CSVLoader,
    ".ipynb": NotebookLoader,
}


def should_skip_file(file_path: Path) -> bool:
    file_name = file_path.name.lower()

    if file_name in SAFE_ENV_FILE_NAMES:
        return False

    return (
        file_path.suffix.lower() in IGNORE_EXTENSIONS
        or any(fnmatch.fnmatch(file_name, pattern) for pattern in IGNORE_FILE_PATTERNS)
        or any(
            fnmatch.fnmatch(file_name, pattern)
            for pattern in SENSITIVE_FILE_PATTERNS
        )
    )


def file_parser(repo_path: str | Path):
    """Load bounded, non-generated, non-secret documents from a repository."""
    repo_path = Path(repo_path).resolve(strict=True)
    if not repo_path.is_dir():
        raise NotADirectoryError(repo_path)

    documents = []
    total_file_bytes = 0

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = sorted(
            directory
            for directory in dirs
            if directory.lower() not in IGNORE_DIRS
        )

        for file in sorted(files):
            file_path = Path(root) / file
            if not file_path.resolve().is_relative_to(repo_path):
                continue

            if should_skip_file(file_path):
                continue

            try:
                file_size = file_path.stat().st_size
            except OSError as exc:
                print(f"Skipping {file_path}: cannot inspect file size: {exc}")
                continue

            if file_size > MAX_FILE_SIZE_BYTES:
                print(
                    f"Skipping {file_path}: "
                    f"{file_size} bytes exceeds the {MAX_FILE_SIZE_BYTES}-byte limit"
                )
                continue

            if total_file_bytes + file_size > MAX_TOTAL_SIZE_BYTES:
                print(
                    f"Skipping {file_path}: repository ingestion reached the "
                    f"{MAX_TOTAL_SIZE_BYTES}-byte limit"
                )
                continue

            suffix = file_path.suffix.lower()
            loader_cls = LOADERS.get(suffix, TextLoader)
            
            try:
                # Use UTF-8 encoding for TextLoader to avoid UnicodeDecodeError on Windows
                if loader_cls == TextLoader:
                    loader = loader_cls(str(file_path), encoding="utf-8")
                else:
                    loader = loader_cls(str(file_path))
                
                docs = loader.load()
                documents.extend(docs)
                total_file_bytes += file_size
            except Exception as e:
                print(f"Skipping {file_path}: {e}")

    return documents

# print(documents)
