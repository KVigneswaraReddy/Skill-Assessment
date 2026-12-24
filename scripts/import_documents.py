#!/usr/bin/env python3
"""Extract answer-keyed MCQs from PDFs/Word documents and append them safely.

Input folders: question-bank-upload/ (recommended), question-documents/ and question-pdfs/.
Supported: text PDFs, scanned PDFs when Tesseract is installed, DOCX, and DOC
(converted with LibreOffice when available). Only clear four-option MCQs with
an identifiable answer are imported into the auto-graded bank. Ambiguous items
are counted in the report for manual review; existing questions are never edited.
"""
from __future__ import annotations
import hashlib, json, re, subprocess, tempfile, os
from pathlib import Path
from datetime import date

ROOT = Path('.')
BANK = ROOT / 'data/questions.json'
REPORT = ROOT / 'data/document_import_report.json'
FOLDERS = [ROOT / 'question-bank-upload', ROOT / 'question-documents', ROOT / 'question-pdfs']

QUESTION_START = re.compile(r'^\s*(?:Q(?:uestion)?\s*)?(\d{1,4})\s*[.)\]:-]\s*(.*)$', re.I)
OPTION_START = re.compile(r'^\s*(?:\(([A-D])\)|([A-D])\s*[.)\]:-])\s*(.*)$', re.I)
ANSWER = re.compile(r'^\s*(?:correct\s+)?(?:answer|ans|key|correct\s+option)\s*[:.\-]?\s*(?:option\s*)?\(?([A-D])\)?\b', re.I)
ANSWER_INLINE = re.compile(r'\b(?:answer|ans|correct\s+option)\s*[:.\-]?\s*(?:option\s*)?\(?([A-D])\)?\b', re.I)

CATEGORY_RULES = [
 ('C Programming', r'(^|[^a-z])c( programming)?([^a-z]|$)|pointer|printf|scanf'),
 ('C++', r'c\+\+|cpp|stl|template'), ('Java', r'\bjava\b|jvm|jre|jdk'),
 ('Python', r'python|pandas|numpy'), ('JavaScript', r'javascript|nodejs|\bjs\b'),
 ('Kotlin', r'kotlin'), ('Data Structures and Algorithms', r'dsa|data.?structure|algorithm|linked.?list|stack|queue|tree|graph|sorting|searching'),
 ('Quantitative Aptitude', r'quant|aptitude|percentage|profit|interest|ratio|time.?work|speed.?distance|probability'),
 ('Logical Reasoning', r'logical|reasoning|puzzle|series|blood.?relation|direction|seating'),
 ('Pseudocode', r'pseudo.?code|sudocode|flow.?chart|output.?tracing'),
 ('Verbal Ability', r'verbal|vocabulary|synonym|antonym'),
 ('English Grammar', r'grammar|tense|preposition|article|sentence|subject.?verb'),
 ('Reading Comprehension', r'reading|comprehension|passage'),
 ('DBMS', r'dbms|database|sql'), ('Operating Systems', r'operating.?system|os|process|thread|scheduling'),
 ('Computer Networks', r'computer.?network|network|tcp|udp|osi'),
]

def category_for(path: Path, text: str):
    # Prefer the document filename, which is the faculty's clearest course label.
    name = path.stem.lower().replace('_', ' ').replace('-', ' ')
    for cat, pat in CATEGORY_RULES:
        if cat == 'C Programming':
            if re.search(r'\bc\s*(?:programming|language|mcq)\b|^c$', name, re.I): return cat
        elif re.search(pat, name, re.I):
            return cat
    # Ignore A-D option labels when scanning content; otherwise every MCQ
    # containing option C could be misclassified as C programming.
    body = re.sub(r'(?im)^\s*[A-D][).:]\s*', ' ', text[:5000])
    body = body.lower()
    for cat, pat in CATEGORY_RULES:
        if cat == 'C Programming':
            if re.search(r'\bc\s+programming\b|\bprintf\s*\(|\bscanf\s*\(|\bsizeof\b|\bmalloc\s*\(|\bcalloc\s*\(', body, re.I): return cat
        elif re.search(pat, body, re.I):
            return cat
    return 'General MCQ Practice'

def extract_pdf(path: Path):
    import pdfplumber
    pages=[]
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or '')
    text='\n'.join(pages)
    if len(re.sub(r'\s','',text)) < 80:
        try:
            from pdf2image import convert_from_path
            import pytesseract
            images=convert_from_path(str(path), dpi=220)
            text='\n'.join(pytesseract.image_to_string(im) for im in images)
        except Exception as exc:
            print(f'  OCR unavailable for {path}: {exc}')
    return text

