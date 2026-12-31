"""Помощник без модели. Как он устроен, разобрано в уроке 16."""
import re

from search import by_stems, corpus, stems, weight

REFUSAL = "В правилах об этом не сказано."


def reply(question, found):
    """Отвечает предложением, в котором больше всего важных слов вопроса."""
    asked = set(stems(question))
    # Первое предложение статьи — её заголовок, отвечать им нельзя.
    sentences = [s for n in found for s in re.split(r"(?<=\.) ", corpus[n])[1:]]
    if not sentences:
        return REFUSAL
    return max(sentences, key=lambda s: sum(weight(stem) for stem in asked & set(stems(s))))


def assistant(question):
    found = by_stems(question)[:3]
    return found, reply(question, found)
