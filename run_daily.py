"""Orchestrator: runs all agents in order, and never lets one failure crash
the whole day -- it just logs what happened and exits cleanly."""
import json
import pathlib
import datetime
import traceback

from agents import research_agent, script_agent, seo_agent, thumbnail_agent, assemble, upload

ROOT = pathlib.Path(__file__).parent
LOG_FILE = ROOT / "data" / "log.json"


def load_log() -> list:
    return json.loads(LOG_FILE.read_text() or "[]") if LOG_FILE.exists() else []


def save_log(entries: list) -> None:
    LOG_FILE.write_text(json.dumps(entries, indent=2))


def main() -> None:
    entry = {"date": str(datetime.date.today()), "status": "started"}
    try:
        topic = research_agent.fetch_today_topic()
        entry["topic"] = topic["title"]

        script = script_agent.write_script(topic)
        meta = seo_agent.write_metadata(script)
        thumb_path = thumbnail_agent.make_thumbnail(script)

        audio_path = assemble.make_audio(script)
        video_path = assemble.make_video(thumb_path, audio_path, script_text=script)

        video_id = upload.upload_video(
            video_path, meta["title"], meta["description"], meta["tags"], thumb_path
        )
        entry.update({"status": "uploaded", "video_id": video_id, "title": meta["title"]})
        print(f"[run_daily] uploaded video {video_id}")
    except Exception as e:
        entry["status"] = "failed"
        entry["error"] = str(e)
        traceback.print_exc()
        print("[run_daily] failed gracefully -- will retry on next scheduled run")
    finally:
        for tmp in ("/tmp/voice.mp3", "/tmp/video.mp4", "/tmp/thumbnail.png", "/tmp/captions.srt"):
            pathlib.Path(tmp).unlink(missing_ok=True)

    logs = load_log()
    logs.append(entry)
    save_log(logs)


if __name__ == "__main__":
    main()
