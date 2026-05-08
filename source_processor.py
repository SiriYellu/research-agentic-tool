"""
Gather and normalize research sources: uploads, optional APIs, and demo fallback data.
"""

from __future__ import annotations

import os
import re
import uuid
from io import BytesIO
from dataclasses import dataclass, field
from typing import Any

import requests

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None  # type: ignore


@dataclass
class Source:
    """One piece of evidence the agent can cite."""

    title: str
    url: str
    snippet: str
    kind: str = "web"  # web | upload | sample | api
    extra: dict[str, Any] = field(default_factory=dict)


def _truncate(text: str, max_chars: int = 1200) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def text_from_upload(name: str, raw_bytes: bytes) -> str:
    """Extract plain text from .txt or .pdf uploads."""
    lower = name.lower()
    if lower.endswith(".txt"):
        return raw_bytes.decode("utf-8", errors="replace")

    if lower.endswith(".pdf"):
        if PdfReader is None:
            return "[PDF parsing unavailable: install pypdf]"
        reader = PdfReader(BytesIO(raw_bytes))
        parts: list[str] = []
        for page in reader.pages[:30]:
            try:
                parts.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n\n".join(parts)

    return ""


def split_into_chunks(text: str, max_chunk: int = 1800) -> list[str]:
    """Split long pasted text into pseudo-sources for the agent."""
    text = text.strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + max_chunk])
        start += max_chunk
    return chunks


def sample_sources_for_topic(topic: str) -> list[Source]:
    """
    Deterministic placeholder results so the demo works with zero API keys.
    """
    tid = str(uuid.uuid4())[:8]
    t = topic.strip() or "your research topic"
    return [
        Source(
            title=f"Overview: {t} (demo sample {tid})",
            url="https://example.org/research-overview",
            snippet=_truncate(
                f"This sample passage discusses {t} at a high level. "
                f"It highlights motivations, common terminology, and why the topic "
                f"matters to students and practitioners. Replace this with live search "
                f"by setting TAVILY_API_KEY or SERPAPI_API_KEY, or paste your own sources."
            ),
            kind="sample",
        ),
        Source(
            title=f"Methods and comparisons around {t} (demo sample)",
            url="https://example.org/methods-comparison",
            snippet=_truncate(
                f"Representative methods for {t} often include classical baselines, "
                f"modern neural approaches, and hybrid systems. Trade-offs include "
                f"compute cost, data needs, interpretability, and robustness under distribution shift."
            ),
            kind="sample",
        ),
        Source(
            title=f"Open challenges and future work on {t} (demo sample)",
            url="https://example.org/future-work",
            snippet=_truncate(
                f"Key limitations include incomplete benchmarks, limited real-world evaluation, "
                f"and gaps in understanding failure modes. Promising directions include "
                f"better uncertainty quantification, scalable data collection, and "
                f"agentic tool use for verification."
            ),
            kind="sample",
        ),
    ]


def fetch_tavily(query: str, api_key: str | None, max_results: int = 5) -> list[Source]:
    if not api_key:
        return []
    try:
        r = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": max_results,
                "include_answer": False,
            },
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        out: list[Source] = []
        for item in data.get("results") or []:
            out.append(
                Source(
                    title=item.get("title") or "Untitled",
                    url=item.get("url") or "",
                    snippet=_truncate(item.get("content") or ""),
                    kind="api",
                    extra={"provider": "tavily"},
                )
            )
        return out
    except Exception:
        return []


def fetch_serpapi(query: str, api_key: str | None, num: int = 5) -> list[Source]:
    if not api_key:
        return []
    try:
        r = requests.get(
            "https://serpapi.com/search.json",
            params={"engine": "google", "q": query, "api_key": api_key, "num": num},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        organic = data.get("organic_results") or []
        out: list[Source] = []
        for item in organic[:num]:
            snippet = item.get("snippet") or item.get("about_this_result", {}).get("source", {}).get("description") or ""
            out.append(
                Source(
                    title=item.get("title") or "Untitled",
                    url=item.get("link") or "",
                    snippet=_truncate(snippet),
                    kind="api",
                    extra={"provider": "serpapi"},
                )
            )
        return out
    except Exception:
        return []


def simple_scrape_article(url: str, timeout: int = 15) -> str | None:
    """
    Very small readability-style extraction for direct URLs (best-effort).
    Use only for sources you have rights to access.
    """
    try:
        from bs4 import BeautifulSoup

        headers = {"User-Agent": "ResearchAgenticTool/1.0 (+https://example.local)"}
        r = requests.get(url, timeout=timeout, headers=headers)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator="\n")
        text = re.sub(r"\n{2,}", "\n", text)
        return _truncate(text, 4000)
    except Exception:
        return None


def gather_sources(
    topic: str,
    pasted_text: str | None,
    uploads: list[tuple[str, bytes]] | None = None,
) -> list[Source]:
    """
    Merge API results (if configured), uploads/pastes, and demo samples as needed.
    """
    sources: list[Source] = []
    api_key_tavily = os.getenv("TAVILY_API_KEY")
    api_key_serp = os.getenv("SERPAPI_API_KEY")

    if api_key_tavily:
        sources.extend(fetch_tavily(topic, api_key_tavily))
    elif api_key_serp:
        sources.extend(fetch_serpapi(topic, api_key_serp))

    # User-provided text as first-class sources
    if pasted_text and pasted_text.strip():
        for i, chunk in enumerate(split_into_chunks(pasted_text)):
            sources.append(
                Source(
                    title=f"User-provided notes (part {i + 1})",
                    url="user://paste",
                    snippet=chunk,
                    kind="upload",
                )
            )

    if uploads:
        for name, raw in uploads:
            body = text_from_upload(name, raw)
            if body.strip():
                for i, chunk in enumerate(split_into_chunks(body)):
                    sources.append(
                        Source(
                            title=f"Upload: {name} (part {i + 1})",
                            url=f"upload://{name}#{i}",
                            snippet=chunk,
                            kind="upload",
                        )
                    )

    if not sources:
        sources.extend(sample_sources_for_topic(topic))

    # De-duplicate very similar snippets to keep the report readable
    seen: set[str] = set()
    deduped: list[Source] = []
    for s in sources:
        key = (s.title, s.snippet[:200])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(s)

    return deduped
