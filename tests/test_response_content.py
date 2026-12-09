from response_content import response_content_to_text


def test_response_content_supports_string_blocks_and_text_dicts():
    content = [
        "The project clones a repository.",
        {"type": "text", "text": " It indexes its files."},
    ]

    assert response_content_to_text(content) == (
        "The project clones a repository. It indexes its files."
    )


def test_response_content_returns_plain_string_unchanged():
    assert response_content_to_text("Plain response") == "Plain response"


def test_response_content_ignores_non_text_blocks():
    content = [
        {"type": "image", "data": "image payload"},
        {"type": "text", "text": "Visible answer"},
    ]

    assert response_content_to_text(content) == "Visible answer"
