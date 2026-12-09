from pathlib import Path

from langchain_community.vectorstores import FAISS
from embeddings import create_embeddings


def create_database(chunks, vectorstore_path: str | Path):
    embeddings = create_embeddings()

    vectorstore = FAISS.from_documents(
       chunks,
       embeddings
    )

    vectorstore.save_local(str(vectorstore_path))

