"""Считает data/similarity.json: близость ответов и эталонов по векторам слов.

pip install "spacy>=3.8,<3.9" pymorphy3
python -m spacy download ru_core_news_md
python data/make_similarity.py
"""
import json
from pathlib import Path

import spacy

DATA = Path(__file__).parent
MODEL = "ru_core_news_md"
EXAMPLES = [
    ["Срок можно восстановить.", "Срок нельзя восстановить."],
    ["10 дней со дня получения решения.", "20 дней со дня получения решения."],
    ["300 рублей.", "Триста рублей."],
    ["Нет, студенты пошлину не платят.", "Студенты освобождены от сбора."],
]


def read(name):
    return [json.loads(line) for line in (DATA / name).read_text(encoding="utf-8").splitlines()]


nlp = spacy.load(MODEL)


def similarity(first, second):
    return min(1.0, round(float(nlp(first).similarity(nlp(second))), 3))


references = {case["id"]: case["reference"] for case in read("cases.jsonl")}
result = {
    "model": f"{MODEL} {nlp.meta['version']}",
    "answers": {
        f"{a['id']}{a['version']}": similarity(a["answer"], references[a["id"]])
        for a in read("answers.jsonl")
    },
    "examples": [[*pair, similarity(*pair)] for pair in EXAMPLES],
}
text = json.dumps(result, ensure_ascii=False, indent=1)
(DATA / "similarity.json").write_text(text + "\n", encoding="utf-8")
