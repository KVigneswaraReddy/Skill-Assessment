#!/usr/bin/env python3
"""Import supported MCQs from a known CC-BY-4.0 public question dataset.

Only questions with a single objectively gradable option are imported into the
current four-option quiz schema. Unsupported question formats are not altered.
"""
import json, re, urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/codeprepdev/codeprep-questions/main/data/questions.json"
BANK = Path("data/questions.json")
ATTRIBUTION = "CodePrep (https://codeprep.dev), CC-BY-4.0"


def norm(s):
    return re.sub(r"\\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(s).lower())).strip()


def convert(item):
    answer = item.get("answer") or {}
    kind = item.get("type")
    if kind not in {"MCQ_SINGLE", "CODE_OUTPUT", "FIND_THE_BUG"}:
        return None
    options = answer.get("options")
    correct_id = answer.get("correctOptionId")
    code = answer.get("code", "")
    if not isinstance(options, list) or len(options) != 4 or not correct_id:
        return None
    texts = [o.get("text", "") if isinstance(o, dict) else str(o) for o in options]
    ids = [o.get("id") if isinstance(o, dict) else None for o in options]
    if correct_id not in ids:
        return None
    language = (answer.get("language") or item.get("technology") or "General").replace("javascript", "JavaScript").replace("python", "Python")
    tech = item.get("technologyName") or language
    return {
        "id": "CODEPREP-" + str(item["id"]).upper(),
        "category": tech,
        "language": language,
        "company": "General practice",
        "topic": (item.get("tags") or [tech])[0],
        "difficulty": item.get("difficultyLabel", "Medium").title(),
        "question_type": "Imported licensed MCQ",
        "question": item.get("prompt", "").strip(),
        "code": code,
        "options": texts,
        "correct_answer": ids.index(correct_id),
        "explanation": item.get("explanation", "").strip(),
        "option_explanations": [],
        "source": {"type": "Open licensed dataset", "name": "CodePrep", "url": "https://github.com/codeprepdev/codeprep-questions", "license": "CC-BY-4.0", "attribution": ATTRIBUTION, "verification_status": "Source license and record retained"},
        "tags": item.get("tags", [])
    }


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "PlacementPrepAI/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("license") != "CC-BY-4.0":
        raise RuntimeError("Dataset license changed; refusing automatic import")
    existing = json.loads(BANK.read_text(encoding="utf-8")) if BANK.exists() else []
    ids = {q["id"] for q in existing}
    fingerprints = {norm(q["question"]) for q in existing}
    additions = []
    for raw in payload.get("questions", []):
        q = convert(raw)
        if not q or not q["question"] or not q["explanation"]:
            continue
        fingerprint = norm(q["question"])
        if q["id"] in ids or fingerprint in fingerprints:
            continue
        additions.append(q)
        ids.add(q["id"])
        fingerprints.add(fingerprint)
    if additions:
        BANK.write_text(json.dumps(existing + additions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CodePrep source: {len(payload.get('questions', []))} records | supported new MCQs: {len(additions)} | bank total: {len(existing)+len(additions)}")

if __name__ == "__main__":
    main()
