# PlacementPrep AI — enhanced GitHub Pages project

A responsive placement-practice website with animated styling, company selection, question counts, MCQ tests, explanations, and a JSON question bank.

## Deploy to GitHub Pages
1. Upload the **contents** of this folder to the root of your GitHub repository.
2. Open **Settings → Pages**.
3. Select **Deploy from a branch**, branch `main`, folder `/ (root)`.
4. Save and open the published Pages URL.

## Current question bank
- `data/questions.json` contains the 26 original questions from the uploaded project plus 15 new original practice questions for pseudocode, logic, verbal ability, English grammar, and reading comprehension.
- Existing records were retained.
- Company-specific counts are computed from records whose `company` field exactly matches that company. A zero count is displayed as zero; general practice questions are never labelled as verified historical company questions.
- Each record carries a `source` object. Only mark a question as previously reported/verified when the reference supports that claim.

## Daily append-only update
The workflow `.github/workflows/daily-question-update.yml` runs daily at 02:00 India time and can also be started manually from **Actions**.

It reads:
- `data/inbox/questions.json` (for questions manually added to the ingestion queue), and
- optional public JSON feeds listed in the GitHub Actions repository variable `QUESTION_FEED_URLS` (comma-separated HTTPS URLs).

Each feed must return a JSON array using the question schema in `data/question-template.json`. New records are appended only; duplicate IDs and normalized question text are skipped. Existing records are never overwritten or deleted. The workflow validates the complete bank and commits changes using the repository's `GITHUB_TOKEN`.

### Configure public feeds
In GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable**.
- Name: `QUESTION_FEED_URLS`
- Value: comma-separated HTTPS URLs for feeds you own or are explicitly permitted to consume and redistribute.

A scheduled workflow does **not** automatically grant permission or access to CodeChef, GeeksforGeeks, LeetCode, HackerRank, GitHub, Google, Meta/Instagram/Facebook, LinkedIn, or Coursera. Configure only official/authorized APIs or feeds that permit the intended use. Do not scrape behind logins/paywalls, bypass anti-bot controls, or republish copyrighted question banks. For sources without an authorized feed, curate original practice questions and store source links/attribution where appropriate. Failed feeds are reported in the workflow log; the existing bank remains intact.

## Question schema
See `data/question-template.json`. `correct_answer` is a zero-based option index. The current quiz interface is MCQ-based and expects four options. Use descriptive/coding question types only after extending the test renderer/judge appropriately.

## Important GitHub Pages limitation
GitHub Pages is static hosting. The browser cannot safely commit to the repository or run a daily crawler. GitHub Actions performs scheduled ingestion and commits. Never place a GitHub personal access token, Gemini key, or other secret in frontend JavaScript.

Student practice history currently uses `localStorage` on the same browser. Cross-device student accounts and secure admin controls require a separate backend (for example Firebase or another authenticated service).

## Question quantity target
The requested 200–500 questions per company is a future content target, not a claim about the included starter database. Counts shown on the site are actual stored counts. Build toward the target using reviewed, attributed, legally reusable questions and authorized sources.


## Expanded language-wise MCQ collection
The dashboard now displays progress toward a target of 1,000 records for each configured programming language/subject. These are targets, not fabricated counts. Counts are computed from `data/questions.json`. A language selector is available in the custom test filters.

