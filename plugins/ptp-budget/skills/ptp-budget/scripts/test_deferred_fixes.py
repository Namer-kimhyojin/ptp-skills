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
        try:
            deep.mkdir(parents=True)
        except OSError:  # 윈도 긴 경로가 꺼져 있으면 폴더 자체를 못 만든다(검사할 파일을 둘 수 없음)
            self.skipTest("이 PC 는 260자 넘는 폴더를 만들 수 없음")
        y = deep / "사업비.xlsx"
        shutil.copy(self.x, y)
        it = {"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
              "지급방법": "카드", "세세목": MEAL, "근거": "식대", "확신": "높음"}
        c = check(y, [it])[0]
        self.assertIn(LONG_PATH, c["사유"])
        self.assertEqual(check(self.x, [it])[0]["상태"], "정상")


class ReviewRound11Test(Base):
    def test_shared_formula_survives_overwriting_its_master(self):
        L = inspect(self.x)["layout"]
        sheet, col = L["status_sheet"], L["status_cols"]["변경예산액"]
        r1, r2 = L["lines"][0]["row"], L["lines"][1]["row"]
        e = Editor(self.x)
        part = Book(self.x).sheet_part(sheet)
        xml = e._get(part)
        xml = re.sub(r'<c r="%s%d"[^>]*?(?:/>|>.*?</c>)' % (col, r1),
                     f'<c r="{col}{r1}"><f t="shared" ref="{col}{r1}:{col}{r2}" si="80">E{r1}+1000</f></c>', xml, count=1, flags=re.S)
        xml = re.sub(r'<c r="%s%d"[^>]*?(?:/>|>.*?</c>)' % (col, r2),
                     f'<c r="{col}{r2}"><f t="shared" si="80"/></c>', xml, count=1, flags=re.S)
        e._put(part, xml)
        e.save(self.x)
        self.assertEqual(Book(self.x).cells(sheet)[f"{col}{r2}"].formula, f"E{r2}+1000")
        set_change(self.x, {L["lines"][0]["세세목"]: 5000}, NOW)
        self.assertEqual(Book(self.x).cells(sheet)[f"{col}{r2}"].formula, f"E{r2}+1000")

    def test_summary_rows_in_other_order_still_compare_amounts(self):
        from init_workbook import check_setup
        from test_init import SETUP
        summary = [{"비목": "직접비", "세목": "홍보", "예산": 15_000_000}, {"비목": "직접비", "세목": "운영", "예산": 50_000_000},
                   {"비목": "간접비", "세목": "인건비", "예산": 30_000_000}, {"비목": "간접비", "세목": "경비", "예산": 5_000_000}]
        probs = " / ".join(check_setup(dict(SETUP, 요약표=summary))["problems"])
        self.assertIn("요약표 '직접비/홍보' 15,000,000원", probs)
        ok = [summary[1] | {"예산": 60_000_000}, summary[0] | {"예산": 5_000_000}] + summary[2:]
        self.assertEqual(check_setup(dict(SETUP, 요약표=ok))["problems"], [])

    def test_replace_reports_planned_amount_it_cannot_move(self):
        import copy
        from init_workbook import create
        from test_init import SETUP
        y = self.tmp / "새.xlsx"
        create(SETUP, y)
        L = inspect(y)["layout"]
        row = {x["세세목"]: x["row"] for x in L["lines"]}["국내여비"]
        e = Editor(y)
        e.set_cells(L["status_sheet"], {f"{L['status_cols']['집행예정']}{row}": 123456})
        e.save(y)
        s2 = copy.deepcopy(SETUP)
        s2["비목표"] = [x for x in s2["비목표"] if x["세세목"] != "국내여비"]
        s2["재원"] = {"국비": 60_000_000, "시비": 40_000_000 - next(x["예산"] for x in SETUP["비목표"] if x["세세목"] == "국내여비")}
        res = create(s2, y, replace=True, now=NOW)
        self.assertEqual(res["dropped_planned"], [{"세세목": "국내여비", "집행예정": 123456}])


class ReviewRound12Test(Base):
    def test_bad_trade_date_is_reported(self):
        from budget_model import Layout, analyze
        r = {"연번": 1, "세세목": MEAL, "금액": 1000, "거래일": "2026-02-30", "전표제출": "2026-03-12", "_formulas": {}}
        res = analyze(Layout.from_dict(inspect(self.x)["layout"]), [r], date(2026, 10, 1), None)
        self.assertIn(("날짜 오류", "거래일 '2026-02-30'"), [(c["유형"], c["내용"]) for c in res["checks"]])

    def test_merged_categories_sum_planned_amounts(self):
        import copy
        from init_workbook import create
        from test_init import SETUP
        y = self.tmp / "새.xlsx"
        create(SETUP, y)
        L = inspect(y)["layout"]
        row = {x["세세목"]: x["row"] for x in L["lines"]}
        col = L["status_cols"]["집행예정"]
        e = Editor(y)
        e.set_cells(L["status_sheet"], {f"{col}{row['국내여비']}": 222222, f"{col}{row['회의비']}": 111111})
        e.save(y)
        s2 = copy.deepcopy(SETUP)
        gone = next(x for x in s2["비목표"] if x["세세목"] == "국내여비")
        next(x for x in s2["비목표"] if x["세세목"] == "회의비")["예산"] += gone["예산"]
        s2["비목표"].remove(gone)
        create(s2, y, replace=True, rename={"국내여비": "회의비"}, now=NOW)
        line = {x["세세목"]: x for x in inspect(y)["layout"]["lines"]}["회의비"]
        self.assertEqual(line["집행예정"], 333333)


if __name__ == "__main__":
    unittest.main()
