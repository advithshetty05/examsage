# ExamSage: AI Exam Preparation Assistant (In Progress)

Ask questions from your own notes and get answers with page numbers.

- [x] Read PDFs and split them into overlapping pieces
- [x] Search by meaning
- [x] Answers for 5 and 10 marks
- [x] Website to upload notes and ask questions
- [ ] Find repeated topics in past papers
- [ ] Test on 30 questions

## Run it

1. `pip install -r requirements.txt`
2. Create a file named `.env` with `GROQ_API_KEY=your_key`
3. `python -m uvicorn app:app`
4. Open http://127.0.0.1:8000

The first run downloads a small embedding model (about 80 MB).

## Built with

Python, FastAPI, ChromaDB, Groq LLM API, pypdf, HTML, CSS and JavaScript
