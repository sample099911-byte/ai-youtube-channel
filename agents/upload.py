"""Upload the video and later pull back its analytics -- both via free quota."""
import os
import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def _get_credentials() -> Credentials:
    return Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
    )


def upload_video(video_path: str, title: str, description: str, tags: list,
                  thumbnail_path: str = None) -> str:
    youtube = build("youtube", "v3", credentials=_get_credentials())
    body = {
        "snippet": {"title": title, "description": description, "tags": tags},
        "status": {"privacyStatus": "public"},
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    response = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    video_id = response["id"]
    if thumbnail_path:
        youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumbnail_path)).execute()
    return video_id


def search_youtube_for_gap(keyword: str, max_results: int = 10) -> list:
    """Used once by niche_agent.py to compare average views against how many
    recent videos already compete for a keyword. Uses the same free quota."""
    youtube = build("youtube", "v3", credentials=_get_credentials())
    search_resp = youtube.search().list(
        q=keyword, part="id", type="video", order="viewCount", maxResults=max_results
    ).execute()
    video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
    if not video_ids:
        return []
    stats_resp = youtube.videos().list(part="statistics,snippet", id=",".join(video_ids)).execute()
    results = []
    now = datetime.datetime.utcnow()
    for item in stats_resp.get("items", []):
        views = int(item["statistics"].get("viewCount", 0))
        published = datetime.datetime.strptime(item["snippet"]["publishedAt"], "%Y-%m-%dT%H:%M:%SZ")
        results.append({"views": views, "published_days_ago": (now - published).days})
    return results


def fetch_recent_metrics(video_id: str) -> dict:
    """CHECK the YouTube Analytics API v2 docs -- dimensions/metrics syntax
    occasionally changes."""
    yt_analytics = build("youtubeAnalytics", "v2", credentials=_get_credentials())
    return yt_analytics.reports().query(
        ids="channel==MINE",
        startDate="7daysAgo",
        endDate="today",
        metrics="views,averageViewPercentage,estimatedMinutesWatched",
        filters=f"video=={video_id}",
    ).execute()
