import os
from io import BytesIO
from typing import Literal
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from groq import APIError, Groq, RateLimitError
from pydantic import BaseModel, Field
from pypdfium2 import PdfiumError
from pypdf.errors import DependencyError, PyPdfError

from answer import NOT_FOUND, write_answer
from papers import read_papers
from read_pdf import read_chunks
from search import build_index, search
from topics import find_topics

MAX_FILE_MB = 20

load_dotenv()
app = FastAPI(title="ExamSage")
notes_by_id = {}  # kept in memory, so uploads are cleared when the server stops


class Question(BaseModel):
    notes_id: str
    question: str = Field(min_length=3, max_length=500)
    marks: Literal["5", "10"]


def read_upload(file):
    data = file.file.read(MAX_FILE_MB * 1024 * 1024 + 1)
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"{file.filename} is too big. The limit is {MAX_FILE_MB} MB.")
    return data


def ask_ai(task, *args):
    """Run a function that calls Groq, and turn its errors into clear messages."""
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(503, "GROQ_API_KEY is missing. Add it to the .env file and restart.")
    try:
        return task(Groq(), *args)
    except RateLimitError:
        raise HTTPException(429, "Too many questions right now. Wait a minute and try again.")
    except APIError:
        raise HTTPException(502, "The AI service did not reply. Check your internet and API key.")


@app.post("/api/notes")
def upload_notes(file: UploadFile):
    data = read_upload(file)
    try:
        chunks = read_chunks(BytesIO(data))
    except (DependencyError, PyPdfError):
        raise HTTPException(400, "This file could not be read. Please choose a PDF without a password.")
    if not chunks:
        raise HTTPException(400, "No text was found in this PDF. It may be scanned pages.")

    notes_id = uuid4().hex
    notes_by_id[notes_id] = build_index(chunks, f"notes-{notes_id}")
    return {
        "notes_id": notes_id,
        "pages": len({chunk["page"] for chunk in chunks}),
        "pieces": len(chunks),
    }


@app.post("/api/answer")
def answer_question(body: Question):
    notes = notes_by_id.get(body.notes_id)
    if notes is None:
        raise HTTPException(404, "Please upload your notes again.")

    pieces = search(notes, body.question)
    answer = ask_ai(write_answer, body.question, body.marks, pieces)
    found = NOT_FOUND not in answer
    sources = [{"page": p["page"], "text": p["text"]} for p in pieces] if found else []
    return {"answer": answer, "found": found, "sources": sources}


@app.post("/api/topics")
def repeated_topics(files: list[UploadFile]):
    questions = []
    for file in files:
        try:
            questions += read_papers(read_upload(file), file.filename)
        except PdfiumError:
            raise HTTPException(400, f"{file.filename} could not be read. Please choose a PDF without a password.")

    papers = list(dict.fromkeys(question["paper"] for question in questions))
    if len(papers) < 2:
        raise HTTPException(400, f"Found {len(papers)} question paper(s). At least two are needed.")
    topics = find_topics(questions)
    return {"papers": papers, "questions": len(questions), "topics": topics}


app.mount("/", StaticFiles(directory="static", html=True))
