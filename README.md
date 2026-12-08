# AI-Powered Prompt Generator for Agentic & Autonomous Decision-Making Systems

## Run
```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...      # optional; omit for OFFLINE mode
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 (UI) or http://127.0.0.1:8000/docs (Swagger API).
Tests: `pytest -q`

## Architecture
Request -> Pattern Detector (ReAct / Plan-Execute / Reflexion / ToT / Multi-Agent / CoT)
-> Skeleton Builder (role, objective, tools, constraints, decision policy, guardrails, failure handling)
-> LLM Meta-Prompting (Claude) [falls back to rule-based offline]
-> Evaluator (rubric score 0-100) -> Auto-Refine loop until score >= threshold -> SQLite history.

## Endpoints
GET /health, GET /api/patterns, POST /api/generate, POST /api/evaluate, POST /api/refine, GET /api/history, GET /api/prompts/{id}

## Frontend (vanilla HTML / CSS / JS, no build step)
```
static/
  index.html        page structure (semantic HTML, accessible forms)
  css/style.css     design tokens, 3-pane layout, light/dark theme, responsive
  js/app.js         API calls (fetch), chip inputs, score ring, history, copy/download
```
FastAPI serves it directly at `/`, so one command (`uvicorn app.main:app`) runs backend and frontend together.
Features: pattern picker, tool/constraint chips, risk & autonomy controls, live quality score with 9-point checklist,
refine-by-feedback, history, copy/download, dark mode, mobile layout.
