# Research Agentic Tool

An **AI-powered research assistant** that takes a topic (and optional sources), runs a **visible multi-step agent workflow**, and produces a **structured research report** with citations, limitations, and future work.

Built for the **AMD Developer Hackathon**, **Track 1: AI Agents & Agentic Workflows**.

## Problem

Students, researchers, and builders often need a **fast-first pass** on a topic: what matters, what the common methods are, what the limits are, and what to read next—without manually opening dozens of tabs.

## Solution

**Research Agentic Tool** is a small but complete pipeline:

1. **Understand** the user’s topic.  
2. **Plan** focused research sub-questions.  
3. **Gather** evidence from optional search APIs, uploads, pasted notes, or built-in demo snippets.  
4. **Extract** short bullets per source.  
5. **Synthesize** Markdown sections (optionally improved via Hugging Face Inference).  
6. **Prepare** a numbered reference list for transparency.

The Streamlit UI surfaces each step so judges and users can see the **agentic workflow**, not just the final text.

## AMD hackathon alignment (Track 1)

- **Agentic workflow**: explicit stages (plan → gather → extract → synthesize → cite).  
- **Open models / HF ecosystem**: optional `HF_TOKEN` + `HF_MODEL_ID` for Hugging Face Inference API (e.g. Qwen, Llama-class instruct models).  
- **AMD / ROCm path (optional)**: run the same app on a ROCm-capable machine with a local OpenAI-compatible server or vLLM; point synthesis to your endpoint by extending `agent.py` (kept simple for the 52-hour timeline).  
- **Hugging Face Spaces**: deploy this repo as a **Streamlit Space** (entry file `app.py`).

## Tech stack

- **Python 3.10+**  
- **Streamlit** — UI  
- **Modular agents** — `agent.py`, `source_processor.py`, `report_generator.py` (no mandatory LangChain dependency; easy to swap in later)  
- **requests** + **BeautifulSoup** — optional / best-effort utilities  
- **pypdf** — PDF text extraction  
- **huggingface_hub** — optional hosted LLM  
- **fpdf2** — optional simple PDF export  

## Agentic workflow (what the app shows)

1. Understanding topic  
2. Planning research questions  
3. Gathering sources  
4. Extracting insights  
5. Synthesizing report  
6. Preparing citations  

## How to run locally

```bash
cd hackathoon
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### Optional configuration (`.env`)

```env
# Live search (either)
TAVILY_API_KEY=...
SERPAPI_API_KEY=...

# Optional better prose via Hugging Face Inference API
HF_TOKEN=...
HF_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct
```

If **no keys** are set, the tool still runs using **demo sample sources** and/or **your pasted text and uploads**.

## Demo flow (2 minutes)

1. Open the app, enter a topic (e.g. *“low-rank adaptation for LLMs”*).  
2. Optionally paste notes or upload a `.txt`/`.pdf`.  
3. Click **Generate Research Report**.  
4. Point out the **workflow panel** while steps complete.  
5. Show **Executive Summary → Findings → Limitations → Future Directions → References**.  
6. Download **Markdown** (and **PDF** if `fpdf2` is installed).

## Project layout

- `app.py` — Streamlit frontend  
- `agent.py` — workflow orchestration, optional HF-backed synthesis  
- `source_processor.py` — sources, uploads, Tavily/SerpAPI, demo fallback  
- `report_generator.py` — Markdown + simple PDF  
- `requirements.txt` — dependencies  

## Future improvements

- Add **LangChain**/**LangGraph** for tool routing and retry logic.  
- Add **vLLM** / **ROCm** local inference with a single config knob.  
- Stronger **citation verification** (quotes, DOI resolution, contradiction detection).  
- **Tavily/SerpAPI** caching and explicit source licensing notes.

## License hackathon demo

Treat third-party content respectfully; prefer APIs with clear terms, user uploads, and openly licensed materials.
