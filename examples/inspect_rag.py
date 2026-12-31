"""Помощник из rag.py под присмотром Inspect AI. Разобрано в уроке 22.

inspect eval examples/inspect_rag.py --model none
inspect eval examples/inspect_rag.py -T ask_model=true --model groq/openai/gpt-oss-20b --limit 5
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
from search import by_stems, corpus


@solver
def our_assistant():
    async def solve(state, generate):
        found, state.output.completion = assistant(state.input_text)
        state.metadata["found"] = found
        return state

    return solve


@solver
def model_assistant():
    async def solve(state, generate):
        found = by_stems(state.input_text)[:3]
        state.metadata["found"] = found
        rules_text = "\n".join(corpus[n] for n in found)
        state.user_prompt.text = (
            "Ответь одним предложением и только по этим правилам. "
            f"Если ответа в них нет, так и скажи.\n\n{rules_text}\n\nВопрос: {state.input_text}")
        return await generate(state)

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
def rules(ask_model=False):
    return Task(
        dataset=[Sample(id=i, input=c["question"], target=c["reference"],
                        metadata={"kind": c["kind"], "group": c["group"]}) for i, c in cases.items()],
        solver=model_assistant() if ask_model else our_assistant(),
        scorer=facts(),
    )
