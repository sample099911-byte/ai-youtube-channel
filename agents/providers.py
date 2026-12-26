"""
Fallback-chain providers: every AI call tries a free provider, and if it's
rate-limited / out of credits / down, automatically moves to the next one.
Nothing in this file ever requires payment -- the last option in each chain
has zero external dependency so it literally cannot run out.
"""
import os
import base64


class AllProvidersFailedError(Exception):
    pass


def call_with_fallback(providers, *args, **kwargs):
    """Try each provider in order. Returns (result, provider_name_used)."""
    errors = []
    for provider in providers:
        try:
            result = provider(*args, **kwargs)
            print(f"[providers] used {provider.__name__}")
            return result, provider.__name__
        except Exception as e:
            print(f"[providers] {provider.__name__} failed: {e}")
            errors.append((provider.__name__, str(e)))
    raise AllProvidersFailedError(errors)


# ---------- TEXT (script / SEO / critic calls) ----------

def cloudflare_text(prompt: str) -> str:
    import requests
    account_id = os.environ["CF_ACCOUNT_ID"]
    api_token = os.environ["CF_API_TOKEN"]
    # CHECK developers.cloudflare.com/workers-ai/models for the current free catalog
    model = os.environ.get("CF_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_token}"},
        json={"messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success", True):
        raise RuntimeError(f"Cloudflare AI error: {data}")
    return data["result"]["response"]


def gemini_text(prompt: str) -> str:
    import requests
    api_key = os.environ["GEMINI_API_KEY"]
    # CHECK ai.google.dev for the current free-tier model name
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    resp = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def groq_text(prompt: str) -> str:
    import requests
    api_key = os.environ["GROQ_API_KEY"]
    model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def local_llm_text(prompt: str) -> str:
    """Tier-3 text fallback: a small open-weight model run locally with
    llama-cpp-python. No external call at all once the model file is
    cached, so it cannot be rate-limited. Off by default -- see README."""
    model_path = os.environ.get("LOCAL_GGUF_PATH", "/tmp/models/local-model.gguf")
    if not os.path.exists(model_path):
        raise RuntimeError(f"No local model at {model_path} -- see README 'Tier 3 setup'.")
    from llama_cpp import Llama
    llm = Llama(model_path=model_path, n_ctx=4096, verbose=False)
    out = llm.create_chat_completion(messages=[{"role": "user", "content": prompt}])
    return out["choices"][0]["message"]["content"]


# ---------- IMAGES (thumbnails) ----------

def cloudflare_image(prompt: str, out_path: str) -> str:
    import requests
    account_id = os.environ["CF_ACCOUNT_ID"]
    api_token = os.environ["CF_API_TOKEN"]
    model = os.environ.get("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    resp = requests.post(
        url, headers={"Authorization": f"Bearer {api_token}"},
        json={"prompt": prompt}, timeout=90,
    )
    resp.raise_for_status()
    img_b64 = resp.json()["result"]["image"]
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(img_b64))
    return out_path


def pexels_image(prompt: str, out_path: str) -> str:
    import requests
    api_key = os.environ["PEXELS_API_KEY"]
    resp = requests.get(
        "https://api.pexels.com/v1/search",
        headers={"Authorization": api_key},
        params={"query": prompt, "per_page": 1}, timeout=30,
    )
    resp.raise_for_status()
    photos = resp.json().get("photos", [])
    if not photos:
        raise RuntimeError("No Pexels results for this prompt")
    img_resp = requests.get(photos[0]["src"]["large"], timeout=30)
    with open(out_path, "wb") as f:
        f.write(img_resp.content)
    return out_path


def local_card_image(prompt: str, out_path: str) -> str:
    """Zero-dependency final fallback. Pure local drawing -- cannot ever run
    out of credits or go down, because it never calls the internet."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1280, 720), color=(18, 18, 28))
    draw = ImageDraw.Draw(img)
    draw.text((60, 320), prompt[:120], fill=(240, 240, 240))
    img.save(out_path)
    return out_path


# ---------- VOICE (narration) ----------

def edge_tts_speak(text: str, out_path: str, voice: str = "en-US-GuyNeural") -> str:
    import asyncio
    import edge_tts

    async def _run():
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(out_path)

    asyncio.run(_run())
    return out_path


def gtts_speak(text: str, out_path: str, lang: str = "en") -> str:
    from gtts import gTTS
    gTTS(text=text, lang=lang).save(out_path)
    return out_path


def piper_speak(text: str, out_path: str) -> str:
    """Tier-3 voice fallback: fully offline neural TTS. Off by default."""
    import subprocess
    voice_model = os.environ.get("PIPER_VOICE_PATH", "/tmp/models/voice.onnx")
    if not os.path.exists(voice_model):
        raise RuntimeError(f"No Piper voice model at {voice_model} -- see README 'Tier 3 setup'.")
    subprocess.run(
        ["piper", "--model", voice_model, "--output_file", out_path],
        input=text.encode("utf-8"), check=True,
    )
    return out_path


# Full 3-tier chains -- every agent imports from here, never hardcodes a
# 1- or 2-provider list, so "3 backups for everything" stays true.
TEXT_PROVIDERS = [cloudflare_text, gemini_text, groq_text, local_llm_text]
IMAGE_PROVIDERS = [cloudflare_image, pexels_image, local_card_image]
VOICE_PROVIDERS = [edge_tts_speak, gtts_speak, piper_speak]
