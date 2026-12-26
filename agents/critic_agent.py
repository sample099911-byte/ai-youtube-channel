"""
Critic Agent: the actual "continuous learning" piece. Runs weekly, reads
performance data, and rewrites the OTHER agents' instruction files based on
what the data shows is working. Also compacts the log so it never grows
without limit, and factors in the win/loss scoreboard.
"""
import json
import pathlib
import datetime
from .providers import call_with_fallback, TEXT_PROVIDERS

ROOT = pathlib.Path(__file__).parent.parent
LOG_FILE = ROOT / "data" / "log.json"
PROMPTS_DIR = ROOT / "prompts"
MAX_RAW_ENTRIES = 60


def load_log() -> list:
    if LOG_FILE.exists():
        return json.loads(LOG_FILE.read_text() or "[]")
    return []


def save_log(entries: list) -> None:
    LOG_FILE.write_text(json.dumps(entries, indent=2))


def compact_log_if_needed(entries: list) -> list:
    if len(entries) <= MAX_RAW_ENTRIES:
        return entries
    old, recent = entries[:-MAX_RAW_ENTRIES], entries[-MAX_RAW_ENTRIES:]
    summary_prompt = (
        "Summarize the key patterns (which titles/hooks/topics performed best or "
        f"worst) from these {len(old)} past video performance records, in under "
        "200 words:\n" + json.dumps(old)
    )
    summary, _ = call_with_fallback(TEXT_PROVIDERS, summary_prompt)
    return [{"type": "lessons_summary", "date": str(datetime.date.today()),
              "summary": summary}] + recent


def _scoreboard_summary() -> str:
    scoreboard_file = ROOT / "data" / "scoreboard.json"
    if not scoreboard_file.exists():
        return "No scoreboard yet."
    board = json.loads(scoreboard_file.read_text() or "{}")
    streak = board.get("streak", 0)
    streak_desc = f"{abs(streak)}-video winning streak" if streak > 0 else \
                  f"{abs(streak)}-video losing streak" if streak < 0 else "no current streak"
    return f"Cumulative score: {board.get('score', 0)}. Currently on a {streak_desc}."


def propose_prompt_updates() -> None:
    entries = compact_log_if_needed(load_log())
    save_log(entries)

    performance_text = json.dumps(entries[-20:], indent=2)
    scoreboard_text = _scoreboard_summary()
    for agent_name in ["script_agent", "seo_agent", "thumbnail_agent"]:
        prompt_path = PROMPTS_DIR / f"{agent_name}.md"
        current = prompt_path.read_text()
        critique_prompt = f"""You are improving the instructions for the '{agent_name}' \
AI agent of a YouTube channel.

CURRENT INSTRUCTIONS:
{current}

RECENT PERFORMANCE DATA (views, retention, CTR per video):
{performance_text}

WIN/LOSS RECORD: {scoreboard_text}
(A "win" beat the trailing average of the last 10 videos; a "loss" didn't.
If on a losing streak, be willing to propose a more significant change,
not just a small wording tweak. If on a winning streak, change less --
figure out what's working and protect it rather than disturbing it.)

Rewrite the instructions to better optimize for what the data shows is working.
Keep it concise. Return ONLY the new instructions, nothing else."""
        new_instructions, used = call_with_fallback(TEXT_PROVIDERS, critique_prompt)
        prompt_path.write_text(new_instructions.strip())
        print(f"[critic_agent] updated {agent_name}.md via {used}")


if __name__ == "__main__":
    propose_prompt_updates()
