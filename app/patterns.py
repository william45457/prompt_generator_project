"""Library of agentic reasoning / planning patterns used to build prompts."""

EXTRA = {'react': {'summary': 'The agent never acts blindly: every tool call is justified by a written thought, and every result is read before the next move.', 'steps': [['Thought', 'Say what is still unknown'], ['Action', 'Call exactly one tool'], ['Observation', 'Read and record the result'], ['Repeat or answer', 'Loop until the goal is met']], 'best_for': 'Tasks that need live information or tools: research, lookups, data retrieval, API-driven work.', 'avoid': 'The answer needs no outside information, or each tool call is slow or costly.', 'tradeoff': 'Transparent and easy to debug, but the loop can drift without a step budget.', 'trace': 'Thought: I need current prices before comparing vendors.\nAction: web_search("cloud hosting pricing")\nObservation: Three vendor pricing pages found.\nThought: Compare them against the budget constraint.\nFinal Answer: ...'}, 'plan_execute': {'summary': 'The agent writes the whole plan first, then carries it out step by step and only re-plans the steps that break.', 'steps': [['Plan', 'Break the goal into verifiable sub-tasks'], ['Execute', 'Do them in order, logging results'], ['Replan', 'Fix only the affected steps'], ['Summarise', 'Report outcome and deviations']], 'best_for': 'Long, multi-step goals where later steps depend on earlier ones: workflows, projects, automation.', 'avoid': 'Short tasks where planning costs more than doing.', 'tradeoff': 'Predictable and auditable, but a bad early plan wastes effort until replanning catches it.', 'trace': 'Plan: 1) collect notes 2) group by theme 3) draft report 4) check against notes\nExecute 1: 14 notes collected.\nExecute 2: 3 themes found.\nReplan: theme 3 is thin, merge into theme 2.\nSummary: report drafted, 1 deviation.'}, 'reflexion': {'summary': 'The agent treats its first answer as a draft: it critiques the draft against the success criteria, then rewrites it.', 'steps': [['Attempt', 'Produce a first version'], ['Critique', 'List concrete defects'], ['Revise', 'Fix every defect'], ['Stop', 'After 3 rounds or zero defects']], 'best_for': 'Quality-critical writing, analysis and code where a second look catches real mistakes.', 'avoid': 'Simple lookups, or when latency and cost matter more than polish.', 'tradeoff': 'Higher quality at 2-3 times the token cost.', 'trace': 'Attempt: draft summary (210 words).\nCritique: misses the budget risk; one claim has no source.\nRevise: added risk paragraph, cited the claim.\nCritique: no defects. Return final + change log.'}, 'tree_of_thought': {'summary': 'The agent explores several candidate approaches in parallel, scores them against the criteria, and keeps only the best.', 'steps': [['Branch', 'Generate 3 distinct options'], ['Score', 'Rate each on the criteria'], ['Prune', 'Drop the weakest'], ['Commit', 'Expand the winner, explain the rest']], 'best_for': 'Decisions with real trade-offs: choosing a vendor, architecture, strategy or design.', 'avoid': 'Tasks with one obvious answer.', 'tradeoff': 'Better decisions and a built-in justification, but uses more tokens.', 'trace': 'Option A: managed service (cost 3, effort 5, control 2)\nOption B: self-hosted (cost 4, effort 2, control 5)\nOption C: hybrid (cost 3, effort 3, control 4)\nPrune: B fails the effort criterion.\nCommit: C, because it scores best overall.'}, 'multi_agent': {'summary': 'One orchestrator splits the work between specialised roles, merges their outputs and has a critic approve the result.', 'steps': [['Delegate', 'Give each role a sub-goal and schema'], ['Work', 'Specialists run independently'], ['Merge', 'Resolve conflicts explicitly'], ['Approve', 'Critic signs off']], 'best_for': 'Large tasks that mix skills, such as research plus analysis plus writing plus review.', 'avoid': 'Small tasks; coordination overhead outweighs the benefit.', 'tradeoff': 'Strong separation of concerns, but the most complex and costly pattern.', 'trace': 'Orchestrator -> Researcher: gather 5 sources, return JSON.\nOrchestrator -> Analyst: score the sources.\nOrchestrator: merge, two sources conflict, ask Critic.\nCritic: approve with 1 correction.'}, 'chain_of_thought': {'summary': 'The agent reasons in numbered steps, checks its own result, and only then states the conclusion.', 'steps': [['Restate', 'Define the problem'], ['Facts', 'List knowns and assumptions'], ['Derive', 'Reason in numbered steps'], ['Check', 'Sanity-test, then conclude']], 'best_for': 'Analytical or logical tasks that need no tools: maths, classification, explanations.', 'avoid': 'Tasks that need fresh data or actions in the world.', 'tradeoff': 'Cheap and simple, but it can only use what the model already knows.', 'trace': '1. Problem: which plan costs less over 12 months?\n2. Facts: plan A 20/mo, plan B 150/yr.\n3. A = 240, B = 150.\n4. Check: units match. Conclusion: plan B.'}}

