"""
Niche Agent: runs ONCE at the start to answer "what should this channel
actually be about" using data -- a real YouTube demand/supply gap signal
plus a monetization heuristic. Proposes candidates; a human makes the
final call.
"""
import json
import pathlib
import datetime
from .providers import call_with_fallback, TEXT_PROVIDERS

ROOT = pathlib.Path(__file__).parent.parent
OUT_FILE = ROOT / "data" / "niche_candidates.json"


def brainstorm_candidates(n: int = 15) -> list:
    prompt = f"""Suggest {n} YouTube channel niches that are:
- Specific enough to search for on YouTube
- Plausibly profitable to advertisers
- Likely underserved relative to how many people want to know about them

Return ONLY a JSON array of strings, nothing else."""
    raw, _ = call_with_fallback(TEXT_PROVIDERS, prompt)
    start, end = raw.find("["), raw.rfind("]") + 1
    return json.loads(raw[start:end])


def youtube_gap_score(keyword: str, youtube_search_fn) -> dict:
    results = youtube_search_fn(keyword)
    if not results:
        return {"keyword": keyword, "score": 0, "note": "no results found"}
    avg_views = sum(r["views"] for r in results) / len(results)
    recent_uploads = sum(1 for r in results if r["published_days_ago"] <= 90)
    score = avg_views / (recent_uploads + 1)
    return {"keyword": keyword, "score": round(score, 1), "avg_views": int(avg_views),
            "recent_competition": recent_uploads}


def monetization_heuristic(candidates: list) -> dict:
    prompt = f"""For each of these YouTube niches, rate likely advertiser
demand/CPM potential 1 (low) to 10 (high), with one line of reasoning.

NICHES: {json.dumps(candidates)}

Return ONLY JSON: {{"niche name": {{"score": N, "reason": "..."}}, ...}}"""
    raw, _ = call_with_fallback(TEXT_PROVIDERS, prompt)
    start, end = raw.find("{"), raw.rfind("}") + 1
    return json.loads(raw[start:end])


def recommend_niches(youtube_search_fn) -> list:
    candidates = brainstorm_candidates()
    gap_scores = [youtube_gap_score(c, youtube_search_fn) for c in candidates]
    money_scores = monetization_heuristic(candidates)

    combined = []
    for g in gap_scores:
        m = money_scores.get(g["keyword"], {"score": 5, "reason": "no data"})
        combined.append({**g, "monetization_score": m["score"], "monetization_reason": m["reason"],
                          "combined_rank": g["score"] * (m["score"] / 10)})
    combined.sort(key=lambda x: x["combined_rank"], reverse=True)
    top5 = combined[:5]
    OUT_FILE.write_text(json.dumps({"generated": str(datetime.date.today()), "candidates": top5}, indent=2))
    return top5


if __name__ == "__main__":
    from .upload import search_youtube_for_gap
    recommend_niches(search_youtube_for_gap)
