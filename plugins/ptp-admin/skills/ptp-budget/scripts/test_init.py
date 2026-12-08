"""처음 시작: setup.json → 새 현황 파일. 값은 모두 가짜."""
import re
import shutil
import tempfile
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path

import analyze as analyze_cli
from append_rows import apply
from init_workbook import SUMIFS_NAME as SUMIFS, check_setup, create
from inspect_workbook import inspect
from xlsx_io import Book

NOW = datetime(2026, 12, 7, 10, 0)

LINES = [
    ("직접비", "운영", "행사 대행", 50_000_000),
    ("직접비", "운영", "장소 임차", 10_000_000),
    ("직접비", "홍보", "홍보물 제작", 5_000_000),
    ("간접비", "인건비", "참여인력 인건비", 30_000_000),
    ("간접비", "경비", "회의비", 2_000_000),
    ("간접비", "경비", "국내여비", 3_000_000),
]
SETUP = {
    "사업명": "OO 지원 사업", "사업기간": ["2026-03-01", "2026-12-31"],
    "재원": {"국비": 60_000_000, "시비": 40_000_000},
    "비목표": [{"비목": a, "세목": b, "세세목": c, "예산": d, "근거": "계획서 예산표"} for a, b, c, d in LINES],
}


class CheckSetupTest(unittest.TestCase):
    def test_valid_setup_has_no_problems(self):
        r = check_setup(SETUP)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["total"], 100_000_000)
        self.assertEqual(r["by_비목"], {"직접비": 65_000_000, "간접비": 35_000_000})

    def test_problems_are_named(self):
        s = dict(SETUP, 사업명="", 재원={"국비": 1})
        s["비목표"] = SETUP["비목표"] + [{"비목": "간접비", "세목": "경비", "세세목": "회의비", "예산": "2,000,000"}]
        probs = " / ".join(check_setup(s)["problems"])
        for word in ("사업명", "재원 합계", "세세목 중복", "예산"):
            self.assertIn(word, probs)

    def test_names_that_break_sumifs(self):
        # 집행 합계(SUMIFS)는 =·<·> 로 시작하면 비교 기호로, *·?·~ 는 와일드카드로 읽어 합계가 틀린다
        bad = ["=외부 강사료", "<특별> 행사", ">초과분", "기타*", "확인?", "물결~표"]
        ok = ["홍보·마케팅(온라인/오프라인)", "-예비비", "+보험료", "기타 & 잡비 \"예비\""]
        s = dict(SETUP)
        s["비목표"] = SETUP["비목표"] + [{"비목": "간접비", "세목": "경비", "세세목": n, "예산": 1000}
                                        for n in bad + ok]
        probs = [p for p in check_setup(s)["problems"] if "집행 합계" in p]
        self.assertEqual(sorted(p.split("'")[1] for p in probs), sorted(bad))

    def test_fund_names_that_break_sumifs(self):
        s = dict(SETUP, 재원={"국비*": 60_000_000, "시비": 40_000_000})
        probs = [p for p in check_setup(s)["problems"] if "집행 합계" in p]
        self.assertEqual(len(probs), 1)
        self.assertIn("재원 '국비*'", probs[0])

    def test_inferred_fund_names_that_break_sumifs(self):
        # 재원표 없이 줄별 재원만 적어도(줄 합으로 재원표를 만듦) 같은 이름 검사를 한다
        s = dict(SETUP, 재원={})
        s["비목표"] = [dict(x, 재원={"국비*": x["예산"] // 2, "국비": x["예산"] - x["예산"] // 2}) for x in SETUP["비목표"]]
        probs = [p for p in check_setup(s)["problems"] if "집행 합계" in p]
        self.assertEqual(probs, [f"재원 '국비*': {SUMIFS}"])

    def test_period_order(self):
        probs = " / ".join(check_setup(dict(SETUP, 사업기간=["2026-12-31", "2026-03-01"]))["problems"])
        self.assertIn("사업기간", probs)


class CreateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_workbook_matches_setup(self):
        create(SETUP, self.x)
        r = inspect(self.x)
        L = r["layout"]
        self.assertEqual(L["title"], "OO 지원 사업 (2026년도)")
        self.assertEqual(L["period"], ["2026-03-01", "2026-12-31"])
        self.assertEqual([(x["세세목"], x["예산"]) for x in L["lines"]], [(c, d) for _, _, c, d in LINES])
        self.assertEqual([(c["비목"], c["세목"], c["세세목"]) for c in L["categories"]], [(a, b, c) for a, b, c, _ in LINES])
        self.assertEqual(r["formula_issues"], [])
        self.assertEqual([x for x in r["ledger_rows"] if x.get("세세목")], [])
        self.assertIn("거래일", L["ledger_cols"])
        self.assertIn("재원구분", L["ledger_cols"])

    def test_status_sheet_fund_table(self):
        """재원 2가지 이상: 합계(16행) 아래 재원별 현황 — 예산(재원표)·집행(재원구분별)·잔액·집행율, 재원 미지정, 합계."""
        create(SETUP, self.x)
        c = Book(self.x).cells("집행현황")
        self.assertIn("재원별 현황", c["A18"].value)
        self.assertEqual([c[a].value for a in ("A19", "E19", "G19", "H19", "I19")], ["재원", "예산액", "집행액", "집행잔액", "집행율(%)"])
        self.assertEqual([c["A20"].value, c["E20"].value], ["국비", 60_000_000])
        self.assertEqual(c["G20"].formula, 'SUMIFS(집행내역[금액],집행내역[재원구분],A20,집행내역[전표제출],"<>")')
        self.assertEqual(c["H20"].formula, "E20-G20")
        self.assertEqual(c["I20"].formula, "IFERROR(G20/E20,0)")
        self.assertEqual([c["A21"].value, c["E21"].value], ["시비", 40_000_000])
        self.assertEqual(c["A22"].value, "재원 미지정")
        self.assertEqual(c["G22"].formula, 'SUMIFS(집행내역[금액],집행내역[재원구분],"",집행내역[세세목],"<>",집행내역[전표제출],"<>")')
        self.assertEqual([c["A23"].value, c["E23"].formula, c["G23"].formula], ["합 계", "SUM(E20:E21)", "SUM(G20:G22)"])
        xml = zipfile.ZipFile(self.x).read("xl/worksheets/sheet1.xml").decode()
        merges = set(re.findall(r'<mergeCell ref="([^"]+)"', xml))
        self.assertTrue({"A19:D19", "A20:D20", "A23:D23"} <= merges)
        self.assertIn("집행현황!$A$1:$L$23", zipfile.ZipFile(self.x).read("xl/workbook.xml").decode())  # 인쇄 범위에 포함
        r = inspect(self.x)  # 재원 표가 세세목 줄로 읽히지 않는다
        self.assertEqual([x["세세목"] for x in r["layout"]["lines"]], [c for _, _, c, _ in LINES])
        self.assertEqual(r["formula_issues"], [])

    def test_one_fund_no_fund_table(self):
        create(dict(SETUP, 재원={"국비": 100_000_000}), self.x)
        c = Book(self.x).cells("집행현황")
        self.assertNotIn("A19", c)

    def test_status_sheet_formulas(self):
        create(SETUP, self.x)
        c = Book(self.x).cells("집행현황")
        # 직접비 3줄(8~10) → 소계 11, 간접비 3줄(12~14) → 소계 15, 합계 16
        self.assertEqual(c["B11"].value, "직접비 소계")
        self.assertEqual(c["E11"].formula, "SUM(E8:E10)")
        self.assertEqual(c["B15"].value, "간접비 소계")
        self.assertEqual(c["A16"].value, "합 계")
        self.assertEqual(c["E16"].formula, "E11+E15")
        self.assertEqual(c["F9"].formula, "E9/$E$16")
        self.assertIn("C14", c["G14"].formula)
        self.assertEqual(c["M17"].formula, "E16-M16")
        self.assertIn("사업기간 : 2026. 3. 1. ~ 2026. 12. 31. (10개월)", c["A3"].value)
        self.assertIn("(국비) 60백만원, (시비) 40백만원", c["A4"].value)
        self.assertNotIn("A24", c)  # 옛 템플릿 행이 남지 않음(18~23행은 재원별 현황)
        xml = zipfile.ZipFile(self.x).read("xl/worksheets/sheet1.xml").decode()
        merges = set(re.findall(r'<mergeCell ref="([^"]+)"', xml))
        self.assertTrue({"A8:A11", "A12:A15", "B8:B9", "B13:B14", "B11:D11", "A16:C16", "A1:L1"} <= merges)
        self.assertNotIn("A18:A23", merges)
        self.assertIn('sqref="E8:O16"', xml)
        self.assertIn("<xm:sqref>I8:I16</xm:sqref>", xml)
        wb = zipfile.ZipFile(self.x).read("xl/workbook.xml").decode()
        self.assertIn("집행현황!$A$1:$L$23", wb)

    def test_many_lines_beyond_template_size(self):
        s = dict(SETUP, 재원={})
        s["비목표"] = [{"비목": f"비목{i // 7}", "세목": f"세목{i // 3}", "세세목": f"항목{i:02d}", "예산": 1000 * (i + 1)}
                     for i in range(20)]
        create(s, self.x)
        r = inspect(self.x)
        self.assertEqual(len(r["layout"]["lines"]), 20)
        self.assertEqual(len(r["layout"]["categories"]), 20)
        self.assertEqual(r["formula_issues"], [])
        self.assertNotIn("재원구분", r["layout"]["ledger_cols"])  # 재원이 둘 미만이면 재원구분 열은 만들지 않는다

    def test_new_workbook_accepts_registration_and_analysis(self):
        create(SETUP, self.x)
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        apply(self.x, [{"file": str(f), "거래일": "2026-08-26", "지급처": "가나카페", "합계": 55000, "적요": "다과",
                        "지급방법": "카드", "세세목": "회의비", "재원": "국비", "근거": "다과", "확신": "높음"}],
              on=date(2026, 8, 31), now=NOW)
        res = analyze_cli.run(self.x, date(2026, 12, 7), None)
        self.assertEqual(res["total"]["집행"], 55000)
        self.assertEqual(res["total"]["예산"], 100_000_000)
        row = [x for x in inspect(self.x)["ledger_rows"] if x.get("세세목")][0]
        self.assertEqual((row["거래일"], row["재원구분"], row["비목"]), ("2026-08-26", "국비", "간접비"))

    def test_codes_fund_and_year(self):
        create(SETUP, self.x)
        b = Book(self.x)
        self.assertEqual([r["재원"] for r in b.table_rows("재원")], ["국비", "시비"])
        self.assertEqual(b.cells("지출분석")["D1"].value, 2026)
        xml = zipfile.ZipFile(self.x).read("xl/worksheets/sheet2.xml").decode()
        self.assertIn("비고!$D$4:$D$9", xml)  # 세세목 목록 상자도 새 비목표 범위

    def test_refuses_to_overwrite(self):
        self.x.write_bytes(b"old")
        with self.assertRaises(FileExistsError):
            create(SETUP, self.x)
        self.assertEqual(self.x.read_bytes(), b"old")

    def test_refuses_invalid_setup(self):
        with self.assertRaises(ValueError):
            create(dict(SETUP, 사업기간=["2026-12-31", "2026-01-01"]), self.x)
        self.assertFalse(self.x.exists())


if __name__ == "__main__":
    unittest.main()
