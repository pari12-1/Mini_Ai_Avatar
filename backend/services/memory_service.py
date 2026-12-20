from datetime import datetime, timezone
from uuid import uuid4

from database.chroma_db import memory_collection


def save_memory(session_id: str, user_message: str, assistant_response: str):
    memory_collection.add(
        ids=[str(uuid4())],
        documents=[user_message],
        metadatas=[
            {
                "session_id": session_id,
                "assistant_response": assistant_response,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "conversation",
            }
        ],
    )


def search_memory(session_id: str, query: str):
    results = memory_collection.query(
        query_texts=[query],
        n_results=3,
        where={"session_id": session_id},
        include=["documents", "metadatas"],
    )
    return [
        {
            "user_message": document,
            "assistant_response": metadata["assistant_response"],
            "timestamp": metadata["timestamp"],
        }
        for document, metadata in zip(results["documents"][0], results["metadatas"][0])
    ]
