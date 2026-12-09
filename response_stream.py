from typing import Any, Iterator

from response_content import response_content_to_text


def stream_graph_response(
    graph: Any,
    input_state: dict[str, Any],
    config: dict[str, Any],
) -> Iterator[str]:
    streamed_chunks = False
    final_content = None

    for mode, payload in graph.stream(
        input_state,
        config=config,
        stream_mode=["messages", "values"],
    ):
        if mode == "messages":
            chunk, metadata = payload
            node = metadata.get("langgraph_node")
            step = metadata.get("langgraph_step", 0)
            is_model_chunk = "ls_provider" in metadata
            is_user_facing_node = node == "tools" or (
                node == "chatbot" and step > 1
            )
            if is_model_chunk and is_user_facing_node:
                text = response_content_to_text(chunk.content)
                if text:
                    streamed_chunks = True
                    yield text
        elif mode == "values":
            messages = payload.get("messages", [])
            if messages:
                final_content = response_content_to_text(messages[-1].content)

    if not streamed_chunks:
        if final_content is None:
            raise RuntimeError("The workflow stream ended without an assistant response.")
        yield final_content
