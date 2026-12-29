import sys
from pypdf import PdfReader

CHUNK_WORDS = 200   # size of one piece
OVERLAP = 40        # words repeated in the next piece, so no idea is cut in half


def read_chunks(path):
    """Split a PDF into small pieces, and remember the page of each one."""
    chunks = []
    for page_number, page in enumerate(PdfReader(path).pages, start=1):
        words = (page.extract_text() or "").split()
        for start in range(0, len(words), CHUNK_WORDS - OVERLAP):
            chunks.append({
                "page": page_number,
                "text": " ".join(words[start:start + CHUNK_WORDS]),
            })
            if start + CHUNK_WORDS >= len(words):
                break
    return chunks


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Use it like this: python read_pdf.py data/notes.pdf")
    chunks = read_chunks(sys.argv[1])
    if not chunks:
        sys.exit("No text found. This PDF is probably scanned images.")
    print(f"Pages with text: {len({c['page'] for c in chunks})}")
    print(f"Pieces: {len(chunks)}")
    print(f"\nFirst piece (page {chunks[0]['page']}):\n{chunks[0]['text'][:300]}")
