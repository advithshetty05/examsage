import os
import sys

from dotenv import load_dotenv
from groq import APIError, Groq

from read_pdf import read_chunks
from search import build_index, search

MODEL = "openai/gpt-oss-120b"
NOT_FOUND = "This is not in your notes."
LENGTH = {
    "5": "about 120 words, with 4 or 5 clear points",
    "10": "about 280 words, with a short introduction, 7 or 8 clear points and a conclusion",
}


def build_prompt(question, marks, pieces):
    """Put the retrieved pieces and the question into one prompt."""
    notes = "\n\n".join(f"[Page {piece['page']}]\n{piece['text']}" for piece in pieces)
    return (
        f"Notes:\n{notes}\n\n"
        f"Question ({marks} marks): {question}\n\n"
        f"Write an exam answer of {LENGTH[marks]}. "
        "Use only the notes above. After each point, write its page like (page 3). "
        "If the notes have only part of the answer, give that part and say what is missing. "
        f'If the notes do not answer the question, reply only: "{NOT_FOUND}" '
        "Use plain text, without tables or markdown symbols."
    )


def write_answer(client, question, marks, pieces):
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You help a student prepare for exams using their own notes."},
            {"role": "user", "content": build_prompt(question, marks, pieces)},
        ],
        temperature=0.2,
        reasoning_effort="low",
        max_completion_tokens=2000,
    )
    return response.choices[0].message.content.strip()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python answer.py data/notes.pdf")

    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is missing. Add it to the .env file.")

    chunks = read_chunks(sys.argv[1])
    if not chunks:
        sys.exit("No text found in this PDF. It may be scanned.")

    print("Preparing your notes...")
    notes = build_index(chunks)
    client = Groq()

    while True:
        question = input("\nAsk a question (or press Enter to stop): ").strip()
        if not question:
            break
        marks = input("Marks (5 or 10): ").strip()
        if marks not in LENGTH:
            print("Please type 5 or 10.")
            continue

        pieces = search(notes, question)
        try:
            answer = write_answer(client, question, marks, pieces)
        except APIError as error:
            print(f"Groq error: {error}")
            continue

        print(f"\n{answer}")
        if NOT_FOUND not in answer:
            pages = sorted({piece["page"] for piece in pieces})
            print("\nPages searched for this answer:", ", ".join(map(str, pages)))
