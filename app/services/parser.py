from pathlib import Path
from PyPDF2 import PdfReader
from docx import Document

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

def extract_text(file_storage):
    suffix = Path(file_storage.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF, DOCX and TXT files are supported.")
    if suffix == ".pdf":
        reader = PdfReader(file_storage.stream)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix == ".docx":
        doc = Document(file_storage)
        text = "\n".join(p.text for p in doc.paragraphs)
    else:
        text = file_storage.read().decode("utf-8", errors="ignore")
    text = " ".join(text.split())
    if len(text) < 40:
        raise ValueError("Could not read enough text. Try a text-based PDF or DOCX.")
    return text
