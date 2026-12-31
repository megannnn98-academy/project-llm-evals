"""Помощник из rag.py под присмотром Inspect AI. Разобрано в уроке 22.

inspect eval examples/inspect_rag.py --model none
inspect view
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, grouped, scorer, stderr
from inspect_ai.solver import solver

from evals import cases, correct
from rag import assistant


@solver
def our_assistant():
    async def solve(state, generate):
        found, state.output.completion = assistant(state.input_text)
        state.metadata["found"] = found
        return state

    return solve


@scorer(metrics=[grouped(accuracy(), "kind"), stderr(cluster="group")])
def facts():
    async def score(state, target):
        answer = state.output.completion
        right = correct(answer, cases[state.sample_id])
        return Score(value=CORRECT if right else INCORRECT, answer=answer,
                     explanation=f"Эталон: {target.text} Статьи: {state.metadata['found']}")

    return score


@task
def rules():
    return Task(
        dataset=[Sample(id=i, input=c["question"], target=c["reference"],
                        metadata={"kind": c["kind"], "group": c["group"]}) for i, c in cases.items()],
        solver=our_assistant(),
        scorer=facts(),
    )
