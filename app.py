import os
from io import BytesIO
from typing import Literal
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from groq import APIError, Groq, RateLimitError
from pydantic import BaseModel, Field
from pypdf.errors import PyPdfError

from answer import NOT_FOUND, write_answer
from read_pdf import read_chunks
from search import build_index, search

MAX_FILE_MB = 20

load_dotenv()
app = FastAPI(title="ExamSage")
notes_by_id = {}  # kept in memory, so uploads are cleared when the server stops


class Question(BaseModel):
    notes_id: str
    question: str = Field(min_length=3, max_length=500)
    marks: Literal["5", "10"]


@app.post("/api/notes")
def upload_notes(file: UploadFile):
    data = file.file.read(MAX_FILE_MB * 1024 * 1024 + 1)
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"This file is too big. The limit is {MAX_FILE_MB} MB.")
    try:
        chunks = read_chunks(BytesIO(data))
    except PyPdfError:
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
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(503, "GROQ_API_KEY is missing. Add it to the .env file and restart.")

    pieces = search(notes, body.question)
    try:
        answer = write_answer(Groq(), body.question, body.marks, pieces)
    except RateLimitError:
        raise HTTPException(429, "Too many questions right now. Wait a minute and try again.")
    except APIError:
        raise HTTPException(502, "The AI service did not reply. Check your internet and API key.")

    found = NOT_FOUND not in answer
    sources = [{"page": p["page"], "text": p["text"]} for p in pieces] if found else []
    return {"answer": answer, "found": found, "sources": sources}


app.mount("/", StaticFiles(directory="static", html=True))
