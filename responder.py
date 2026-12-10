import os
import streamlit as st
import uuid
from pathlib import Path
from dotenv import load_dotenv
from typing import Iterator, Literal, TypedDict

load_dotenv()

st.set_page_config(
    page_title="GitHub Repository Assistant",
    page_icon="🤖",
    layout="wide"
)

# --- Imports for pipeline ---
from clone_url import clone_url
from parse_files import file_parser
from chunks_splitter import chunks_splitter
from database import create_database
from langgraph_backend import (
    workflow,
    State,
    extract_requested_file_name,
    is_file_content_request,
)


class AssistantResponse(TypedDict):
    content: str
    render_mode: Literal["markdown", "code"]
    language: str | None


def get_workspace_paths() -> tuple[Path, Path]:
    workspace_id = st.session_state.setdefault(
        "repository_workspace_id",
        uuid.uuid4().hex,
    )
    workspace_path = Path(__file__).resolve().parent / "repositories" / workspace_id
    return workspace_path / "repo", workspace_path / "vectorstore"


def process_repository(
    repo_url: str,
    repo_path: Path,
    vectorstore_path: Path,
):
    """Clone, parse, chunk, and build vector database from a GitHub repo."""
    with st.status("🔄 Processing repository...", expanded=True) as status:
        st.write("📥 Cloning repository...")
        try:
            clone_url(repo_url, repo_path)
            st.write("✅ Repository cloned successfully")
        except Exception as e:
            st.error(f"❌ Failed to clone repository: {e}")
            return False

        st.write("📄 Parsing files...")
        try:
            documents = file_parser(repo_path)
            st.write(f"✅ Parsed {len(documents)} documents")
        except Exception as e:
            st.error(f"❌ Failed to parse files: {e}")
            return False

        st.write("✂️ Splitting into chunks...")
        try:
            chunks = chunks_splitter(documents)
            st.write(f"✅ Created {len(chunks)} chunks")
        except Exception as e:
            st.error(f"❌ Failed to split chunks: {e}")
            return False

        st.write("🧠 Building vector database...")
        try:
            create_database(chunks, vectorstore_path)
            st.write("✅ Vector database built successfully")
        except Exception as e:
            st.error(f"❌ Failed to build database: {e}")
            return False

        status.update(label="✅ Repository processed successfully!", state="complete")

    return True


from chat_history import ChatHistoryMessage, build_conversation_messages
from response_content import response_content_to_text
from response_stream import stream_graph_response

def infer_language_from_filename(file_name: str | None) -> str | None:
    if not file_name or "." not in file_name:
        return None

    extension = file_name.rsplit(".", 1)[-1].lower()
    language_map = {
        "py": "python",
        "ipynb": "json",
        "js": "javascript",
        "jsx": "javascript",
        "ts": "typescript",
        "tsx": "typescript",
        "md": "markdown",
        "json": "json",
        "yaml": "yaml",
        "yml": "yaml",
        "toml": "toml",
        "ini": "ini",
        "cfg": "ini",
        "html": "html",
        "css": "css",
        "scss": "scss",
        "sh": "bash",
        "bat": "bat",
        "ps1": "powershell",
        "txt": "text",
        "csv": "csv",
    }
    return language_map.get(extension, "text")


def ask_question(
    question: str,
    repo_path: Path,
    vectorstore_path: Path,
    chat_history: list[ChatHistoryMessage],
) -> AssistantResponse:
    try:
        result = workflow.invoke(
            {
                "messages": [
                    *build_conversation_messages(chat_history, question)
                ]
            },
            config={
                "configurable": {
                    "repo_path": str(repo_path),
                    "vectorstore_path": str(vectorstore_path),
                }
            },
        )
        content = response_content_to_text(result["messages"][-1].content)

        requested_file = extract_requested_file_name(question)

        if requested_file and is_file_content_request(question):
            return {
                "content": content,
                "render_mode": "code",
                "language": infer_language_from_filename(requested_file),
            }

        return {
            "content": content,
            "render_mode": "markdown",
            "language": None,
        }

    except Exception as e:
        return {
            "content": f"Error: {e}",
            "render_mode": "markdown",
            "language": None,
        }


def stream_question(
    question: str,
    repo_path: Path,
    vectorstore_path: Path,
    chat_history: list[ChatHistoryMessage],
) -> Iterator[str]:
    return stream_graph_response(
        workflow,
        {
            "messages": build_conversation_messages(chat_history, question),
        },
        config={
            "configurable": {
                "repo_path": str(repo_path),
                "vectorstore_path": str(vectorstore_path),
            }
        },
    )


# ===== STREAMLIT UI =====

