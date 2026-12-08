"""구글폼 접수함: 예산 탭 CSV, 응답 → items, 영수증 묶음 틀, 폼 값 대조·접수번호 중복 막기."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from append_rows import apply, check
from form_intake import budget_rows, form_items, parse_amount, parse_date, scan_items
from inspect_workbook import inspect

HERE = Path(__file__).resolve().parent
T = HERE.parent / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 7, 10, 0)
HEAD = ["타임스탬프", "이메일 주소", "사용일", "지급처", "금액(원, 부가세 포함)", "세세목", "지급방법", "사용 내용", "영수증", "접수번호"]


class FormIntakeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)
        self.rc = self.tmp / "영수증"
        (self.rc / "하위").mkdir(parents=True)
        (self.rc / "R0001_사진.jpg").write_bytes(b"a")
        (self.rc / "하위" / "R0002_전표.pdf").write_bytes(b"b")
        (self.rc / "R0002_이체.pdf").write_bytes(b"c")
        self.csv = self.tmp / "응답.csv"
        rows = [HEAD,
                ["2026. 12. 2 오후 3:00:00", "a@x.kr", "2026. 12. 2", "가나식당", "84,000", "회의 식대 및 다과", "카드",
                 "식대 4인", "https://drive.google.com/open?id=abc", "R0001"],
                ["", "b@x.kr", "12/3/2026", "(주)다라", "60000", "회의 식대 및 다과", "현금", "", "", "R0002"],
                ["", "c@x.kr", "2026-12-04", "마바", "1000", "회의 식대 및 다과", "카드", "", "", ""],
                ["", "d@x.kr", "2026-12-05", "사아", "2000", "회의 식대 및 다과", "카드", "", "", "R0003"]]
        with open(self.csv, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(rows)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_parse(self):
        self.assertEqual(parse_date("2026. 3. 12"), "2026-03-12")
        self.assertEqual(parse_date("3/12/2026"), "2026-03-12")
        self.assertEqual(parse_date("2026-02-30"), None)
        self.assertEqual(parse_amount("84,000원"), 84000)
        self.assertEqual(parse_amount("0"), None)

    def test_form_items(self):
        res = form_items(self.csv, self.rc)
        a, b, c = res["items"]
        self.assertEqual(a["접수번호"], "R0001")
        self.assertEqual(a["거래일"], "2026-12-02")
        self.assertEqual(a["합계"], 84000)
        self.assertEqual(a["확신"], "낮음")
        self.assertEqual(a["폼"]["지급처"], "가나식당")
        self.assertTrue(a["file"].endswith("R0001_사진.jpg"))
        self.assertEqual(b["거래일"], "2026-12-03")
        self.assertIsNone(b["지급방법"])  # 목록에 없는 '현금'은 비움
        self.assertEqual(len(b["추가파일"]), 1)  # 하위 폴더까지 찾고 하나는 추가파일로
        self.assertIsNone(c["file"])
        notes = "\n".join(res["notes"])
        self.assertIn("접수번호 없음", notes)
        self.assertIn("R0003: 영수증 파일 없음", notes)
        self.assertIn("R0002: 영수증 2개", notes)

    def test_form_items_skips_done(self):
        res = form_items(self.csv, self.rc, done={"R0001"})
        self.assertEqual(res["skipped"], ["R0001"])
        self.assertEqual([i["접수번호"] for i in res["items"]], ["R0002", "R0003"])

    def test_missing_columns(self):
        bad = self.tmp / "bad.csv"
        bad.write_text("타임스탬프,이름\n1,2\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            form_items(bad, self.rc)

    def test_scan(self):
        (self.rc / "_미등록").mkdir()
        (self.rc / "_미등록" / "x.jpg").write_bytes(b"x")
        (self.rc / "메모.txt").write_text("x")
        items = scan_items(self.rc)
        self.assertEqual(len(items), 3)
        self.assertTrue(all(i["확신"] == "낮음" and i["합계"] is None for i in items))

    def _item(self, **kw):
        it = {"접수번호": "R0001", "file": str(self.rc / "R0001_사진.jpg"), "거래일": "2026-03-12", "지급처": "가나식당",
              "합계": 84000, "적요": "식대 4인", "지급방법": "카드", "세세목": "회의 식대 및 다과", "근거": "식대 4인",
              "확신": "높음", "폼": {"거래일": "2026-03-12", "지급처": "(주)가나식당", "합계": 84000,
                                   "세세목": "회의 식대 및 다과", "지급방법": "카드"}}
        it.update(kw)
        return it

    def test_check_form_diff(self):
        ok = check(self.x, [self._item()])[0]
        self.assertEqual(ok["상태"], "정상")  # (주) 표기 차이는 같은 지급처
        bad = check(self.x, [self._item(합계=48000)])[0]
        self.assertEqual(bad["상태"], "확인 필요")
        self.assertIn("폼 입력과 다름(합계)", bad["사유"])

    def test_receipt_no_registered_once(self):
        r = apply(self.x, [self._item()], date(2026, 3, 31), NOW)
        self.assertEqual(r["count"], 1)
        rows = inspect(self.x)["ledger_rows"]
        self.assertTrue(any("[접수 R0001]" in str(x.get("내용")) for x in rows))
        # 같은 접수번호를 다시 넣으면 다른 값이어도 막히고, force 로도 못 넣는다
        again = self._item(합계=50000, 지급처="다른곳", force=True)
        again["폼"] = None
        c = check(self.x, [again])[0]
        self.assertTrue(c["상태"].startswith("중복 의심"))
        self.assertIn("접수 R0001", c["상태"])
        with self.assertRaises(ValueError):
            apply(self.x, [again], date(2026, 3, 31), NOW)
        # 예산 탭 CSV 에 등록 접수번호가 실린다
        rows = budget_rows(self.x, date(2026, 12, 31))
        self.assertEqual(rows[0][-1], "등록접수번호")
        hit = [r for r in rows[1:] if r[2] == "회의 식대 및 다과"][0]
        self.assertEqual(hit[-1], "R0001")
        self.assertEqual(hit[4], 84000)
        # 기준일이 전표 제출보다 앞이면 집행에도, 등록 접수번호에도 넣지 않는다
        early = [r for r in budget_rows(self.x, date(2026, 3, 30))[1:] if r[2] == "회의 식대 및 다과"][0]
        self.assertEqual((early[4], early[-1]), (0, ""))

    def test_same_no_twice_in_batch(self):
        c = check(self.x, [self._item(), self._item(file=str(self.rc / "R0002_이체.pdf"), 합계=1000, 지급처="x")])
        self.assertTrue(c[1]["상태"].startswith("중복 의심(이번 #1"))

    def test_cli(self):
        out = self.tmp / "예산.csv"
        p = subprocess.run([sys.executable, str(HERE / "form_intake.py"), "sheet", str(self.x), "--out", str(out),
                            "--asof", "2026-12-31"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(out.read_bytes().startswith(b"\xef\xbb\xbf"))
        j = self.tmp / "items.json"
        p = subprocess.run([sys.executable, str(HERE / "form_intake.py"), "items", str(self.csv), str(self.rc),
                            "--out", str(j), "--xlsx", str(self.x)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(json.loads(j.read_text(encoding="utf-8"))), 3)
        self.assertIn("접수번호 없음", p.stdout)

    def test_relative_folder_other_out_dir(self):
        """영수증 폴더를 상대 경로로, --out 은 다른 폴더로 줘도 append_rows 가 파일을 찾는다."""
        from append_rows import _load_items
        (self.tmp / "out").mkdir()
        for mode, args in (("scan", ["영수증"]), ("items", [str(self.csv), "영수증"])):
            out = self.tmp / "out" / f"{mode}.json"
            p = subprocess.run([sys.executable, str(HERE / "form_intake.py"), mode, *args, "--out", "out/" + out.name],
                               cwd=self.tmp, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            items = [it for it in _load_items(out) if it.get("file")]
            self.assertTrue(items)
            for it in items:
                self.assertTrue(Path(it["file"]).is_file(), it["file"])

    def test_link_only_row_has_data(self):
        """비고에 캐시 값 없는 HYPERLINK 수식만 있는 행도 집행 행으로 본다."""
        from budget_model import _has_data
        self.assertTrue(_has_data({"_formulas": {"비고": 'HYPERLINK("증빙/a.jpg","a.jpg")'}}))
        self.assertFalse(_has_data({"_formulas": {"연번": "ROW()-1"}}))

    def test_receipt_needs_content_column(self):
        """내용 열이 없는 양식이면 접수번호를 남길 수 없어 폼 접수분 등록을 막는다."""
        from unittest import mock
        import append_rows
        real = append_rows.inspect(self.x)
        real["layout"]["ledger_cols"].pop("내용")
        with mock.patch.object(append_rows, "inspect", return_value=real):
            c = append_rows.check(self.x, [self._item()])[0]
            self.assertIn(append_rows.NO_NOTE, c["사유"])
            with self.assertRaises(ValueError):
                append_rows.apply(self.x, [self._item()], date(2026, 3, 31), NOW)


if __name__ == "__main__":
    unittest.main()
