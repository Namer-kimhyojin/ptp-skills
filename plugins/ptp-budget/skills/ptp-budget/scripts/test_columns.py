"""사용일자(거래일)·재원구분 열이 있는 양식."""
import shutil
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from append_rows import apply, check
from budget_model import trade_date_of
from inspect_workbook import inspect
from test_inspect import rewrite_xlsx

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 7, 10, 0)


class ColumnsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        rewrite_xlsx(T, self.x, [("*", "결재일", "사용일자"), ("*", "지급방법", "재원구분")])
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        self.item = {"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
                     "지급방법": "카드", "세세목": "회의 식대 및 다과", "근거": "식대", "확신": "높음", "재원": "국비"}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_trade_date_and_fund_columns_are_filled(self):
        apply(self.x, [self.item], on=date(2026, 12, 7), now=NOW)
        row = inspect(self.x)["ledger_rows"][0]
        self.assertEqual(row["거래일"], "2026-03-12")
        self.assertEqual(row["재원구분"], "국비")
        self.assertNotIn("[거래", row["내용"])  # 거래일 열이 있으면 내용에 날짜 꼬리표를 붙이지 않는다
        self.assertEqual(trade_date_of(row), date(2026, 3, 12))

    def test_missing_fund_needs_confirmation(self):
        it = dict(self.item)
        del it["재원"]
        c = check(self.x, [it])[0]
        self.assertEqual(c["상태"], "확인 필요")
        self.assertIn("재원", c["사유"])


class NoSubmitColumnTest(unittest.TestCase):
    """전표제출 열을 못 찾으면 등록한 집행이 집행액에 안 잡힌다 → 쓰지 않는다."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        rewrite_xlsx(T, self.x, [("*", "전표제출", "처리메모")])
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        self.item = {"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 33000, "적요": "식대",
                     "지급방법": "카드", "세세목": "회의 식대 및 다과", "근거": "식대", "확신": "높음"}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_check_flags_missing_submit_column(self):
        c = check(self.x, [self.item])[0]
        self.assertEqual(c["상태"], "확인 필요")
        self.assertIn("전표제출 열", c["사유"])

    def test_apply_refuses_without_writing(self):
        before = self.x.read_bytes()
        with self.assertRaisesRegex(ValueError, "전표제출"):
            apply(self.x, [self.item], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(self.x.read_bytes(), before)  # 백업도 만들지 않고 원본 그대로
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name != "a.pdf"], ["사업비.xlsx"])


if __name__ == "__main__":
    unittest.main()
