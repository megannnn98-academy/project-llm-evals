"""Помощник из rag.py с записью в Langfuse. Разобрано в уроке 25.

Нужны переменные LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY и LANGFUSE_BASE_URL.

python examples/langfuse_rag.py             один вопрос с оценкой
python examples/langfuse_rag.py experiment  прогон всех вопросов
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langfuse import Evaluation, Langfuse, observe, propagate_attributes

from evals import cases, correct
from rag import reply
from search import bm25, by_stems

PERSONAL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d ()-]{8,}\d")


def hide(data, **_):
    """Прячет почту и телефоны до отправки. Вызывается для всего, что уходит в Langfuse."""
    if isinstance(data, str):
        return PERSONAL.sub("[скрыто]", data)
    if isinstance(data, dict):
        return {key: hide(value) for key, value in data.items()}
    if isinstance(data, (list, tuple)):
        return [hide(value) for value in data]
    return data


langfuse = Langfuse(mask=hide)


@observe(as_type="retriever")
def find(question):
    found = by_stems(question)[:3]
    langfuse.update_current_span(metadata={"scores": {n: round(bm25(question, n), 2) for n in found}})
    return found


@observe()
def compose(question, found):
    return reply(question, found)


@observe(name="вопрос")
def ask(question, session):
    with propagate_attributes(session_id=session, version="top3", tags=["course"]):
        return compose(question, find(question)), langfuse.get_current_trace_id()


def facts(*, input, output, metadata, **_):
    return Evaluation(name="facts", value=float(correct(output, cases[metadata["id"]])))


def total(*, item_results, **_):
    values = [e.value for item in item_results for e in item.evaluations if e.name == "facts"]
    return Evaluation(name="верно", value=sum(values), comment=f"из {len(values)}")


def experiment():
    return langfuse.run_experiment(
        name="три статьи",
        data=[{"input": c["question"], "expected_output": c["reference"], "metadata": {"id": i}}
              for i, c in cases.items()],
        task=lambda *, item, **_: compose(item["input"], find(item["input"])),
        evaluators=[facts],
        run_evaluators=[total],
    )


if __name__ == "__main__":
    if "experiment" in sys.argv:
        print(experiment().format())
    else:
        answer, trace = ask("Я студент. Нужно ли платить пошлину? Пишите на me@example.com", session="разговор-1")
        print(answer)
        langfuse.create_score(trace_id=trace, name="палец", value=1, data_type="BOOLEAN")
    langfuse.flush()
