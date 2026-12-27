from pathlib import Path
from pypdf import PdfReader
from docx import Document

def extract_text(file_storage):
    suffix = Path(file_storage.filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(file_storage.stream)
        text = "\n".join(p.extract_text() or "" for p in reader.pages[:10])
    elif suffix == ".docx":
        doc = Document(file_storage.stream)
        parts = [p.text for p in doc.paragraphs]
        parts += [c.text for t in doc.tables for r in t.rows for c in r.cells]
        text = "\n".join(parts)
    elif suffix == ".txt":
        text = file_storage.read().decode("utf-8", errors="ignore")
    else:
        raise ValueError("Only PDF, DOCX and TXT files are supported.")
    return text
