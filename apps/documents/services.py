from pathlib import Path
from pypdf import PdfReader


def extract_text_from_document(document) -> str:
    """Extract readable text from an uploaded PDF or plain-text official document."""
    if not document.file:
        return ""
    file_path = Path(document.file.path)
    if not file_path.exists():
        return ""

    ext = file_path.suffix.lower()
    if ext in {".txt", ".md"}:
        return file_path.read_text(encoding="utf-8", errors="ignore").strip()

    if ext == ".pdf":
        reader = PdfReader(str(file_path))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append(f"[Page {idx}]\n{text}")
        return "\n\n".join(pages)

    return ""
