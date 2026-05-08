# Project plan: Research Agentic Tool

Living document for the team—edit headings and bullets as the hackathon scope shifts.

---

## 1. Project title

**Research Agentic Tool: an assistant for structured research discovery and report generation**

Short names we can use on slides or a Space:

- **ResearchPilot AI**
- **ScholarFlow Agent**

Pick one and stay consistent in the demo.

---

## 2. Problem statement

People doing research—students, lab teams, or builders exploring a new field—lose time to the same loop: search, skim many sources, pull out what matters, and reshape it into something readable. A lot of tools will summarize a blob of text, but they rarely **show a research-shaped workflow**: breaking the topic into questions, grounding claims in sources, and finishing with limitations, next steps, and references.

We want an assistant that takes a **broad topic**, runs a **visible agent-style pipeline**, and delivers a **structured report** so users see *how* conclusions are supported, not only the final paragraphs.

---

## 3. Target users

- Graduate students doing literature prep  
- Researchers who need a fast first pass before deep reading  
- Hackathon teams documenting a technical area  
- Early startup / product folks making a research brief  
- Analysts who need a short, cited overview  
- Developers ramping on an unfamiliar stack or paper topic  

---

## 4. Core idea

The user enters a **research topic** (and optionally paste or upload material). The system then:

1. **Understands** the topic in context.  
2. **Plans** concrete sub-questions.  
3. **Gathers or ingests** sources (search APIs, user content, or safe offline stubs).  
4. **Extracts** short, source-linked points.  
5. **Synthesizes** a coherent report.  
6. **Scores evidence** (Strong / Moderate / Limited) and drafts a **Research Gaps and Evidence Strength** section.  
7. **Lists references** and keeps export paths simple.

That sequence is what makes this closer to a **guided research workflow** than a one-shot chat answer.

---

## 5. Hackathon track fit

**AMD Developer Hackathon — Track 1: AI Agents & Agentic Workflows**

We frame the pipeline as multiple agent-style responsibilities (they can be one codebase with clear stages):

| Step | Role |
| --- | --- |
| Planning | Turn the topic into sub-questions |
| Sources | Collect or normalize inputs |
| Insights | Pull key lines per source |
| Synthesis | Assemble sections (summary, analysis, comparison, limits, future work) |
| Gaps & evidence | Mark multi-source vs thin claims and list missing coverage |
| Citations | Build a numbered reference list |
| Export | Markdown and PDF for handoff |

Optional extras that strengthen the AMD story later: **Hugging Face** models (e.g. Qwen-class instruct), **open weights**, and **ROCm / vLLM / AMD Developer Cloud** for faster local or hosted inference—documented as a scaling path even if the first demo uses lighter hosting.

---

## 6. Minimum viable product (submission baseline)

Ship these for a credible hackathon demo:

- Streamlit app with topic input  
- Optional paste and file upload  
- Generated **research questions**  
- Source handling (API + user content + **demo-safe fallback** when keys are missing)  
- Per-source insight extraction  
- **Evidence labels** (Strong / Moderate / Limited) on key findings  
- **Research Gaps and Evidence Strength** section (missing coverage, weaker claims, next steps)  
- **Structured Markdown** report (executive summary, findings, analysis, comparison, limitations, future directions, references)  
- **Markdown** and **PDF** download  
- **Visible workflow** list in the UI  

---

## 7. What makes the project strong (not “just another summarizer”)

### Research question decomposition

The app **plans** before it writes: sub-questions steer reading and synthesis. Example topic: *AI agents for healthcare research summarization* → questions about problem framing, trusted sources, risk, and how citations support trust.

### Source-aware reports

Output is anchored in **whatever sources exist** (search hits, uploads, paste, or stub text)—not a generic monologue.

### Transparent workflow

Steps are **shown in the UI** so demos can narrate plan → gather → extract → synthesize → score evidence → draft gaps → cite → export.

### Demo-safe fallback

Missing API keys should **not** brick the presentation: stubs plus user-supplied text keep the flow alive.

### Limitations and future work

The report includes **limitations** and **future directions**, which matches how research teams actually communicate uncertainty.

