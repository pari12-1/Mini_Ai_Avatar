from pathlib import PureWindowsPath
from uuid import uuid4
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from fastapi import UploadFile
from lxml.etree import XMLSyntaxError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from services.memory_service import connect, rank

MAX_DOCUMENT_CHARS = 250_000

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


    document_id = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO docs VALUES(?,?,?,?)",(session_id,document_id,filename,text))
    return {"filename":filename,"document_id":document_id,"chunks":(len(text)+649)//650}

def search_documents(session_id, document_id, query):
    with connect() as db:
        row = db.execute("SELECT name,body FROM docs WHERE s=? AND id=?",(session_id,document_id)).fetchone()
    if not row:
        raise LookupError("Upload the document again to use it in this chat.")
    name,text = row
    chunks = [text[i:i+800] for i in range(0,len(text),650)]
    return [f"Source Document: {name}\n\n{chunks[i]}" for i in rank(query,chunks,5)]
