from chat_history import build_conversation_messages


def test_chat_history_is_preserved_and_current_question_is_appended_once():
    history = [
        {"role": "user", "content": "What does app.py do?"},
        {"role": "assistant", "content": "It starts the application."},
    ]

    messages = build_conversation_messages(history, "What does that function do?")

    assert [message.type for message in messages] == ["human", "ai", "human"]
    assert [message.content for message in messages] == [
        "What does app.py do?",
        "It starts the application.",
        "What does that function do?",
    ]