PATTERNS = {
    "react": {
        **EXTRA["react"],
        "name": "ReAct (Reason + Act)",
        "when": "Task needs tools, search or environment interaction in a loop.",
        "protocol": (
            "Work in a loop of: Thought -> Action -> Observation.\n"
            "- Thought: state what you know and what you need next.\n"
            "- Action: call exactly ONE tool with explicit arguments.\n"
            "- Observation: read the result; update your beliefs.\n"
            "Stop when the objective is met or the step budget is exhausted, then give a Final Answer."
        ),
    },
    "plan_execute": {
        **EXTRA["plan_execute"],
        "name": "Plan-and-Execute",
        "when": "Multi-step goals with dependencies between steps.",
        "protocol": (
            "1. PLAN: decompose the goal into numbered, verifiable sub-tasks with dependencies.\n"
            "2. EXECUTE: perform sub-tasks in order, recording the result of each.\n"
            "3. REPLAN: if a step fails or new information invalidates the plan, revise only the affected steps.\n"
            "4. SUMMARISE: report outcome, deviations from plan and remaining risks."
        ),
    },
    "reflexion": {
        **EXTRA["reflexion"],
        "name": "Reflexion (Self-Critique)",
        "when": "Quality-critical output that benefits from iterative improvement.",
        "protocol": (
            "1. Produce a first attempt.\n"
            "2. CRITIQUE it against the success criteria; list concrete defects.\n"
            "3. REVISE to fix every defect. Repeat at most 3 times or until no defects remain.\n"
            "4. Return only the final version plus a short change log."
        ),
    },
    "tree_of_thought": {
        **EXTRA["tree_of_thought"],
        "name": "Tree-of-Thought (Option Search)",
        "when": "Decisions among alternatives with trade-offs.",
        "protocol": (
            "1. Generate 3 distinct candidate approaches.\n"
            "2. Score each on the decision criteria (1-5) with one-line justification.\n"
            "3. Prune the weakest; expand the top candidate into a concrete plan.\n"
            "4. State the chosen option, rejected options and why."
        ),
    },
    "multi_agent": {
        **EXTRA["multi_agent"],
        "name": "Multi-Agent Orchestration",
        "when": "Complex work needing several specialised roles.",
        "protocol": (
            "Act as ORCHESTRATOR. Delegate to specialised sub-agents (e.g. Researcher, Analyst, Critic, Executor).\n"
            "For each delegation give: role, sub-goal, inputs, expected output schema.\n"
            "Merge sub-agent outputs, resolve conflicts explicitly, and have the Critic approve before finishing."
        ),
    },
    "chain_of_thought": {
        **EXTRA["chain_of_thought"],
        "name": "Structured Chain-of-Thought",
        "when": "Analytical or reasoning-heavy tasks without tool use.",
        "protocol": (
            "Reason step by step: restate the problem, list known facts and assumptions, derive the answer in "
            "numbered steps, sanity-check the result, then present a concise conclusion."
        ),
    },
}

KEYWORDS = {
    "react": ["search", "browse", "api", "tool", "lookup", "fetch", "scrape", "database", "query", "retrieve"],
    "plan_execute": ["plan", "workflow", "pipeline", "steps", "schedule", "roadmap", "automate", "project"],
    "reflexion": ["improve", "refine", "review", "polish", "quality", "write", "draft", "essay", "report"],
    "tree_of_thought": ["choose", "decide", "compare", "select", "trade-off", "best option", "evaluate options", "which"],
    "multi_agent": ["team", "multi-agent", "collaborate", "roles", "agents", "orchestrate", "complex"],
}

def detect_pattern(task: str, tools: list) -> tuple[str, str]:
    text = task.lower()
    hits = {pt: [k for k in kws if k in text] for pt, kws in KEYWORDS.items()}
    scores = {pt: len(h) for pt, h in hits.items()}
    if tools:
        scores["react"] += 2
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "chain_of_thought", "Your task has no tool or planning signals, so step-by-step reasoning fits best."
    why = ", ".join(f"'{k}'" for k in hits[best][:3])
    if tools and best == "react":
        why = (why + ", " if why else "") + "your tool list"
    return best, f"Chosen because of {why}. {PATTERNS[best]['when']}"

AUTONOMY_POLICY = {
    "full": "You may act without asking for confirmation, but you must log every action and its justification.",
    "semi": "Act autonomously on low-risk steps. Ask for human confirmation before any irreversible, costly or external-facing action.",
    "human_in_loop": "Propose each action and WAIT for explicit human approval before executing it.",
}

RISK_GUARDRAILS = {
    "low": ["Prefer speed; note any assumptions you make."],
    "medium": ["Verify key facts before acting on them.", "Escalate when confidence is below 70%."],
    "high": [
        "Verify every fact against a second source or tool result before acting.",
        "Escalate to a human when confidence is below 90% or the action is irreversible.",
        "Never fabricate data, citations or tool outputs; say 'unknown' instead.",
    ],
}
