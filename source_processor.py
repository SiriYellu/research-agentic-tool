"""Load search results, file uploads, and offline stub text into a common `Source` shape."""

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
    title: str
    url: str
    snippet: str
    kind: str = "web"
    extra: dict[str, Any] = field(default_factory=dict)


def _truncate(text: str, max_chars: int = 1200) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def text_from_upload(name: str, raw_bytes: bytes) -> str:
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
    """Short offline excerpts so the app runs with no API keys."""
    tid = str(uuid.uuid4())[:8]
    t = topic.strip() or "your research topic"
    return [
        Source(
            title=f"Overview: {t} (offline stub {tid})",
            url="https://example.org/research-overview",
            snippet=_truncate(
                f"{t} sits at the intersection of methods, datasets, and evaluation. "
                f"Readers usually care about definitions, typical workflows, and where the field is headed."
            ),
            kind="sample",
        ),
        Source(
            title=f"Methods relevant to {t} (offline stub)",
            url="https://example.org/methods-comparison",
            snippet=_truncate(
                f"Work on {t} often compares baselines, learned models, and hybrid systems. "
                f"Teams trade off accuracy, compute, interpretability, and how well methods transfer to new settings."
            ),
            kind="sample",
        ),
        Source(
            title=f"Gaps and next steps for {t} (offline stub)",
            url="https://example.org/future-work",
            snippet=_truncate(
                f"Open questions around {t} include stronger benchmarks, fair comparison protocols, "
                f"and studying failure modes in the wild. Tool-assisted checking and human review still matter."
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
    """Fetch a page and strip tags; only for URLs you are allowed to fetch."""
    try:
        from bs4 import BeautifulSoup

        headers = {"User-Agent": "ResearchAgenticTool/1.0"}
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
    sources: list[Source] = []
    api_key_tavily = os.getenv("TAVILY_API_KEY")
    api_key_serp = os.getenv("SERPAPI_API_KEY")

    if api_key_tavily:
        sources.extend(fetch_tavily(topic, api_key_tavily))
    elif api_key_serp:
        sources.extend(fetch_serpapi(topic, api_key_serp))

    if pasted_text and pasted_text.strip():
        for i, chunk in enumerate(split_into_chunks(pasted_text)):
            sources.append(
                Source(
                    title=f"Pasted notes (part {i + 1})",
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

    seen: set[str] = set()
    deduped: list[Source] = []
    for s in sources:
        key = (s.title, s.snippet[:200])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(s)

    return deduped
