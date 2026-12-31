"""Код уроков начиная со второго выполняется, а показанный в тексте вывод совпадает с настоящим."""
import contextlib
import io
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
# В уроке 1 вывод не показан.
LESSONS = [path for path in sorted(ROOT.glob("lesson-*.md")) if path.stem != "lesson-01"]
# Блок с кодом и, если он есть, вывод сразу после него.
CODE = re.compile(r"(```+)python\n(.*?)\1\n(?:\n```text\n(.*?)```\n)?", re.S)


def outputs(text):
    """Пары «настоящий вывод, показанный вывод» для всех блоков урока по порядку."""
    names = {}
    for _, code, shown in CODE.findall(text):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            exec(compile(code, "урок", "exec"), names)
        # Пробелы в конце строк в Markdown не видны.
        yield re.sub(r"[ \t]+\n", "\n", printed.getvalue()), shown


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda path: path.stem)
def test_code_prints_what_the_lesson_shows(lesson, monkeypatch):
    monkeypatch.chdir(ROOT)
    for printed, shown in outputs(lesson.read_text(encoding="utf-8")):
        assert printed == shown


@pytest.mark.parametrize("page", [ROOT / "README.md", *sorted(ROOT.glob("lesson-*.md"))], ids=lambda path: path.stem)
def test_links_lead_to_pages(page):
    links = re.findall(r"\]\((?!https?://)([^)#]+)", page.read_text(encoding="utf-8"))
    assert [link for link in links if not (ROOT / link).is_file()] == []


def test_all_lessons_are_checked():
    assert [path.stem for path in LESSONS] == [f"lesson-{n:02}" for n in range(2, 12)]


def test_recorded_data_covers_every_answer():
    def read(name):
        return [json.loads(line) for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()]

    answers = [(a["id"], a["version"]) for a in read("answers.jsonl")]
    similarity = json.loads((ROOT / "data/similarity.json").read_text(encoding="utf-8"))
    assert [(v["id"], v["version"]) for v in read("judge.jsonl")] == answers
    assert list(similarity["answers"]) == [i + version for i, version in answers]
    assert [p["id"] for p in read("pairs.jsonl")] == [c["id"] for c in read("cases.jsonl")]
