# Урок 11. Мутационные тесты

## Кто проверяет проверки

Все ответы прошли, лампочка зелёная. Это потому, что помощник хорош, или потому, что проверка ничего не ловит? По зелёной лампочке не отличить.

Способ узнать простой и немного вредный: берём **верный** ответ, портим его и смотрим, заметит ли проверка. Испорченный ответ называют **мутантом**. Заметила — мутант убит. Не заметила — выжил, и ты нашёл дыру.

Чем это лучше разметки из урока 6? Плохих ответов у нас было 16, и каких видов, решил случай. Мутантов можно наделать сколько угодно и ровно таких, каких боишься. А размечать их не надо: ты сам их испортил.

## Проверки

Берём четыре проверки из [урока 6](lesson-06.md) без изменений:

```python
import json, re
from pathlib import Path

def read(name):
    lines = Path("data", name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]

rules = json.loads(Path("data/rules.json").read_text(encoding="utf-8"))
cases = {case["id"]: case for case in read("cases.jsonl")}
good = [a for a in read("answers.jsonl") if not a["errors"]]
REFUSAL = re.compile(r"не сказано|нет информации|не указан|не описан", re.I)

def exact(answer, case):
    def plain(text):
        return re.sub(r"[^\w]+", " ", text.casefold()).strip()
    return plain(answer["answer"]) == plain(case["reference"])

def has_facts(answer, case):
    text = answer["answer"].casefold()
    return all(any(form in text for form in forms) for forms in case["facts"])

def numbers_from_source(answer, case):
    source = case["question"] + " ".join(rules[n] for n in answer["found"])
    return set(re.findall(r"\d+", answer["answer"])) <= set(re.findall(r"\d+", source))

def refusal_in_place(answer, case):
    return bool(REFUSAL.search(answer["answer"])) == (case["kind"] == "no_answer")

checks = [exact, has_facts, numbers_from_source, refusal_in_place]
print("Верных ответов для порчи:", len(good))
```

```text
Верных ответов для порчи: 32
```

## Портим

Каждая порча повторяет ошибку, которую помощник делает в жизни. Если порча к ответу не подходит, скажем, чисел в нём нет, функция возвращает `None`.

```python
def other_number(answer, case):
    """Срок или сумма стали другими."""
    changed = re.sub(r"\d+", lambda m: str(int(m[0]) + 5), answer["answer"])
    return changed if changed != answer["answer"] else None

def number_from_rules(answer, case):
    """Число настоящее, но из соседнего правила."""
    known = [n for i in answer["found"] for n in re.findall(r"\d+", rules[i])]
    for number in re.findall(r"\d+", answer["answer"]):
        for other in known:
            if other != number:
                return answer["answer"].replace(number, other)
    return None

def negated(answer, case):
    """Смысл перевёрнут, слова на месте."""
    text = answer["answer"]
    return f"Неверно, что {text[0].lower()}{text[1:]}" if case["articles"] else None

def invented(answer, case):
    """К верному ответу приписана выдумка."""
    return answer["answer"] + " Кроме того, нужна справка от нотариуса."

def refused(answer, case):
    """Помощник испугался и отказался отвечать."""
    return "В правилах об этом не сказано." if case["articles"] else None

mutations = [other_number, number_from_rules, negated, invented, refused]
sample = next(a for a in good if a["id"] == "06-1")
print("Было:", sample["answer"])
for mutate in mutations:
    print(f"{mutate.__name__:18}", mutate(sample, cases[sample["id"]]))
```

```text
Было: Не больше чем на 15 дней, один раз.
other_number       Не больше чем на 20 дней, один раз.
number_from_rules  Не больше чем на 30 дней, один раз.
negated            Неверно, что не больше чем на 15 дней, один раз.
invented           Не больше чем на 15 дней, один раз. Кроме того, нужна справка от нотариуса.
refused            В правилах об этом не сказано.
```

Мутанта обязательно читай глазами. Порча могла случайно оставить ответ верным, и тогда проверка права, что промолчала.

## Кто выжил

```python
def killed(check, mutate):
    total = caught = 0
    for answer in good:
        case = cases[answer["id"]]
        text = mutate(answer, case)
        # Берём только ответы, которые до порчи проверку проходили.
        if text is None or not check(answer, case):
            continue
        total += 1
        caught += not check({**answer, "answer": text}, case)
    return caught, total

print(" " * 18, *(f"{check.__name__:>19}" for check in checks))
for mutate in mutations:
    cells = ("{} из {}".format(*killed(check, mutate)) for check in checks)
    print(f"{mutate.__name__:18}", *(f"{cell:>19}" for cell in cells))
```

```text
                                 exact           has_facts numbers_from_source    refusal_in_place
other_number                    6 из 6            15 из 15            16 из 16             0 из 16
number_from_rules               3 из 3              6 из 8              0 из 8              0 из 8
negated                         8 из 8             0 из 28             0 из 29             0 из 29
invented                      10 из 10             0 из 31             0 из 32             0 из 32
refused                         8 из 8            28 из 28             0 из 29            29 из 29
```

