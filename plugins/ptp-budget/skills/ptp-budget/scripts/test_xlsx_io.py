"""xlsx_io 읽기: 템플릿의 시트·표·행을 정확히 읽는지."""
import unittest
from datetime import date
from pathlib import Path

from xlsx_io import Book, col_to_idx, date_to_serial, idx_to_col, serial_to_date

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"


class ReadTest(unittest.TestCase):
    def test_sheets_and_tables(self):
        b = Book(T)
        self.assertEqual(b.sheet_names(), ["집행현황", "집행내역", "지출분석", "비고"])
        t = b.tables()
        self.assertEqual(t["집행내역"].columns[:5], ["연번", "비목", "세목", "세세목", "금액"])
        self.assertEqual(t["집행내역"].col_letters["전표제출"], "G")
        self.assertEqual((t["집행내역"].header_row, t["집행내역"].first_row, t["집행내역"].last_row), (1, 2, 45))
        self.assertEqual(t["관항목"].sheet, "비고")

    def test_table_rows_values_and_formulas(self):
        rows = Book(T).table_rows("집행내역")
        self.assertEqual(len(rows), 44)
        self.assertEqual(rows[0]["_row"], 2)
        self.assertTrue(rows[0]["_formulas"]["비목"].startswith("IFERROR(VLOOKUP("))
        self.assertEqual(rows[1]["_formulas"]["연번"], "ROW()-1")  # 공유 수식도 문자열로
        self.assertIsNone(rows[0]["세세목"])

    def test_shared_strings_and_numbers(self):
        b = Book(T)
        c = b.cells("집행현황")
        self.assertEqual(c["A1"].value, "■ OO 기업지원 사업 (2026년도)")
        self.assertEqual(c["E8"].value, 380000000)
        self.assertEqual(c["E24"].formula, "E23+E17")
        cats = b.table_rows("관항목")
        self.assertEqual(cats[0]["세세목"], "행사 기획/운영 용역")

    def test_defined_names(self):
        self.assertEqual(Book(T).defined_names()["비목구분"], "관항목[#All]")

    def test_col_and_date_helpers(self):
        for c in ["A", "Z", "AA", "XFD"]:
            self.assertEqual(idx_to_col(col_to_idx(c)), c)
        self.assertEqual(date_to_serial(date(2026, 12, 7)), 46363)
        self.assertEqual(serial_to_date(46363), date(2026, 12, 7))


if __name__ == "__main__":
    unittest.main()
