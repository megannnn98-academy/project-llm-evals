"""Два поиска по data/corpus.json. Как они устроены, разобрано в уроке 12."""
import json, math, re
from collections import Counter
from pathlib import Path

corpus = json.loads((Path(__file__).parent / "data/corpus.json").read_text(encoding="utf-8"))


def words(text):
    return re.findall(r"\w+", text.casefold())


def stems(text):
    return [word[:5] for word in words(text) if len(word) > 2]


def rank(score):
    """Номера статей от лучшей к худшей. Нулевые не берём, при равенстве — порядок в базе."""
    return [n for n in sorted(corpus, key=score, reverse=True) if score(n) > 0]


def by_words(question):
    asked = set(words(question))
    return rank(lambda n: len(asked & set(words(corpus[n]))))


index = {n: Counter(stems(text)) for n, text in corpus.items()}
average = sum(sum(counts.values()) for counts in index.values()) / len(index)


def weight(stem):
    having = sum(stem in counts for counts in index.values())
    return math.log(1 + (len(index) - having + 0.5) / (having + 0.5))


def bm25(question, n):
    counts, total = index[n], 0.0
    length = sum(counts.values()) / average
    for stem in set(stems(question)):
        total += weight(stem) * counts[stem] * 2.5 / (counts[stem] + 1.5 * (0.25 + 0.75 * length))
    return total


def by_stems(question):
    return rank(lambda n: bm25(question, n))
