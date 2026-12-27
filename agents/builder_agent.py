"""Builder Agent -- meta-agent #2 of 3. Writes code into agents/proposals/ only."""
import json
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS

ROOT = pathlib.Path(__file__).parent.parent
PLAN_FILE = ROOT / "data" / "current_build_plan.json"
PROPOSALS_DIR = ROOT / "agents" / "proposals"


def build_from_plan():
    if not PLAN_FILE.exists():
        print("[builder_agent] no build plan found")
        return None
    plan = json.loads(PLAN_FILE.read_text())

    prompt = f"""Write a single, complete Python file implementing this plan.

PLAN:
{json.dumps(plan, indent=2)}

Hard requirements:
- Match this project's style: a plain function/class, clear docstring,
  reads API keys via os.environ.get(...), RAISES on failure (never
  silently swallows errors).
- No eval, exec, os.system, compile(), or subprocess with shell=True.
- No hardcoded secrets -- only os.environ.get(...).
- Return ONLY raw Python code, no markdown fences, no explanation.
"""
    code, used = call_with_fallback(TEXT_PROVIDERS, prompt)
    print(f"[builder_agent] code drafted via {used}")
    code = code.strip()
    if code.startswith("```"):
        code = code.split("```")[1]
        if code.startswith("python"):
            code = code[len("python"):]
    code = code.strip() + "\n"

    PROPOSALS_DIR.mkdir(parents=True, exist_ok=True)
    target = PROPOSALS_DIR / pathlib.Path(plan["target_file"]).name
    target.write_text(code)
    print(f"[builder_agent] wrote proposal to {target}")
    return target


if __name__ == "__main__":
    build_from_plan()
