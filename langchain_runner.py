"""LangChain chains for hosted Qwen / Llama-class models via Hugging Face Inference API."""

from __future__ import annotations

import os


def invoke_research_llm(system: str, user: str) -> str | None:
    """
    Runs system + user through a PromptTemplate | HF endpoint | StrOutputParser chain.
    Returns None when no token, import failure, or remote error (caller keeps rule-based paths).
    """
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN")
    repo_id = os.getenv("HF_MODEL_ID", "Qwen/Qwen2.5-1.5B-Instruct")
    if not token:
        return None
    try:
        from langchain_community.llms import HuggingFaceEndpoint
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import PromptTemplate

        llm = HuggingFaceEndpoint(
            repo_id=repo_id,
            huggingfacehub_api_token=token,
            temperature=0.25,
            max_new_tokens=700,
        )
        prompt = PromptTemplate.from_template(
            "System:\n{system}\n\nUser:\n{user}\n\nAssistant:"
        )
        chain = prompt | llm | StrOutputParser()
        text = chain.invoke({"system": system, "user": user})
        out = str(text).strip()
        return out or None
    except Exception:
        return None
