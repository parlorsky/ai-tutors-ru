"""Подбор по обязательным условиям. Работает без сети."""
import csv
from pathlib import Path

QUESTIONS = {
    "free": "Начать с ИИ без оплаты",
    "plan": "Составить план под свою цель",
    "file": "Прикрепить свой документ к занятию",
    "library": "Заниматься по встроенной коллекции учебных материалов",
    "ege": "Решать готовые варианты ЕГЭ по информатике",
}
DATA = Path(__file__).with_name("tutors.csv")


def read_data(path=DATA):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["name", *QUESTIONS, "terms", "task", "sources"]:
            raise ValueError("Проверьте заголовок CSV")
        rows = list(reader)
    names = set()
    for row in rows:
        if None in row or not all(value and value.strip() for value in row.values()):
            raise ValueError("Неполная строка или лишняя колонка")
        if row["name"] in names:
            raise ValueError("Повтор названия")
        names.add(row["name"])
        if any(row[key] not in {"yes", "no", "unknown"} for key in QUESTIONS):
            raise ValueError("Допустимы только yes, no и unknown")
        if not all(url.startswith("https://") for url in row["sources"].split()):
            raise ValueError("Нужны ссылки HTTPS")
    if not rows:
        raise ValueError("Нет данных")
    return rows


def classify(row, required):
    if not required:
        return "Без фильтра"
    if any(row[key] == "no" for key in required):
        return "Есть противоречие"
    if any(row[key] == "unknown" for key in required):
        return "Нужно уточнить"
    return "Подтверждено"


def ask(read=input):
    required = []
    for key, label in QUESTIONS.items():
        while True:
            answer = read(f"{label}? [д/Н] ").strip().casefold()
            if answer in {"д", "да", "y", "yes"}:
                required.append(key)
                break
            if answer in {"", "н", "нет", "n", "no"}:
                break
            print("Введите «да» или «нет». Enter пропускает условие.")
    return required


def show(rows, required):
    print("\nПроверяются только отмеченные свойства. Отдельно сверьте регион и тариф.")
    if "free" in required and len(required) > 1:
        print("Бесплатный старт не гарантирует, что все выбранные функции доступны вместе бесплатно.")
    if required and not any(classify(row, required) == "Подтверждено" for row in rows):
        print("Полных подтверждений нет. Ни одно условие не снято.")
    labels = {"yes": "да", "unknown": "нет данных", "no": "нет"}
    for row in rows:
        verdict = classify(row, required)
        if verdict == "Подтверждено" and len(required) > 1:
            verdict = "Свойства подтверждены по отдельности"
        print(f"\n{row['name']} — {verdict}")
        for key in required:
            print(f"  {QUESTIONS[key]} — {labels[row[key]]}")
        print(" ", row["terms"], row["task"])
        for source in row["sources"].split():
            print(" ", source)


if __name__ == "__main__":
    try:
        data = read_data()
        print("Adun — проект составителя. Порядок фиксированный. Выберите обязательные условия.")
        show(data, ask())
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("\nВыбор прерван.")
    except (ValueError, OSError, csv.Error) as error:
        raise SystemExit(f"Не удалось прочитать таблицу — {error}")
