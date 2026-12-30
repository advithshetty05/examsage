import re
import sys

import chromadb
from rank_bm25 import BM25Okapi

from read_pdf import read_chunks
from topics import COMMON_WORDS, singular

RESULTS = 4  # best pieces for each question
CANDIDATES = 20  # pieces compared from each kind of search


def keywords(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [singular(word) for word in words if word not in COMMON_WORDS]


class Notes:
    """The pieces of one PDF, ready for search by meaning (ChromaDB) and by words (BM25)."""

    def __init__(self, chunks, name="notes"):
        self.chunks = chunks
        self.words = BM25Okapi([keywords(chunk["text"]) or ["-"] for chunk in chunks])
        self.meaning = chromadb.EphemeralClient().create_collection(
            name, metadata={"hnsw:space": "cosine"}
        )
        for start in range(0, len(chunks), 100):
            batch = chunks[start:start + 100]
            self.meaning.add(
                ids=[str(start + i) for i in range(len(batch))],
                documents=[chunk["text"] for chunk in batch],
            )

    def by_meaning(self, question):
        count = min(CANDIDATES, len(self.chunks))
        found = self.meaning.query(query_texts=[question], n_results=count)
        return [int(number) for number in found["ids"][0]]

    def by_words(self, question):
        scores = self.words.get_scores(keywords(question))
        best = sorted(range(len(scores)), key=lambda number: -scores[number])
        return [number for number in best[:CANDIDATES] if scores[number] > 0]

    def search(self, question):
        """Join both rankings, then add the piece after each result, because answers often continue there."""
        meaning, words = self.by_meaning(question), self.by_words(question)
        points = {}
        for ranking in (meaning, words):
            for rank, number in enumerate(ranking):
                points[number] = points.get(number, 0) + 1 / (10 + rank)

        # The top result of each search is always kept, even if the other search did not find it.
        best = sorted(points, key=lambda number: -points[number])[:RESULTS] + meaning[:1] + words[:1]
        numbers = {number + step for number in best for step in (0, 1) if number + step < len(self.chunks)}
        return [self.chunks[number] for number in sorted(numbers)]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python search.py data/notes.pdf")

    chunks = read_chunks(sys.argv[1])
    if not chunks:
        sys.exit("No text found in this PDF. It may be scanned.")

    print("Preparing your notes...")
    notes = Notes(chunks)
    print(f"Ready. {len(chunks)} pieces stored.")

    while True:
        question = input("\nAsk a question (or press Enter to stop): ").strip()
        if not question:
            break
        for piece in notes.search(question):
            print(f"\nPage {piece['page']}")
            print(piece["text"][:300])
