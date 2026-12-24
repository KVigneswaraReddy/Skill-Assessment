#!/usr/bin/env python3
"""Extract clearly structured MCQs from text-based PDFs and append to data/questions.json.
Scanned PDFs require OCR and are reported for manual processing; no answers are guessed.
"""
import json, re, hashlib, sys
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "question-pdfs"
BANK = ROOT / "data" / "questions.json"
REPORT = ROOT / "data" / "pdf_import_report.json"

QUESTION_START = re.compile(r"(?im)^\s*(?:Q(?:uestion)?\s*)?(\d{1,4})\s*[.)\]:-]\s*(.+?)\s*$")
OPTION_START = re.compile(r"(?im)^\s*([A-D])\s*[).:-]\s*(.*?)\s*$")
ANSWER = re.compile(r"(?i)(?:answer\s*(?:key)?|correct\s*answer)\s*[:\-]\s*(?:Q?\s*)?(\d{1,4})\s*[.)\-:]?\s*([A-D])\b")
ANSWER_ALT = re.compile(r"(?im)^\s*(\d{1,4})\s*[.)\-:]\s*([A-D])\s*$")
EXPL = re.compile(r"(?is)(?:explanation|solution|rationale)\s*[:\-]\s*(.+?)(?=\n\s*(?:explanation|solution|rationale)\s*[:\-]|\Z)")


def read_pdf(path):
    doc = fitz.open(path)
    return "\n".join(page.get_text("text") for page in doc)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def parse_pdf(path):
    text = read_pdf(path).replace("\r", "")
    if len(re.sub(r"\s", "", text)) < 80:
        return [], {"file": str(path.relative_to(ROOT)), "status": "needs_ocr", "reason": "No usable embedded text; likely scanned PDF."}
    answers = {}
    for m in ANSWER.finditer(text): answers[int(m.group(1))] = m.group(2).upper()
    for m in ANSWER_ALT.finditer(text): answers.setdefault(int(m.group(1)), m.group(2).upper())
    explanations = {}
    for m in EXPL.finditer(text):
        # Associate a numbered explanation when the text starts with a question number.
        body = norm(m.group(1))
        nm = re.match(r"(\d{1,4})\s*[.)\-:]\s*(.*)", body)
        if nm: explanations[int(nm.group(1))] = nm.group(2)
    starts = list(QUESTION_START.finditer(text))
    parsed, unresolved = [], 0
    for idx, m in enumerate(starts):
        qnum = int(m.group(1))
        end = starts[idx+1].start() if idx+1 < len(starts) else len(text)
        block = text[m.start():end]
        # Avoid treating answer-key lines as questions.
        if re.search(r"(?i)answer\s*(?:key)?\s*[:\-]", block[:100]): continue
        om = list(OPTION_START.finditer(block))
        if len(om) < 2: continue
        question = norm(block[:om[0].start()])
        question = re.sub(r"^(?:Q(?:uestion)?\s*)?\d{1,4}\s*[.)\]:-]\s*", "", question, flags=re.I)
        opts = []
        for oi, opt in enumerate(om):
            oe = om[oi+1].start() if oi+1 < len(om) else len(block)
            opts.append(norm(block[opt.start(1)+1:oe]).strip(" .\n"))
        # Require conventional A-D options in sequence; avoid low-confidence fragments.
        labels = [x.group(1).upper() for x in om]
        if not question or len(opts) not in (3,4) or labels != list("ABCD")[:len(labels)]: continue
        answer_letter = answers.get(qnum)
        if answer_letter not in labels:
            unresolved += 1
            continue
        digest = hashlib.sha256((norm(question).lower()+"|"+"|".join(opts).lower()).encode()).hexdigest()
        parsed.append({
            "id": "pdf-"+digest[:16], "question": question, "options": opts,
            "correct_answer": labels.index(answer_letter),
            "explanation": explanations.get(qnum, "Explanation was not present in the PDF; review the answer key before using this question."),
            "category": "General", "topic": "Imported PDF MCQs", "difficulty": "Medium",
            "source": {"provider": path.stem, "type": "PDF repository import", "file": str(path.relative_to(ROOT)), "verification_status": "answer-key matched; explanation may require review"}
        })
    return parsed, {"file": str(path.relative_to(ROOT)), "status": "processed", "extracted": len(parsed), "skipped_without_answer": unresolved, "note": "Only questions with a matched answer key were imported. Check category/topic tags and explanations."}


def main():
    BANK.parent.mkdir(parents=True, exist_ok=True)
    if BANK.exists():
        raw = json.loads(BANK.read_text(encoding="utf-8"))
        bank = raw if isinstance(raw, list) else raw.get("questions", [])
    else: bank = []
    if not isinstance(bank, list): raise ValueError("data/questions.json must be a JSON array or an object containing 'questions'.")
    known = set()
    for q in bank:
        if isinstance(q, dict):
            key = hashlib.sha256((norm(q.get("question", "")).lower()+"|"+"|".join(map(str,q.get("options",[]))).lower()).encode()).hexdigest()
            known.add(key)
    reports, added = [], 0
    pdfs = sorted(PDF_DIR.rglob("*.pdf")) if PDF_DIR.exists() else []
    for path in pdfs:
        try:
            qs, report = parse_pdf(path)
            for q in qs:
                key = hashlib.sha256((norm(q["question"]).lower()+"|"+"|".join(q["options"]).lower()).encode()).hexdigest()
                if key not in known:
                    bank.append(q); known.add(key); added += 1
            reports.append(report)
        except Exception as exc:
            reports.append({"file": str(path.relative_to(ROOT)), "status": "error", "reason": str(exc)})
    BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    REPORT.write_text(json.dumps({"pdf_files_found": len(pdfs), "new_questions_added": added, "total_questions": len(bank), "files": reports}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"PDF files: {len(pdfs)} | New MCQs: {added} | Total bank: {len(bank)}")
    for r in reports: print(r)

if __name__ == "__main__": main()
