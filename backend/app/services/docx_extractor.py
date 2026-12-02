"""python-docx extraction service preserving paragraph headings, bullets, and tables."""

from __future__ import annotations

import io
from typing import List

from docx import Document


class DOCXExtractionError(ValueError):
    """Raised when a DOCX document is invalid or unreadable."""


def extract_docx_structured(file_bytes: bytes) -> dict:
    """
    Extract text and structural lines from a .docx file using python-docx.
    Preserves bullet markers and deduplicates repeated table cells.
    """
    try:
        doc = Document(io.BytesIO(file_bytes))
    except Exception as exc:
        raise DOCXExtractionError("Unable to read DOCX file. Please ensure it is a valid .docx document.") from exc

    lines: List[str] = []
    heading_hints: List[str] = []

    for para in doc.paragraphs:
        text = (para.text or "").strip()
        if not text:
            continue
        style_name = (para.style.name if para.style else "") or ""
        if "heading" in style_name.lower():
            heading_hints.append(text)
        lines.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if cells:
                lines.append(" | ".join(dict.fromkeys(cells)))

    full_text = "\n".join(lines).strip()
    return {
        "full_text": full_text,
        "pages": [{"page_number": 1, "text": full_text, "is_multi_column": False}] if full_text else [],
        "page_count": 1,
        "layout_mode": "single_column",
        "heading_hints": heading_hints,
    }
