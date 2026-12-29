# ExamSage: AI Exam Preparation Assistant (In Progress)

Ask questions from your own notes and get answers with page numbers.

- [x] Read PDFs and split them into overlapping pieces
- [x] Search by meaning
- [ ] Answers for 5 and 10 marks
- [ ] Find repeated topics in past papers
- [ ] Test on 30 questions

## Run it

1. `pip install pypdf chromadb`
2. Put your notes in the `data` folder as `notes.pdf`
3. `python search.py data/notes.pdf`, then type a question

The first run downloads a small embedding model (about 80 MB).