### Research gap finder + evidence strength (shipping now)

Each run adds **Research Gaps and Evidence Strength**: strong lines backed by multiple sources, moderate/limited lines that need more proof, explicit “missing question” prompts when the corpus barely touches a planned sub-question, and pragmatic **future research directions**. **Key Findings** prepend **Strong / Moderate / Limited** tags using overlap and simple hedging cues so judges see transparency without extra API setup.

### Human-readable export

Markdown and PDF support **editing, sharing, and archiving** outside the browser.

---

## 8. Optional advanced features (time-boxed)

**A — Quick wins**

- “Report type” selector: academic brief, startup memo, lit-review tone, technical comparison, beginner explainer  

**B — Demo polish**

- Layer reviewer-style rubrics on top of the existing evidence labels (e.g., show why a claim stayed “Limited”)

**C — Uniqueness**

- Automatic disagreement matrix when contradictory passages are detected  

**D — Platform bonus**

- Default or documented path with **Qwen** (or similar) on **Hugging Face Inference**; **Space** deployment for judges  

**E — AMD scaling narrative**

- README / deck section: **ROCm**, **vLLM**, **AMD Developer Cloud** for serving open models faster as the workload grows  

---

## 9. Target feature set for “final” hackathon version

1. Topic → research questions  
2. Robust source processing  
3. Insight extraction  
4. Structured report generation  
5. References  
6. Markdown + PDF export  
7. Visible agent workflow  
8. Limitations + future work **plus** the automated gaps & evidence view  
9. Fallback demo mode  
10. README + UI that read like a deliberate product, not a throwaway script  

---

## 10. System architecture

```text
User input (topic, optional paste / files)
        ↓
Topic handling
        ↓
Research question planner
        ↓
Source processor (API / upload / fallback)
        ↓
Insight extraction
        ↓
Report synthesizer + evidence scoring
        ↓
Research gap & coverage check
        ↓
Citation organizer
        ↓
Markdown / PDF export
```

---

## 11. Repository layout

```text
hackathoon/
├── app.py                 # Streamlit UI
├── agent.py               # Orchestration and synthesis helpers
├── source_processor.py    # Search, paste, upload, fallback sources
├── report_generator.py    # Markdown + PDF
├── langchain_runner.py   # LangChain + HF Inference (Qwen / Llama-class)
├── requirements.txt
├── README.md
└── PROJECT_PLAN.md        # This file
```

---

## 12. Team split (suggested)

| Who | Focus |
| --- | --- |
| Siri | UI testing, report wording, screenshots, demo script |
| Najmi | GitHub repo, deployment, Hugging Face Space if feasible |
| Teammate 3 | README polish, slides, screen recording |
| Everyone | Final install test + submission checklist |

Adjust names and roles to match reality.

---

## 13. Demo flow (~2 minutes)

1. **State the problem** — search and synthesis are fragmented; people need structure and traceability.  
2. **Open the app** and enter: `AI agents for healthcare research summarization`.  
3. **Point at the workflow panel** — we do not jump straight to a single blob answer.  
4. **Scroll the finished report** — questions, labeled findings, **Research Gaps and Evidence Strength**, limits, future work, references.  
5. **Download** Markdown or PDF and mention optional HF / AMD scaling if asked.  

---

## 14. How this differs from typical “summarizer” demos

| Typical tools | Our direction |
| --- | --- |
| One-shot answer | Staged **research** workflow |
| Summarize only what’s pasted | **Sources +** user content + controlled fallback |
| Hidden steps | **Visible** pipeline for demos |
| Brittle without keys | **Fallback mode** for live presentations |
| Rarely structured limits / next steps | **Limitations**, **future work**, and a **gaps & evidence** section |
| Chat-only output | **Exportable** report |

---

## 15. One-line pitches

- **ResearchPilot framing:** *ResearchPilot AI turns a broad topic into a structured, source-aware report through a transparent agentic workflow.*

- **Generic backup:** *Our tool moves users from topic discovery to an organized, cited draft by walking through planning, sources, synthesis, and export—not a single black-box answer.*

Use whichever matches the branding you choose in §1.
