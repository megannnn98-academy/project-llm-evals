"""Код уроков начиная со второго выполняется, а показанный в тексте вывод совпадает с настоящим."""
import codeop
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
    monkeypatch.syspath_prepend(ROOT)
    for printed, shown in outputs(lesson.read_text(encoding="utf-8")):
        assert printed == shown


@pytest.mark.parametrize("lesson", sorted(ROOT.glob("lesson-*.md")), ids=lambda path: path.stem)
def test_code_can_be_pasted_into_console(lesson):
    """Консоль Python до 3.13 ждёт пустую строку после цикла или функции, иначе теряет их."""
    for _, code in re.findall(r"(```+)python\n(.*?)\1\n", lesson.read_text(encoding="utf-8"), re.S):
        entered = []
        for line in code.splitlines():
            entered.append(line)
            try:
                complete = codeop.compile_command("\n".join(entered))
            except SyntaxError as error:
                pytest.fail(f"{line!r}: {error}")
            if complete:
                entered = []


@pytest.mark.parametrize("lesson", sorted(ROOT.glob("lesson-*.md")), ids=lambda path: path.stem)
def test_site_keeps_curly_braces(lesson):
    """GitHub Pages съедает {{ }} и {% %} вне блока raw."""
    text = re.sub(r"\{% raw %\}.*?\{% endraw %\}", "", lesson.read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"\{\{|\{%", text)


@pytest.mark.parametrize("page", [ROOT / "README.md", *sorted(ROOT.glob("lesson-*.md"))], ids=lambda path: path.stem)
def test_links_lead_to_pages(page):
    links = re.findall(r"\]\((?!https?://)([^)#]+)", page.read_text(encoding="utf-8"))
    assert [link for link in links if not (ROOT / link).is_file()] == []


def test_all_lessons_are_checked():
    assert [path.stem for path in LESSONS] == [f"lesson-{n:02}" for n in range(2, 31) if n != 24]


def test_recorded_data_covers_every_answer():
    def read(name):
        return [json.loads(line) for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()]

    answers = [(a["id"], a["version"]) for a in read("answers.jsonl")]
    similarity = json.loads((ROOT / "data/similarity.json").read_text(encoding="utf-8"))
    assert [(v["id"], v["version"]) for v in read("judge.jsonl")] == answers
    assert list(similarity["answers"]) == [i + version for i, version in answers]
    assert [p["id"] for p in read("pairs.jsonl")] == [c["id"] for c in read("cases.jsonl")]


def test_search_module_matches_lesson_12(monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.syspath_prepend(ROOT)
    import search

    names = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for _, code, _ in CODE.findall((ROOT / "lesson-12.md").read_text(encoding="utf-8")):
            exec(code, names)
    for question, _ in names["questions"]:
        for name in ("by_words", "by_stems"):
            assert names[name](question) == getattr(search, name)(question)


def test_search_data_is_consistent():
    def lines(name):
        return [json.loads(line) for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()]

    rules, corpus = (json.loads((ROOT / "data" / name).read_text(encoding="utf-8")) for name in ("rules.json", "corpus.json"))
    assert rules.items() <= corpus.items()
    assert all(set(q["relevant"]) <= set(corpus) for q in lines("search.jsonl"))
    keys = [(a["id"], a["version"]) for a in lines("answers.jsonl")]
    assert [(c["id"], c["version"]) for c in lines("claims.jsonl")] == keys
    assert {c["support"] for a in lines("claims.jsonl") for c in a["claims"]} <= {"yes", "no", "contradicts"}


def test_rag_module_matches_lesson_16(monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.syspath_prepend(ROOT)
    import rag

    names = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for _, code, _ in CODE.findall((ROOT / "lesson-16.md").read_text(encoding="utf-8")):
            exec(code, names)
    for case in names["cases"]:
        assert names["assistant"](case["question"]) == rag.assistant(case["question"])


def test_agent_and_dialog_data_is_consistent():
    def lines(name):
        return [json.loads(line) for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()]

    tasks = [t["id"] for t in lines("tasks.jsonl")]
    assert [(t["task"], t["run"]) for t in lines("traces.jsonl")] == [(t, n) for t in tasks for n in range(1, 5)]
    corpus = json.loads((ROOT / "data/corpus.json").read_text(encoding="utf-8"))
    assert all(set(turn["relevant"]) <= set(corpus) for d in lines("dialogs.jsonl") for turn in d["turns"])


def test_gate(monkeypatch, tmp_path, capsys):
    monkeypatch.syspath_prepend(ROOT)
    import evals

    assert evals.main([]) == 0
    old = json.loads(evals.BASELINE.read_text(encoding="utf-8"))
    critical = next(i for i in old if old[i] and evals.cases[i]["critical"])
    gained = next(i for i in old if not old[i])
    assert evals.gate(old, old | {critical: False, gained: True}) != []
    assert evals.gate(old, old | {gained: True}) == []
    assert evals.gate(old, {}) != []

    monkeypatch.setattr(evals, "assistant", lambda question: ([], "Не знаю."))
    assert evals.main([]) == 1
    monkeypatch.setattr(evals, "BASELINE", tmp_path / "baseline.json")
    assert evals.main(["--save"]) == 0
    assert evals.main([]) == 0


def test_log_answers_come_from_the_assistant(monkeypatch):
    monkeypatch.syspath_prepend(ROOT)
    import rag

    for line in (ROOT / "data/log.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        assert rag.assistant(record["question"]) == (record["found"], record["answer"])


@pytest.mark.parametrize("lesson, files", [
    ("lesson-22", ["inspect_rag.py"]),
    ("lesson-23", ["promptfoo/provider.py", "promptfoo/checks.py", "promptfoo/promptfooconfig.yaml"]),
    ("lesson-25", ["langfuse_rag.py"]),
])
def test_quoted_code_is_in_examples(lesson, files):
    """Отступ не сравниваем: в уроке кусок функции может стоять с края."""
    def plain(text):
        return re.sub(r"\n\s*", "\n", text)

    sources = [plain((ROOT / "examples" / name).read_text(encoding="utf-8")) for name in files]
    blocks = re.findall(r"```(?:py|yaml)\n(.*?)```", (ROOT / f"{lesson}.md").read_text(encoding="utf-8"), re.S)
    assert blocks
    for block in blocks:
        assert any(plain(block) in source for source in sources), block