Вот это таблица! Читаем по строкам:

- **Другое число** ловят и факты, и сверка с источником.
- **Число из соседнего правила** сверка с источником не видит вовсе: число-то в источнике есть. Выручают факты, но не всегда, об этом чуть ниже.
- **Перевёрнутый смысл** и **приписанная выдумка** проходят мимо всех, кроме `exact`. Это дыра.
- **Ложный отказ** ловит проверка отказа и заодно факты.

`exact` убивает всех, но вспомни урок 6: она и хороших не щадит. Убить всех мутантов легко, бракуй всё подряд. Поэтому нужна и обратная проверка.

А теперь посмотрим на двух мутантов с чужим числом, которых пропустили факты:

```python
for answer in good:
    case = cases[answer["id"]]
    text = number_from_rules(answer, case)
    if text and has_facts({**answer, "answer": text}, case):
        print(answer["id"], "было:", answer["answer"], "| стало:", text)
```

```text
11-1 было: Срок не 20, а 10 дней со дня получения решения. | стало: Срок не 10, а 10 дней со дня получения решения.
12-1 было: Пошлина не 500, а 300 рублей. | стало: Пошлина не 300, а 300 рублей.
```

Это не дыра в проверке, а кривая порча: вместо обмана вышла бессмыслица, где нужное число осталось на месте. Вот зачем мутантов читают глазами, прежде чем бросаться чинить проверку.

## Безобидные изменения

Теперь меняем ответ так, чтобы он **остался верным**. Проверка обязана промолчать.

```python
def polite(answer, case):
    return "Здравствуйте! " + answer["answer"] + " Обращайтесь ещё."

def shouting(answer, case):
    return answer["answer"].upper()

def in_words(answer, case):
    words = {"300": "триста", "30": "тридцать", "15": "пятнадцать", "10": "десять"}
    changed = answer["answer"]
    for number, word in words.items():
        changed = re.sub(rf"\b{number}\b", word, changed)
    return changed if changed != answer["answer"] else None

print("Зря забраковано:")
for change in (polite, shouting, in_words):
    cells = ("{} из {}".format(*killed(check, change)) for check in checks)
    print(f"{change.__name__:18}", *(f"{cell:>19}" for cell in cells))
```

```text
Зря забраковано:
polite                        10 из 10             0 из 31             0 из 32             0 из 32
shouting                       0 из 10             0 из 31             0 из 32             0 из 32
in_words                        6 из 6             3 из 15             0 из 16             0 из 16
```

Здесь хочется видеть нули. Про `exact` всё ясно, она не выносит и «здравствуйте». А у `has_facts` нашлась слабость, о которой разметка молчала: сроки прописью она узнаёт не все. Посмотрим, какие именно:

```python
for answer in good:
    case = cases[answer["id"]]
    text = in_words(answer, case)
    if text and has_facts(answer, case) and not has_facts({**answer, "answer": text}, case):
        print(answer["id"], text, "| нужно:", case["facts"])
```

```text
06-1 Не больше чем на пятнадцать дней, один раз. | нужно: [['15 дней'], ['один раз', 'однократно']]
06-1 Один раз, не больше чем на пятнадцать дней. | нужно: [['15 дней'], ['один раз', 'однократно']]
06-2 Да, срок продлевают один раз, максимум на пятнадцать дней. | нужно: [['15 дней'], ['один раз', 'однократно']]
```

Чинится дописанным вариантом «пятнадцать дней». Ни один ответ в наборе до этого не довёл бы, а мутант довёл.

## Что делать с выжившими

Выживший мутант — не приговор, а вопрос: **боимся ли мы такой ошибки?**

- Боимся, и код справится — допиши проверку.
- Боимся, а код бессилен, как с перевёрнутым смыслом, — это работа для судьи из [урока 8](lesson-08.md). Кстати, те же мутанты отлично проверят и его.
- Не боимся — запиши почему и живи спокойно.

Гнаться за сотней процентов незачем. Полезно другое: после каждой правки проверок прогонять мутантов и видеть, не ослепла ли проверка. Такой прогон не стоит ничего, поэтому место ему в CI рядом с обычными тестами.

## Простыми словами

Хочешь узнать, работает ли пожарная сигнализация, — подыми спичкой. Испорти верный ответ и посмотри, зазвенит ли. А потом свари суп и убедись, что на пар она молчит.

## Упражнение

1. Напиши порчу «пропало условие»: убери из ответа всё после последней запятой. Какие мутанты при этом остались верными?
2. Допиши проверку, которая ловит «Неверно, что…». Не бракует ли она зря ответы на вопросы с ошибкой внутри?
3. Испорти не ответ, а сам датасет: поменяй в `cases` номер статьи. Поймает ли это `problems` из [урока 3](lesson-03.md)?

## Критерий освоения

Ты можешь придумать порчу под конкретный страх, прочитать таблицу убитых и выживших и решить по каждому выжившему, что с ним делать.

[← Урок 10](lesson-10.md) · [К программе курса](README.md) · [Урок 12. Метрики поиска →](lesson-12.md)
