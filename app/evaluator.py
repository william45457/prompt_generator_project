from .schemas import Evaluation

REQUIRED = {
    "Role": ["# role", "## role"],
    "Objective": ["objective", "goal"],
    "Reasoning Protocol": ["reasoning", "protocol"],
    "Tools": ["tools"],
    "Constraints": ["constraints"],
    "Decision Policy": ["decision policy", "escalat"],
    "Output Format": ["output format"],
    "Failure Handling": ["failure", "fallback"],
    "Safety Guardrails": ["guardrail", "safety"],
}

def evaluate(prompt: str) -> Evaluation:
    low = prompt.lower()
    missing, notes = [], []
    for section, keys in REQUIRED.items():
        if not any(k in low for k in keys):
            missing.append(section)
    coverage = (len(REQUIRED) - len(missing)) / len(REQUIRED)
    score = round(coverage * 80)
    words = len(prompt.split())
    if 150 <= words <= 1200:
        score += 10
    else:
        notes.append(f"Length {words} words is outside the ideal 150-1200 range.")
    if "{" in prompt and "}" in prompt and "{{" not in prompt and "json" not in low:
        notes.append("Unresolved placeholder braces detected.")
    else:
        score += 5
    if "step" in low and ("budget" in low or "max" in low):
        score += 5
    else:
        notes.append("No explicit step/iteration budget (risk of infinite loops).")
    return Evaluation(score=min(score, 100), missing_sections=missing, notes=notes)
