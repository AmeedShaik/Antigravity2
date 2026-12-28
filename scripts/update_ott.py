#!/usr/bin/env python3
"""Fetch latest weekly OTT releases across multiple languages and enrich with TMDB posters."""

import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

LANGUAGES = {
    "English": "new OTT releases this week English Netflix Prime Video JioHotstar",
    "Hindi": "new OTT releases this week Hindi Netflix Prime Video JioHotstar SonyLIV ZEE5",
    "Telugu": "new OTT releases this week Telugu Aha Netflix Prime Video JioHotstar ZEE5",
    "Tamil": "new OTT releases this week Tamil Netflix Prime Video JioHotstar Sun NXT ZEE5",
    "Malayalam": "new OTT releases this week Malayalam Netflix Prime Video JioHotstar ManoramaMAX",
    "Kannada": "new OTT releases this week Kannada Netflix Prime Video ZEE5",
    "Korean": "new Korean drama movie OTT releases this week Netflix Prime Video",
}

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ott_releases.json")


def tmdb_search(query):
    if not TMDB_API_KEY:
        return {}
    url = (
        "https://api.themoviedb.org/3/search/multi?"
        f"api_key={urllib.parse.quote_plus(TMDB_API_KEY)}&query={urllib.parse.quote_plus(query)}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for res in data.get("results", []):
            if res.get("media_type") in ("movie", "tv") and res.get("poster_path"):
                return {
                    "thumb": f"https://image.tmdb.org/t/p/w500{res['poster_path']}",
                    "rating": round(float(res.get("vote_average") or 7.5), 1),
                    "overview": res.get("overview") or "",
                }
    except Exception:
        pass
    return {}


def fetch_rss_items(query, language, limit=6):
    encoded = urllib.parse.quote_plus(query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=en-IN&gl=IN&ceid=IN:en"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()
    root = ET.fromstring(xml_data)
    items = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        link = (item.findtext("link") or "").strip()
        clean_title = re.sub(r"\s+-\s+[^-]+$", "", title)
        meta = tmdb_search(clean_title)
        items.append({
            "title": clean_title,
            "language": language,
            "published": pub_date,
            "link": link,
            "thumb": meta.get("thumb", ""),
            "rating": meta.get("rating", ""),
            "overview": meta.get("overview", ""),
        })
    return items


def main():
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    all_headlines = []
    for lang, query in LANGUAGES.items():
        try:
            all_headlines.extend(fetch_rss_items(query, lang))
        except Exception as exc:
            print(f"Warning: failed to fetch {lang}: {exc}")

    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "languages": list(LANGUAGES.keys()),
        "tmdb_enabled": bool(TMDB_API_KEY),
        "headlines": all_headlines,
    }
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Updated {DATA_PATH} with {len(all_headlines)} headlines (TMDB={bool(TMDB_API_KEY)}).")


if __name__ == "__main__":
    main()
