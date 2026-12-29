# ExamSage: AI Exam Preparation Assistant (In Progress)

Ask questions from your own notes and get answers with page numbers.

- [x] Read PDFs and split them into overlapping pieces
- [x] Search by meaning
- [x] Answers for 5 and 10 marks
- [ ] Find repeated topics in past papers
- [ ] Test on 30 questions

## Run it

1. `pip install pypdf chromadb groq python-dotenv`
2. Put your notes in the `data` folder as `notes.pdf`
3. Create a file named `.env` with `GROQ_API_KEY=your_key`
4. `python answer.py data/notes.pdf`, then type a question and the marks

To see only the matching notes, run `python search.py data/notes.pdf`.

The first run downloads a small embedding model (about 80 MB).
