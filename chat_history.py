from typing import Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


class ChatHistoryMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


def to_langchain_messages(
    history: list[ChatHistoryMessage],
) -> list[BaseMessage]:
    messages: list[BaseMessage] = []

    for entry in history:
        message_type = HumanMessage if entry["role"] == "user" else AIMessage
        messages.append(message_type(content=entry["content"]))

    return messages


def build_conversation_messages(
    history: list[ChatHistoryMessage],
    question: str,
) -> list[BaseMessage]:
    messages = to_langchain_messages(history)
    messages.append(HumanMessage(content=question))
    return messages
