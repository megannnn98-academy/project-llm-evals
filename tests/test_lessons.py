"""Код уроков 2–6 выполняется, а показанный в тексте вывод совпадает с настоящим."""
import contextlib
import io
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
LESSONS = sorted(ROOT.glob("lesson-0[2-6].md"))
# Блок с кодом и, если он есть, вывод сразу после него.
CODE = re.compile(r"```python\n(.*?)```\n(?:\n```text\n(.*?)```\n)?", re.S)


def outputs(text):
    """Пары «настоящий вывод, показанный вывод» для всех блоков урока по порядку."""
    names = {}
    for code, shown in CODE.findall(text):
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
    assert len(LESSONS) == 5
