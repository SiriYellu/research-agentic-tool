"""Multi-step research pipeline: questions, sources, extraction, synthesis, references."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Callable

from source_processor import Source, gather_sources

WORKFLOW_STEPS = [
    "Understanding topic",
    "Planning research questions",
    "Gathering sources",
    "Extracting insights",
    "Synthesizing report",
    "Preparing citations",
]

StepCallback = Callable[[str, str], None]


def _optional_llm(system: str, user: str) -> str | None:
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN")
    model = os.getenv("HF_MODEL_ID", "Qwen/Qwen2.5-1.5B-Instruct")
    if not token:
        return None
    try:
        from huggingface_hub import InferenceClient

        client = InferenceClient(model=model, token=token)
    except Exception:
        return None

    if hasattr(client, "chat_completion"):
        try:
            resp = client.chat_completion(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=700,
            )
            choice = resp.choices[0]
            msg = getattr(choice, "message", None)
            if msg is not None and getattr(msg, "content", None):
                return str(msg.content).strip()
            content = getattr(choice, "content", None)
            if isinstance(content, str) and content.strip():
                return content.strip()
        except Exception:
            pass

    try:
        prompt = f"{system}\n\n### Request\n{user}\n\n### Answer\n"
        out = client.text_generation(prompt, max_new_tokens=700)
        return str(out).strip()
    except Exception:
        return None


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    out = [p.strip() for p in parts if len(p.strip()) > 40]
    return out[:8] or ([text.strip()] if text.strip() else [])


def plan_research_questions(topic: str) -> list[str]:
    topic = topic.strip() or "the topic"
    llm = _optional_llm(
        "You write concise research sub-questions. Output one question per line, no numbering.",
        f"Topic: {topic}\nList 5 focused sub-questions a researcher should answer.",
    )
    if llm:
        lines = [ln.strip("- •\t ").strip() for ln in llm.splitlines() if ln.strip()]
        if len(lines) >= 3:
            return lines[:7]
    return [
        f"What is {topic}, and why does it matter?",
        f"What are the dominant methods or frameworks used for {topic}?",
        f"How do approaches compare on accuracy, cost, and practical deployability?",
        f"What datasets, benchmarks, or evaluation practices are standard for {topic}?",
        f"What are known limitations, risks, or failure modes?",
        f"What open problems or future directions are most promising?",
    ]


@dataclass
class SourceInsight:
    source_index: int
    title: str
    url: str
    bullets: list[str]


def extract_insights(sources: list[Source]) -> list[SourceInsight]:
    insights: list[SourceInsight] = []
    for i, s in enumerate(sources):
        sents = _split_sentences(s.snippet)
        bullets = sents[:5]
        if len(bullets) < 2 and s.snippet:
            bullets = [
                s.snippet[:280] + ("…" if len(s.snippet) > 280 else ""),
            ]
        insights.append(SourceInsight(i + 1, s.title, s.url, bullets))
    return insights


def _fallback_section(title: str, body_lines: list[str]) -> str:
    return "\n".join([title] + [f"- {b}" for b in body_lines])


def synthesize_report_fields(
    topic: str,
    research_questions: list[str],
    sources: list[Source],
    insights: list[SourceInsight],
) -> dict[str, str]:
    joined_context = "\n\n".join(
        f"Source [{i + 1}] {s.title} ({s.url}):\n{s.snippet}" for i, s in enumerate(sources)
    )
    bullet_lines = []
    for ins in insights:
        for b in ins.bullets:
            bullet_lines.append(f"[{ins.source_index}] {b}")

    sys = (
        "You are a careful research assistant. Use ONLY the provided context. "
        "If context is thin, say so explicitly. Write clear Markdown fragments without a top-level H1."
    )
    user = (
        f"Research topic: {topic}\n\n"
        f"Research questions:\n"
        + "\n".join(f"- {q}" for q in research_questions)
        + "\n\nContext from sources:\n"
        + joined_context[:12000]
        + "\n\nProduce sections exactly with these headings (use ##):\n"
        "## Executive Summary\n## Key Findings\n## Detailed Analysis\n"
        "## Comparison of Ideas or Methods\n## Limitations\n## Future Directions\n"
    )

    llm = _optional_llm(sys, user)
    sections = {
        "executive_summary": "",
        "key_findings": "",
        "detailed_analysis": "",
        "comparison": "",
        "limitations": "",
        "future_directions": "",
    }
    if llm:
        current = None
        buf: list[str] = []
        mapping = {
            "executive summary": "executive_summary",
            "key findings": "key_findings",
            "detailed analysis": "detailed_analysis",
            "comparison of ideas or methods": "comparison",
            "limitations": "limitations",
            "future directions": "future_directions",
        }

        def flush():
            nonlocal buf, current
            if current and buf:
                sections[current] = "\n".join(buf).strip()
            buf = []

        for line in llm.splitlines():
            m = re.match(r"^##\s+(.*)$", line.strip())
            if m:
                flush()
                title_key = m.group(1).strip().lower()
                current = mapping.get(title_key)
                buf = []
                continue
            if current:
                buf.append(line)
        flush()

    if not sections["executive_summary"]:
        sections["executive_summary"] = (
            f"This report pulls together **{topic.strip() or 'the topic'}** from "
            f"{len(sources)} source(s). See Key Findings for points tied to those sources."
        )
    if not sections["key_findings"]:
        sections["key_findings"] = _fallback_section(
            "Key findings (from sources):", bullet_lines[:12] or ["Not enough text in the sources to list concrete claims."]
        )
    if not sections["detailed_analysis"]:
        chunks: list[str] = []
        for ins in insights:
            chunks.append(f"### Source {ins.source_index}: {ins.title}\n" + "\n".join(f"- {b}" for b in ins.bullets))
        sections["detailed_analysis"] = "\n\n".join(chunks)
    if not sections["comparison"]:
        sections["comparison"] = (
            "This section is a **general pattern** when sources are thin—not a deep literature review:\n\n"
            "- **Classical / rule-based**: simpler to reason about; may cap out on messy real data.\n"
            "- **Learned models**: often stronger on benchmarks; need data, tuning, and guardrails.\n"
            "- **Hybrids**: common in production when you need both stability and flexibility."
        )
    if not sections["limitations"]:
        sections["limitations"] = (
            "- Coverage depends on search/API success, uploads, and paste length.\n"
            "- Short snippets are not a substitute for full papers or clinical guidance.\n"
            "- Errors and omissions are possible; always verify critical facts at the source."
        )
    if not sections["future_directions"]:
        sections["future_directions"] = (
            "- Wire in better retrieval and caching with clear usage rights.\n"
            "- Add checks for quotes, dates, and disagreements between sources.\n"
            "- Experiment with larger local models (e.g. ROCm + vLLM) when hardware allows."
        )

    return sections


def run_pipeline(
    topic: str,
    pasted_text: str | None,
    uploads: list[tuple[str, bytes]] | None,
    on_step: StepCallback | None = None,
) -> dict:

    def emit(step: str, detail: str = "") -> None:
        if on_step:
            on_step(step, detail)

    emit(WORKFLOW_STEPS[0], "Read topic and optional pasted or uploaded text.")
    research_questions = plan_research_questions(topic)
    emit(WORKFLOW_STEPS[1], f"Drafted {len(research_questions)} research questions.")

    emit(WORKFLOW_STEPS[2], "Fetching search hits, ingesting uploads, or loading offline stubs.")
    sources = gather_sources(topic, pasted_text, uploads)
    emit(WORKFLOW_STEPS[2], f"{len(sources)} source(s) in hand.")

    emit(WORKFLOW_STEPS[3], "Pulling candidate bullets from each source.")
    insights = extract_insights(sources)
    emit(WORKFLOW_STEPS[3], f"Notes for {len(insights)} source(s).")

    emit(WORKFLOW_STEPS[4], "Writing section drafts (hosted model optional).")
    fields = synthesize_report_fields(topic, research_questions, sources, insights)
    emit(WORKFLOW_STEPS[4], "Sections assembled.")

    references_md = "\n".join(
        f"{i + 1}. [{s.title}]({s.url}) — *{s.kind}*" for i, s in enumerate(sources)
    )

    emit(WORKFLOW_STEPS[5], "Reference list built.")
    return {
        "topic": topic.strip() or "Research topic",
        "research_questions": research_questions,
        "sources": sources,
        "insights": insights,
        "sections": fields,
        "references_md": references_md,
    }
