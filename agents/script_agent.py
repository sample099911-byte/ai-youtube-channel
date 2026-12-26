"""Script Agent: writes the narration, grounded in today's research item."""
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS

PROMPT_FILE = pathlib.Path(__file__).parent.parent / "prompts" / "script_agent.md"


def write_script(research_item: dict) -> str:
    instructions = PROMPT_FILE.read_text()
    prompt = f"""{instructions}

SOURCE TITLE: {research_item['title']}
SOURCE SUMMARY: {research_item['summary']}
SOURCE URL: {research_item['url']}
"""
    script, used = call_with_fallback(TEXT_PROVIDERS, prompt)
    print(f"[script_agent] generated via {used}")
    return script
