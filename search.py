import sys

import chromadb

from read_pdf import read_chunks

RESULTS = 3


def build_index(chunks, name="notes"):
    """Store every piece in ChromaDB, which turns each one into an embedding."""
    collection = chromadb.EphemeralClient().create_collection(
        name, metadata={"hnsw:space": "cosine"}
    )
    for start in range(0, len(chunks), 100):
        batch = chunks[start:start + 100]
        collection.add(
            ids=[str(start + i) for i in range(len(batch))],
            documents=[chunk["text"] for chunk in batch],
            metadatas=[{"page": chunk["page"]} for chunk in batch],
        )
    return collection


def search(collection, question):
    """Return the pieces closest in meaning to the question, best first."""
    found = collection.query(
        query_texts=[question], n_results=min(RESULTS, collection.count())
    )
    return [
        {"page": meta["page"], "text": text, "distance": distance}
        for meta, text, distance in zip(
            found["metadatas"][0], found["documents"][0], found["distances"][0]
        )
    ]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python search.py data/notes.pdf")

    chunks = read_chunks(sys.argv[1])
    if not chunks:
        sys.exit("No text found in this PDF. It may be scanned.")

    print("Preparing your notes...")
    notes = build_index(chunks)
    print(f"Ready. {notes.count()} pieces stored.")

    while True:
        question = input("\nAsk a question (or press Enter to stop): ").strip()
        if not question:
            break
        for result in search(notes, question):
            print(f"\nPage {result['page']} (distance {result['distance']:.2f})")
            print(result["text"][:300])
