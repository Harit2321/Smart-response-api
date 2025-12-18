# searchapi_utils.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("SEARCHAPI_API_KEY")
BASE = "https://www.searchapi.io/api/v1/search"

def searchapi_search_simple(query: str, engine: str = "google", num_results: int = 5) -> dict:
    """
    Simple wrapper for SearchAPI (searchapi.io).
    Returns:
      {"ok": True, "results": [ {title, link, snippet}, ... ], "raw": raw_json}
    or
      {"ok": False, "error": "..."}
    """
    if not API_KEY:
        return {"ok": False, "error": "SEARCHAPI_API_KEY missing in .env"}

    params = {
        "api_key": API_KEY,
        "q": query,
        "engine": engine,
        "num": num_results
    }

    try:
        resp = requests.get(BASE, params=params, timeout=12)
        resp.raise_for_status()
        data = resp.json()

        results = []
        for item in data.get("organic_results", [])[:num_results]:
            results.append({
                "title": item.get("title", "(no title)"),
                "link": item.get("link", ""),
                "snippet": item.get("snippet", "") or item.get("snippet_html", "") or ""
            })

        # Fallback: try other keys if organic_results empty
        if not results:
            for key in ("news_results", "top_results"):
                if key in data and isinstance(data[key], list):
                    for item in data[key][:num_results]:
                        results.append({
                            "title": item.get("title", "(no title)"),
                            "link": item.get("link", "") or item.get("source", ""),
                            "snippet": item.get("snippet", "") or str(item)
                        })
                    if results:
                        break

        return {"ok": True, "results": results, "raw": data}
    except Exception as e:
        return {"ok": False, "error": str(e)}
