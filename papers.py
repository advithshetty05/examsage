import re
import sys

import numpy as np
import pypdfium2 as pdfium
import wordninja
from rapidocr_onnxruntime import RapidOCR

from topics import find_topics

SCALE = 2.5  # makes the page image bigger, so OCR can read small text
ocr = RapidOCR()


def fix_spaces(text):
    """OCR often joins words, like 'neatdiagram'. Split them again."""
    def split_word(match):
        parts = wordninja.split(match.group())
        return match.group() if any(len(part) == 1 and part not in "aA" for part in parts) else " ".join(parts)

    def split_short_form(match):
        # "IPsecurity" is IP + security, but "RSAAlgorithm" is RSA + Algorithm.
        capitals, rest = match.groups()
        if len(wordninja.split(capitals[-1] + rest)) < len(wordninja.split(rest)):
            return f"{capitals[:-1]} {capitals[-1]}{rest}"
        return f"{capitals} {rest}"

    text = re.sub(r"([A-Z]{2,})([a-z]{4,})", split_short_form, text)
    text = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[a-z]{2})(?=\d)|(?<=\d)(?=[a-z]{2})", " ", text)
    text = re.sub(r"(?<=[,.?:)])(?=[A-Za-z])|(?<=[A-Za-z])(?=\()", " ", text)
    text = re.sub(r"[A-Za-z]?[a-z]{5,}", split_word, text)
    return text.replace(" an eat ", " a neat ")


def read_page(image):
    """Return (paper name or None, questions) for one page of a VTU question paper."""
    lines, _ = ocr(image)
    width = image.shape[1]
    items = [
        {"text": text.strip(), "left": box[0][0] / width, "right": box[2][0] / width,
         "top": box[0][1], "middle": (box[0][1] + box[2][1]) / 2, "height": box[2][1] - box[0][1]}
        for box, text, _ in lines or []
    ]

    paper = None
    for item in items:
        header = re.search(r"Examination,?\s*(.*20\d\d)", item["text"])
        if header:
            paper = re.sub(r"(?<=[A-Za-z])(?=20\d\d)", " ", header.group(1))

    # Every question has one course outcome (CO1 to CO5) beside its first line.
    questions = [
        {"middle": item["middle"], "column": item["left"], "end": float("inf"), "parts": [], "marks": None}
        for item in sorted(items, key=lambda item: item["middle"])
        if re.fullmatch(r"C[O0]+\d", item["text"]) and item["left"] > 0.7
    ]
    ends = [item["middle"] for item in items
            if re.fullmatch(r"OR|Module.*|\d\s*of\s*\d|.*\*{2,}.*", item["text"])]

    for current, following in zip(questions, questions[1:]):
        current["end"] = following["middle"]
    for question in questions:
        question["end"] = min([question["end"]] + [end for end in ends if end > question["middle"]])

    for item in sorted(items, key=lambda item: (round(item["middle"] / 12), item["left"])):
        for question in questions:
            same_row = abs(item["middle"] - question["middle"]) < item["height"] * 0.6
            if not same_row and not question["middle"] < item["middle"] < question["end"] - item["height"] * 0.6:
                continue
            # From left to right: question number, letter, question, marks, level, CO.
            before_co = question["column"] - item["left"]
            if same_row and 0.06 < before_co < 0.1 and re.fullmatch(r"\d{1,2}", item["text"]):
                question["marks"] = int(item["text"])
            elif item["left"] > 0.15 and before_co > 0.1 and not re.fullmatch(r"[a-dA-D]\W?", item["text"]):
                question["parts"].append(item["text"])
            break

    return paper, [
        {"text": fix_spaces(" ".join(question["parts"])), "marks": question["marks"]}
        for question in questions if question["parts"]
    ]


def read_papers(pdf, default_name="Paper 1"):
    """Read every question from a PDF that holds one or more question papers."""
    questions, paper = [], default_name
    document = pdfium.PdfDocument(pdf)
    for page in document:
        image = np.array(page.render(scale=SCALE).to_pil().convert("RGB"))
        name, found = read_page(image)
        paper = name or paper
        questions += [{"paper": paper, **question} for question in found]
    document.close()
    rejoin_letters(questions)
    return questions


def rejoin_letters(questions):
    """Fix 'BPCSS teganography' when another question has the word 'steganography'."""
    known = {word.lower() for question in questions for word in re.findall(r"[A-Za-z]+", question["text"])}

    def fix(match):
        word = match[2] + match[3]
        return f"{match[1]} {word}" if word.lower() in known else match[0]

    for question in questions:
        question["text"] = re.sub(r"\b([A-Z]{2,})([A-Z]) ([a-z]{4,})\b", fix, question["text"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python papers.py data/papers.pdf")

    print("Reading the papers. This can take a minute...")
    questions = read_papers(sys.argv[1])
    papers = list(dict.fromkeys(question["paper"] for question in questions))
    print(f"Found {len(questions)} questions in {len(papers)} papers: {', '.join(papers)}")
    if len(papers) < 2:
        sys.exit("At least two papers are needed to find repeated topics.")

    topics = find_topics(questions)
    print("\nRepeated topics:")
    for topic in topics:
        print(f"  {topic['papers']} of {len(papers)}  {topic['name']}")
    for topic in topics:
        print(f"\n{topic['name']}: {topic['papers']} of {len(papers)} papers")
        for question in topic["questions"]:
            print(f"  - {question['paper']}: {question['text']}")
