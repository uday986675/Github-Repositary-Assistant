from collections.abc import Mapping
from typing import Any


def response_content_to_text(content: str | list[str | dict[str, Any]]) -> str:
    if isinstance(content, str):
        return content

    text_parts = []
    for block in content:
        if isinstance(block, str):
            text_parts.append(block)
        elif isinstance(block, Mapping) and block.get("type") == "text":
            text = block.get("text")
            if isinstance(text, str):
                text_parts.append(text)

    return "".join(text_parts)
