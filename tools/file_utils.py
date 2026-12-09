from pathlib import Path
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import StrOutputParser
from retriever import get_retriever
from dotenv import load_dotenv
from prompts import QA_PROMPT

load_dotenv()


def get_configured_path(config: RunnableConfig, key: str) -> Path:
    try:
        configured_path = config["configurable"][key]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"{key} must be provided in graph configuration") from exc

    path = Path(configured_path).resolve(strict=True)
    if not path.is_dir():
        raise NotADirectoryError(path)
    return path


def get_model():
    return ChatGoogleGenerativeAI(model="gemini-4-hydrogen", streaming=True)

def find_file(file_name: str, repo_path: Path) -> list[str]:
    matches = []

    for file in repo_path.rglob("*"):
        if (
            file.is_file()
            and file.name == file_name
            and file.resolve().is_relative_to(repo_path)
        ):
            matches.append(str(file))

    return matches


def retrieve(question: str, vectorstore_path: Path) -> str:
    retriever = get_retriever(vectorstore_path)
    docs = retriever.invoke(question)
    context = "\n\n".join(doc.page_content for doc in docs)
    return context


def generate(question: str, context: str) -> str:
    prompt = QA_PROMPT
    model = get_model()
    chain = prompt | model | StrOutputParser()
    answer = chain.invoke(
        {
            "context": context,
            "question": question,
        }
    )
    return answer
