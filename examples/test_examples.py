"""Примеры уроков 22, 23 и 25 работают без моделей и без внешних серверов.

pip install -r examples/requirements.txt
python -m pytest -q examples
"""
import gzip
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))


def shown(lesson, output):
    """Есть ли в уроке блок с точно таким выводом."""
    return f"```text\n{output}\n```" in (HERE.parent / f"lesson-{lesson}.md").read_text(encoding="utf-8")


def test_inspect(tmp_path):
    from inspect_ai import eval

    from inspect_rag import rules

    log, = eval(rules(), model=None, epochs=2, log_dir=str(tmp_path), display="none")
    assert log.status == "success"
    metrics = {name: round(m.value, 3) for score in log.results.scores for name, m in score.metrics.items()}
    assert shown(22, "\n".join(f"{name:<15}{metrics[name]:.3f}" for name in sorted(metrics)))


def test_inspect_with_model(tmp_path):
    from inspect_ai import eval
    from inspect_ai.model import ModelOutput, get_model

    from inspect_rag import rules

    prompts = []

    def reply(messages, *_):
        prompts.append(messages[-1].text)
        return ModelOutput.from_content("mockllm/model", "Не знаю.")

    log, = eval(rules(ask_model=True), model=get_model("mockllm/model", custom_outputs=reply), limit=5,
                log_dir=str(tmp_path), display="none")
    assert log.status == "success", log.error
    assert len(prompts) == 5
    assert all("Вопрос: " in prompt and "дней" in prompt for prompt in prompts)


@pytest.fixture
def server(monkeypatch):
    """Вместо Langfuse: принимает всё и запоминает."""
    received = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def answer(self, body):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            if self.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            received.append((self.path, body))
            self.answer(b'{"successes": [], "errors": []}')

        def do_GET(self):
            self.answer(b'{"data": []}')

        def log_message(self, *_):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test")
        monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
        monkeypatch.setenv("LANGFUSE_BASE_URL", f"http://127.0.0.1:{httpd.server_port}")
        monkeypatch.setenv("NO_PROXY", "127.0.0.1")
        yield received
        httpd.shutdown()


def run(*command, **options):
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=180, **options)


def test_langfuse_sends_steps_and_hides_personal_data(server):
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    done = run(sys.executable, str(HERE / "langfuse_rag.py"))
    assert done.returncode == 0, done.stderr
    assert done.stdout == "Студенты пошлину не платят.\n"

    spans = [span for path, body in server if path.endswith("/traces")
             for resource in ExportTraceServiceRequest.FromString(body).resource_spans
             for scope in resource.scope_spans for span in scope.spans]
    assert sorted(span.name for span in spans) == ["compose", "find", "вопрос"]
    inputs = [json.loads(a.value.string_value) for span in spans for a in span.attributes
              if a.key == "langfuse.observation.input"]
    assert len(inputs) == 3 and all("[скрыто]" in i["args"][0] for i in inputs)
    assert not any(b"me@example.com" in body for _, body in server)

    score, = [json.loads(body)[0] for path, body in server if path.endswith("/scores")]
    assert score["name"] == "палец"
    assert score["traceId"] == spans[0].trace_id.hex()


def test_langfuse_experiment(server):
    done = run(sys.executable, str(HERE / "langfuse_rag.py"), "experiment")
    assert done.returncode == 0, done.stderr
    lesson = (HERE.parent / "lesson-25.md").read_text(encoding="utf-8")
    block = re.search(r"```text\n(Average Scores:.*?)```", lesson, re.S)[1]
    assert block in done.stdout


@pytest.mark.skipif(not shutil.which("promptfoo"), reason="нет promptfoo: npm install -g promptfoo@0.128.0")
def test_promptfoo(tmp_path):
    environment = {**os.environ, "PROMPTFOO_DISABLE_TELEMETRY": "1", "PROMPTFOO_DISABLE_UPDATE": "1",
                   "PROMPTFOO_CONFIG_DIR": str(tmp_path), "PROMPTFOO_PYTHON": sys.executable}
    report = tmp_path / "report.json"
    command = ("promptfoo", "eval", "--no-cache", "--no-table", "-o", str(report))
    done = run(*command, cwd=HERE / "promptfoo", env=environment)
    assert done.returncode == 100, done.stdout + done.stderr
    stats = json.loads(report.read_text(encoding="utf-8"))["results"]["stats"]
    passed, failed, errors = stats["successes"], stats["failures"], stats["errors"]
    total = passed + failed + errors
    assert shown(23, f"✓ {passed} passed ({passed / total:.2%})\n✗ {failed} failed ({failed / total:.2%})\n"
                     f"{errors} errors ({errors / total:.0%})")

    done = run(*command, cwd=HERE / "promptfoo", env={**environment, "PROMPTFOO_PASS_RATE_THRESHOLD": "40"})
    assert done.returncode == 0

    done = run(sys.executable, "compare.py", str(report), cwd=HERE / "promptfoo")
    assert done.returncode == 1
    lesson = (HERE.parent / "lesson-23.md").read_text(encoding="utf-8")
    assert f"```text\n{done.stdout}```" in lesson
