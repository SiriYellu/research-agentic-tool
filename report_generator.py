"""Build Markdown reports and a plain PDF using fpdf2."""

from __future__ import annotations

from typing import Any


def build_research_gaps_markdown(gaps: dict[str, list[str]]) -> str:
    lines: list[str] = [
        "## Research Gaps and Evidence Strength",
        "",
        "### Strong Evidence",
        "",
    ]
    for p in gaps.get("strong_evidence", []):
        lines.append(f"- **[Strong]** {p}")
    lines.extend(["", "### Moderate or Limited Evidence", ""])
    for p in gaps.get("weak_or_limited_evidence", []):
        lines.append(f"- {p}")
    lines.extend(["", "### Missing Questions", ""])
    for p in gaps.get("missing_questions", []):
        lines.append(f"- {p}")
    lines.extend(["", "### Future Research Directions", ""])
    for p in gaps.get("future_research_directions", []):
        lines.append(f"- {p}")
    return "\n".join(lines).strip() + "\n"


def build_markdown_report(bundle: dict[str, Any]) -> str:
    topic = bundle["topic"]
    questions: list[str] = bundle["research_questions"]
    sections: dict[str, str] = bundle["sections"]
    references_md: str = bundle["references_md"]
    gaps = bundle.get("research_gaps") or {}

    q_block = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions))

    gaps_block = build_research_gaps_markdown(gaps) if gaps else ""

    md = f"""# {topic}

## Executive Summary

{sections.get("executive_summary", "").strip()}

## Research Questions

{q_block}

## Key Findings

{sections.get("key_findings", "").strip()}

{gaps_block}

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
    lines = []
    for line in md.splitlines():
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        line = line.replace("**", "")
        lines.append(line)
    return "\n".join(lines)


def try_build_simple_pdf(text: str) -> bytes | None:
    try:
        from fpdf import FPDF

        def _core_font_safe(s: str) -> str:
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
