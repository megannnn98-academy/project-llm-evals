"""Сочиняет data/log.jsonl: две недели работы помощника.

Ответы, найденные статьи и баллы настоящие, их даёт rag.py. Поток вопросов, время, токены,
оценки пользователей и повторные вопросы придуманы генератором случайных чисел.

python data/make_log.py
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evals import cases, correct
from rag import REFUSAL, assistant
from search import bm25, corpus, words

# С девятого дня люди начинают спрашивать о том, чего в базе нет.
NEW = [
    "Можно ли заплатить пошлину в рассрочку?",
    "Дадут ли рассрочку на пошлину?",
    "Как оформить рассрочку?",
    "Рассрочка доступна студентам?",
]
rnd = random.Random(7)
known = list(cases.values())
popularity = [4 if c["kind"] == "fact" else 2 if c["kind"] == "condition" else 1 for c in known]
records = []
for day in range(1, 15):
    for _ in range(rnd.randint(52, 68)):
        if day >= 9 and rnd.random() < 0.25:
            question = rnd.choice(NEW)
            found, answer = assistant(question)
            good = answer == REFUSAL
        else:
            case = rnd.choices(known, popularity)[0]
            question = case["question"]
            found, answer = assistant(question)
            good = correct(answer, case)
        attempts = 1 + (rnd.random() < 0.06) + (rnd.random() < 0.02)
        reaction = rnd.random()
        records.append({
            "n": len(records) + 1,
            "day": day,
            "question": question,
            "found": found,
            "score": round(bm25(question, found[0]), 2) if found else 0.0,
            "answer": answer,
            "search_ms": round(rnd.lognormvariate(3.4, 0.3)),
            "model_ms": round(sum(rnd.lognormvariate(6.7, 0.45) for _ in range(attempts)) + 2000 * (attempts - 1)),
            "attempts": attempts,
            "tokens_in": (350 + 2 * sum(len(words(corpus[n])) for n in found)) * attempts,
            "tokens_out": 20 + 3 * len(words(answer)),
            "vote": ("up" if reaction < 0.04 else "down" if reaction < 0.05 else None) if good
            else ("up" if reaction < 0.02 else "down" if reaction < 0.14 else None),
            "asked_again": rnd.random() < (0.05 if good else 0.35),
            "good": good,
        })
(ROOT / "data/log.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
