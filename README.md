# Multi‑Agent Task Solver

A small, production‑style prototype that turns a plain‑English business request into a structured, multi‑agent workflow. The system plans the work, executes specialized agents, shares context between them, and aggregates results with visible progress updates.

The default example analyzes financial trends over a recent period and generates an executive summary plus a chart.

---

## Overview

- **Input**: A high‑level request such as “Summarize the last 3 quarters’ financial trends and create a chart.”
- **Planning**: A `PlannerAgent` extracts required parameters (time period, data focus) and asks clarifying questions if needed.
- **Execution**: Specialized agents run in sequence, passing results in a shared context.
- **Aggregation**: An `Aggregator` returns a structured final result with summary, chart path, provenance, and timestamp.
- **Visibility**: Each agent logs status to the console (start, completion, file outputs).

---

## Architecture

Key modules: `multi_agent_solver.py`

- **PlannerAgent**: Parses the user request, extracts `time_period` and `data_type` (e.g., revenue, profit), persists clarifications for reuse, and emits a task plan.
- **RetrieverAgent**: Produces realistic mock data for the requested period and focus using `pandas` (no external data dependency). Adds basic provenance.
- **AnalystAgent**: Computes revenue percentage deltas and gross‑margin deltas with deterministic `pandas` operations; emits a compact trend summary.
- **VisualizerAgent**: Renders a line chart (revenue and gross margin) with `matplotlib`, saving a PNG under `charts/`.
- **SummarizerAgent**: Creates an executive summary grounded in the computed DataFrame; includes confidence and reuses chart path.
- **Aggregator**: Combines agent outputs into a single JSON‑like dict containing `executive_summary`, `chart`, `provenance`, and `timestamp`.
- **Orchestrator**: Runs the plan, coordinates agents, and manages `context` (shared memory). Supports:
  - Single‑run mode with optional post‑run refinement
  - Live conversation mode (multi‑turn, mid‑execution clarifications)

---

## Orchestration Flow

1. User request is parsed by `PlannerAgent`. If `time_period` or `data_type` is missing, the planner asks targeted questions and caches answers.
2. A simple dependency plan is created: `retriever → analyst → visualizer → summarizer`.
3. Each agent logs progress and writes results into `context` (`t1`, `t2`, `t3`, `t4`).
4. `Aggregator` emits the final structured result and prints a summary plus the saved chart path.

---

## Design Decisions

- **Deterministic core, LLM‑optional**: All critical calculations and visuals are deterministic (`pandas`, `matplotlib`). LLM usage is isolated to the optional enrichment module to avoid runtime fragility.
- **Explicit, minimal plan graph**: A linear dependency chain keeps orchestration transparent and easy to reason about while still separating roles.
- **Context‑first sharing**: Agents communicate through a shared `context` dict with stable keys (`t1`..`t4`) to minimize coupling and ease debugging.
- **Clarification before action**: The planner extracts parameters and only asks specific clarifying questions (time period, data type) to reduce ambiguity and repetition.
- **Provenance stub**: Retriever includes a simple provenance list, laying groundwork for traceability without external systems.
- **Visibility via logging**: Uniform, lightweight `Agent.log` keeps users informed of progress without introducing a logging framework.

---

## Trade‑offs (24‑hour Constraint)

- **Mock data instead of live connectors**: Chosen for reliability and speed. Swapping in real data sources is straightforward within `RetrieverAgent.generate_mock_data`.
- **Linear orchestration**: No parallelism or failure recovery graph to keep complexity low. Adequate for the scoped scenario.
- **Simple NLP for planning**: Regex/keyword extraction for `time_period`/`data_type` over a full parser/NLU stack. This is robust enough for the task and fast to implement.
- **Console‑based UX**: CLI prompts and prints instead of a web UI to focus on agent logic and orchestration.
- **Basic tests (manual)**: Emphasis on run instructions and quick manual checks over formal test suites given the time box.

---

## How to Run

Prerequisites:

- Python 3.9+
- macOS/Linux/Windows shell

run virtau:

```bash
cd "$(pwd)"

python3 -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate
```

Install dependencies and run the multi‑agent solver:

```bash
pip install -r requirements.txt
python multi_agent_solver.py
```

You will be prompted to choose a mode:

- `1: Single run` — Enter one request, get results, optionally refine and rerun with preserved context.
- `2: Live conversation mode` — Multi‑turn loop where the orchestrator asks/accepts clarifications mid‑session.

Example inputs:

- “Summarize the last 3 quarters’ financial trends and create a chart.”
- “Analyze revenue for last year.”
- “Show profit for the past 3 months.”

Outputs:

- Console logs for each agent’s start/completion.
- Final JSON‑like result printed with keys `executive_summary`, `chart`, `provenance`, `timestamp`.
- PNG chart saved under `charts/financial_trends_<id>.png`.

---

## How to Test Quickly

Manual smoke tests:

1. Single‑run success path
   - Start mode `1` and input: “Summarize the last 3 quarters’ financial trends and create a chart.”
   - Expect: No clarifications (defaults handle quarters), a chart path printed, and a summary with two bullet observations.

2. Clarification handling
   - Input: “Analyze.”
   - Expect: Prompts for time period and data focus; after answering, normal execution and outputs.

3. Live conversation refinement
   - Start mode `2`, provide time period/data focus once, run.
   - Then enter a new time period (e.g., “last year”) or data focus (“profit”) to update context and rerun.

Artifacts to verify:

- `charts/` contains a new PNG.
- Console includes agent logs: Retriever/Analyst/Visualizer/Summarizer/Aggregator.

---

## Avoiding Common LLM Pitfalls

- **Hallucination**: Numerical analysis and visuals are computed deterministically from tabular data; summaries reference computed values.
- **Repetition**: Planner asks only for missing details and caches clarifications to reduce repeated prompts.
- **Grounding & provenance**: Results carry a provenance field from the retriever stage for traceability.
- **Ambiguity handling**: Targeted clarifying questions for `time_period` and `data_type` before execution.

---

## Extensibility

- Plug real data sources into `RetrieverAgent.generate_mock_data`.
- Add agents (e.g., forecaster, anomaly detector) by extending the plan and context.
- Replace console logging with a web UI that streams agent events.
- Integrate the optional enrichment pipeline in `knowledge_base_enrichment.py` for retrieval‑augmented answers.

---

## Repository Structure

- `multi_agent_solver.py` — Multi‑agent system and CLI.
- `charts/` — Generated charts.
