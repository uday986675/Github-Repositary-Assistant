from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from .file_utils import find_file, get_configured_path

@tool
def find_file_tool(file_name: str, config: RunnableConfig) -> str:
    """
    Find the location of a file.

    Use this tool only if the user wants to locate a file.
    """
    repo_path = get_configured_path(config, "repo_path")
    matches = find_file(file_name, repo_path)

    if not matches:
        return "No matching files found."

    return "\n".join(matches)