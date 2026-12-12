# EVIDA: An Expert-Informed AI Advisory Framework for Evidence-Driven Public Health Intervention Development

An expert-informed, human-in-the-loop consultation system that helps public health researchers, product developers, and policy teams translate early intervention concepts and incomplete evidence into structured, decision-relevant R&D roadmaps.

Instead of relying on an unconstrained chatbot, the system separates **structured LLM extraction and advice** from a **deterministic state machine** that manages typed project memory, routes methodological modules (`M1`–`M10`), tracks downstream dependency invalidation when new evidence arrives, and enforces human confirmation gates on every decision checkpoint.

---

## Core Design Principles

* **Product Performance vs. Intervention Effectiveness:** Explicitly separates intrinsic biological or technical efficacy from real-world delivery touchpoints, coverage, adherence, equity, acceptability, and operational feasibility.
* **Deterministic State & Dependency Invalidation:** Every evidence item (`EV-`), assumption (`AS-`), gap (`GAP-`), action (`ACT-`), and decision (`DEC-`) is stored in a typed Pydantic state. When new evidence contradicts an earlier assumption, downstream gaps, actions, and confirmed decisions are automatically flagged as `needs_review` while preserving full audit history.
* **Data Readiness Before Complex Modeling:** Routes projects with poor, partial, or unknown data readiness to auditing, cleaning, and proportionate methods before recommending complex simulations.
* **Grounded & Non-Fabricating:** Retrieves curated methodological rules and reference case cards deterministically based on active modules and context. Never invents data, citations, or regulatory waivers; marks provisional reasoning stubs explicitly.
* **Human-in-the-Loop Governance:** Recommendations remain `pending_confirmation` until explicitly confirmed, flagged, or rejected by a human stakeholder.

---

## System Architecture

Each consultation turn runs a deterministic-wrapped pipeline (`core/llm_client.py`):

1. **Structured Extraction:** Parses explicit facts, constraints, evidence, assumptions, and contradictions from the user's message into a strict Pydantic schema via the Gemini API.
2. **State Update & Invalidation (`core/engine.py`):** Assigns backend-owned IDs, invalidates contradicted evidence/assumptions, flags dependent downstream records as `needs_review`, and deterministically selects active workflow modules (`M1`–`M10`).
3. **Knowledge Retrieval (`core/knowledge.py`):** Selects matching methodological rules (`knowledge/rules.json`) and curated reference cases (`knowledge/cases.json`) using active-module overlap and keyword matching.
4. **Grounded Advisory Generation:** Produces concise methodological guidance, 1–3 targeted clarifying questions, governance/readiness warnings, and new gap/action/decision proposals strictly referencing existing record IDs.
5. **Versioned Persistence (`core/state_store.py`):** Saves immutable revision logs and exports both machine-readable `.json` states and human-readable `.md` roadmaps.

---

## Repository Structure

```text
.
├── app.py                     # Two-panel Streamlit workbench (chat + live editable roadmap)
├── core/
│   ├── schema.py              # Typed Pydantic schemas for ProjectState and roadmap entities
│   ├── engine.py              # Deterministic M1–M10 module router & dependency invalidation engine
│   ├── knowledge.py           # Deterministic rule & case retriever
│   ├── llm_client.py          # Gemini API structured-output pipeline & turn orchestrator
│   └── state_store.py         # Local JSON persistence & Markdown roadmap exporter
├── knowledge/
│   ├── rules.json             # Approved methodological & governance rules
│   └── cases.json             # Curated reference case cards (provisional stubs pending citations)
├── prompts/
│   └── system_prompt.txt      # Versioned advisory system prompt
├── eval/
│   ├── cases.json             # 5 staged multi-turn evaluation cases (development & held-out splits)
│   ├── run_benchmark.py       # Head-to-head benchmark runner & blinded review packet generator
│   └── score_rubric.py        # Interactive 0/1/2 rubric scorer & IEEE LaTeX table generator
└── requirements.txt
