"""Проверка помощника перед слиянием. Разобрана в уроке 26.

python evals.py          сравнить с data/baseline.json, код выхода 1 — сливать нельзя
python evals.py --save   записать текущий результат как новую точку отсчёта
"""
import json
import sys
from pathlib import Path

from rag import assistant

DATA = Path(__file__).parent / "data"
BASELINE = DATA / "baseline.json"
cases = {c["id"]: c for c in map(json.loads, (DATA / "cases.jsonl").read_text(encoding="utf-8").splitlines())}


def correct(answer, case):
    text = answer.casefold()
    return all(any(form in text for form in forms) for forms in case["facts"])


def evaluate(answer):
    """answer — функция «вопрос → ответ». Возвращает {номер вопроса: верно ли}."""
    return {i: correct(answer(case["question"]), case) for i, case in cases.items()}


def gate(old, new):
    """Причины не сливать. Пустой список — можно."""
    if old.keys() != new.keys():
        return ["набор вопросов изменился: запишите новую точку отсчёта отдельно"]
    broken = [i for i in new if old[i] and not new[i]]
    reasons = [f"сломался критический вопрос {i}: {cases[i]['question']}" for i in broken if cases[i]["critical"]]
    if sum(new.values()) < sum(old.values()):
        reasons.append(f"верных ответов стало меньше: было {sum(old.values())}, стало {sum(new.values())}")
    return reasons


def main(arguments):
    new = evaluate(lambda question: assistant(question)[1])
    if "--save" in arguments:
        BASELINE.write_text(json.dumps(new, indent=1) + "\n", encoding="utf-8")
        print("Записано:", sum(new.values()), "из", len(new))
        return 0
    old = json.loads(BASELINE.read_text(encoding="utf-8"))
    reasons = gate(old, new)
    print("Верно:", sum(new.values()), "из", len(new))
    for reason in reasons:
        print("НЕЛЬЗЯ:", reason)
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
