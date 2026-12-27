"""
Architect Agent -- meta-agent #1 of 3. Designs a scoped build plan from
either a feature request or a sustained failure pattern. Writes no code,
deploys nothing.
"""
import json
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS

ROOT = pathlib.Path(__file__).parent.parent
REQUESTS_FILE = ROOT / "data" / "feature_requests.md"
LOG_FILE = ROOT / "data" / "log.json"
PLAN_FILE = ROOT / "data" / "current_build_plan.json"


def _pending_requests() -> list:
    if not REQUESTS_FILE.exists():
        return []
    lines = REQUESTS_FILE.read_text().splitlines()
    return [line.strip().lstrip("- ").strip() for line in lines
            if line.strip().startswith("-") and "[DONE]" not in line and "(example" not in line]


def _sustained_failure_context():
    if not LOG_FILE.exists():
        return None
    entries = json.loads(LOG_FILE.read_text() or "[]")
    recent = entries[-3:]
    if len(recent) == 3 and all(e.get("status") == "failed" for e in recent):
        return json.dumps([e.get("error", "") for e in recent])
    return None


def design_next_build():
    requests = _pending_requests()
    failure_context = _sustained_failure_context()
    if not requests and not failure_context:
        print("[architect_agent] nothing pending")
        return None

    task_description = (f"User feature request: {requests[0]}" if requests else
                         f"Sustained pipeline failure, recent errors: {failure_context}")

    prompt = f"""You are the Architect Agent for a free, open-source YouTube
automation pipeline (Python, runs on GitHub Actions, no paid services).

TASK: {task_description}

Design ONE concrete, SMALL, scoped build plan. Return ONLY JSON:
{{
  "kind": "new_provider" | "new_agent" | "fix",
  "target_file": "a short filename, e.g. shorts_agent.py",
  "function_or_class_name": "...",
  "interface_description": "exact inputs/outputs, matching this project's call_with_fallback(providers, *args) pattern where relevant",
  "resource_used": "the specific free/open-source tool or API, and why it's actually free",
  "reasoning": "why this is the right small next step, in 1-2 sentences"
}}"""
    raw, used = call_with_fallback(TEXT_PROVIDERS, prompt)
    print(f"[architect_agent] plan drafted via {used}")
    start, end = raw.find("{"), raw.rfind("}") + 1
    plan = json.loads(raw[start:end])
    plan["_source_request"] = requests[0] if requests else None
    PLAN_FILE.write_text(json.dumps(plan, indent=2))
    return plan


if __name__ == "__main__":
    design_next_build()
