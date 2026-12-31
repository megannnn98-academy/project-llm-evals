"""Правило из evals.py по отчёту Promptfoo: python compare.py report.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evals import gate

report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
versions = {}
for row in report["results"]["results"]:
    versions.setdefault(row["provider"]["label"], {})[row["vars"]["id"]] = row["success"]
old, new = versions["как сейчас"], versions["простой поиск"]
print("Верно: было", sum(old.values()), "стало", sum(new.values()))
reasons = gate(old, new)
for reason in reasons:
    print("НЕЛЬЗЯ:", reason)
sys.exit(1 if reasons else 0)
