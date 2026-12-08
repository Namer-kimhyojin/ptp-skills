"""update_excel.py 단위 시험. 실행: python -m unittest discover -s skills/ptp-rcms/scripts"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import openpyxl

from update_excel import DETAIL_HEADERS, normalize, run, to_date_text, to_int

HERE = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 8, 10, 0)
A = {"PDF파일명": "증빙_05.pdf", "비목": "연구재료비", "항목명": "시약 A", "집행일자": "2026-05-20",
     "금액": 165000, "공급가액": 150000, "부가세": 15000, "거래처": "가나상사", "RCMS등록": "성공"}
B = {"PDF파일명": "증빙_05.pdf", "비목": "연구활동비", "항목명": "서울 출장", "집행일자": "2026-05-22",
     "금액": "45,000원", "RCMS등록": "등록대기"}


def rows(path, sheet):
    ws = openpyxl.load_workbook(path)[sheet]
    return [[c.value for c in r] for r in ws.iter_rows()]


class ValueTest(unittest.TestCase):
    def test_to_int(self):
        self.assertEqual(to_int("150,000원"), 150000)
        self.assertEqual(to_int("₩ 1,000"), 1000)
        self.assertEqual(to_int(3.0), 3)
        self.assertIsNone(to_int(""))
        for bad in ("12만원", 1.5, True):
            with self.assertRaises(ValueError):
                to_int(bad)

    def test_to_date_text(self):
        self.assertEqual(to_date_text("2026.5.2"), "2026-05-02")
        self.assertEqual(to_date_text("2026/05/20"), "2026-05-20")
        self.assertEqual(to_date_text("2026년 5월 20일"), "2026-05-20")
        self.assertEqual(to_date_text(datetime(2026, 5, 20, 9, 30)), "2026-05-20")
        with self.assertRaises(ValueError):
            to_date_text("5월 20일")

    def test_normalize_required_and_vat(self):
        _, errs = normalize({"항목명": "x"})
        self.assertEqual(len(errs), 3)
        e, errs = normalize({**A, "금액": 150000})
        self.assertEqual(errs, [])
        self.assertIn("공급가액+부가세", e["경고"])
        _, errs = normalize({**A, "RCMS등록": "완료"})
        self.assertTrue(errs)


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "RCMS집행.xlsx"

    def test_create_append_and_summary(self):
        r = run(str(self.x), [A, B], now=NOW)
        self.assertEqual(len(r["추가"]), 2)
        d = rows(self.x, "상세내역")
        self.assertEqual(d[0], DETAIL_HEADERS)
        self.assertEqual(d[2][5], 45000)  # 문자열 금액이 숫자로
        s = rows(self.x, "비목별집계")
        self.assertEqual(s[1], ["연구재료비", 1, 165000, "2026-05-20"])
        self.assertEqual(s[-1][:3], ["합계", 1, 165000])  # 등록대기(B)는 집계에서 뺌
        self.assertFalse((self.tmp / "백업").exists())  # 새 파일은 백업 없음

    def test_duplicates_existing_and_same_batch(self):
        run(str(self.x), [A], now=NOW)
        same_date_other_format = {**A, "집행일자": "2026.5.20", "금액": "165,000"}
        r = run(str(self.x), [same_date_other_format, B, dict(B)], now=NOW)
        self.assertEqual(len(r["추가"]), 1)
        self.assertEqual(len(r["중복"]), 2)
        self.assertIn("이번 #2", r["중복"][1])
        self.assertEqual(len(rows(self.x, "상세내역")), 3)
        self.assertEqual(len(list((self.tmp / "백업").iterdir())), 1)

    def test_force_allows_duplicate(self):
        run(str(self.x), [A], now=NOW)
        r = run(str(self.x), [{**A, "force": True}], now=NOW)
        self.assertEqual(len(r["추가"]), 1)

    def test_check_only_does_not_write(self):
        run(str(self.x), [A], now=NOW)
        before = self.x.read_bytes()
        r = run(str(self.x), [A, B], check_only=True, now=NOW)
        self.assertEqual((len(r["추가"]), len(r["중복"])), (1, 1))
        self.assertEqual(self.x.read_bytes(), before)

    def test_invalid_rows_skipped(self):
        r = run(str(self.x), [{**A, "금액": "12만원"}, B], now=NOW)
        self.assertEqual(len(r["오류"]), 1)
        self.assertEqual(len(rows(self.x, "상세내역")), 2)

    def test_summary_keeps_order_and_clears_old_rows(self):
        run(str(self.x), [{**B, "RCMS등록": "성공"}, A], now=NOW)  # 연구활동비 먼저
        run(str(self.x), [{**A, "PDF파일명": "c.pdf", "금액": 1000, "공급가액": None, "부가세": None}], now=NOW)
        s = rows(self.x, "비목별집계")
        self.assertEqual([r[0] for r in s[1:]], ["연구활동비", "연구재료비", "합계"])
        ws = openpyxl.load_workbook(self.x)["비목별집계"]
        self.assertEqual(ws.max_row, 4)

    def test_old_14_column_file_upgraded(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "상세내역"
        ws.append(DETAIL_HEADERS[:14])
        ws.append(["2026-05-01 09:00", "old.pdf", "여비", "출장", "2026-04-30", 30000,
                   None, None, "코레일", "", "", "성공", "", ""])
        wb.save(self.x)
        r = run(str(self.x), [{**B, "RCMS등록": "수동처리"}], now=NOW)
        self.assertEqual(len(r["추가"]), 1)
        d = rows(self.x, "상세내역")
        self.assertEqual(d[0], DETAIL_HEADERS)
        self.assertEqual(rows(self.x, "비목별집계")[-1][:3], ["합계", 2, 75000])

    def test_foreign_header_refused(self):
        wb = openpyxl.Workbook()
        wb.active.title = "상세내역"
        wb.active.append(["연번", "세세목", "금액"])
        wb.save(self.x)
        with self.assertRaises(SystemExit):
            run(str(self.x), [A], now=NOW)


class CliTest(unittest.TestCase):
    def test_cp949_console_and_exit_codes(self):
        tmp = Path(tempfile.mkdtemp())
        data = tmp / "e.json"
        data.write_text(json.dumps([A, {**B, "금액": "12만원"}], ensure_ascii=False), encoding="utf-8-sig")
        env = {**os.environ, "PYTHONIOENCODING": "cp949"}
        p = subprocess.run([sys.executable, str(HERE / "update_excel.py"), "--file", str(tmp / "a.xlsx"),
                            "--data-file", str(data)], capture_output=True, env=env)
        self.assertEqual(p.returncode, 1, p.stderr.decode("utf-8", "replace"))  # 오류 1건 → 1, 나머지는 저장
        self.assertTrue((tmp / "a.xlsx").exists())


if __name__ == "__main__":
    unittest.main()
