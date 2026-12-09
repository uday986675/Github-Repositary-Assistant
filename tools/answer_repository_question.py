from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from .file_utils import retrieve, generate, get_configured_path

@tool
def answer_repository_question(question: str, config: RunnableConfig) -> str:
    """
    Answer high-level questions about the repository.

    Use this tool only when the user asks:
    - how the project works
    - explain the architecture
    - summarize functionality
    - explain algorithms
    - describe implementation

    Do NOT use this tool when the user asks:
    - show a file
    - display code
    - print the contents of a file
    - read app.py
    """
    vectorstore_path = get_configured_path(config, "vectorstore_path")
    context = retrieve(question, vectorstore_path)
    return generate(question, context=context)