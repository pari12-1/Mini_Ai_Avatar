from pathlib import PureWindowsPath
from uuid import uuid4
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from lxml.etree import XMLSyntaxError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from database.chroma_db import document_collection


MAX_DOCUMENT_CHARS = 250_000
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def save_document(session_id: str, file: UploadFile):
    filename = PureWindowsPath(file.filename or "").name
    extension = PureWindowsPath(filename).suffix.lower()
    if extension not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX files are supported.")

    try:
        if extension == ".pdf":
            reader = PdfReader(file.file)
            if reader.is_encrypted:
                raise ValueError("Upload an unlocked PDF.")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            text = "\n".join(paragraph.text for paragraph in Document(file.file).paragraphs)
    except (BadZipFile, PackageNotFoundError, PdfReadError, XMLSyntaxError, KeyError) as error:
        raise ValueError("The file could not be read as a PDF or DOCX.") from error

    if not text.strip():
        raise ValueError("No readable text found in the document.")
    if len(text) > MAX_DOCUMENT_CHARS:
        raise ValueError("The document exceeds 250,000 characters of extracted text.")

    chunks = text_splitter.split_text(text)
    document_id = str(uuid4())
    document_collection.add(
        ids=[f"{document_id}-{index}" for index in range(len(chunks))],
        documents=chunks,
        metadatas=[
            {"filename": filename, "session_id": session_id, "document_id": document_id}
            for _ in chunks
        ],
    )
    return {"filename": filename, "document_id": document_id, "chunks": len(chunks)}


def search_documents(session_id: str, document_id: str, query: str):
    results = document_collection.query(
        query_texts=[query],
        n_results=5,
        where={"$and": [{"session_id": session_id}, {"document_id": document_id}]},
        include=["documents", "metadatas", "distances"],
    )
    if not results["ids"][0]:
        raise LookupError("Upload the document again to use it in this chat.")

    return [
        f"Source Document: {metadata['filename']}\n\n{document}"
        for document, metadata, distance in zip(
            results["documents"][0], results["metadatas"][0], results["distances"][0]
        )
        if distance <= 2.0
    ]
