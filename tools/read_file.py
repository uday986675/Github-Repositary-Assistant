from pathlib import Path
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from .file_utils import find_file, get_configured_path


@tool
def read_file(file_name: str, config: RunnableConfig) -> str:
    """
    Read and return the COMPLETE contents of a file.

    Use this tool whenever the user asks:
    - show app.py
    - display app.py
    - what does app.py contain
    - give me app.py
    - print app.py
    - read app.py
    - give me requirements.txt
    - show requirements.txt

    Return the exact file contents with no summary and no added commentary.
    """
    repo_path = get_configured_path(config, "repo_path")
    file_name = file_name.replace("\\", "/")

    # Handle full relative paths
    path = (repo_path / Path(file_name)).resolve()
    if not path.is_relative_to(repo_path):
        return "The requested path must be inside the repository."

    if path.is_file():
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return "Cannot display binary files."
        except OSError as exc:
            return f"Error reading file: {exc}"

    matches = find_file(file_name, repo_path)

    if not matches:
        return f"No file named '{file_name}' was found."

    if len(matches) > 1:
        return (
            f"Multiple files named '{file_name}' were found:\n"
            + "\n".join(matches)
            + "\nPlease specify the path."
        )

    file_path = Path(matches[0])

    try:
        content = file_path.read_text(encoding="utf-8")
        return content

    except UnicodeDecodeError:
        return "Cannot display binary files."

    except Exception as e:
        return f"Error reading file: {e}"