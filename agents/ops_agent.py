"""
Ops Agent: watches for a function whose ENTIRE fallback chain has been
failing, and researches a plain-English recommendation -- it does not
write or deploy code itself (that's the Architect/Builder/Verifier's job).
"""
import json
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS

ROOT = pathlib.Path(__file__).parent.parent
LOG_FILE = ROOT / "data" / "log.json"
FAILURE_THRESHOLD = 3


def _recent_failures(entries: list, n: int = FAILURE_THRESHOLD) -> list:
    recent = entries[-n:]
    return recent if len(recent) == n and all(e.get("status") == "failed" for e in recent) else []


def check_and_propose_fix():
    if not LOG_FILE.exists():
        return None
    entries = json.loads(LOG_FILE.read_text() or "[]")
    failures = _recent_failures(entries)
    if not failures:
        print("[ops_agent] no sustained failure pattern -- nothing to do")
        return None

    error_summary = json.dumps([e.get("error", "") for e in failures])
    prompt = f"""The last {FAILURE_THRESHOLD} daily runs of a YouTube automation
pipeline all failed. Errors: {error_summary}

Suggest ONE additional free/open-source tool or API that could serve as a
new backup for whichever step is failing. Explain: 1) the likely failing
step, 2) the free tool you suggest, 3) why. Under 150 words. No code."""
    recommendation, used = call_with_fallback(TEXT_PROVIDERS, prompt)
    print(f"[ops_agent] generated recommendation via {used}")
    return recommendation


if __name__ == "__main__":
    rec = check_and_propose_fix()
    if rec:
        out_path = ROOT / "data" / "ops_recommendation.md"
        out_path.write_text(f"# Self-healing recommendation\n\n{rec}\n")
        print(f"[ops_agent] wrote recommendation to {out_path}")
