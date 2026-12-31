"""Вопросы и проверка из evals.py для Promptfoo. Разобрано в уроке 23."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals import cases, correct


def create_tests():
    return [{"description": f"{i} {case['kind']}", "vars": {"id": i, "question": case["question"]},
             "metadata": {"kind": case["kind"]}} for i, case in cases.items()]


def get_assert(output, context):
    case = cases[context["vars"]["id"]]
    right = correct(output, case)
    return {"pass": right, "score": float(right), "reason": f"Эталон: {case['reference']}"}
