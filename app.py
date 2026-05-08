"""Streamlit frontend for the Research Agentic Tool."""

from __future__ import annotations

from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from agent import WORKFLOW_STEPS, run_pipeline
from report_generator import build_markdown_report, markdown_to_plain_text, try_build_simple_pdf

load_dotenv()

st.set_page_config(
    page_title="Research Agentic Tool",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    st.markdown("# Research Agentic Tool")
    st.caption("Topic → search & uploaded text → structured report. LangChain + HF (Qwen/Llama-class) when configured; always demo-ready without keys.")

    with st.sidebar:
        st.header("Setup")
        st.markdown(
            """
            Optional `.env` or system variables:

            - `TAVILY_API_KEY` **or** `SERPAPI_API_KEY` for web search  
            - `HF_TOKEN` **or** `HUGGINGFACEHUB_API_TOKEN`, plus optional `HF_MODEL_ID` — **LangChain** routes prompts to **Hugging Face Inference** (default Qwen; use a Llama-class repo id if you prefer)  

            With no keys, the app still runs using short bundled examples and anything you paste or upload.
            """
        )

    col_in, col_flow = st.columns((1.1, 0.9))

    with col_in:
        st.subheader("Input")
        topic = st.text_area(
            "Research topic or question",
            placeholder="What is diffusion guidance in image generation?",
            height=100,
            label_visibility="collapsed",
        )
        pasted = st.text_area(
            "Optional: paste notes or excerpts",
            height=140,
            placeholder="Paste text you already trust (quotes, bullets, abstract text)…",
        )
        uploads = st.file_uploader(
            "Optional: .txt or .pdf",
            type=["txt", "pdf"],
            accept_multiple_files=True,
        )
        run = st.button("Generate Research Report", type="primary", use_container_width=True)

    with col_flow:
        st.subheader("Agent workflow")
        step_placeholders = {name: st.empty() for name in WORKFLOW_STEPS}

    report_container = st.container()

    if not run:
        for name in WORKFLOW_STEPS:
            step_placeholders[name].markdown(f"- ○ **{name}** — waiting…")
        st.stop()

    if not topic.strip():
        st.warning("Please enter a research topic or question.")
        st.stop()

    upload_pairs: list[tuple[str, bytes]] = []
    if uploads:
        for f in uploads:
            upload_pairs.append((f.name, f.getvalue()))

    trace: dict[str, str] = {}

    def on_step(step: str, detail: str) -> None:
        trace[step] = detail

    status = st.status("Running pipeline…", expanded=True)
    with status:
        st.write("Starting…")

        def wrapped(step: str, detail: str) -> None:
            on_step(step, detail)
            st.write(f"**{step}** — {detail}")

        bundle = run_pipeline(topic, pasted or None, upload_pairs or None, on_step=wrapped)
        st.success("Done.")

    for name in WORKFLOW_STEPS:
        extra = trace.get(name, "")
        step_placeholders[name].markdown(f"- ✓ **{name}** — {extra or 'complete'}")

    md = build_markdown_report(bundle)

    with report_container:
        st.subheader("Report")
        st.info(
            "This view goes beyond plain summarization: **Research Gaps and Evidence Strength** calls out "
            "what looks well supported, what is thin, and what still needs better sources."
        )
        st.download_button(
            label="Download Markdown",
            data=md,
            file_name=f"research_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        plain = markdown_to_plain_text(md)
        pdf_bytes = try_build_simple_pdf(plain)
        if pdf_bytes:
            st.download_button(
                label="Download PDF",
                data=pdf_bytes,
                file_name=f"research_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.caption("PDF needs `fpdf2` (see `requirements.txt`).")

        st.markdown(md)


if __name__ == "__main__":
    main()
