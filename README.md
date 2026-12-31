# LLM Evals — практический курс

[← Все курсы Academy](https://github.com/megannnn98-academy) · [Открыть курс DeepEval](deepeval-course/index.md)

Самостоятельный русскоязычный курс по оценке LLM. Примеры ориентированы на Python и RAG.

## Программа

1. [Анализ ошибок](lesson-01.md)
2. [Таксономия ошибок](lesson-02.md)
3. [Тестовый датасет](lesson-03.md)
4. [Эталонные ответы](lesson-04.md)
5. [Разделение выборок](lesson-05.md)
6. [Детерминированные метрики](lesson-06.md)
7. [Семантические метрики](lesson-07.md)
8. [LLM-as-a-Judge](lesson-08.md)
9. [Калибровка судьи](lesson-09.md)
10. [Попарное сравнение](lesson-10.md)
11. [Мутационные тесты](lesson-11.md)
12. [Метрики поиска](lesson-12.md)
13. [Recall@k и MRR](lesson-13.md)
14. [Оценка контекста](lesson-14.md)
15. [Faithfulness](lesson-15.md)
16. [End-to-end RAG](lesson-16.md)
17. [Тестирование агентов](lesson-17.md)
18. [Многошаговые диалоги](lesson-18.md)
19. [Метаморфные тесты](lesson-19.md)
20. [Безопасность](lesson-20.md)
21. [Статистика экспериментов](lesson-21.md)
22. [Inspect AI](lesson-22.md)
23. [Promptfoo](lesson-23.md)
24. [DeepEval на практике](deepeval-course/index.md) — отдельный модуль из 13 уроков и итоговый практикум с ноутбуками
25. [Langfuse](lesson-25.md)
26. [CI/CD](lesson-26.md)
27. [Production monitoring](lesson-27.md)
28. [Стоимость и задержка](lesson-28.md)
29. [Обратная связь](lesson-29.md)
30. [Итоговый проект](lesson-30.md)

## Как запускать примеры

Урокам 2–21 и 26–30 нужны только Python 3.10 или новее, папка `data` и файлы `search.py`, `rag.py` и `evals.py`. Ключи и пакеты не нужны:

```text
git clone https://github.com/megannnn98-academy/project-llm-evals
cd project-llm-evals
python
```

Правила, вопросы и ответы в `data` вымышлены. Что ещё там лежит и что из этого измерено, а что сочинено, написано в [описании данных](data/README.md). Урокам 22, 23 и 25 нужны пакеты, их ставят по ходу урока, а примеры лежат в папке `examples`. Для модуля DeepEval есть [своя инструкция](deepeval-course/index.md).

Поправил урок — проверь, что код работает и показанный вывод совпадает с настоящим:

```text
pip install pytest
python -m pytest -q tests
```

Примеры и вывод уроков 22, 23 и 25 проверяются отдельно, им нужны пакеты и `promptfoo`:

```text
pip install -r examples/requirements.txt
npm install -g promptfoo@0.128.0
python -m pytest -q examples
```
