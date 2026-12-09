import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path


def remove_readonly(func, path, excinfo):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, onerror=remove_readonly)


def clone_url(url: str, target_path: str | Path) -> bool:
    """Clone a repository into the requested path without affecting other clones."""
    target_path = Path(target_path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise RuntimeError("Git is not installed or not in PATH") from exc

    backup_path = None
    with tempfile.TemporaryDirectory(
        prefix=f".{target_path.name}-clone-",
        dir=target_path.parent,
    ) as temporary_directory:
        clone_path = Path(temporary_directory) / "repository"
        result = subprocess.run(
            ["git", "clone", "--depth", "1", url, str(clone_path)],
            capture_output=True,
            text=True,
            timeout=600,
        )

        if result.returncode != 0:
            error_message = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(f"Git clone failed: {error_message}")

        if target_path.exists():
            backup_path = Path(
                tempfile.mkdtemp(
                    prefix=f".{target_path.name}-backup-",
                    dir=target_path.parent,
                )
            )
            backup_path.rmdir()
            target_path.replace(backup_path)

        try:
            clone_path.replace(target_path)
        except Exception:
            if backup_path is not None and backup_path.exists():
                backup_path.replace(target_path)
            raise

    if backup_path is not None:
        remove_directory(backup_path)

    return True


if __name__ == "__main__":
    repo_url = "https://github.com/langchain-ai/langgraph.git"
    try:
        clone_url(repo_url, Path("repositories") / "langgraph")
        print("Cloning completed successfully!")
    except Exception as exc:
        print(f"Fatal error: {exc}")
        raise SystemExit(1) from exc
