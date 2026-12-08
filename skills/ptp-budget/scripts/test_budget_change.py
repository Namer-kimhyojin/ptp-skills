"""예산변경: 차수별 이력(요청·승인·반려)과 승인 반영. 값은 모두 가짜."""
import copy
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import budget_change as bc
from append_rows import set_change
from init_workbook import create
from inspect_workbook import inspect
from test_init import SETUP
from xlsx_io import Book, Editor, LockedError

NOW = datetime(2026, 12, 8, 10, 0)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def made(self, **kw):
        s = copy.deepcopy(SETUP)
        s.update(kw)
        x = self.tmp / "m.xlsx"
        create(s, x)
        return x

    def budget(self, x):
        return {l["세세목"]: l["예산"] for l in inspect(x)["layout"]["lines"]}

    def plan(self, x):
        return {l["세세목"]: l["변경예산"] for l in inspect(x)["layout"]["lines"]}

    def cell(self, x, ref, sheet="집행현황"):
        c = Book(x).cells(sheet).get(ref)
        return c.value if c else None


class RequestTest(Base):
    def test_request_writes_column_and_history(self):
        x = self.made()
        r = bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW, 사유="행사 축소")
        self.assertEqual(r["차수"], 1)
        self.assertEqual(self.plan(x)["행사 대행"], 45_000_000)
        h = bc.history(x)
        self.assertEqual(len([y for y in h if y["차수"] == 0 and y["상태"] == "당초"]), 6)
        one = {y["세세목"]: y for y in h if y["차수"] == 1}
        self.assertEqual(set(one), {"행사 대행", "장소 임차"})
        self.assertEqual((one["행사 대행"]["변경 전"], one["행사 대행"]["변경 후"], one["행사 대행"]["증감"]),
                         (50_000_000, 45_000_000, -5_000_000))
        self.assertEqual((one["장소 임차"]["상태"], one["장소 임차"]["요청일"], one["장소 임차"]["사유"]),
                         ("요청", "2026-12-08", "행사 축소"))
        self.assertEqual(one["행사 대행"]["비목"], "직접비")
        self.assertTrue(Path(r["backup"]).exists())

    def test_request_again_replaces_pending(self):
        x = self.made()
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW)
        r = bc.request(x, {"장소 임차": None, "홍보물 제작": 10_000_000}, NOW, 사유="다시")
        self.assertEqual(r["차수"], 1)
        one = {y["세세목"]: y["변경 후"] for y in bc.history(x) if y["차수"] == 1}
        self.assertEqual(one, {"행사 대행": 45_000_000, "홍보물 제작": 10_000_000})
        self.assertEqual(len([y for y in bc.history(x) if y["차수"] == 0]), 6)  # 당초는 한 번만

    def test_request_from_column(self):
        x = self.made()
        set_change(x, {"회의비": 1_000_000, "국내여비": 4_000_000}, NOW)  # (안) 열을 손으로 적은 것과 같음
        r = bc.request(x, None, NOW)
        self.assertEqual({y["세세목"]: y["증감"] for y in bc.history(x) if y["차수"] == r["차수"]},
                         {"회의비": -1_000_000, "국내여비": 1_000_000})

    def test_request_rejects_unknown_and_bad_values(self):
        x = self.made()
        with self.assertRaises(ValueError):
            bc.request(x, {"없는 세세목": 1}, NOW)
        with self.assertRaises(ValueError):
            bc.request(x, {"회의비": -5}, NOW)
        with self.assertRaises(ValueError):
            bc.request(x, {}, NOW)  # 바뀌는 줄이 없음

    def test_column_values_are_validated(self):
        x = self.made()
        for bad in (-500, 1500.5):
            e = Editor(x)
            e.set_cells("집행현황", {"M13": bad})  # 회의비 줄 (안) 칸에 손으로 적은 값
            e.save(x)
            with self.assertRaisesRegex(ValueError, "회의비"):
                bc.request(x, None, NOW)

    def test_locked_file_refused(self):
        x = self.made()
        (self.tmp / f"~${x.name}").write_bytes(b"")
        with self.assertRaises(LockedError):
            bc.request(x, {"회의비": 1_000_000}, NOW)


