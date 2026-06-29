"""Document text extraction for PDF, DOCX, and plain-text uploads."""
from __future__ import annotations

import io
import os

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


class UnsupportedFileType(Exception):
    """Raised when an uploaded file has an unsupported extension."""


def is_allowed(filename: str) -> bool:
    return os.path.splitext(filename.lower())[1] in ALLOWED_EXTENSIONS


def extract_text(filename: str, data: bytes) -> str:
    """Extract plain text from an uploaded document.

    Args:
        filename: Original file name (used to detect the type).
        data: Raw file bytes.

    Returns:
        Extracted text content.

    Raises:
        UnsupportedFileType: If the extension is not supported.
    """
    ext = os.path.splitext(filename.lower())[1]

    if ext in (".txt", ".md"):
        return _decode_text(data)
    if ext == ".pdf":
        return _extract_pdf(data)
    if ext == ".docx":
        return _extract_docx(data)

    raise UnsupportedFileType(f"Unsupported file type: {ext or '(none)'}")


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text)
    return "\n".join(parts)


def _extract_docx(data: bytes) -> str:
    import docx

    document = docx.Document(io.BytesIO(data))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    # Include table cell text — contracts often place key terms in tables.
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)
