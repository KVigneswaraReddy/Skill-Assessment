#!/usr/bin/env python3
"""Append approved question records from the repository inbox and configured public JSON feeds.

No existing question is deleted or overwritten. Feed endpoints must be authorized/permitted
to redistribute the supplied question content. Configure QUESTION_FEED_URLS as a
comma-separated GitHub Actions repository variable.
"""
import hashlib, json, os, re, sys, urllib.request
from pathlib import Path

BANK = Path("data/questions.json")
INBOX = Path("data/inbox/questions.json")

def load_json(path):
    if not path.exists():
        return []
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise ValueError(f"{path} must contain a JSON array")
    return value

def norm(value):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(value).lower())).strip()

def validate(q):
    required = ("id","category","topic","difficulty","question","options","correct_answer","explanation")
    missing = [k for k in required if k not in q]
    if missing:
        raise ValueError(f"{q.get('id','<no id>')}: missing {', '.join(missing)}")
    if not isinstance(q["options"], list) or len(q["options"]) != 4:
        raise ValueError(f"{q['id']}: exactly four options are required by this quiz UI")
    if not isinstance(q["correct_answer"], int) or not 0 <= q["correct_answer"] < 4:
        raise ValueError(f"{q['id']}: correct_answer must be an option index from 0 to 3")
    if not str(q["question"]).strip() or not str(q["explanation"]).strip():
        raise ValueError(f"{q['id']}: question and explanation cannot be blank")
    q.setdefault("language", "General")
    q.setdefault("company", "General practice")
    q.setdefault("question_type", "Practice MCQ")
    q.setdefault("code", "")
    q.setdefault("option_explanations", [])
    q.setdefault("tags", [])
    q.setdefault("source", {"type":"Curated public feed","url":"","verification_status":"Needs review"})
    q.setdefault("date_added", __import__("datetime").date.today().isoformat())
    return q

def fetch_feed(url):
    request = urllib.request.Request(url, headers={"User-Agent":"PlacementPrepQuestionUpdater/1.0"})
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"Feed {url} did not return a JSON array")
    return payload

def main():
    existing = load_json(BANK)
    by_id = {str(q["id"]): q for q in existing}
    by_text = {norm(q["question"]) for q in existing}
    incoming = load_json(INBOX)
    for url in filter(None, (x.strip() for x in os.getenv("QUESTION_FEED_URLS","").split(","))):
        try:
            incoming.extend(fetch_feed(url))
            print(f"Fetched permitted feed: {url}")
        except Exception as exc:
            print(f"WARNING: feed unavailable ({url}): {exc}", file=sys.stderr)
    added, skipped = [], 0
    for raw in incoming:
        q = validate(dict(raw))
        qid, fingerprint = str(q["id"]), norm(q["question"])
        if qid in by_id or fingerprint in by_text:
            skipped += 1
            continue
        added.append(q)
        by_id[qid] = q
        by_text.add(fingerprint)
    # Preserve original order and append only genuinely new records.
    if added:
        BANK.write_text(json.dumps(existing + added, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Existing: {len(existing)} | Added: {len(added)} | Duplicates skipped: {skipped} | Total: {len(existing)+len(added)}")
    # An empty/missing feed is not an error: the old bank remains untouched.

if __name__ == "__main__":
    main()
