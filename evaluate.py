"""Test ExamSage on 30 questions: 25 with answers in the notes and 5 without."""
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import APIError, Groq

from answer import NOT_FOUND, write_answer
from read_pdf import read_chunks
from search import Notes

SAVED = Path("data/answers.json")
REPORT = Path("data/results.txt")
WAIT_SECONDS = 35  # keeps us under the free Groq limit of tokens per minute


def main(notes_path):
    load_dotenv()
    tests = json.loads(Path("questions.json").read_text(encoding="utf-8"))
    print("Preparing the notes. This can take a few minutes...")
    notes = Notes(read_chunks(notes_path))

    # Part 1: does search find a correct page? This does not use Groq.
    for test in tests:
        test["pieces"] = notes.search(test["question"])
        test["found_pages"] = [piece["page"] for piece in test["pieces"]]
    in_notes = [test for test in tests if test["pages"]]
    hits = [test for test in in_notes if set(test["pages"]) & set(test["found_pages"])]
    print(f"\nSearch found a correct page for {len(hits)} of {len(in_notes)} questions.")
    for test in in_notes:
        if test not in hits:
            print(f"  Missed: {test['question']} (found {test['found_pages']}, correct {test['pages']})")

    # Part 2: write the answers. Finished answers are saved, so the test can continue after a stop.
    saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}
    client = Groq(max_retries=5)
    print(f"\nWriting {len(tests)} answers. This takes about {len(tests) * WAIT_SECONDS // 60 + 2} minutes.")
    for number, test in enumerate(tests, start=1):
        old = saved.get(test["question"])
        if not old or old["found_pages"] != test["found_pages"]:
            try:
                answer = write_answer(client, test["question"], "5", test["pieces"])
            except APIError as error:
                sys.exit(f"Groq error: {error}\nRun the same command later to continue.")
            saved[test["question"]] = {"found_pages": test["found_pages"], "answer": answer}
            SAVED.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
            if number < len(tests):
                time.sleep(WAIT_SECONDS)
        test["answer"] = saved[test["question"]]["answer"]
        print(f"  {number} of {len(tests)} done")

    outside = [test for test in tests if not test["pages"]]
    refused = sum(NOT_FOUND in test["answer"] for test in outside)
    answered = sum(NOT_FOUND not in test["answer"] for test in in_notes)
    summary = (
        f"Search found a correct page: {len(hits)} of {len(in_notes)}\n"
        f"Gave an answer when the notes have one: {answered} of {len(in_notes)}\n"
        f"Said 'not in your notes' when they do not: {refused} of {len(outside)}\n"
    )
    details = "\n".join(
        f"{'=' * 70}\n{number}. {test['question']}\n"
        f"Correct pages: {test['pages'] or 'not in the notes'} | Pages found: {test['found_pages']}\n\n"
        f"{test['answer']}\n"
        for number, test in enumerate(tests, start=1)
    )
    REPORT.write_text(f"{summary}\n{details}", encoding="utf-8")
    print(f"\n{summary}\nAll answers are in {REPORT}. Read them and check each one with the notes.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python evaluate.py data/dsp_notes.pdf")
    main(sys.argv[1])
