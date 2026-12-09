from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

import retriever
from tools import answer_repository_question as answer_tool
from tools import file_utils


def test_retriever_loads_the_requested_index(monkeypatch, tmp_path: Path):
    embeddings = object()
    expected_retriever = object()
    vectorstore = Mock()
    vectorstore.as_retriever.return_value = expected_retriever
    load_local = Mock(return_value=vectorstore)
    monkeypatch.setattr(
        retriever,
        "HuggingFaceEmbeddings",
        lambda **kwargs: embeddings,
    )
    monkeypatch.setattr(
        retriever,
        "FAISS",
        SimpleNamespace(load_local=load_local),
    )

    result = retriever.get_retriever(tmp_path)

    assert result is expected_retriever
    load_local.assert_called_once_with(
        str(tmp_path),
        embeddings=embeddings,
        allow_dangerous_deserialization=True,
    )
    vectorstore.as_retriever.assert_called_once_with(search_kwargs={"k": 4})


def test_retrieve_joins_documents_from_the_selected_index(monkeypatch, tmp_path: Path):
    fake_retriever = Mock()
    fake_retriever.invoke.return_value = [
        Document(page_content="first source"),
        Document(page_content="second source"),
    ]
    get_retriever = Mock(return_value=fake_retriever)
    monkeypatch.setattr(file_utils, "get_retriever", get_retriever)

    context = file_utils.retrieve("question", tmp_path)

    assert context == "first source\n\nsecond source"
    get_retriever.assert_called_once_with(tmp_path)
    fake_retriever.invoke.assert_called_once_with("question")


def test_generate_uses_a_mocked_model_with_question_and_context(monkeypatch):
    prompts = []

    def mocked_model(prompt_value):
        prompts.append(prompt_value.to_string())
        return "mocked answer"

    monkeypatch.setattr(
        file_utils,
        "get_model",
        lambda: RunnableLambda(mocked_model),
    )

    answer = file_utils.generate("How does it work?", "Relevant code")

    assert answer == "mocked answer"
    assert len(prompts) == 1
    assert "Relevant code" in prompts[0]
    assert "How does it work?" in prompts[0]


def test_repository_question_tool_uses_configured_index_and_mocked_answer(
    monkeypatch,
    tmp_path: Path,
):
    vectorstore_path = tmp_path / "vectorstore"
    vectorstore_path.mkdir()
    retrieve = Mock(return_value="retrieved context")
    generate = Mock(return_value="mocked answer")
    monkeypatch.setattr(answer_tool, "retrieve", retrieve)
    monkeypatch.setattr(answer_tool, "generate", generate)

    answer = answer_tool.answer_repository_question.invoke(
        {"question": "How does the repository work?"},
        config={"configurable": {"vectorstore_path": str(vectorstore_path)}},
    )

    assert answer == "mocked answer"
    retrieve.assert_called_once_with("How does the repository work?", vectorstore_path)
    generate.assert_called_once_with(
        "How does the repository work?",
        context="retrieved context",
    )
