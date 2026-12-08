"""확인표(check)·일괄 등록(apply)·변경안 기록(set_change)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from append_rows import apply, check, set_change
from budget_model import find_duplicates
from inspect_workbook import inspect

HERE = Path(__file__).resolve().parent
T = HERE.parent / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 7, 10, 0)


class AppendTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)
        src = self.tmp / "받은증빙"
        src.mkdir()
        for n in ("a.jpg", "b.pdf", "c.pdf", "d.pdf"):
            (src / n).write_bytes(n.encode())
        self.A = {"file": str(src / "a.jpg"), "거래일": "2026-03-12", "지급처": "가나식당", "공급가": 76364, "부가세": 7636,
                  "합계": 84000, "적요": "식대 4인", "지급방법": "카드", "세세목": "회의 식대 및 다과", "근거": "식대 4인", "확신": "높음"}
        self.B = dict(self.A, file=str(src / "b.pdf"))
        self.C = dict(self.A, file=str(src / "c.pdf"), 세세목="없는세세목", 합계=1000)
        self.D = {"file": str(src / "d.pdf"), "거래일": "2026-03-20", "지급처": "(주)코레일", "합계": 12000, "적요": "관내출장 교통비",
                  "지급방법": "계좌이체", "세세목": "관내출장", "근거": "열차 승차권", "확신": "낮음"}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_budget_account_mismatch_flagged(self):
        c = check(self.x, [dict(self.A, 예산과목="사업추진비")])[0]
        self.assertEqual(c["상태"], "확인 필요")
        self.assertIn("증빙 예산과목 '사업추진비' ≠ 재단계정 '회의행사비'", c["사유"])

    def test_budget_account_match_ok(self):
        self.assertEqual(check(self.x, [dict(self.A, 예산과목="회의 행사비")])[0]["상태"], "정상")

    def test_check_statuses(self):
        s = [x["상태"] for x in check(self.x, [self.A, self.B, self.C, self.D])]
        self.assertEqual(s, ["정상", "중복 의심(이번 #1)", "세세목 없음", "확인 필요"])

    def test_check_flags_missing_values(self):
        bad = dict(self.A, 합계=None, 지급방법="현금")
        r = check(self.x, [bad])[0]
        self.assertEqual(r["상태"], "확인 필요")
        self.assertIn("합계", r["사유"])
        self.assertIn("지급방법", r["사유"])

    def test_apply_writes_rows_files_and_links(self):
        r = apply(self.x, [self.A, self.D], on=date(2026, 12, 7), now=NOW)
        self.assertEqual((r["count"], r["sum"]), (2, 96000))
        rows = inspect(self.x)["ledger_rows"]
        a, d = rows[0], rows[1]
        self.assertEqual(a["내용"], "식대 4인 [거래 2026-03-12] (공급가 76364 / 부가세 7636)")
        self.assertEqual(d["내용"], "관내출장 교통비 [거래 2026-03-20]")
        self.assertEqual((a["전표제출"], a["결재일"], a["지급방법"], a["지급처"], a["금액"]),
                         ("2026-12-07", "2026-12-07", "카드", "가나식당", 84000))
        rel = "증빙/2_일반운영비/03_회의 식대 및 다과/0001_20260312_회의식대및다과_가나식당_84000.jpg"
        self.assertIn(f'HYPERLINK("{rel}"', a["_formulas"]["비고"])
        self.assertEqual((self.tmp / rel).read_bytes(), b"a.jpg")
        self.assertTrue((self.tmp / "증빙/2_일반운영비/05_관내출장/0002_20260320_관내출장_코레일_12000.pdf").exists())
        self.assertTrue(Path(r["backup"]).exists())

    def test_apply_refuses_duplicates_without_force(self):
        before = self.x.read_bytes()
        with self.assertRaises(ValueError):
            apply(self.x, [self.A, self.B], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(self.x.read_bytes(), before)
        self.assertFalse((self.tmp / "증빙").exists())
        r = apply(self.x, [self.A, dict(self.B, force=True)], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(r["count"], 2)

    def test_apply_refuses_unknown_category_even_with_force(self):
        with self.assertRaises(ValueError):
            apply(self.x, [dict(self.C, force=True)], on=date(2026, 12, 7), now=NOW)

    def test_second_run_detects_existing_duplicate(self):
        apply(self.x, [self.A], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(check(self.x, [self.B])[0]["상태"], "중복 의심(기존 #1)")

    def test_duplicate_with_unknown_existing_date(self):
        existing = [{"연번": 3, "지급처": "㈜가나식당", "금액": 84000, "내용": "식대", "결재일": "2026-04-01", "_formulas": {}}]
        self.assertEqual(find_duplicates(existing, [self.A]), {0: "중복 의심(일자 미상, 기존 #3)"})

    def test_long_payee_names_are_not_cut_for_duplicates(self):
        existing = [{"연번": 1, "지급처": "International Conference Services Ltd", "금액": 84000,
                     "거래일": "2026-03-12", "_formulas": {}}]
        new = [dict(self.A, 지급처="International Conference Systems Ltd", 합계=84000, 거래일="2026-03-12")]
        self.assertEqual(find_duplicates(existing, new), {})

    def test_locked_exit_code(self):
        items = self.tmp / "items.json"
        items.write_text(json.dumps([self.A], ensure_ascii=False), encoding="utf-8")
        (self.tmp / "~$사업비.xlsx").touch()
        p = subprocess.run([sys.executable, str(HERE / "append_rows.py"), "apply", str(self.x), str(items)],
                           capture_output=True, text=True, encoding="utf-8", env={"PYTHONUTF8": "1", **__import__("os").environ})
        self.assertEqual(p.returncode, 2)
        self.assertIn("엑셀에서 파일을 닫은 뒤", p.stderr)

    def test_check_cli_prints_table(self):
        items = self.tmp / "items.json"
        items.write_text(json.dumps([self.A], ensure_ascii=False), encoding="utf-8")
        p = subprocess.run([sys.executable, str(HERE / "append_rows.py"), "check", str(self.x), str(items)],
                           capture_output=True, text=True, encoding="utf-8", env={"PYTHONUTF8": "1", **__import__("os").environ})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("| 1 | a.jpg | 2026-03-12 | 가나식당 | 84,000 | 회의 식대 및 다과 | 식대 4인 | 정상 |", p.stdout)

    def test_set_change_writes_change_column(self):
        r = set_change(self.x, {"행사 기획/운영 용역": 129000000}, NOW)
        self.assertEqual(r["changed"], 1)
        line = inspect(self.x)["layout"]["lines"][0]
        self.assertEqual((line["변경예산"], line["예산"]), (129000000, 380000000))
        with self.assertRaises(ValueError):
            set_change(self.x, {"없는세세목": 1}, NOW)


if __name__ == "__main__":
    unittest.main()
