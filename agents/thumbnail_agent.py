"""Thumbnail Agent: describes then generates the thumbnail image."""
import pathlib
from .providers import call_with_fallback, TEXT_PROVIDERS, IMAGE_PROVIDERS

PROMPT_FILE = pathlib.Path(__file__).parent.parent / "prompts" / "thumbnail_agent.md"


def make_thumbnail(script: str, out_path: str = "/tmp/thumbnail.png") -> str:
    instructions = PROMPT_FILE.read_text()
    prompt = f"{instructions}\n\nSCRIPT:\n{script}\n\nWrite ONE image-generation prompt, nothing else."
    image_prompt, _ = call_with_fallback(TEXT_PROVIDERS, prompt)
    call_with_fallback(IMAGE_PROVIDERS, image_prompt, out_path)
    return out_path
