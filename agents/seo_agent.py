"""SEO Agent: turns the script into a title, description and tags."""
import json
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS

PROMPT_FILE = pathlib.Path(__file__).parent.parent / "prompts" / "seo_agent.md"


def write_metadata(script: str) -> dict:
    instructions = PROMPT_FILE.read_text()
    prompt = f"""{instructions}

VIDEO SCRIPT:
{script}

Return ONLY valid JSON in this exact shape:
{{"title": "...", "description": "...", "tags": ["...", "..."]}}"""
    raw, used = call_with_fallback(TEXT_PROVIDERS, prompt)
    print(f"[seo_agent] generated via {used}")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}") + 1
        return json.loads(raw[start:end])
