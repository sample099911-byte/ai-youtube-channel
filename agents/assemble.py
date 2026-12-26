"""Assembly: narration audio (3-tier fallback) + an ffmpeg still-image video
with burned-in captions. ffmpeg on GitHub-hosted ubuntu-latest runners ships
with libass built in, which is what makes the captions burn-in work with no
extra install step."""
import re
import subprocess
import pathlib
from .providers import call_with_fallback, VOICE_PROVIDERS


def make_audio(script_text: str, out_path: str = "/tmp/voice.mp3") -> str:
    _, used = call_with_fallback(VOICE_PROVIDERS, script_text, out_path)
    print(f"[assemble] voice generated via {used}")
    return out_path


def _get_duration_seconds(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def _srt_timestamp(seconds: float) -> str:
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    ms = int(round((s - int(s)) * 1000))
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{ms:03d}"


def _write_captions_srt(script_text: str, duration_seconds: float, out_path: str) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", script_text) if s.strip()]
    if not sentences:
        sentences = [script_text.strip()]
    total_words = sum(len(s.split()) for s in sentences) or 1

    lines, t = [], 0.0
    for i, sentence in enumerate(sentences, start=1):
        share = len(sentence.split()) / total_words
        seg_end = min(t + max(1.0, duration_seconds * share), duration_seconds)
        lines.append(f"{i}\n{_srt_timestamp(t)} --> {_srt_timestamp(seg_end)}\n{sentence}\n")
        t = seg_end
    pathlib.Path(out_path).write_text("\n".join(lines))
    return out_path


def make_video(image_path: str, audio_path: str, script_text: str = None,
               out_path: str = "/tmp/video.mp4") -> str:
    duration = _get_duration_seconds(audio_path)
    vf = "zoompan=z='min(zoom+0.0006,1.2)':d=1:s=1280x720,format=yuv420p"

    if script_text:
        srt_path = "/tmp/captions.srt"
        _write_captions_srt(script_text, duration, srt_path)
        vf += f",subtitles={srt_path}:force_style='Fontsize=20,PrimaryColour=&H00FFFFFF,Outline=2'"

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", image_path,
        "-i", audio_path,
        "-vf", vf,
        "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", out_path,
    ]
    subprocess.run(cmd, check=True)
    return out_path
