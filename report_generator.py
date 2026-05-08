"""Build the final Markdown report and optional plain-text/PDF exports."""

from __future__ import annotations

from typing import Any


def build_markdown_report(bundle: dict[str, Any]) -> str:
    topic = bundle["topic"]
    questions: list[str] = bundle["research_questions"]
    sections: dict[str, str] = bundle["sections"]
    references_md: str = bundle["references_md"]

    q_block = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions))

    md = f"""# {topic}

## Executive Summary

{sections.get("executive_summary", "").strip()}

## Research Questions

{q_block}

## Key Findings

{sections.get("key_findings", "").strip()}

## Detailed Analysis

{sections.get("detailed_analysis", "").strip()}

## Comparison of Ideas or Methods

{sections.get("comparison", "").strip()}

## Limitations

{sections.get("limitations", "").strip()}

## Future Directions

{sections.get("future_directions", "").strip()}

## References

{references_md}
"""
    return md.strip() + "\n"


def markdown_to_plain_text(md: str) -> str:
    """Very small Markdown stripper for PDF export (headings → lines)."""
    lines = []
    for line in md.splitlines():
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        line = line.replace("**", "")
        lines.append(line)
    return "\n".join(lines)


def try_build_simple_pdf(text: str) -> bytes | None:
    """Optional PDF via fpdf2; returns None if dependency missing."""
    try:
        from fpdf import FPDF

        def _core_font_safe(s: str) -> str:
            # Helvetica only supports Latin-1; replace everything else for a reliable demo PDF.
            return (s or " ").encode("latin-1", "replace").decode("latin-1")

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        for paragraph in text.split("\n"):
            pdf.multi_cell(0, 6, _core_font_safe(paragraph))
            pdf.ln(2)
        out = pdf.output(dest="S")
        if isinstance(out, (bytes, bytearray)):
            return bytes(out)
        return str(out).encode("latin-1", errors="replace")
    except Exception:
        return None
