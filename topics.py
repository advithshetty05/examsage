import re
from collections import defaultdict

# Words that appear in many exam questions but do not name a topic.
COMMON_WORDS = set("""
a an and any are as at be between by do does for from given has have how if in into is it its life lifecycle of on one or that the
their them these this those three to two using was what when which why will with your
advantages affect algorithm algorithms analyze application applications applied apply approach approaches aspects basic
benefits brief briefly challenges characteristics compare components compute concept concepts considerations consider
construct define demonstrate derive describe design detail details determine develop diagram diagrams differences
different differentiate discuss distinguish draw enhance evaluate example examples explain features fields find following
fundamentals general generate give help illustrate importance important involved limitations list main mention method
methods model models necessary neat need needs note obtain outline overview phase phases principle principles procedure
process properties purpose real reasons requirements role rules show short significance solve standard state steps
strength strengths structure suggest suitable summarize system systems technique techniques types use used user various
work working world write
""".split())
MAX_QUESTIONS = 8  # a phrase in more questions than this is usually a whole chapter


def singular(word):
    keep = len(word) < 5 or not word.endswith("s") or word.endswith(("ss", "us", "is"))
    return word if keep else word[:-1]


def find_short_forms(texts):
    """Find pairs like LSB = least significant bit, so both count as one topic."""
    short_forms = {word for text in texts for word in re.findall(r"\b[A-Z]{2,6}\b", text)}
    meanings = {}
    for text in texts:
        words = re.findall(r"[A-Za-z]+", text)
        for short in (short for short in short_forms if len(short) > 2):
            for start in range(len(words) - len(short) + 1):
                group = words[start:start + len(short)]
                if all(len(word) > 1 and word[0].upper() == letter for word, letter in zip(group, short)):
                    meanings.setdefault(short, " ".join(singular(word.lower()) for word in group))
    return short_forms, meanings


def split_groups(text, meanings):
    """Split a question into groups of useful words, cutting at common words and symbols."""
    text = " ".join(singular(word.lower()) for word in re.findall(r"[A-Za-z]+|[^\sA-Za-z-]", text))
    for short, meaning in meanings.items():
        text = re.sub(rf"\b{meaning}\b", short.lower(), text)

    groups = [[]]
    for word in text.split():
        if word in COMMON_WORDS or not word.isalpha() or len(word) < 2:
            groups.append([])
        else:
            groups[-1].append(word)
    return [tuple(group) for group in groups if group]


def contains(longer, shorter):
    return any(longer[i:i + len(shorter)] == shorter for i in range(len(longer) - len(shorter) + 1))


def find_topics(questions):
    """Find topics that appear in two or more papers, and the questions about each one."""
    texts = [question["text"] for question in questions]
    short_forms, meanings = find_short_forms(texts)
    common = {singular(word) for word in COMMON_WORDS}

    where, first = defaultdict(set), set()
    for number, text in enumerate(texts):
        groups = split_groups(text, meanings)
        first.update(groups[:1])
        for group in groups:
            for size in range(1, 5):
                for start in range(len(group) - size + 1):
                    where[group[start:start + size]].add(number)

    def papers(numbers):
        return len({questions[number]["paper"] for number in numbers})

    def is_short_form(phrase):
        return len(phrase) == 1 and len(phrase[0]) > 2 and phrase[0].upper() in short_forms

    # One word names a topic only if it is a short form (RSA) or is asked about by itself ("What is Watermarking?").
    phrases = {
        phrase: numbers for phrase, numbers in where.items()
        if papers(numbers) > 1 and phrase[0] not in common and phrase[-1] not in common
        and (len(phrase) > 1 or is_short_form(phrase) or phrase in first)
    }

    # Narrow topics first. A phrase is kept if it is a short form or adds a question that no topic has yet.
    chosen, covered = {}, set()
    order = sorted(phrases, key=lambda p: (len(phrases[p]) > MAX_QUESTIONS, -papers(phrases[p]), -len(phrases[p]), -len(p), p))
    for phrase in order:
        numbers = phrases[phrase]
        narrower = [other for other in phrases if len(other) > len(phrase) and contains(other, phrase)]
        if len(numbers) > MAX_QUESTIONS and len(narrower) > 1:
            continue
        if is_short_form(phrase) or numbers - covered:
            chosen[phrase] = numbers
            covered |= numbers

    topics = []
    for phrase, numbers in chosen.items():
        name = " ".join(word.upper() if word.upper() in short_forms else word.capitalize() for word in phrase)
        if name in meanings:
            name = f"{meanings[name].title()} ({name})"
        topics.append({
            "name": name,
            "papers": papers(numbers),
            "questions": [questions[number] for number in sorted(numbers)],
        })
    return sorted(topics, key=lambda topic: (-topic["papers"], -len(topic["questions"]), topic["name"]))
