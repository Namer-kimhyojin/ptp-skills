"""증빙 경로 규칙과 폴더 자동 관리(등록·정리·처음 도입)."""
import csv
import shutil
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from budget_model import Category, evidence_relpath, safe_folder, slug, trade_date_of
from inspect_workbook import inspect
from organize_evidence import apply_adopt, apply_sync, plan_adopt, plan_sync, register
from xlsx_io import Editor, Formula

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 7, 10, 0)
DIR1 = "증빙/1_사업운영비/01_행사 기획·운영 용역"
DIR_MEAL = "증빙/2_일반운영비/03_회의 식대 및 다과"


def link(rel: str) -> Formula:
    return Formula(f'HYPERLINK("{rel}","{rel.rsplit("/", 1)[-1]}")')


class RuleTest(unittest.TestCase):
    def test_relpath_rule(self):
        cat = Category("행사 기획/운영 용역", "행사운영", "사업운영비", 1, 1)
        p = evidence_relpath(cat, 3, date(2026, 3, 15), "(주)다라기획", 4800000, ".PDF")
        self.assertEqual(str(p), f"{DIR1}/0003_20260315_행사기획운영용역_다라기획_4800000.pdf")

    def test_safe_folder_and_slug(self):
        self.assertEqual(safe_folder(' 홍보영상 제작/게재 : "1차" '), "홍보영상 제작·게재 1차")
        self.assertEqual(slug("㈜가나 다라"), "가나다라")
        self.assertEqual(slug("주식회사 ABC-테크(본사)"), "ABC테크본사")
        self.assertEqual(slug("가" * 30), "가" * 20)

    def test_trade_date_sources(self):
        self.assertEqual(trade_date_of({"내용": "식대 [거래 2026-03-12] (공급가 1 / 부가세 0)"}), date(2026, 3, 12))
        self.assertEqual(trade_date_of({"내용": "식대", "_formulas": {"비고": 'HYPERLINK("증빙/a/b/0001_20260401_x_y_1.pdf","x")'}}),
                         date(2026, 4, 1))
        self.assertEqual(trade_date_of({"내용": None, "결재일": "2026-05-02"}), date(2026, 5, 2))
        self.assertIsNone(trade_date_of({"내용": "식대"}))


class FolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)
        self.src = self.tmp / "받은증빙"
        self.src.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _file(self, name: str, data: bytes = b"pdf") -> Path:
        p = self.src / name
        p.write_bytes(data)
        return p

    def _rows(self, rows):
        e = Editor(self.x)
        e.append_table_rows("집행내역", rows)
        e.save(self.x)

    def _log(self):
        with open(self.tmp / "증빙" / "_정리기록.csv", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    def test_register_copies_and_suffixes_collision(self):
        rel = f"{DIR1}/0001_20260315_행사기획운영용역_다라기획_4800000.pdf"
        a = register(self.x, self._file("계산서.pdf", b"A"), rel)
        b = register(self.x, self._file("이체.pdf", b"B"), rel)
        self.assertEqual(str(a), rel)
        self.assertEqual(str(b), rel.replace("_4800000.pdf", "_4800000_2.pdf"))
        self.assertTrue((self.src / "계산서.pdf").exists())  # 원본 그대로
        self.assertEqual((self.tmp / rel).read_bytes(), b"A")
        self.assertEqual([r["동작"] for r in self._log()], ["등록", "등록"])

    def test_sync_moves_when_category_changed(self):
        old = f"{DIR1}/0001_20260312_행사기획운영용역_가나식당_84000.jpg"
        register(self.x, self._file("영수증.jpg"), old)
        self._rows([{"세세목": "행사 기획/운영 용역", "금액": 84000, "지급처": "가나식당",
                     "내용": "식대 [거래 2026-03-12]", "비고": link(old)}])
        e = Editor(self.x)  # 사용자가 엑셀에서 세세목을 바꿈
        e.set_cells("집행내역", {"D2": "회의 식대 및 다과"})
        e.save(self.x)
        plan = plan_sync(self.x)
        new = f"{DIR_MEAL}/0001_20260312_회의식대및다과_가나식당_84000.jpg"
        self.assertEqual(plan["moves"], [{"연번": 1, "from": old, "to": new}])
        self.assertTrue((self.tmp / old).exists())  # 계획만으로는 안 움직임
        apply_sync(self.x, plan, NOW)
        self.assertTrue((self.tmp / new).exists())
        self.assertFalse((self.tmp / old).exists())
        self.assertIn(new, inspect(self.x)["ledger_rows"][0]["_formulas"]["비고"])
        self.assertTrue(any((self.tmp / "백업").iterdir()))
        self.assertEqual(self._log()[-1]["동작"], "이동")

    def test_sync_reports_missing_orphans_and_relinks(self):
        good = f"{DIR1}/0001_20260312_행사기획운영용역_가나식당_84000.jpg"
        register(self.x, self._file("a.jpg"), good)
        stray = self.tmp / DIR1 / "아무파일.pdf"
        stray.write_bytes(b"x")
        self._rows([
            {"세세목": "행사 기획/운영 용역", "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]",
             "비고": link(good.replace("0001_", "0009_"))},  # 깨진 링크, 파일은 연번 다른 이름으로 존재
            {"세세목": "관내출장", "금액": 12000, "지급처": "코레일", "내용": "출장 [거래 2026-03-20]"},  # 링크 없음
        ])
        plan = plan_sync(self.x)
        self.assertEqual([m["연번"] for m in plan["relinks"]], [1])
        self.assertEqual(plan["missing"], [2])
        self.assertEqual(plan["orphans"], [f"{DIR1}/아무파일.pdf"])
        apply_sync(self.x, plan, NOW)
        self.assertTrue((self.tmp / "증빙" / "_미등록" / "아무파일.pdf").exists())
        self.assertIn(good, inspect(self.x)["ledger_rows"][0]["_formulas"]["비고"])

    def test_adopt_existing_loose_files(self):
        self._rows([{"세세목": "관내출장", "금액": 12000, "지급처": "코레일", "결재일": date(2026, 3, 20)}])
        a, b = self._file("스캔001.pdf"), self._file("스캔002.pdf")
        plan = plan_adopt(self.x, {str(a): 1, str(b): None})
        rel = "증빙/2_일반운영비/05_관내출장/0001_20260320_관내출장_코레일_12000.pdf"
        self.assertEqual(plan["copies"], [{"연번": 1, "from": str(a), "to": rel}])
        self.assertEqual(plan["unmatched"], [str(b)])
        apply_adopt(self.x, plan, NOW)
        self.assertTrue((self.tmp / rel).exists())
        self.assertTrue((self.tmp / "증빙" / "_미등록" / "스캔002.pdf").exists())
        self.assertTrue(a.exists() and b.exists())  # 원본은 복사만
        self.assertIn(rel, inspect(self.x)["ledger_rows"][0]["_formulas"]["비고"])


if __name__ == "__main__":
    unittest.main()
