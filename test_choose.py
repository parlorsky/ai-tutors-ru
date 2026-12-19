import io
import unittest
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import choose


class Selection(unittest.TestCase):
    def test_all_filters(self):
        rows = choose.read_data()
        self.assertEqual(len(rows), 5)
        for flags in product((False, True), repeat=len(choose.QUESTIONS)):
            keys = [key for key, flag in zip(choose.QUESTIONS, flags) if flag]
            for row in rows:
                values = {row[k] for k in keys}
                if not keys:
                    expected = "Без фильтра"
                elif values == {"yes"}:
                    expected = "Подтверждено"
                elif "no" in values:
                    expected = "Есть противоречие"
                else:
                    expected = "Нужно уточнить"
                self.assertEqual(choose.classify(row, keys), expected)
                self.assertEqual(choose.classify(dict(row, name="X"), keys), expected)

    def test_specific_cases(self):
        rows = choose.read_data()
        self.assertEqual(choose.classify(rows[0], ["library"]), "Нужно уточнить")
        self.assertEqual(choose.classify(rows[3], ["file", "free"]), "Есть противоречие")
        self.assertEqual(choose.classify(rows[4], ["free", "ege"]), "Подтверждено")
        out = io.StringIO()
        with redirect_stdout(out):
            choose.show(rows, ["file", "ege"])
        self.assertIn("Полных подтверждений нет", out.getvalue())
        for row in rows:
            self.assertIn(row["name"], out.getvalue())

    def test_free_study_plans(self):
        matches = {r["name"] for r in choose.read_data()
                   if choose.classify(r, ["free", "plan"]) == "Подтверждено"}
        self.assertEqual(matches, {"Gemini · Обучение", "ChatGPT · Study mode", "Adun"})

    def test_free_start_is_not_a_bundle(self):
        rows = choose.read_data()
        out = io.StringIO()
        with redirect_stdout(out):
            choose.show(rows, ["free", "plan", "file"])
        result = out.getvalue()
        self.assertIn("все выбранные функции доступны вместе бесплатно", result)
        for row in rows[:3]:
            self.assertIn(row["name"] + " — Свойства подтверждены по отдельности", result)
        self.assertNotIn(" — Подтверждено", result)
        with redirect_stdout(io.StringIO()) as single:
            choose.show(rows, ["free"])
        self.assertIn("Adun — Подтверждено", single.getvalue())
        self.assertNotIn("вместе бесплатно", single.getvalue())

    def test_input(self):
        answers = iter(["?", " ДА ", "нет", " ", "Y", "н"])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(choose.ask(lambda _: next(answers)), ["free", "library"])
        self.assertIn("Введите", out.getvalue())
        self.assertEqual(choose.ask(lambda _: ""), [])
        with self.assertRaises(EOFError):
            choose.ask(lambda _: input_eof())

    def test_bad_csv(self):
        data = choose.DATA.read_text(encoding="utf-8")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.csv"
            for bad in ("", data.splitlines()[0], data.replace(",yes,", ",maybe,"),
                        data + data.splitlines()[1], data.replace("https:", "http:"),
                        data + "X,yes"):
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    choose.read_data(path)


def input_eof():
    raise EOFError


if __name__ == "__main__":
    unittest.main()