class ApproveTest(Base):
    def test_approve_updates_budget_and_clears_column(self):
        x = self.made()
        rows_before = inspect(x)["ledger_rows"]
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW, 사유="행사 축소")
        r = bc.approve(x, NOW, 승인일="2026-12-20", 문서="OO과-123")
        self.assertEqual(r["차수"], 1)
        b = self.budget(x)
        self.assertEqual((b["행사 대행"], b["장소 임차"]), (45_000_000, 15_000_000))
        self.assertEqual(sum(b.values()), 100_000_000)
        self.assertIsNone(self.plan(x)["행사 대행"])
        one = [y for y in bc.history(x) if y["차수"] == 1]
        self.assertTrue(all(y["상태"] == "승인" and y["승인일"] == "2026-12-20" and y["문서번호"] == "OO과-123" for y in one))
        self.assertEqual(len(inspect(x)["ledger_rows"]), len(rows_before))

    def test_next_request_starts_from_approved(self):
        x = self.made()
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW)
        bc.approve(x, NOW, 승인일="2026-12-20")
        r = bc.request(x, {"행사 대행": 40_000_000, "장소 임차": 20_000_000}, NOW)
        self.assertEqual(r["차수"], 2)
        two = {y["세세목"]: y["변경 전"] for y in bc.history(x) if y["차수"] == 2}
        self.assertEqual(two["행사 대행"], 45_000_000)

    def test_column_edited_after_request_is_refused(self):
        x = self.made()
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW)
        set_change(x, {"행사 대행": 44_000_000}, NOW)
        before = x.read_bytes()
        with self.assertRaisesRegex(ValueError, "다시 요청"):
            bc.approve(x, NOW, 승인일="2026-12-20")
        self.assertEqual(x.read_bytes(), before)

    def test_no_pending_request(self):
        x = self.made()
        with self.assertRaisesRegex(ValueError, "요청"):
            bc.approve(x, NOW, 승인일="2026-12-20")

    def test_total_change_needs_fund_amounts(self):
        x = self.made()
        bc.request(x, {"행사 대행": 55_000_000}, NOW, 사유="협약변경 증액")
        with self.assertRaisesRegex(ValueError, "재원"):
            bc.approve(x, NOW, 승인일="2026-12-20")
        with self.assertRaisesRegex(ValueError, "합"):
            bc.approve(x, NOW, 승인일="2026-12-20", 재원={"국비": 60_000_000, "시비": 40_000_000})
        bc.approve(x, NOW, 승인일="2026-12-20", 재원={"국비": 65_000_000, "시비": 40_000_000})
        self.assertEqual(sum(self.budget(x).values()), 105_000_000)
        self.assertEqual(self.cell(x, "E20"), 65_000_000)
        self.assertIn("(국비) 65백만원, (시비) 40백만원", self.cell(x, "A4"))

    def test_single_fund_total_change_is_automatic(self):
        x = self.made(재원={"국비": 100_000_000})
        bc.request(x, {"행사 대행": 55_000_000}, NOW)
        bc.approve(x, NOW, 승인일="2026-12-20")
        self.assertIn("(국비) 105백만원", self.cell(x, "A4"))

    def test_fund_names_with_parentheses(self):
        x = self.made(재원={"국비(산업부)": 60_000_000, "시비": 40_000_000})
        bc.request(x, {"행사 대행": 55_000_000}, NOW)
        with self.assertRaisesRegex(ValueError, "재원"):
            bc.approve(x, NOW, 승인일="2026-12-20")  # 재원 2가지 → 금액 필요(하나로 잘못 읽어 자동 배정하면 안 됨)
        bc.approve(x, NOW, 승인일="2026-12-20", 재원={"국비(산업부)": 65_000_000, "시비": 40_000_000})
        self.assertEqual(self.cell(x, "E20"), 65_000_000)
        self.assertIn("(국비(산업부)) 65백만원, (시비) 40백만원", self.cell(x, "A4"))

    def test_unknown_fund_refused(self):
        x = self.made()
        bc.request(x, {"행사 대행": 55_000_000}, NOW)
        with self.assertRaisesRegex(ValueError, "재원"):
            bc.approve(x, NOW, 승인일="2026-12-20", 재원={"국비": 65_000_000, "도비": 40_000_000})


class RejectTest(Base):
    def test_reject_clears_column_keeps_history(self):
        x = self.made()
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW)
        r = bc.reject(x, NOW, 사유="전담기관 반려")
        self.assertEqual(r["차수"], 1)
        self.assertIsNone(self.plan(x)["행사 대행"])
        self.assertEqual(self.budget(x)["행사 대행"], 50_000_000)
        self.assertTrue(all(y["상태"] == "반려" for y in bc.history(x) if y["차수"] == 1))
        self.assertEqual(bc.request(x, {"회의비": 1_000_000, "국내여비": 4_000_000}, NOW)["차수"], 2)

    def test_status_sheet_still_recognized(self):
        x = self.made()
        bc.request(x, {"행사 대행": 45_000_000, "장소 임차": 15_000_000}, NOW)
        self.assertEqual(inspect(x)["layout"]["status_sheet"], "집행현황")
        self.assertIn(bc.SHEET, Book(x).sheet_names())


if __name__ == "__main__":
    unittest.main()
