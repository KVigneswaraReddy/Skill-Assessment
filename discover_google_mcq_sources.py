#!/usr/bin/env python3
"""Discover course-wise MCQ source pages through Google Programmable Search.

This script stores discovery metadata (title, URL and snippet) only. It does NOT
copy page text or MCQs. Import question content only from feeds/datasets whose
redistribution licence or provider permission has been verified.
"""
import json, os, sys, urllib.parse, urllib.request, datetime
from pathlib import Path

OUT = Path("data/discovered_mcq_sources.json")
COURSES = [
    "C programming MCQ with answers placement",
    "C++ programming MCQ with answers placement",
    "Java programming MCQ with answers placement",
    "Python programming MCQ with answers placement",
    "JavaScript MCQ with answers",
    "Data Structures and Algorithms MCQ with answers",
    "DBMS SQL MCQ with answers",
    "Operating Systems MCQ with answers",
    "Computer Networks MCQ with answers",
    "Object Oriented Programming MCQ with answers",
    "Quantitative aptitude MCQ placement questions",
    "Logical reasoning verbal ability English grammar MCQ placement",
]

def main():
    key, cx = os.getenv("GOOGLE_CSE_API_KEY"), os.getenv("GOOGLE_CSE_CX")
    if not key or not cx:
        print("Google discovery skipped: configure GOOGLE_CSE_API_KEY and GOOGLE_CSE_CX GitHub Actions secrets.")
        return
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"sources": []}
    known = {x.get("url") for x in old.get("sources", [])}
    found = list(old.get("sources", []))
    for query in COURSES:
        params = urllib.parse.urlencode({"key": key, "cx": cx, "q": query, "num": 10})
        url = "https://www.googleapis.com/customsearch/v1?" + params
        req = urllib.request.Request(url, headers={"User-Agent": "PlacementPrepAI-SourceDiscovery/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("items", []):
                link = item.get("link", "")
                if not link.startswith("https://") or link in known:
                    continue
                found.append({
                    "query": query,
                    "title": item.get("title", ""),
                    "url": link,
                    "snippet": item.get("snippet", ""),
                    "discovered_at": datetime.date.today().isoformat(),
                    "content_status": "URL discovered only - licence/permission review required"
                })
                known.add(link)
            print(f"Google discovery completed: {query}")
        except Exception as exc:
            print(f"WARNING: Google query failed ({query}): {exc}", file=sys.stderr)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"updated": datetime.date.today().isoformat(), "sources": found}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Discovered source URLs stored: {len(found)}")

if __name__ == "__main__":
    main()
