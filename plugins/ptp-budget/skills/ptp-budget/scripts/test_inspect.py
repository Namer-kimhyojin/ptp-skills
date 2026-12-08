"""양식 인식(inspect)과 샘플형 수식 오류 탐지."""
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from inspect_workbook import inspect

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"


def rewrite_xlsx(src: Path, dst: Path, edits) -> Path:
    """zip 안 XML 문자열을 바꾼 사본. edits: [(part 또는 '*', old, new)]"""
    with zipfile.ZipFile(src) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    for part, old, new in edits:
        names = [n for n in parts if n.endswith((".xml", ".rels"))] if part == "*" else [part]
        hit = 0
        for n in names:
            s = parts[n].decode("utf-8")
            hit += s.count(old)
            parts[n] = s.replace(old, new).encode("utf-8")
        assert hit, (part, old)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
    return dst


def make_buggy(src: Path, d: Path) -> Path:
    """샘플에서 본 오류 4종을 되넣은 사본."""
    return rewrite_xlsx(src, d / "buggy.xlsx", [
        ("xl/worksheets/sheet2.xml", ",FALSE),\"\")", "),\"\")"),
        ("xl/tables/table1.xml", ",FALSE),\"\")", "),\"\")"),
        ("xl/worksheets/sheet1.xml", '<c r="G24" s="221"><f>G17+G23</f></c>', '<c r="G24" s="221"><v>1500000</v></c>'),
        ("xl/worksheets/sheet1.xml", "<f>J17+J23</f>", "<f>SUM(#REF!+J17)</f>"),
        ("xl/sharedStrings.xml", "사업운영비 소계", "연구활동비 소계"),
    ])


class InspectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_layout_from_template(self):
        r = inspect(T)
        L = r["layout"]
        self.assertEqual(L["title"], "OO 기업지원 사업 (2026년도)")
        self.assertEqual(L["period"], ["2026-01-01", "2026-12-31"])
        self.assertEqual(L["status_sheet"], "집행현황")
        self.assertEqual(L["ledger_table"], "집행내역")
        self.assertEqual(L["status_cols"]["세세목"], "C")
        self.assertEqual(L["status_cols"]["예산액"], "E")
        self.assertEqual(L["status_cols"]["집행예정"], "J")
        self.assertEqual(L["status_cols"]["변경예산액"], "M")
        self.assertEqual(len(L["lines"]), 14)
        self.assertEqual(sum(x["예산"] for x in L["lines"]), 500_000_000)
        self.assertEqual(L["lines"][0], {"세세목": "행사 기획/운영 용역", "계정": "위탁용역비", "예산": 380000000,
                                         "집행예정": 0, "변경예산": None, "row": 8})
        first, last = L["categories"][0], L["categories"][-1]
        self.assertEqual(first, {"세세목": "행사 기획/운영 용역", "세목": "행사운영", "비목": "사업운영비", "비목순번": 1, "세세목순번": 1})
        self.assertEqual((last["비목"], last["비목순번"], last["세세목순번"]), ("일반운영비", 2, 5))
        self.assertEqual(r["formula_issues"], [])
        self.assertEqual(len(r["ledger_rows"]), 44)

    def test_detects_sample_style_bugs(self):
        issues = inspect(make_buggy(T, self.tmp))["formula_issues"]
        kinds = {i["kind"] for i in issues}
        self.assertEqual(kinds, {"vlookup_approx", "ref_error", "hardcoded_total", "label_mismatch"})
        hard = [i for i in issues if i["kind"] == "hardcoded_total"]
        self.assertEqual([(i["sheet"], i["cell"]) for i in hard], [("집행현황", "G24")])

    def test_mapping_override(self):
        p = rewrite_xlsx(T, self.tmp / "renamed.xlsx", [("*", "세세목", "내역")])
        r = inspect(p, {"세세목": "내역"})
        self.assertEqual(len(r["layout"]["lines"]), 14)
        self.assertEqual(r["layout"]["ledger_cols"]["세세목"], "내역")
        self.assertIn("세세목", r["ledger_rows"][0])  # 표준 이름으로 돌려줌

    def test_mapping_file_beside_workbook_is_used(self):
        p = rewrite_xlsx(T, self.tmp / "renamed.xlsx", [("*", "세세목", "내역")])
        (self.tmp / "renamed.map.json").write_text('{"세세목": "내역"}', encoding="utf-8")
        r = inspect(p)  # 등록·분석 명령도 같은 대응표를 쓰도록 자동으로 읽음
        self.assertEqual(r["layout"]["ledger_cols"]["세세목"], "내역")

    def test_dates_in_ledger_become_iso(self):
        from datetime import date
        from xlsx_io import Editor
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": "관내출장", "금액": 1000, "전표제출": date(2026, 3, 2)}])
        out = self.tmp / "d.xlsx"
        e.save(out)
        row = inspect(out)["ledger_rows"][0]
        self.assertEqual((row["전표제출"], row["연번"]), ("2026-03-02", 1))


if __name__ == "__main__":
    unittest.main()
