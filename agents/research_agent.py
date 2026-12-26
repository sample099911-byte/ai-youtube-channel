"""
Research Agent: finds today's topic from a free, self-renewing public data
feed instead of guessing. Swap this function for any other free API
(Google Patents, Wikipedia Current Events, FRED, NASA, etc.) -- that swap
is literally how you change your channel's "unique domain."
"""
import xml.etree.ElementTree as ET

ARXIV_API = "http://export.arxiv.org/api/query"


def fetch_today_topic(category: str = "cs.AI", max_results: int = 5) -> dict:
    import requests
    params = {
        "search_query": f"cat:{category}",
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": max_results,
    }
    resp = requests.get(ARXIV_API, params=params, timeout=30)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entry = root.find("atom:entry", ns)
    if entry is None:
        raise RuntimeError("No arXiv entries found for this category")
    title = entry.find("atom:title", ns).text.strip()
    summary = entry.find("atom:summary", ns).text.strip()
    link = entry.find("atom:id", ns).text.strip()
    return {"title": title, "summary": summary, "url": link}
