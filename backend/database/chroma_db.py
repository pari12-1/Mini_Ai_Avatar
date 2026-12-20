import chromadb

from settings import DATA_DIR


memory_client = chromadb.PersistentClient(path=str(DATA_DIR / "chroma_storage"))
memory_collection = memory_client.get_or_create_collection("avatar_memory")

document_client = chromadb.PersistentClient(path=str(DATA_DIR / "chroma_db"))
document_collection = document_client.get_or_create_collection("documents")
