"""create --google: 구글 시트용 현황 파일 + 메뉴 스크립트 + 설치 안내."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from init_workbook import create
from inspect_workbook import inspect
from test_init import SETUP
from xlsx_io import Book, _parse_styles


class GoogleCreateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비현황.xlsx"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_outputs_and_ledger_columns(self):
        res = create(SETUP, self.x, google=True)
        gs, guide = Path(res["gas"]), Path(res["guide"])
        self.assertEqual(gs.name, "사업비메뉴.gs")
        self.assertIn("function onOpen(", gs.read_text(encoding="utf-8"))
        g = guide.read_text(encoding="utf-8")
        self.assertIn("개인정보", g.split("\n## ")[0])  # 맨 앞 경고
        self.assertIn("OO 지원 사업", g)
        b = Book(self.x)
        cols = b.tables()["집행내역"].columns
        self.assertEqual(cols[-2:], ["입력자", "입력시각"])
        self.assertIn("재원구분", cols)  # 재원 2가지 → 목록 상자도 그대로
        self.assertEqual(inspect(self.x)["formula_issues"], [])

    def test_config_sheet_feeds_menu(self):
        create(SETUP, self.x, google=True)
        c = Book(self.x).cells("_구성")
        self.assertEqual([c[f"{L}1"].value for L in "ABCDE"], ["비목", "세목", "세세목", "예산", "변경예산"])
        self.assertEqual((c["A2"].value, c["C2"].value), ("직접비", "행사 대행"))
        self.assertEqual(c["D2"].formula, "집행현황!E8")
        self.assertEqual(c["E6"].formula, 'IF(집행현황!M13="","",집행현황!M13)')  # 회의비 = 집행현황 13행
        self.assertEqual([c[f"H{r}"].value for r in (2, 3)], ["국비", "시비"])
        self.assertTrue(c["G2"].value)  # 지급방법 목록(양식 비고 시트에서)

    def test_summary_sheet(self):
        create(SETUP, self.x, google=True)
        c = Book(self.x).cells("요약")
        self.assertEqual(c["A1"].value, "OO 지원 사업")
        self.assertEqual([c[f"{L}4"].value for L in "ABCDEF"], ["구분", "예산", "집행", "잔액", "집행률", "기간 경과율"])
        self.assertEqual(c["B5"].formula, "집행현황!E16")
        self.assertEqual(c["C5"].formula, "집행현황!G16")
        self.assertIn("DATE(2026,3,1)", c["F5"].formula)
        _, xfs = _parse_styles(Book(self.x)._parts["xl/styles.xml"])
        self.assertEqual((xfs[c["B5"].style], xfs[c["E5"].style]), (3, 10))  # #,##0 · 0.00%
        rows = {c[f"A{r}"].value: r for r in range(8, 12) if f"A{r}" in c}
        self.assertEqual(c[f"B{rows['직접비']}"].formula, "집행현황!E11")
        self.assertEqual(c[f"C{rows['간접비']}"].formula, "집행현황!G15")
        flat = " ".join(str(x.formula) for x in c.values() if x.formula)
        self.assertIn("COUNTIFS(집행내역!D:D", flat)

    def test_analysis_month_dropdowns(self):
        create(SETUP, self.x, google=True)
        with zipfile.ZipFile(self.x) as z:
            part = Book(self.x).sheet_part("지출분석")
            xml = z.read(part).decode("utf-8")
        self.assertRegex(xml, r'<dataValidation [^>]*sqref="D1"[^>]*>\s*<formula1>"2025,2026,2027"</formula1>')
        self.assertRegex(xml, r'<dataValidation [^>]*sqref="D2"[^>]*>\s*<formula1>"1,2,3,4,5,6,7,8,9,10,11,12"</formula1>')

    def test_google_refuses_replace(self):
        create(SETUP, self.x)
        with self.assertRaises(ValueError):
            create(SETUP, self.x, replace=True, google=True)

    def test_cli_flag(self):
        st = self.tmp / "setup.json"
        st.write_text(json.dumps(SETUP, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("init_workbook.py")), "create", str(st), str(self.x), "--google"],
                           capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONUTF8": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("사업비메뉴.gs", r.stdout)
        self.assertIn("구글_설치안내.md", r.stdout)
        self.assertTrue((self.tmp / "사업비메뉴.gs").exists())


if __name__ == "__main__":
    unittest.main()
