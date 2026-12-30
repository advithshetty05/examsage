# ExamSage: AI Exam Preparation Assistant

Upload your notes, ask an exam question and get a 5 or 10 mark answer from your own notes, with page numbers. If the notes do not have the answer, ExamSage says so and does not guess.

![An answer with page numbers](docs/answer.png)

It also reads past question papers, even scanned ones, and lists the topics that repeat.

![Topics that repeat in past papers](docs/topics.png)

## How it works

1. **Read:** `pypdf` reads the notes. Each page is split into pieces of 200 words, and each piece shares 40 words with the next one.
2. **Search:** each question is searched by meaning (embeddings in ChromaDB) and by exact words (BM25). The two results are joined.
3. **Answer:** the best pieces go to an LLM on Groq, which must answer only from them and give the page of each point.
4. **Repeated topics:** RapidOCR reads the question papers. Python code, not the LLM, groups and counts the topics, so the counts are the same every time.

## Test

`evaluate.py` asks 30 questions about a 255 page set of notes: 25 that the notes answer and 5 that they do not. Each answer was then compared with the notes.

| Check | First version | Final version |
|---|---|---|
| Search found a correct page | 25 of 25 | 25 of 25 |
| Answer is complete and correct | 15 of 25 | 21 of 25 |
| Answer has a mistake or a missing part | 8 of 25 | 3 of 25 |
| No answer, although the notes have one | 2 of 25 | 1 of 25 |
| Says "This is not in your notes" when it should | 5 of 5 | 5 of 5 |

The first version searched only by meaning. The final version also searches by exact words and reads the text that comes just after each result.

The search was improved with these same questions, so the score can be lower on other notes.

## Run it

1. `pip install -r requirements.txt`
2. Create a file named `.env` with `GROQ_API_KEY=your_key`
3. `python -m uvicorn app:app`
4. Open http://127.0.0.1:8000

The first run downloads a small embedding model (about 80 MB).

## Limits

- Notes must have typed text. Question papers can be scanned.
- Question papers must be in the VTU format.
- Answers that are spread over many pages can be incomplete.
- Small power numbers can be lost when the PDF is read, so check formulas in the notes.

## Built with

Python, FastAPI, ChromaDB, BM25, Groq LLM API, RapidOCR, pypdf, HTML, CSS and JavaScript
