"""Streamlit frontend for the Research Agentic Tool."""

from __future__ import annotations

from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from agent import WORKFLOW_STEPS, run_pipeline
from report_generator import build_markdown_report, markdown_to_plain_text, try_build_simple_pdf

load_dotenv()

st.set_page_config(
    page_title="Research Agent — Structured reports",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    st.markdown("# Research Agentic Tool")
    st.markdown(
        "Give a **topic**, add **sources** (optional web search, pasted text, or PDFs), and get a "
        "**structured report** with citations, **Strong / Moderate / Limited** evidence labels, "
        "and a **Research Gaps and Evidence Strength** section."
    )
    st.caption(
        "Synthesis uses **LangChain** → **Hugging Face Inference** (default Qwen; set `HF_MODEL_ID` for Llama-class) when "
        "`HF_TOKEN` is set. No keys? The pipeline still runs with bundled stubs and your uploads."
    )

    with st.sidebar:
        st.markdown("### Configure")
        st.markdown(
            """
            **Optional** `.env` or environment:

            | Variable | Purpose |
            |----------|---------|
            | `TAVILY_API_KEY` *or* `SERPAPI_API_KEY` | Live web search |
            | `HF_TOKEN` *or* `HUGGINGFACEHUB_API_TOKEN` | Hosted LLM via LangChain |
            | `HF_MODEL_ID` | Model repo (default: Qwen instruct) |
            """
        )
        st.divider()
        st.markdown("### Pipeline")
        st.caption(
            "Questions → sources → insights → synthesis → **gaps & evidence** → references → export."
        )

    col_in, col_flow = st.columns((1.05, 0.95), gap="large")

    with col_in:
        st.subheader("Input")
        topic = st.text_area(
            "Research topic or question",
            placeholder="e.g. AI agents for healthcare research summarization",
            height=110,
            help="Required. Shown in the report title and used for search when APIs are configured.",
        )
        pasted = st.text_area(
            "Optional: paste notes, quotes, or article excerpts",
            height=130,
            placeholder="Paste text you already trust…",
            help="Treated as first-class sources alongside search or bundled snippets.",
        )
        uploads = st.file_uploader(
            "Optional: upload .txt or .pdf",
            type=["txt", "pdf"],
            accept_multiple_files=True,
            help="PDF text is extracted locally with pypdf.",
        )
        run = st.button("Generate research report", type="primary", use_container_width=True)

        if not run:
            st.divider()
            st.markdown(
                "**Includes:** research questions · per-source notes · key findings with evidence labels · "
                "gap analysis · Markdown & PDF export."
            )

    with col_flow:
        st.subheader("Agent workflow")
        step_placeholders = {name: st.empty() for name in WORKFLOW_STEPS}

    report_container = st.container()

    if not run:
        for name in WORKFLOW_STEPS:
            step_placeholders[name].markdown(f"- ○ **{name}** — *waiting…*")
        st.stop()

    if not topic.strip():
        st.warning("Enter a research topic or question above, then run again.")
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
        st.divider()
        st.subheader("Report output")
        st.success(
            "Below: full report. Look for **Key Findings** (Strong / Moderate / Limited) and "
            "**Research Gaps and Evidence Strength** before Limitations."
        )
        d_col1, d_col2 = st.columns(2, gap="small")
        with d_col1:
            st.download_button(
                label="Download Markdown",
                data=md,
                file_name=f"research_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with d_col2:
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
                st.caption("Install `fpdf2` for PDF (see requirements).")

        st.markdown("---")
        st.markdown(md)


if __name__ == "__main__":
    main()
