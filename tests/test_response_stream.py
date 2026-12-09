from unittest.mock import Mock

import pytest
from typing import Annotated, TypedDict

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from response_stream import stream_graph_response


class MessageState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def test_stream_graph_response_yields_only_user_facing_chunks():
    graph = Mock()
    graph.stream.return_value = iter(
        [
            (
                "messages",
                (
                    AIMessageChunk(content="tool selection"),
                    {
                        "langgraph_node": "chatbot",
                        "langgraph_step": 1,
                        "ls_provider": "mock",
                    },
                ),
            ),
            (
                "messages",
                (
                    AIMessageChunk(content="First "),
                    {
                        "langgraph_node": "tools",
                        "langgraph_step": 2,
                        "ls_provider": "mock",
                    },
                ),
            ),
            (
                "messages",
                (
                    AIMessageChunk(content="answer."),
                    {
                        "langgraph_node": "tools",
                        "langgraph_step": 2,
                        "ls_provider": "mock",
                    },
                ),
            ),
            (
                "values",
                {"messages": [AIMessage(content="First answer.")]},
            ),
        ]
    )
    config = {"configurable": {"repo_path": "repo"}}

    chunks = list(stream_graph_response(graph, {"messages": []}, config))

    assert chunks == ["First ", "answer."]
    graph.stream.assert_called_once_with(
        {"messages": []},
        config=config,
        stream_mode=["messages", "values"],
    )


def test_stream_graph_response_yields_tokens_from_a_real_graph_stream():
    model = FakeListChatModel(responses=["Streamed answer"])

    def answer_with_tool(state: MessageState):
        response = model.invoke([HumanMessage(content="question")])
        return {"messages": [response]}

    def return_tool_answer(state: MessageState):
        return {"messages": [AIMessage(content=state["messages"][-1].content)]}

    graph_builder = StateGraph(MessageState)
    graph_builder.add_node("tools", answer_with_tool)
    graph_builder.add_node("chatbot", return_tool_answer)
    graph_builder.add_edge(START, "tools")
    graph_builder.add_edge("tools", "chatbot")
    graph_builder.add_edge("chatbot", END)

    answer = "".join(
        stream_graph_response(
            graph_builder.compile(),
            {"messages": [HumanMessage(content="question")]},
            {},
        )
    )

    assert answer == "Streamed answer"


def test_stream_graph_response_falls_back_to_final_state_for_static_results():
    graph = Mock()
    graph.stream.return_value = iter(
        [("values", {"messages": [AIMessage(content="A file path")]})]
    )

    assert list(stream_graph_response(graph, {}, {})) == ["A file path"]


def test_stream_graph_response_errors_when_graph_has_no_final_answer():
    graph = Mock()
    graph.stream.return_value = iter([])

    with pytest.raises(RuntimeError, match="without an assistant response"):
        list(stream_graph_response(graph, {}, {}))
