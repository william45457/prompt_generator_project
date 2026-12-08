from typing import List, Optional
from pydantic import BaseModel, Field

PATTERNS = ["react", "plan_execute", "reflexion", "tree_of_thought", "multi_agent", "chain_of_thought"]

class GenerateRequest(BaseModel):
    task: str = Field(..., min_length=5, description="What the agent should achieve")
    pattern: Optional[str] = Field(None, description="Force a reasoning pattern; auto-detected if omitted")
    tools: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    risk_level: str = Field("medium", pattern="^(low|medium|high)$")
    output_format: str = "markdown"
    autonomy: str = Field("semi", pattern="^(full|semi|human_in_loop)$")

class Evaluation(BaseModel):
    score: int
    missing_sections: List[str]
    notes: List[str]

class GenerateResponse(BaseModel):
    id: int
    pattern: str
    pattern_reason: str
    prompt: str
    evaluation: Evaluation
    iterations: int
    mode: str  # "llm" or "offline"

class RefineRequest(BaseModel):
    prompt: str = Field(..., min_length=20)
    feedback: str = Field(..., min_length=3)

class EvaluateRequest(BaseModel):
    prompt: str = Field(..., min_length=20)
