# Research Agentic Tool

Prototype for the **AMD Developer Hackathon — Track 1: AI Agents & Agentic Workflows**.

We built a small Streamlit app that takes a research topic (plus optional files or pasted text), walks through a **visible multi-step flow**, and outputs a **structured report** with references. The point is to get from “I need to learn this area” to “here are questions, a draft synthesis, and a source list” without juggling twenty browser tabs.

**Honesty note:** descriptions and summaries in this repo are our own wording for the submission. **No AI-generated branding or copied content**—third-party tools and models are named only for normal attribution (see stack below). The hackathon theme is AI agents; this project is an agent-style workflow, not a claim of fully automated scholarship.

## What problem we’re solving

Lit reviews and topic scans eat time. We wanted a **first pass** that still shows its work: sub-questions, per-source notes, and a report outline you can edit or extend.

## What we built

1. Read the topic and optional user-provided text.  
2. Propose sub-questions.  
3. Pull sources from search APIs if configured; otherwise use short **offline stubs** or the user’s paste/uploads.  
4. Extract short bullets per source.  
5. Fill report sections (hosted Hugging Face Inference optional via token + model id).  
6. Emit a reference list tied to those sources.  
7. **Research Gap Finder** — flags missing coverage, follow-up questions, and evidence that is thin versus multi-source.  
8. **Evidence labels** — every key finding is tagged **Strong**, **Moderate**, or **Limited** using simple overlap and wording heuristics (no API key required).

The right-hand **workflow** panel mirrors those stages so a demo audience can follow the agentic shape.

## Project plan

Roadmap, MVP scope, differentiation, demo script, and team roles live in **[PROJECT_PLAN.md](PROJECT_PLAN.md)**. Update that file first when scope or naming changes, then tighten this README if needed.

## Stack (with credit)

| Piece | Role |
|--------|------|
| Python 3.10+ | Runtime |
| [Streamlit](https://streamlit.io/) | UI |
| [requests](https://requests.readthedocs.io/) | HTTP for Tavily / SerpAPI |
| [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/) | Optional HTML cleanup |
| [pypdf](https://pypdf.readthedocs.io/) | PDF text extraction |
| [huggingface_hub](https://huggingface.co/docs/huggingface_hub) | Optional `InferenceClient` for synthesis |
| [fpdf2](https://py-pdf.github.io/fpdf2/) | Simple PDF download |

Default model id in code is **Qwen/Qwen2.5-1.5B-Instruct** (override with `HF_MODEL_ID`). Tavily and SerpAPI are optional; trademarks belong to their owners.

## Run it locally

```powershell
cd path\to\hackathoon
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Optional `.env`:

```env
TAVILY_API_KEY=...
# or
SERPAPI_API_KEY=...

HF_TOKEN=...
HF_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct
```

With no keys, offline stubs plus your paste/upload still drive the pipeline.

## Quick demo script (~2 min)

1. Start the app, enter a topic (e.g. *AI agents for healthcare research summarization*).  
2. Optionally paste notes or drop a `.txt` / `.pdf`.  
3. Click **Generate Research Report**.  
4. Walk through the **workflow** list as it updates.  
5. Scroll the report—including **Research Gaps and Evidence Strength** and labeled key findings; download **Markdown** and **PDF**.  
6. Mention Track 1: staged tools, transparent steps, optional HF and (later) heavier local inferencing on AMD ROCm if you extend it.

## Repo layout

- `app.py` — UI  
- `agent.py` — pipeline and optional HF calls  
- `source_processor.py` — sources and uploads  
- `report_generator.py` — Markdown + PDF  
- `PROJECT_PLAN.md` — structured plan for the team and judges  

## What we’d do next

- Tighter retrieval and caching with explicit rights and attribution.  
- Stronger citation checks (quotes, dates, conflicting claims).  
- Optional LangGraph-style routing if the tool surface grows.  
- Local serving (e.g. vLLM on ROCm) behind one config flag.

## Use of third-party content

Respect site terms, API limits, and privacy. This prototype is for learning and the hackathon demo—not medical or legal advice.
