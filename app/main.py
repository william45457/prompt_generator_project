from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .generator import generate, refine_user, llm
from .patterns import PATTERNS
from .evaluator import evaluate
from .schemas import GenerateRequest, GenerateResponse, RefineRequest, EvaluateRequest, Evaluation

STATIC = Path(__file__).resolve().parent.parent / "static"

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield

app = FastAPI(title="AI Prompt Generator for Agentic Systems", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "mode": "llm" if llm.enabled else "offline", "provider": llm.provider}

@app.get("/api/patterns")
def patterns():
    return {k: {a: b for a, b in v.items() if a != "protocol"} for k, v in PATTERNS.items()}

@app.post("/api/generate", response_model=GenerateResponse)
def api_generate(req: GenerateRequest):
    if req.pattern and req.pattern not in PATTERNS:
        raise HTTPException(422, f"Unknown pattern. Choose from {list(PATTERNS)}")
    pattern, reason, prompt, ev, iters, mode = generate(req)
    pid = db.save(req.task, pattern, prompt, ev.score, mode, req.model_dump())
    return GenerateResponse(id=pid, pattern=pattern, pattern_reason=reason, prompt=prompt,
                            evaluation=ev, iterations=iters, mode=mode)

@app.post("/api/evaluate", response_model=Evaluation)
def api_evaluate(body: EvaluateRequest):
    return evaluate(body.prompt)

@app.post("/api/refine")
def api_refine(body: RefineRequest):
    prompt, ev, mode = refine_user(body.prompt, body.feedback)
    return {"prompt": prompt, "evaluation": ev, "mode": mode}

@app.get("/api/history")
def api_history(limit: int = 20):
    return db.history(limit)

@app.get("/api/prompts/{pid}")
def api_get(pid: int):
    row = db.get(pid)
    if not row:
        raise HTTPException(404, "Not found")
    return row
