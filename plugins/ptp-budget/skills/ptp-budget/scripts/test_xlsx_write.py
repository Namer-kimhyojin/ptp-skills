"""xlsx_io 쓰기: 행 추가·표 확장·날짜 서식·확장(extLst) 보존·값 시트·백업·잠김."""
import re
import shutil
import tempfile
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path

from xlsx_io import Book, Editor, Formula, LayoutError, backup, is_locked

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"
FIRST_SSM = "행사 기획/운영 용역"


class WriteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "out.xlsx"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_append_fills_empty_formula_rows_first(self):
        e = Editor(T)
        rows = e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 84000, "전표제출": date(2026, 12, 7)}])
        self.assertEqual(rows, [2])
        e.save(self.out)
        r = Book(self.out).table_rows("집행내역")[0]
        self.assertEqual((r["세세목"], r["금액"]), (FIRST_SSM, 84000))
        self.assertIn("VLOOKUP", r["_formulas"]["비목"])

    def test_second_append_continues_after_last_used_row(self):
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1}])
        e.save(self.out)
        e2 = Editor(self.out)
        self.assertEqual(e2.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 2}]), [3])

    def test_date_written_as_serial_with_date_style(self):
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1, "전표제출": date(2026, 12, 7)}])
        e.save(self.out)
        b = Book(self.out)
        c = b.cells("집행내역")["G2"]
        self.assertEqual(c.value, 46363)
        self.assertTrue(b.is_date_style(c.style))

    def test_formula_and_text_values(self):
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1, "내용": "식대 <4인> & 다과",
                                          "비고": Formula('HYPERLINK("증빙/a.pdf","a.pdf")')}])
        e.save(self.out)
        r = Book(self.out).table_rows("집행내역")[0]
        self.assertEqual(r["내용"], "식대 <4인> & 다과")
        self.assertEqual(r["_formulas"]["비고"], 'HYPERLINK("증빙/a.pdf","a.pdf")')

    def test_extends_table_when_full(self):
        n = len(Book(T).table_rows("집행내역"))
        e = Editor(T)
        written = e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1}] * (n + 2))
        self.assertEqual(written[-1], n + 3)
        e.save(self.out)
        b = Book(self.out)
        t = b.tables()["집행내역"]
        self.assertEqual(t.last_row, n + 3)
        last = b.table_rows("집행내역")[-1]
        self.assertIn("VLOOKUP", last["_formulas"]["비목"])
        self.assertEqual(last["_formulas"]["연번"], "ROW()-1")
        xml = zipfile.ZipFile(self.out).read(t.part).decode()
        self.assertIn(f'ref="A1:K{n + 3}"', xml)
        sheet = zipfile.ZipFile(self.out).read(b.sheet_part("집행내역")).decode()
        self.assertIn(f'sqref="H2:H{n + 3}"', sheet)  # 조건부 서식 범위도 따라감

    def test_refuses_when_value_below_table(self):
        e = Editor(T)
        e.set_cells("집행내역", {"D47": "다른 표"})
        e.save(self.out)
        n = len(Book(self.out).table_rows("집행내역"))
        with self.assertRaises(LayoutError):
            Editor(self.out).append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1}] * (n + 1))

    def test_extlst_and_other_parts_preserved(self):
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": FIRST_SSM, "금액": 1}])
        e.save(self.out)
        a, b = zipfile.ZipFile(T), zipfile.ZipFile(self.out)
        for n in ["xl/worksheets/sheet1.xml", "xl/worksheets/sheet3.xml", "xl/worksheets/sheet4.xml",
                  "xl/theme/theme1.xml", "xl/sharedStrings.xml", "xl/comments1.xml"]:
            self.assertEqual(a.read(n), b.read(n), n)
        ext = lambda z: re.findall(rb"<extLst>.*?</extLst>", z.read("xl/worksheets/sheet2.xml"), re.S)
        self.assertEqual(ext(a), ext(b))

    def test_put_value_sheet_and_calc_on_load(self):
        e = Editor(T)
        e.put_value_sheet("점검결과", [["유형", "건"], ["증빙 누락", 2]])
        e.save(self.out)
        b = Book(self.out)
        self.assertIn("점검결과", b.sheet_names())
        self.assertEqual(b.cells("점검결과")["B2"].value, 2)
        self.assertIn('fullCalcOnLoad="1"', zipfile.ZipFile(self.out).read("xl/workbook.xml").decode())
        e2 = Editor(self.out)
        e2.put_value_sheet("점검결과", [["유형"], ["교체됨"]])
        e2.save(self.tmp / "o2.xlsx")
        b2 = Book(self.tmp / "o2.xlsx")
        self.assertEqual(b2.sheet_names().count("점검결과"), 1)
        self.assertEqual(b2.cells("점검결과")["A2"].value, "교체됨")
        self.assertNotIn("B2", b2.cells("점검결과"))

    def test_set_cells_existing_row(self):
        e = Editor(T)
        e.set_cells("집행현황", {"M8": 129000000})
        e.save(self.out)
        c = Book(self.out).cells("집행현황")
        self.assertEqual(c["M8"].value, 129000000)
        self.assertEqual(c["E8"].value, 380000000)

    def test_backup_and_lock(self):
        x = self.tmp / "사업비.xlsx"
        shutil.copy(T, x)
        p = backup(x, datetime(2026, 12, 7, 9, 5))
        self.assertEqual(p, self.tmp / "백업" / "사업비_20261207-0905.xlsx")
        self.assertTrue(p.exists())
        self.assertNotEqual(backup(x, datetime(2026, 12, 7, 9, 5)), p)  # 같은 분에 두 번이면 다른 이름
        self.assertFalse(is_locked(x))
        (self.tmp / "~$사업비.xlsx").touch()
        self.assertTrue(is_locked(x))


if __name__ == "__main__":
    unittest.main()
