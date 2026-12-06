"""PyMuPDF-based PDF text extraction (including multi-column reading order) and PDF report export."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PDFExtractionError(ValueError):
    """Raised when a PDF cannot be parsed or contains no extractable text."""


@dataclass
class ExtractedBlock:
    page_number: int
    text: str
    column_index: int
    y_pos: float


def _sort_page_blocks_reading_order(blocks: list, page_width: float) -> tuple[List[ExtractedBlock], bool]:
    """
    Order PyMuPDF text blocks by reading order, handling both single-column and
    two-column resume layouts without interleaving left and right columns.
    """
    text_blocks = []
    for block in blocks:
        # block tuple: (x0, y0, x1, y1, text, block_no, block_type)
        if len(block) < 7 or block[6] != 0:
            continue
        raw = (block[4] or "").strip()
        if not raw:
            continue
        x0, y0, x1, _y1 = float(block[0]), float(block[1]), float(block[2]), float(block[3])
        text_blocks.append((x0, y0, x1, raw))

    if not text_blocks:
        return [], False

    mid_x = page_width * 0.50
    left_blocks = [b for b in text_blocks if b[2] <= mid_x + page_width * 0.06]
    right_blocks = [b for b in text_blocks if b[0] >= mid_x - page_width * 0.06]
    spanning_blocks = [
        b
        for b in text_blocks
        if b not in left_blocks and b not in right_blocks
    ]

    # Heuristic: multi-column if both left and right sides have >= 2 distinct blocks
    is_multi_column = len(left_blocks) >= 2 and len(right_blocks) >= 2

    if not is_multi_column:
        ordered = sorted(text_blocks, key=lambda b: (round(b[1], 1), round(b[0], 1)))
        return [
            ExtractedBlock(page_number=0, text=b[3], column_index=0, y_pos=b[1])
            for b in ordered
        ], False

    # Keep top header spanning blocks first, then left column top-to-bottom, then right column
    spanning_sorted = sorted(spanning_blocks, key=lambda b: (round(b[1], 1), round(b[0], 1)))
    top_headers = [b for b in spanning_sorted if b[1] < page_width * 0.35]
    bottom_spanning = [b for b in spanning_sorted if b[1] >= page_width * 0.35]

    left_sorted = sorted(left_blocks, key=lambda b: (round(b[1], 1), round(b[0], 1)))
    right_sorted = sorted(right_blocks, key=lambda b: (round(b[1], 1), round(b[0], 1)))

    result: List[ExtractedBlock] = []
    for b in top_headers:
        result.append(ExtractedBlock(page_number=0, text=b[3], column_index=0, y_pos=b[1]))
    for b in left_sorted:
        result.append(ExtractedBlock(page_number=0, text=b[3], column_index=1, y_pos=b[1]))
    for b in right_sorted:
        result.append(ExtractedBlock(page_number=0, text=b[3], column_index=2, y_pos=b[1]))
    for b in bottom_spanning:
        result.append(ExtractedBlock(page_number=0, text=b[3], column_index=0, y_pos=b[1]))
    return result, True


def extract_pdf_with_layout(file_bytes: bytes) -> dict:
    """
    Extract text and page/layout metadata from a PDF using PyMuPDF.
    Returns {full_text, pages: [{page_number, text, is_multi_column}], layout_mode, page_count}.
    """
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError("Unable to read PDF file. It may be corrupted or not a valid PDF.") from exc

    try:
        if doc.is_encrypted or doc.needs_pass:
            raise PDFExtractionError(
                "Password-protected or encrypted PDFs are not supported. Please upload an unlocked PDF."
            )

        pages_output: List[dict] = []
        any_multi_column = False
        all_page_texts: List[str] = []

        for idx, page in enumerate(doc, start=1):
            rect = page.rect
            blocks = page.get_text("blocks") or []
            ordered_blocks, is_multi_col = _sort_page_blocks_reading_order(blocks, rect.width or 600.0)
            if is_multi_col:
                any_multi_column = True
            page_text = "\n".join(b.text for b in ordered_blocks if b.text.strip())
            if not page_text.strip():
                # Fallback to standard PyMuPDF text mode
                page_text = (page.get_text("text") or "").strip()

            if page_text.strip():
                pages_output.append(
                    {
                        "page_number": idx,
                        "text": page_text,
                        "is_multi_column": is_multi_col,
                    }
                )
                all_page_texts.append(page_text)

        full_text = "\n\n".join(all_page_texts).strip()
        return {
            "full_text": full_text,
            "pages": pages_output,
            "page_count": len(doc),
            "layout_mode": "multi_column" if any_multi_column else "single_column",
        }
    finally:
        doc.close()
        try:
            fitz.TOOLS.store_shrink(100)
        except Exception:
            pass


def generate_analysis_pdf_report(analysis_dict: dict) -> bytes:
    """Generate a clean, downloadable PDF summary report using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4
    margin_x = 42
    max_width = 511
    y = 48

    def ensure_space(needed: float = 28) -> None:
        nonlocal page, y
        if y + needed > 795:
            page = doc.new_page(width=595, height=842)
            y = 48

    def draw_wrapped(text: str, fontsize: float = 10.0, bold: bool = False, color=(0.06, 0.09, 0.16), spacing: float = 4.0):
        nonlocal y
        fontname = "helv" if not bold else "hebo"
        words = (text or "").split()
        if not words:
            y += spacing
            return
        lines: List[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if fitz.get_text_length(candidate, fontname=fontname, fontsize=fontsize) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        for line in lines:
            ensure_space(fontsize + 8)
            page.insert_text((margin_x, y), line, fontname=fontname, fontsize=fontsize, color=color)
            y += fontsize + 4.2
        y += spacing

    jd_title = analysis_dict.get("job_description", {}).get("title", "Target Role")
    resume_name = analysis_dict.get("resume", {}).get("file_name", "Resume")
    overall = float(analysis_dict.get("overall_score", 0.0))

    draw_wrapped("CareerFit AI — Explainable Resume & JD Matching Report", fontsize=15, bold=True, color=(0.14, 0.39, 0.92), spacing=4)
    draw_wrapped(f"Target Role: {jd_title}   |   Resume: {resume_name}", fontsize=10, color=(0.28, 0.33, 0.41), spacing=4)
    draw_wrapped(
        f"Estimated Compatibility Score: {overall:.1f}%   |   Mandatory Coverage: {float(analysis_dict.get('mandatory_coverage_pct', 0.0)):.1f}%   |   Preferred Coverage: {float(analysis_dict.get('preferred_coverage_pct', 0.0)):.1f}%",
        fontsize=11,
        bold=True,
        spacing=4,
    )
    draw_wrapped(
        "Note: This is an estimated resume-to-job compatibility score for personal review, not an official ATS score or hiring prediction.",
        fontsize=8.5,
        color=(0.39, 0.45, 0.55),
        spacing=8,
    )

    draw_wrapped("Executive Explanation", fontsize=12, bold=True, spacing=2)
    draw_wrapped(analysis_dict.get("explanation_summary", ""), fontsize=9.8, spacing=8)

    draw_wrapped("Category Score Breakdown", fontsize=12, bold=True, spacing=2)
    components = analysis_dict.get("score_breakdown", {}).get("components", {})
    for key, detail in components.items():
        label = key.replace("_", " ").title()
        draw_wrapped(
            f"- {label}: {float(detail.get('score', 0)):.1f}% (Weight {float(detail.get('weight', 0))*100:.0f}%, +{float(detail.get('weighted_contribution', 0)):.2f} pts)",
            fontsize=9.5,
            spacing=1.5,
        )
    y += 6

    matched_tech = analysis_dict.get("matched_technical_skills", [])
    missing_tech = analysis_dict.get("missing_technical_skills", [])
    draw_wrapped("Technical Skill Alignment", fontsize=12, bold=True, spacing=2)
    draw_wrapped(f"Detected Technical Skills ({len(matched_tech)}): {', '.join(matched_tech) or 'None'}", fontsize=9.5, spacing=3)
    draw_wrapped(f"Not Found in Resume ({len(missing_tech)}): {', '.join(missing_tech) or 'None'}", fontsize=9.5, color=(0.72, 0.11, 0.11), spacing=8)

    exp = analysis_dict.get("experience_comparison", {})
    edu = analysis_dict.get("education_comparison", {})
    draw_wrapped("Experience & Education Assessment", fontsize=12, bold=True, spacing=2)
    draw_wrapped(
        f"Experience: {exp.get('summary', '')} (Full-time: {exp.get('full_time_years') or 'N/A'} yrs | Internship: {exp.get('internship_years') or 0} yrs | Projects: {exp.get('project_count', 0)})",
        fontsize=9.5,
        spacing=3,
    )
    draw_wrapped(
        f"Education: {edu.get('summary', '')} (Level: {edu.get('qualification_level_compatibility', '')}; Specialization: {edu.get('specialization_compatibility', '')})",
        fontsize=9.5,
        spacing=8,
    )

    req_matches = analysis_dict.get("requirement_matches", [])
    if req_matches:
        draw_wrapped("Requirement-to-Evidence Mapping (Top Requirements)", fontsize=12, bold=True, spacing=3)
        for idx, rm in enumerate(req_matches[:18], start=1):
            conf = rm.get("calibrated_confidence")
            conf_str = f" | Confidence {conf*100:.0f}%" if conf is not None else ""
            draw_wrapped(
                f"{idx}. [{rm.get('importance_level', 'general').upper()}] {rm.get('requirement_text', '')}",
                fontsize=9.5,
                bold=True,
                spacing=1,
            )
            draw_wrapped(
                f"   Class: {rm.get('match_classification', '')} | Evidence: {rm.get('evidence_classification', '')}{conf_str}",
                fontsize=8.8,
                color=(0.14, 0.39, 0.92),
                spacing=1,
            )
            ev_list = rm.get("evidence_records", [])
            if ev_list:
                top_ev = ev_list[0]
                draw_wrapped(
                    f"   Supporting Sentence ({top_ev.get('section_type', 'resume')}): \"{top_ev.get('sentence_text', '')[:220]}\"",
                    fontsize=8.8,
                    color=(0.25, 0.30, 0.38),
                    spacing=4,
                )
            else:
                draw_wrapped(f"   Explanation: {rm.get('explanation', '')}", fontsize=8.8, color=(0.35, 0.40, 0.48), spacing=4)

    pdf_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return pdf_bytes
