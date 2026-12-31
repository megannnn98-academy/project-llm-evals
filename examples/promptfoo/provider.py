"""Помощник из rag.py для Promptfoo. Разобрано в уроке 23."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from rag import reply
from search import by_stems, by_words


def call_api(prompt, options, context):
    """options["config"] приходит из promptfooconfig.yaml."""
    search = {"stems": by_stems, "words": by_words}[options["config"]["search"]]
    found = search(prompt)[:3]
    return {"output": reply(prompt, found), "metadata": {"found": found}}
