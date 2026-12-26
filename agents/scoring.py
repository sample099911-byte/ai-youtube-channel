"""
Scoring: turns raw YouTube metrics into a simple win/loss signal and a
running score + streak. A video is a WIN if its views beat the trailing
average of the last 10 already-scored videos, a LOSS if they don't.
Run weekly, not daily -- same-day counts are too noisy to score fairly.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
LOG_FILE = ROOT / "data" / "log.json"
SCOREBOARD_FILE = ROOT / "data" / "scoreboard.json"


def _load_json(path: pathlib.Path, default):
    if path.exists():
        text = path.read_text().strip()
        return json.loads(text) if text else default
    return default


def _extract_views(metrics_response: dict) -> int:
    try:
        return int(metrics_response["rows"][0][0])
    except (KeyError, IndexError, TypeError, ValueError):
        return 0


def score_latest_videos() -> dict:
    entries = _load_json(LOG_FILE, [])
    scoreboard = _load_json(SCOREBOARD_FILE, {"score": 0, "streak": 0, "history": []})

    already_scored = {h["video_id"] for h in scoreboard["history"]}
    uploaded = [e for e in entries if e.get("status") == "uploaded" and e.get("video_id")]
    unscored = [e for e in uploaded if e["video_id"] not in already_scored]

    if not unscored:
        print("[scoring] nothing new to score")
        return scoreboard

    from .upload import fetch_recent_metrics

    for entry in unscored:
        recent_history = scoreboard["history"][-10:]
        baseline = sum(h["views"] for h in recent_history) / len(recent_history) if recent_history else 0

        try:
            views = _extract_views(fetch_recent_metrics(entry["video_id"]))
        except Exception as e:
            print(f"[scoring] could not fetch metrics for {entry['video_id']}: {e}")
            continue

        result = "win" if views >= baseline else "loss"
        scoreboard["score"] += 1 if result == "win" else -1

        same_direction = (result == "win" and scoreboard["streak"] >= 0) or \
                          (result == "loss" and scoreboard["streak"] <= 0)
        if same_direction:
            scoreboard["streak"] += 1 if result == "win" else -1
        else:
            scoreboard["streak"] = 1 if result == "win" else -1

        scoreboard["history"].append({
            "video_id": entry["video_id"], "title": entry.get("title", ""),
            "views": views, "baseline_at_the_time": round(baseline, 1), "result": result,
        })
        print(f"[scoring] '{entry.get('title','')}': {views} views vs baseline "
              f"{baseline:.0f} -> {result.upper()} (score now {scoreboard['score']}, "
              f"streak {scoreboard['streak']})")

    scoreboard["history"] = scoreboard["history"][-200:]
    SCOREBOARD_FILE.write_text(json.dumps(scoreboard, indent=2))
    return scoreboard


if __name__ == "__main__":
    print(json.dumps(score_latest_videos(), indent=2))
