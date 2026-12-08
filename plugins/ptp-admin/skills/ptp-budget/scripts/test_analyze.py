"""집행·변경·점검 분석과 시트·HTML 출력."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from budget_model import Layout, analyze
from inspect_workbook import inspect
from xlsx_io import Book, Editor

HERE = Path(__file__).resolve().parent
T = HERE.parent / "assets" / "template.xlsx"
D = date(2026, 10, 1)


def layout(changes: dict | None = None) -> Layout:
    L = Layout.from_dict(inspect(T)["layout"])
    for line in L.lines:
        if changes and line.세세목 in changes:
            line.변경예산 = changes[line.세세목]
    return L


def row(ssm, amt, sub="2026-03-02", no=1, payee="코레일", memo="출장 [거래 2026-03-01]", link=True, method="계좌이체"):
    f = {"비고": f'HYPERLINK("증빙/x/{no:04d}_20260301_a_b_{amt}.pdf","x")'} if link else {}
    return {"연번": no, "세세목": ssm, "금액": amt, "전표제출": sub, "결재일": sub, "지급처": payee, "내용": memo,
            "지급방법": method, "_formulas": f}


class AnalyzeTest(unittest.TestCase):
    def line(self, res, ssm):
        return next(x for x in res["lines"] if x["세세목"] == ssm)

    def test_execution_counts_only_submitted_rows(self):
        res = analyze(layout(), [row("관내출장", 84000), row("관내출장", 50000, sub=None, no=2)], D, None)
        x = self.line(res, "관내출장")
        self.assertEqual((x["집행"], x["잔액"]), (84000, 4000000 - 84000))
        self.assertAlmostEqual(x["집행률"], 84000 / 4000000)
        self.assertEqual(res["total"]["집행"], 84000)
        self.assertEqual(res["monthly"], {"2026-03": 84000})
        self.assertEqual(res["by_method"], {"계좌이체": 84000})
        by_bi = {b["비목"]: b for b in res["by_비목"]}
        self.assertEqual(by_bi["일반운영비"]["예산"], 45000000)

    def test_over_budget_and_slow_warnings(self):
        res = analyze(layout(), [row("관내출장", 1200000), row("회의 식대 및 다과", 1100000, no=2)], D, None)
        w = {(x["세세목"], x["msg"].split()[0]) for x in res["warnings"]}
        self.assertIn(("관내출장", "집행"), w)  # 30% < 경과 75% − 20%p
        self.assertIn(("회의 식대 및 다과", "예산"), w)  # 1,100,000 > 1,000,000
        self.assertTrue(any(x["msg"].startswith("집행 부진") for x in res["warnings"] if x["세세목"] == "관내출장"))

    def test_partial_change_column(self):
        res = analyze(layout({"행사 기획/운영 용역": 380500000, "조달 수수료": 2500000}), [], D, None)
        ch = res["change"]
        self.assertTrue(ch["total_match"])
        x = {l["세세목"]: l for l in ch["lines"]}
        self.assertEqual(x["행사 기획/운영 용역"]["증감"], 500000)
        self.assertEqual(x["조달 수수료"]["증감"], -500000)
        self.assertEqual(x["기술컨설팅 지원"]["증감"], 0)  # 빈 칸 = 당초와 같음
        self.assertEqual(ch["approval"]["사업운영비"], "비목 내 조정")  # 비목 안에서만 오감
        self.assertEqual(ch["approval"]["일반운영비"], "변경 없음")

    def test_no_change_column_values(self):
        self.assertIsNone(analyze(layout(), [], D, None)["change"])

    def test_approval_with_limit(self):
        L = layout({"관내출장": 15250000, "행사 기획/운영 용역": 368750000})
        ch = analyze(L, [], D, 0.2)["change"]
        self.assertEqual(ch["approval"], {"사업운영비": "범위 내", "일반운영비": "승인 필요"})
        self.assertEqual(ch["moves_by_비목"], {"사업운영비": -11250000, "일반운영비": 11250000})
        self.assertEqual(analyze(L, [], D, None)["change"]["approval"]["일반운영비"], "지침 확인 필요")

    def test_shortfall_after_change(self):
        ch = analyze(layout({"관내출장": 100000}), [row("관내출장", 84000), row("관내출장", 30000, no=2)], D, None)["change"]
        x = next(l for l in ch["lines"] if l["세세목"] == "관내출장")
        self.assertEqual(x["변경후잔액"], 100000 - 114000)
        self.assertTrue(any("변경 후 부족" in w["msg"] for w in ch["warnings"]))

    def test_checks(self):
        rows = [row("관내출장", 84000, sub=None, link=False),
                row("관내출장", 12000, no=2), row("관내출장", 12000, no=3),
                row("없는세세목", 1, no=4)]
        res = analyze(layout(), rows, D, None,
                      evidence={"missing": [2], "orphans": ["증빙/x/고아.pdf"]},
                      formula_issues=[{"sheet": "집행현황", "cell": "G24", "kind": "hardcoded_total", "detail": "숫자 고정"}])
        kinds = [(c["유형"], c["연번"]) for c in res["checks"]]
        for k in [("전표제출 없음", 1), ("증빙 링크 없음", 1), ("증빙 누락", 2), ("중복 의심", 3),
                  ("세세목 미분류", 4), ("미등록 증빙", None), ("양식 수식 오류", None)]:
            self.assertIn(k, kinds)
        self.assertTrue(all(c["고칠 방법"] for c in res["checks"]))


    def test_by_fund_and_unassigned_check(self):
        L = layout()
        L.ledger_cols["재원구분"] = "재원구분"  # 재원 2가지 이상으로 만든 파일
        rows = [dict(row("관내출장", 84000, no=1), 재원구분="국비"),
                dict(row("관내출장", 16000, no=2), 재원구분="시비"),
                dict(row("관내출장", 5000, no=3), 재원구분=None),
                dict(row("관내출장", 7000, sub=None, no=4), 재원구분="국비")]  # 전표 미제출: 집행 아님
        res = analyze(L, rows, D, None)
        self.assertEqual(res["by_fund"], {"국비": 84000, "시비": 16000, "재원 미지정": 5000})
        self.assertIn(("재원 미지정", 3), [(c["유형"], c["연번"]) for c in res["checks"]])
        self.assertNotIn(("재원 미지정", 1), [(c["유형"], c["연번"]) for c in res["checks"]])

    def test_fund_table_in_sheet_and_html(self):
        import analyze as A
        L = layout()
        L.ledger_cols["재원구분"] = "재원구분"
        rows = [dict(row("관내출장", 84000, no=1), 재원구분="국비"), dict(row("관내출장", 5000, no=2), 재원구분="")]
        res = analyze(L, rows, D, None)
        s1 = A.sheets(res)["분석_집행현황"]
        at = [r[0] if r else None for r in s1].index("재원별")
        self.assertEqual(s1[at + 1][:2], ["국비", 84000])
        self.assertEqual(s1[at + 2][:2], ["재원 미지정", 5000])
        html = A.render_html(res)
        self.assertIn("재원별 집행", html)
        self.assertIn("재원 미지정", html)

    def test_no_fund_column_no_fund_table(self):
        res = analyze(layout(), [row("관내출장", 84000)], D, None)
        self.assertEqual(res["by_fund"], {})
        self.assertNotIn("재원 미지정", [c["유형"] for c in res["checks"]])


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        e = Editor(T)
        e.append_table_rows("집행내역", [{"세세목": "관내출장", "금액": 84000, "전표제출": date(2026, 3, 2), "지급방법": "카드"}])
        e.save(self.x)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_write_sheets_and_html(self):
        html = self.tmp / "대시보드.html"
        p = subprocess.run([sys.executable, str(HERE / "analyze.py"), str(self.x), "--asof", "2026-10-01",
                            "--write-sheets", "--html", str(html)], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(p.returncode, 0, p.stderr)
        names = Book(self.x).sheet_names()
        self.assertIn("분석_집행현황", names)
        self.assertIn("점검결과", names)
        self.assertNotIn("분석_변경대비", names)  # 변경(안)이 없으면 만들지 않음
        self.assertEqual(Book(self.x).cells("분석_집행현황")["A1"].value, "기준일 2026-10-01")
        h = html.read_text(encoding="utf-8")
        self.assertIn("<svg", h)
        self.assertNotIn("http", h)  # 외부 리소스 없음
        self.assertIn("OO 기업지원 사업", h)
        self.assertTrue(any((self.tmp / "백업").iterdir()))


    def test_write_sheets_invalidates_old_change_report(self):
        e = Editor(self.x)
        e.put_value_sheet("분석_변경대비", [["기준일 2026-03-01"], ["비목", "세세목"], ["옛 변경안"]])
        e.save(self.x)
        p = subprocess.run([sys.executable, str(HERE / "analyze.py"), str(self.x), "--asof", "2026-10-01",
                            "--write-sheets"], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(p.returncode, 0, p.stderr)
        vals = [c.value for c in Book(self.x).cells("분석_변경대비").values()]
        self.assertNotIn("옛 변경안", vals)
        self.assertIn("기준일 2026-10-01", vals)
        self.assertTrue(any("변경(안) 없음" in str(v) for v in vals))

if __name__ == "__main__":
    unittest.main()
