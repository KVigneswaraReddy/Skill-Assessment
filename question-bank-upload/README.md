# Faculty MCQ upload folder

Upload your course-wise PDF, DOCX, or DOC question banks directly into this folder using GitHub: open this folder → **Add file → Upload files** → select documents → **Commit changes**.

The repository GitHub Actions workflow runs automatically after the commit. It extracts four-option MCQs with a clearly identifiable answer key and appends them to `data/questions.json`. Students will NOT see a separate PDF/Word section. Imported questions appear in the normal course tiles, category selector, language filter, custom tests, and question counts.

## Suggested file names
- `C_Programming.pdf`
- `DSA.docx`
- `Quantitative_Aptitude.pdf`
- `Logical_Reasoning.docx`
- `English_Grammar.pdf`
- `Verbal_Ability.docx`
- `Reading_Comprehension.pdf`

For mixed-topic documents, use a general filename such as `Placement_MCQ_Collection.pdf`; the importer will try to classify each question individually. Separate course-specific files give more reliable categorization.

## Supported formats and answer keys
- Text-based PDF, scanned/image PDF (OCR), DOCX, and legacy DOC.
- Four options labelled A–D.
- Answer beside each question (`Answer: B`) or a final answer-key section (`1-A, 2-C, 3-B`).
- Questions without a reliable answer key are not auto-graded or imported into the student test bank; they are listed in `data/document_import_report.json` for review.

Only upload documents you own or are authorized to use and republish. If this repository is public, uploaded source documents may also be publicly downloadable.
