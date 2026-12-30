# ExamSage: AI Exam Preparation Assistant (In Progress)

Ask questions from your own notes and get answers with page numbers.

- [x] Read PDFs and split them into overlapping pieces
- [x] Search by meaning
- [x] Answers for 5 and 10 marks
- [x] Website to upload notes and ask questions
- [x] Find repeated topics in past papers
- [ ] Test on 30 questions

## Run it

1. `pip install -r requirements.txt`
2. Create a file named `.env` with `GROQ_API_KEY=your_key`
3. `python -m uvicorn app:app`
4. Open http://127.0.0.1:8000

The first run downloads a small embedding model (about 80 MB).

Repeated topics need two or more VTU question papers. Scanned papers are read with OCR.
The topics are found by code in `topics.py`, without an LLM, so the counts are the same every time.

## Built with

Python, FastAPI, ChromaDB, Groq LLM API, RapidOCR, pypdf, HTML, CSS and JavaScript