# --- Sidebar: Repository configuration ---
with st.sidebar:
    st.header(":material/folder_open: Repository")
    st.caption("Connect a GitHub repository to start exploring its code.")
    repo_url = st.text_input(
        "GitHub Repository URL",
        placeholder="https://github.com/username/repo",
        help="Enter the full URL of the GitHub repository you want to analyze",
    )

    with st.container(horizontal=True):
        process_btn = st.button(
            "Process repository",
            type="primary",
            icon=":material/rocket_launch:",
            width="stretch",
        )
        clear_btn = st.button(
            "Clear",
            icon=":material/delete:",
            help="Clear the current repository and conversation",
            width="content",
        )

    if clear_btn:
        for key in [
            "repo_processed",
            "messages",
            "repo_url",
            "repo_path",
            "vectorstore_path",
        ]:
            if key in st.session_state:
                del st.session_state[key]
        st.session_state["repository_workspace_id"] = uuid.uuid4().hex
        st.rerun()

    with st.expander("How it works", icon=":material/info:"):
        st.markdown(
            "1. Clone the repository\n"
            "2. Index its source files\n"
            "3. Ask questions and get answers grounded in the code"
        )

# --- Main area ---
st.markdown(":small[:material/code: CODEBASE ASSISTANT]")
st.title("Understand any repository")
st.caption("Explore code, find key files, and get answers grounded in the source.")

if process_btn:
    if not repo_url:
        st.error("Enter a GitHub repository URL to get started.")
    else:
        st.session_state["repo_processed"] = False
        repo_path, vectorstore_path = get_workspace_paths()
        success = process_repository(repo_url, repo_path, vectorstore_path)
        if success:
            st.session_state["repo_processed"] = True
            st.session_state["repo_url"] = repo_url
            st.session_state["repo_path"] = str(repo_path)
            st.session_state["vectorstore_path"] = str(vectorstore_path)

# --- Chat interface ---
if st.session_state.get("repo_processed"):
    st.badge(
        "Repository indexed",
        icon=":material/check_circle:",
        color="green",
    )
    st.caption(st.session_state["repo_url"])

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat history
    for message in st.session_state.messages:
        avatar = (
            ":material/person:"
            if message["role"] == "user"
            else ":material/smart_toy:"
        )
        with st.chat_message(message["role"], avatar=avatar):
            if message.get("render_mode") == "code":
                st.code(message["content"], language=message.get("language") or "text")
            else:
                st.markdown(message["content"])

    suggested_prompt = None
    if not st.session_state.messages:
        st.markdown("#### Start with a question")
        suggested_prompt = st.pills(
            "Try asking",
            [
                "What does this project do?",
                "Show me the main entry point",
                "How are the key modules connected?",
                "Where is error handling implemented?",
            ],
            label_visibility="collapsed",
        )

    # Chat input
    prompt = st.chat_input("Ask anything about the code...")
    prompt = prompt or suggested_prompt
    if prompt:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate assistant response
        with st.chat_message("assistant"):
            requested_file = extract_requested_file_name(prompt)
            is_code_request = (
                requested_file is not None and is_file_content_request(prompt)
            )
            if is_code_request:
                with st.spinner("Reading file..."):
                    answer = ask_question(
                        prompt,
                        Path(st.session_state["repo_path"]),
                        Path(st.session_state["vectorstore_path"]),
                        st.session_state.messages[:-1],
                    )
                if answer["render_mode"] == "code":
                    st.code(answer["content"], language=answer["language"] or "text")
                else:
                    st.markdown(answer["content"])
            else:
                thinking_placeholder = st.empty()
                thinking_placeholder.markdown("_Thinking..._")

                def response_chunks():
                    first_chunk = True
                    for chunk in stream_question(
                        prompt,
                        Path(st.session_state["repo_path"]),
                        Path(st.session_state["vectorstore_path"]),
                        st.session_state.messages[:-1],
                    ):
                        if first_chunk:
                            thinking_placeholder.empty()
                            first_chunk = False
                        yield chunk

                try:
                    content = st.write_stream(response_chunks())
                    thinking_placeholder.empty()
                    answer = {
                        "content": content,
                        "render_mode": "markdown",
                        "language": None,
                    }
                except Exception as e:
                    thinking_placeholder.empty()
                    answer = {
                        "content": f"Error: {e}",
                        "render_mode": "markdown",
                        "language": None,
                    }
                    st.error(answer["content"])

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer["content"],
            "render_mode": answer["render_mode"],
            "language": answer["language"],
        })

else:
    with st.container(border=True):
        st.subheader("Your next codebase, made searchable")
        st.write(
            "Paste a public GitHub repository URL in the sidebar. "
            "Once it is indexed, ask questions in plain language and explore "
            "the relevant code."
        )

        steps = st.columns(3)
        with steps[0]:
            st.markdown(":material/cloud_download: **Connect**")
            st.caption("Clone a public GitHub repository.")
        with steps[1]:
            st.markdown(":material/database: **Index**")
            st.caption("Build a searchable map of its source files.")
        with steps[2]:
            st.markdown(":material/forum: **Ask**")
            st.caption("Get contextual answers about how it works.")

    st.caption("Start by entering a repository URL in the sidebar.")
