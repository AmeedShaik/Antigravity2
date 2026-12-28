#!/usr/bin/env python3
"""Fetch latest weekly OTT releases from Google News RSS and update data/ott_releases.json."""

import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

RSS_URL = (
    "https://news.google.com/rss/search?"
    "q=new+OTT+releases+this+week+Netflix+Prime+Video+JioHotstar&hl=en-IN&gl=IN&ceid=IN:en"
)
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ott_releases.json")


def fetch_rss_items(limit=12):
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()
    root = ET.fromstring(xml_data)
    items = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        link = (item.findtext("link") or "").strip()
        # Clean source suffix like " - Esquire India"
        clean_title = re.sub(r"\s+-\s+[^-]+$", "", title)
        items.append({
            "title": clean_title,
            "published": pub_date,
            "link": link,
        })
    return items


def main():
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "headlines": fetch_rss_items(),
    }
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Updated {DATA_PATH} with {len(payload['headlines'])} headlines.")


if __name__ == "__main__":
    main()