### Licensed public dataset importer
The daily workflow runs `scripts/import_open_datasets.py` before the general append-only feed importer. It imports only supported four-option, single-answer MCQs from the [CodePrep open interview question dataset](https://github.com/codeprepdev/codeprep-questions), which identifies its sample as CC-BY-4.0 and requires attribution to CodePrep (https://codeprep.dev). The importer checks the license field at runtime and refuses the import if the license changes. Its current sample covers JavaScript and Python among other technologies; it does **not** provide 1,000 questions for C, C++, Java, Kotlin, or every other language. Unsupported formats are skipped rather than forced into the MCQ interface.

### Add more authorized sources
Configure `QUESTION_FEED_URLS` as comma-separated HTTPS URLs returning JSON arrays in the project's question schema. Use only datasets or feeds whose licenses explicitly permit redistribution and automated retrieval. Do not scrape question pages from CodeChef, LeetCode, HackerRank, GeeksforGeeks, LinkedIn, Google, Meta, Instagram, Facebook, or Coursera unless the relevant terms/API/license permit storing and republishing the question text. Where redistribution is not permitted, store metadata and links or create original practice questions instead.

The workflow appends only new IDs and normalized question text. It never deletes or overwrites existing records. The 1,000-per-language progress indicator reflects actual records; reaching that target requires adding enough reviewed, properly licensed questions through the importer or authorized feeds.

## Google Search discovery and course-wise external MCQ libraries
The dashboard includes an **External MCQ Libraries** section with subject-wise links and provider-advertised counts. For example, CSE Gyan lists 300 C MCQs, 300 C++ MCQs, 280 Java MCQs, 280 Python MCQs, 400 JavaScript MCQs, 280 Data Structures MCQs, 520 DBMS MCQs, 360 Operating Systems MCQs and 280 Computer Networks MCQs. Its main page advertises 6,180 questions across 297 quizzes. CSQuiz advertises 16,000+ questions across 16 subjects. These are external provider counts, not local question-bank records; students open the source site to practise.

### Daily Google Search source discovery (optional)
The workflow can discover additional course-wise MCQ pages daily using Google Programmable Search JSON API. Add these repository **Actions secrets**:
- `GOOGLE_CSE_API_KEY`: API key for the Custom Search JSON API.
- `GOOGLE_CSE_CX`: Programmable Search Engine ID.

The script `scripts/discover_google_mcq_sources.py` saves source title, URL, search query and snippet to `data/discovered_mcq_sources.json`. It stores discovery metadata only; it does not scrape or republish copyrighted question text. Search results are candidates and must be checked for source quality and redistribution rights before importing question content. The local bank is updated only from licensed datasets, authorized feeds and reviewed inbox records.

### Current external sources
- [CSE Gyan course-wise MCQ library](https://csegyan.com/Quiz/csegyan-mcq/mcq.php) — provider advertises 6,180 questions across 297 quizzes.
- [CSQuiz](https://csquiz.in/) — provider advertises 16,000+ MCQs across 16 subjects.
- [MCQ Bytes](https://mcqbytes.in/subjects) — topic-wise collections for programming, DSA, DBMS and networks.

The counts displayed in the external-library cards are discovery references only. The main dashboard's **Question Bank** number remains the count of records physically stored in `data/questions.json`. Do not add external provider totals to the local bank total.


## In-page MCQ practice and online resource discovery (latest update)
The MCQ section now combines two clearly separated routes for students:

1. **Practise stored MCQs here:** starts the existing in-page timed quiz using records actually present in `data/questions.json`. The local question count is displayed and refreshed after loading the bank.
2. **Find online MCQs:** lets students choose a subject, provider (Google, GeeksforGeeks, CodeChef, HackerRank, LeetCode, GitHub or Coursera), question type and optional topic. It opens a targeted Google search in a new tab. Provider cards also link to their own practice pages, and Google-discovered resource links are displayed when available in `data/discovered_mcq_sources.json`.

### Why external question text is not automatically copied into the page
GitHub Pages is static and cannot safely proxy arbitrary websites, bypass CORS, authenticate to providers, or scrape content from the student's browser. CodeChef, LeetCode and HackerRank are primarily coding-practice platforms, not open MCQ feeds. Google Search provides discovery links and snippets; it does not grant rights to republish the underlying questions. The Custom Search JSON API requires an API key and search-engine ID, and Google currently notes that this API is closed to new customers; existing customers are expected to transition by January 1, 2027. See the [Google API overview](https://developers.google.com/custom-search/v1/overview).

The daily GitHub Actions workflow continues to import only question data from licensed datasets and authorized JSON feeds. For sources without redistribution permission, students can follow the in-page search links and practise on the original provider site. To show third-party question text and answers inside the same quiz interface, add an official API/export or a dataset license that explicitly allows storage and redistribution. Never put provider credentials or GitHub tokens in frontend JavaScript.

## Faculty upload of PDF and Word MCQ files (course-wise integration)

Faculty should upload PDF, DOCX, or DOC files directly into the repository folder `question-bank-upload/`. In GitHub, open that folder, choose **Add file → Upload files**, select the documents, and commit the changes. The `push` trigger watches this folder, so the GitHub Actions importer starts automatically after the commit. No separate upload website or student-facing PDF section is required.

Extracted questions are appended to `data/questions.json` and appear in the existing course-wise tiles and test filters (C, C++, Java, Python, DSA, Quantitative Aptitude, Logical Reasoning, Pseudocode, Verbal Ability, English Grammar, Reading Comprehension, DBMS, OS, Networks, etc.). Students practise them through the same normal MCQ interface as every other question. Imported questions contribute to the regular total and course-wise counts.

Supported files: text PDFs, scanned PDFs using OCR, DOCX, and legacy DOC. For automatic grading, questions must have four options labelled A–D and a clearly marked answer either beside each question or in an answer-key section. Questions with missing/ambiguous answers are reported for faculty review and are not assigned guessed answers. Mixed-topic documents are classified question-by-question when recognizable; separate course-named files give more reliable classification.

The workflow preserves existing questions, appends only new records, and skips duplicates. Uploaded source files remain in the GitHub repository; if the repository is public, those original files may be publicly accessible. Upload only material you own or are permitted to republish. See `question-bank-upload/README.md` for detailed instructions.


## Direct faculty upload from the GitHub Pages website (latest)
The dashboard includes a Faculty document upload panel. Faculty can select PDF, DOCX, or DOC files and upload them directly from the page to `question-bank-upload/<course>/` using the GitHub Contents API. The upload panel asks for the GitHub owner, repository, branch, and a temporary fine-grained PAT restricted to that repository with Contents read/write permission. The token is held only in JavaScript memory for the upload and cleared from the input afterward; it is not saved to localStorage, committed, or embedded in source code.

Each file is written under a unique timestamp/UUID filename, so an upload never overwrites an existing document. A push to `question-bank-upload/**` triggers the existing GitHub Actions document importer. The importer now uses the selected course folder to categorize extracted questions. Imported MCQs are appended to the regular `data/questions.json` bank and appear in the existing course practice tiles and filters. No separate student-facing PDF section is shown.

For a public GitHub Pages site, do not share a write token with students or publish it in the repository. Only trusted faculty should use this panel. Anyone possessing the token can write to the selected repository. For a production multi-faculty deployment, use a GitHub App or authenticated serverless backend instead of asking faculty to paste a PAT. The direct upload currently limits each file to 20 MB; large documents should be compressed/split or uploaded through GitHub's repository interface.
