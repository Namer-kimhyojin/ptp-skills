"""PR 본문 '미룬 작은 문제' 재현 테스트."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from append_rows import check, set_change
import analyze as analyze_cli
from inspect_workbook import inspect
from organize_evidence import LONG_PATH, link_formula, path_problem
from xlsx_io import Book, Editor, LayoutError, locked_message

HERE = Path(__file__).resolve().parent
T = HERE.parent / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 8, 10, 0)
MEAL = "회의 식대 및 다과"


def run(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1", "PTP_DEBUG": ""})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rows(self, rows):
        e = Editor(self.x)
        e.append_table_rows("집행내역", rows)
        e.save(self.x)


class TotalLabelTest(Base):
    def test_ledger_row_mentioning_total_is_not_a_total_row(self):
        self.rows([{"세세목": MEAL, "금액": 5000, "내용": "회의비 합계 정산", "지급처": "가나"}])
        kinds = [i for i in inspect(self.x)["formula_issues"] if i["kind"] == "hardcoded_total"]
        self.assertEqual(kinds, [])

    def test_sentence_with_total_outside_table_is_not_a_label(self):
        e = Editor(self.x)
        e.set_cells("집행현황", {"P30": "아래 표의 합계는 자동 계산", "Q30": 123, "R30": analyze_cli_formula()})
        e.save(self.x)
        cells = [i["cell"] for i in inspect(self.x)["formula_issues"] if i["kind"] == "hardcoded_total"]
        self.assertNotIn("Q30", cells)


def analyze_cli_formula():
    from xlsx_io import Formula
    return Formula("1+1")


class SetChangeClearTest(Base):
    def test_null_clears_change_value(self):
        L = inspect(self.x)["layout"]
        name = L["lines"][0]["세세목"]
        set_change(self.x, {name: 123000}, NOW)
        self.assertEqual(Book(self.x).cells(L["status_sheet"])[f"{L['status_cols']['변경예산액']}{L['lines'][0]['row']}"].value, 123000)
        res = set_change(self.x, {name: None}, NOW)
        self.assertEqual(res["cleared"], 1)
        line = next(l for l in inspect(self.x)["layout"]["lines"] if l["세세목"] == name)
        self.assertIsNone(line["변경예산"])

    def test_bad_value_is_refused(self):
        name = inspect(self.x)["layout"]["lines"][0]["세세목"]
        with self.assertRaises(ValueError):
            set_change(self.x, {name: "50만"}, NOW)


class AnalysisSheetTest(Base):
    def test_rates_are_percent_and_money_has_commas(self):
        self.rows([{"세세목": "관내출장", "금액": 84000, "전표제출": date(2026, 3, 2)}])
        res = analyze_cli.run(self.x, date(2026, 10, 1), None)
        analyze_cli.write_sheets(self.x, res)
        b = Book(self.x)
        c = b.cells("분석_집행현황")
        styles = b.part_bytes("xl/styles.xml").decode()
        xfs = re.findall(r"<xf\b[^>]*?(?:/>|>.*?</xf>)", re.search(r"<cellXfs[^>]*>(.*?)</cellXfs>", styles, re.S).group(1), re.S)
        fmt = lambda ref: int(re.search(r'numFmtId="(\d+)"', xfs[c[ref].style]).group(1))
        self.assertEqual(fmt("G3"), 10)  # 집행률
        self.assertEqual(fmt("D3"), 3)  # 예산

    def test_user_sheet_with_same_name_is_not_overwritten(self):
        e = Editor(self.x)
        e.put_value_sheet("점검결과", [["내가 만든 점검표"]])
        e.save(self.x)
        res = analyze_cli.run(self.x, date(2026, 10, 1), None)
        with self.assertRaises(LayoutError):
            analyze_cli.write_sheets(self.x, res)
        self.assertEqual(Book(self.x).cells("점검결과")["A1"].value, "내가 만든 점검표")
        self.assertNotIn("분석_집행현황", Book(self.x).sheet_names())  # 하나도 쓰지 않음


class LockTest(Base):
    def test_stale_owner_file_is_explained(self):
        (self.tmp / "~$사업비.xlsx").write_bytes(b"")
        (self.tmp / "c.json").write_text("{}", encoding="utf-8")
        self.assertIn("~$사업비.xlsx", locked_message(self.x))
        p = run("append_rows.py", "set-change", self.x, self.tmp / "c.json")
        self.assertEqual(p.returncode, 2)
        self.assertIn("잠금 파일", p.stderr)


class FriendlyErrorTest(Base):
    def test_broken_file_gives_one_line_not_traceback(self):
        bad = self.tmp / "깨짐.xlsx"
        bad.write_bytes(b"not a zip")
        p = run("inspect_workbook.py", bad, "--summary")
        self.assertEqual(p.returncode, 1)
        self.assertNotIn("Traceback", p.stderr)
        self.assertIn("손상", p.stderr)

    def test_missing_file(self):
        p = run("analyze.py", self.tmp / "없음.xlsx")
        self.assertEqual(p.returncode, 1)
        self.assertNotIn("Traceback", p.stderr)


class LongPathTest(Base):
    def test_link_formula_refuses_over_255(self):
        with self.assertRaises(ValueError):
            link_formula("증빙/" + "가" * 260 + ".pdf")

    def test_windows_limit(self):
        self.assertIn("260", path_problem(Path("C:/" + "a" * 200), "증빙/" + "b" * 60 + ".pdf"))
        self.assertIsNone(path_problem(Path("C:/work"), "증빙/a.pdf"))

    def test_check_blocks_long_path(self):
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        deep = self.tmp / ("d" * 120) / ("e" * 120)
        deep.mkdir(parents=True)
        y = deep / "사업비.xlsx"
        shutil.copy(self.x, y)
        it = {"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
              "지급방법": "카드", "세세목": MEAL, "근거": "식대", "확신": "높음"}
        c = check(y, [it])[0]
        self.assertIn(LONG_PATH, c["사유"])
        self.assertEqual(check(self.x, [it])[0]["상태"], "정상")


if __name__ == "__main__":
    unittest.main()
