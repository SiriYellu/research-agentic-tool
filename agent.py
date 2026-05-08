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
    "Research gaps and evidence",
    "Preparing citations",
]

StepCallback = Callable[[str, str], None]


def _optional_llm(system: str, user: str) -> str | None:
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN")
    model = os.getenv("HF_MODEL_ID", "Qwen/Qwen2.5-1.5B-Instruct")
    if not token:
        return None
    try:
        from langchain_runner import invoke_research_llm

        lc_text = invoke_research_llm(system, user)
        if lc_text:
            return lc_text
    except Exception:
        pass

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


HEDGE_WORDS = frozenset(
    (
        "may",
        "might",
        "could",
        "possibly",
        "perhaps",
        "unclear",
        "uncertain",
        "limited",
        "preliminary",
        "speculative",
        "appears",
        "seems",
        "suggest",
        "potential",
        "not enough",
        "insufficient",
    )
)


def _word_tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z]{4,}", s.lower()))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    uni = len(a | b)
    return inter / uni if uni else 0.0


def _substring_overlap(a: str, b: str) -> bool:
    a_l, b_l = a.lower(), b.lower()
    shorter, longer = (a_l, b_l) if len(a_l) <= len(b_l) else (b_l, a_l)
    if len(shorter) < 35:
        return shorter in longer
    return False


def _single_source_strength(text: str) -> str:
    low = text.lower()
    hedges = sum(1 for h in HEDGE_WORDS if h in low)
    if hedges >= 2 or len(text) < 55:
        return "Limited"
    return "Moderate"


def label_findings_from_insights(insights: list[SourceInsight]) -> list[tuple[str, str]]:
    items: list[tuple[str, int]] = []
    for ins in insights:
        for b in ins.bullets:
            t = b.strip()
            if len(t) < 15:
                continue
            items.append((t, ins.source_index))

    if not items:
        return []

    n = len(items)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    for i in range(n):
        ti, si = items[i]
        wi = _word_tokens(ti)
        for j in range(i + 1, n):
            tj, sj = items[j]
            if si == sj:
                continue
            wj = _word_tokens(tj)
            if _jaccard(wi, wj) >= 0.22 or _substring_overlap(ti, tj):
                union(i, j)

    clusters: dict[int, list[int]] = {}
    for i in range(n):
        r = find(i)
        clusters.setdefault(r, []).append(i)

    out: list[tuple[str, str]] = []
    for idxs in clusters.values():
        texts = [items[i][0] for i in idxs]
        srcs = {items[i][1] for i in idxs}
        rep = max(texts, key=len)
        if len(srcs) >= 2:
            label = "Strong"
        else:
            label = _single_source_strength(rep)
        out.append((rep, label))

    rank = {"Strong": 0, "Moderate": 1, "Limited": 2}
    out.sort(key=lambda x: (rank[x[1]], -len(x[0])))
    return out[:12]


def _clamp_list(items: list[str], lo: int = 2, hi: int = 4) -> list[str]:
    dedup: list[str] = []
    seen: set[str] = set()
    for s in items:
        k = s.strip()
        if not k or k.lower() in seen:
            continue
        seen.add(k.lower())
        dedup.append(k)
    return dedup[:hi] if len(dedup) >= lo else dedup


def identify_research_gaps(
    topic: str,
    research_questions: list[str],
    source_insights: list[SourceInsight],
    sources: list[Source],
) -> dict[str, list[str]]:
    labeled = label_findings_from_insights(source_insights)
    t = topic.strip() or "this topic"
    corpus = " ".join(s.snippet for s in sources).lower()

    weak_pool: list[str] = []
    moderate_limited: list[tuple[str, str]] = []
    for text, lab in labeled:
        if lab == "Moderate":
            moderate_limited.append(("Moderate", text))
            weak_pool.append(text)
        elif lab == "Limited":
            moderate_limited.append(("Limited", text))
            weak_pool.append(text)

    weak_or_limited_evidence = [f"[{lab}] {text}" for lab, text in moderate_limited[:6]]

    missing_questions: list[str] = []
    for q in research_questions:
        words = [w.lower() for w in re.findall(r"[a-zA-Z]{5,}", q)]
        words = words[:6]
        if not words:
            continue
        hits = sum(1 for w in words if w in corpus)
        if hits < max(1, len(words) // 3):
            missing_questions.append(f"Current sources only weakly cover: {q}")

    if not missing_questions:
        missing_questions.append(
            f"No single source in this run gives a primary-study review of {t}; add papers or structured bibliographies."
        )

    future_research_directions: list[str] = [
        f"Collect peer-reviewed or registry-linked evidence specifically on {t}, not only secondary commentary.",
        "Add quantitative benchmarks (datasets, metrics, human evaluation) where the sources stay qualitative.",
        "Trace disagreements: when sources conflict, list claims side by side with citations.",
    ]
    if weak_pool:
        future_research_directions.insert(
            0,
            f"Strengthen evidence for claims currently marked Moderate or Limited ({len(weak_pool)} candidate points in this report).",
        )

    strong_evidence = _clamp_list([text for text, lab in labeled if lab == "Strong"], 2, 4)
    if len(strong_evidence) < 2:
        strong_evidence = _clamp_list(
            strong_evidence
            + [
                f"The snippets collectively outline why {t} matters and which tensions show up across discussions.",
                f"Readers can still trace shared terminology and goals across the {len(sources)} sources, even where details differ.",
            ],
            2,
            4,
        )

    weak_or_limited_evidence = _clamp_list(weak_or_limited_evidence, 2, 4)
    if len(weak_or_limited_evidence) < 2:
        weak_or_limited_evidence = _clamp_list(
            weak_or_limited_evidence
            + [
                "[Limited] Few snippets include hands-on deployment detail for real clinics or labs.",
                "[Moderate] Risk and governance notes are mentioned but not settled with policy references.",
            ],
            2,
            4,
        )

    missing_questions = _clamp_list(missing_questions, 2, 4)
    future_research_directions = _clamp_list(future_research_directions, 2, 4)

    return {
        "strong_evidence": strong_evidence,
        "weak_or_limited_evidence": weak_or_limited_evidence,
        "missing_questions": missing_questions,
        "future_research_directions": future_research_directions,
    }


def _markdown_key_findings(labeled: list[tuple[str, str]]) -> str:
    if not labeled:
        return "No extractable claims yet—try richer sources, a longer paste, or uploads."
    return "\n".join(f"- **[{lab}]** {text}" for text, lab in labeled)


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
    labeled = label_findings_from_insights(insights)
    fields["key_findings"] = _markdown_key_findings(labeled)
    emit(WORKFLOW_STEPS[4], "Sections assembled.")

    emit(WORKFLOW_STEPS[5], "Scoring evidence strength and listing gaps for follow-up work.")
    research_gaps = identify_research_gaps(topic, research_questions, insights, sources)

    references_md = "\n".join(
        f"{i + 1}. [{s.title}]({s.url}) — *{s.kind}*" for i, s in enumerate(sources)
    )

    emit(WORKFLOW_STEPS[6], "Reference list built.")
    return {
        "topic": topic.strip() or "Research topic",
        "research_questions": research_questions,
        "sources": sources,
        "insights": insights,
        "sections": fields,
        "research_gaps": research_gaps,
        "references_md": references_md,
    }