def extract_docx(path: Path):
    from docx import Document
    doc=Document(path)
    chunks=[p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            chunks.extend(cell.text for cell in row.cells if cell.text.strip())
    return '\n'.join(chunks)

def extract_doc(path: Path):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(['libreoffice','--headless','--convert-to','docx','--outdir',td,str(path)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        converted=Path(td)/(path.stem+'.docx')
        return extract_docx(converted)

def clean(s):
    return re.sub(r'\s+',' ',s).strip().strip('|')

def filename_category(path: Path):
    """Return a category from an explicit course folder or clearly named file."""
    # The in-page faculty uploader stores files under question-bank-upload/<course>/.
    # Check the immediate parent first, then the filename for legacy/manual uploads.
    candidates = [path.parent.name, path.stem.split('__', 1)[0], path.stem]
    aliases = [
      ('C Programming', r'^(?:c|c language|c programming|c mcq|c questions)$'),
      ('C++', r'^(?:c\+\+|cpp|c plus plus)(?: mcq| questions)?$'),
      ('Java', r'^(?:core )?java(?: programming)?(?: mcq| questions)?$'),
      ('Python', r'^python(?: programming)?(?: mcq| questions)?$'),
      ('JavaScript', r'^(?:java script|javascript|js)(?: mcq| questions)?$'),
      ('Kotlin', r'^kotlin(?: mcq| questions)?$'),
      ('Data Structures and Algorithms', r'^(?:dsa|data structures?(?: and algorithms)?|algorithms?)(?: mcq| questions)?$'),
      ('Quantitative Aptitude', r'^(?:qa|quantitative aptitude|quant aptitude|aptitude)(?: mcq| questions)?$'),
      ('Logical Reasoning', r'^(?:lr|logical reasoning|reasoning)(?: mcq| questions)?$'),
      ('Pseudocode', r'^(?:pseudo ?code|sudocode|logic and output)(?: mcq| questions)?$'),
      ('Verbal Ability', r'^(?:verbal ability|verbal)(?: mcq| questions)?$'),
      ('English Grammar', r'^(?:english grammar|grammar)(?: mcq| questions)?$'),
      ('Reading Comprehension', r'^(?:reading comprehension|comprehension|passages?)(?: mcq| questions)?$'),
      ('DBMS', r'^(?:dbms|database|sql)(?: mcq| questions)?$'),
      ('Operating Systems', r'^(?:os|operating systems?)(?: mcq| questions)?$'),
      ('Computer Networks', r'^(?:cn|computer networks?)(?: mcq| questions)?$'),
      ('OOP Concepts', r'^(?:oop|object oriented programming)(?: mcq| questions)?$'),
    ]
    for candidate in candidates:
        name = re.sub(r'[^a-z0-9+#]+', ' ', candidate.lower()).strip()
        name = re.sub(r'\s+(?:mcqs?|question bank|placement questions|question paper)$', '', name).strip()
        for category, pattern in aliases:
            if re.fullmatch(pattern, name):
                return category
    return None


def category_for_question(path: Path, question: str, fallback_text: str = ''):
    """Infer a category for each MCQ, allowing mixed-course documents."""
    explicit = filename_category(path)
    if explicit:
        return explicit
    text = (question + ' ' + fallback_text[:350]).lower()
    rules = [
      ('C++', r'\bc\+\+\b|\bstl\b|\btemplates?\b|operator overloading'),
      ('Java', r'\bjava\b|\bjvm\b|\bjre\b|\bjdk\b|\bbytecode\b'),
      ('Python', r'\bpython\b|\bself\b.*\bclass\b|\btuple\b|\bdictionary\b|\blist comprehension\b'),
      ('JavaScript', r'\bjavascript\b|\bnode(?:\.js)?\b|\bclosure\b|\bhoisting\b|\bdom\b'),
      ('Kotlin', r'\bkotlin\b|\bnull safety\b'),
      ('C Programming', r'\bc programming\b|\bc language\b|\bprintf\s*\(|\bscanf\s*\(|\bmalloc\s*\(|\bcalloc\s*\(|\bpointer\b|\bsizeof\b|\bstruct\b'),
      ('Data Structures and Algorithms', r'linked.?list|stack|queue|binary tree|bst|graph traversal|hash table|heap|sorting algorithm|binary search|time complexity|space complexity'),
      ('Quantitative Aptitude', r'percentage|percent|discount|sale price|cost price|profit and loss|simple interest|compound interest|ratio and proportion|time and work|speed and distance|average|probability|permutation|combination|mixture|data interpretation'),
      ('Logical Reasoning', r'blood relation|direction sense|seating arrangement|syllogism|coding and decoding|number series|letter series|logical reasoning|statement and conclusion|calendar|clock puzzle'),
      ('Pseudocode', r'pseudocode|pseudo code|sudocode|flowchart|dry run|predict the output|what is the output'),
      ('Reading Comprehension', r'read the following passage|passage and answer|according to the passage|comprehension'),
      ('English Grammar', r'grammatically correct|parts of speech|preposition|article usage|subject verb agreement|tense|active voice|passive voice|direct and indirect speech|error spotting'),
      ('Verbal Ability', r'synonym|antonym|one word substitution|idiom|phrase meaning|sentence completion|para jumbles|verbal ability|meaning of the word|opposite in meaning'),
      ('DBMS', r'\bdbms\b|\bsql\b|normalization|primary key|foreign key|acid properties|database transaction|relational algebra'),
      ('Operating Systems', r'operating system|process scheduling|deadlock|semaphore|paging|virtual memory|thread synchronization'),
      ('Computer Networks', r'computer network|\bosi model\b|\btcp\b|\budp\b|\bip address\b|subnetting|dns protocol|http protocol'),
      ('OOP Concepts', r'object oriented|polymorphism|inheritance|encapsulation|abstraction|constructor|overloading|overriding'),
    ]
    for category, pattern in rules:
        if re.search(pattern, text, re.I):
            return category
    # If no per-question clue exists, use a document-level content hint only
    # when that hint is unambiguous; otherwise keep it in General MCQ Practice.
    return category_for(path, fallback_text) if fallback_text else 'General MCQ Practice'


def language_for(category):
    return {'C Programming':'C','C++':'C++','Java':'Java','Python':'Python','JavaScript':'JavaScript','Kotlin':'Kotlin','DBMS':'SQL','Data Structures and Algorithms':'DSA','Pseudocode':'Pseudocode','Quantitative Aptitude':'Quantitative Aptitude','Logical Reasoning':'Logical Reasoning','Verbal Ability':'Verbal Ability','English Grammar':'English Grammar','Reading Comprehension':'Reading Comprehension','Operating Systems':'Operating Systems','Computer Networks':'Computer Networks','OOP Concepts':'OOP Concepts'}.get(category, 'General')

def parse_mcqs(text, path):
    # Normalize line wraps while preserving question/option/answer markers.
    raw_lines=[clean(x) for x in text.replace('\x0c','\n').splitlines()]
    lines=[]
    inline_opt=re.compile(r'(?<![A-Za-z0-9])(?:\(([A-D])\)|([A-D])\s*[.)])\s*',re.I)
    for raw in raw_lines:
        marks=list(inline_opt.finditer(raw))
        letters=[(m.group(1) or m.group(2)).upper() for m in marks]
        if len(marks)>=2 and len(set(letters))==len(letters):
            prefix=raw[:marks[0].start()].strip()
            if prefix: lines.append(prefix)
            for i,m in enumerate(marks):
                end=marks[i+1].start() if i+1<len(marks) else len(raw)
                lines.append(f"{letters[i]}) {raw[m.end():end].strip()}")
        else:
            lines.append(raw)
    lines=[x for x in lines if x]
    blocks=[]; current=None; answer_key_mode=False; answer_key={}
    for line in lines:
        if re.match(r'^(answer\s*key|answers|key to answers)\s*:?$',line,re.I):
            if current: blocks.append(current); current=None
            answer_key_mode=True; continue
        if answer_key_mode:
            # Typical answer key formats: 1-A, 1. A, 1) B, Q1: C
            for m in re.finditer(r'(?:Q)?(\d{1,4})\s*[-.):]?\s*([A-D])\b',line,re.I):
                answer_key[int(m.group(1))]=m.group(2).upper()
            continue
        qm=QUESTION_START.match(line)
        if qm:
            if current: blocks.append(current)
            current={'number':int(qm.group(1)),'question':[qm.group(2)] if qm.group(2) else [],'options':{},'answer':None,'explanation':[],'in_explanation':False}
            continue
        if current is None: continue
        om=OPTION_START.match(line)
        if om:
            key=(om.group(1) or om.group(2)).upper(); val=om.group(3)
            current['options'][key]=[val] if val else []
            current['in_explanation']=False
            continue
        am=ANSWER.match(line) or ANSWER_INLINE.search(line)
        if am:
            current['answer']=am.group(1).upper()
            # Keep trailing explanation text if present.
            tail=line[am.end():].strip(' :-–—')
            if tail: current['explanation'].append(tail)
            current['in_explanation']=True
            continue
        if re.match(r'^(explanation|solution|reason)\s*[:.-]',line,re.I):
            current['explanation'].append(re.sub(r'^(explanation|solution|reason)\s*[:.-]\s*','',line,flags=re.I));current['in_explanation']=True;continue
        if current['in_explanation']:
            current['explanation'].append(line)
        elif current['options']:
            # Wrapped option text: attach to the most recent option.
            last=list(current['options'])[-1];current['options'][last].append(line)
        else:
            current['question'].append(line)
    if current: blocks.append(current)

    out=[]; skipped=0; categories=set()
    for b in blocks:
        opts=[clean(' '.join(b['options'].get(k,[]))) for k in 'ABCD']
        answer=b['answer'] or answer_key.get(b['number'])
        qtext=clean(' '.join(b['question']))
        if not qtext or not all(opts) or not answer:
            skipped+=1; continue
        # Avoid importing likely headings or fragments.
        if len(qtext)<12: skipped+=1; continue
        category=category_for_question(path, qtext, ' '.join(opts))
        lang=language_for(category)
        categories.add(category)
        digest=hashlib.sha1((str(path)+qtext).encode('utf-8')).hexdigest()[:12].upper()
        exp=clean(' '.join(b['explanation'])) or f'Answer key in source document indicates option {answer}.'
        out.append({
          'id':f'DOC-{digest}', 'category':category, 'language':lang, 'company':'General practice',
          'topic':category, 'difficulty':'Medium', 'question_type':'Imported document MCQ',
          'question':qtext, 'code':'', 'options':opts, 'correct_answer':'ABCD'.index(answer),
          'explanation':exp, 'option_explanations':[], 'tags':[category,lang,'Faculty document import'],
          'source':{'type':'PDF/Word document import','file':str(path).replace('\\','/'),'url':'','verification_status':'Extracted from user-provided document; answer key detected'},
          'date_added':date.today().isoformat()
        })
    return out,skipped,sorted(categories) if categories else ['No category detected']

def norm(s): return re.sub(r'[^a-z0-9]+',' ',str(s).lower()).strip()

def main():
    existing=json.loads(BANK.read_text(encoding='utf-8')) if BANK.exists() else []
    ids={str(q.get('id')) for q in existing}; texts={norm(q.get('question','')) for q in existing}
    added=[]; files=[]; skipped=0; errors=[]
    for folder in FOLDERS:
        folder.mkdir(parents=True,exist_ok=True)
        for path in sorted(folder.rglob('*')):
            if not path.is_file() or path.name.startswith('~$'): continue
            ext=path.suffix.lower()
            if ext not in ('.pdf','.docx','.doc'): continue
            try:
                if ext=='.pdf': text=extract_pdf(path)
                elif ext=='.docx': text=extract_docx(path)
                else: text=extract_doc(path)
                records,missed,cat=parse_mcqs(text,path)
                before=len(added)
                for q in records:
                    fingerprint=norm(q['question'])
                    if q['id'] in ids or fingerprint in texts: continue
                    added.append(q);ids.add(q['id']);texts.add(fingerprint)
                skipped+=missed
                files.append({'file':str(path).replace('\\','/'),'categories':cat,'extracted':len(records),'added':len(added)-before,'unanswered_or_unparsed':missed,'status':'processed'})
                print(f'{path}: extracted {len(records)}, added {len(added)-before}, skipped {missed}')
            except Exception as exc:
                errors.append({'file':str(path),'error':str(exc)});print(f'ERROR {path}: {exc}')
    if added:
        BANK.write_text(json.dumps(existing+added,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'updated_on':date.today().isoformat(),'existing_before_import':len(existing),'added_this_run':len(added),'total_questions':len(existing)+len(added),'skipped_unanswered_or_unparsed':skipped,'files':files,'errors':errors,'note':'Only four-option MCQs with a detected answer key are auto-imported. Questions are categorized individually when possible and appended to the normal course bank. Review extracted content before formal assessment.'}
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
