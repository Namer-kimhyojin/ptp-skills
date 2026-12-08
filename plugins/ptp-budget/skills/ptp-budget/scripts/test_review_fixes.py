"""전체 리뷰에서 나온 결함 재현 테스트."""
import re
import shutil
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

from append_rows import apply, set_change
import analyze as analyze_cli
from budget_model import Layout, analyze, evidence_relpath, link_of
from inspect_workbook import inspect
from organize_evidence import apply_sync, plan_adopt, plan_sync
from test_inspect import rewrite_xlsx
from xlsx_io import Book, Editor, Formula, LayoutError

T = Path(__file__).resolve().parents[1] / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 7, 10, 0)
MEAL = "회의 식대 및 다과"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"
        shutil.copy(T, self.x)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rows(self, rows):
        e = Editor(self.x)
        e.append_table_rows("집행내역", rows)
        e.save(self.x)

    def expected(self, no, d, payee, amt):
        L = Layout.from_dict(inspect(self.x)["layout"])
        return str(evidence_relpath(L.category(MEAL), no, d, payee, amt, ".pdf"))


class SyncTest(Base):
    def test_sync_does_not_give_linked_file_to_another_row(self):
        rel2 = self.expected(2, date(2026, 2, 25), "가나통신", 33000)
        (self.tmp / rel2).parent.mkdir(parents=True)
        (self.tmp / rel2).write_bytes(b"feb")
        self.rows([
            {"세세목": MEAL, "금액": 33000, "지급처": "가나통신", "내용": "1월 [거래 2026-01-25]"},
            {"세세목": MEAL, "금액": 33000, "지급처": "가나통신", "내용": "2월 [거래 2026-02-25]",
             "비고": Formula(f'HYPERLINK("{rel2}","x")')},
        ])
        plan = plan_sync(self.x)
        self.assertEqual(plan["moves"], [])
        self.assertEqual(plan["missing"], [1])

    def test_sync_copies_file_outside_evidence_folder(self):
        scan = self.tmp / "스캔" / "영수증.pdf"
        scan.parent.mkdir()
        scan.write_bytes(b"r")
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]",
                    "비고": Formula(f'HYPERLINK("{scan}","영수증.pdf")')}])
        plan = plan_sync(self.x)
        self.assertEqual(len(plan["moves"]), 1)
        apply_sync(self.x, plan, NOW)
        self.assertTrue(scan.exists())  # 증빙 폴더 밖 원본은 그대로
        self.assertTrue((self.tmp / self.expected(1, date(2026, 3, 12), "가나식당", 84000)).exists())

    def test_sheet_hyperlink_is_recognised_and_replaced(self):
        old = "증빙/옛폴더/영수증.pdf"
        (self.tmp / old).parent.mkdir(parents=True)
        (self.tmp / old).write_bytes(b"r")
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]"}])
        y = self.tmp / "y.xlsx"
        rel_t = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
        rewrite_xlsx(self.x, y, [
            ("xl/worksheets/sheet2.xml", "<pageMargins", '<hyperlinks><hyperlink ref="K2" r:id="rId9"/></hyperlinks><pageMargins'),
            ("xl/worksheets/_rels/sheet2.xml.rels", "</Relationships>",
             f'<Relationship Id="rId9" Type="{rel_t}" Target="{quote(old)}" TargetMode="External"/></Relationships>')])
        shutil.move(y, self.x)
        row = inspect(self.x)["ledger_rows"][0]
        self.assertEqual(link_of(row), old)
        plan = plan_sync(self.x)
        self.assertEqual(plan["missing"], [])
        self.assertEqual(plan["orphans"], [])
        apply_sync(self.x, plan, NOW)
        xml = Book(self.x).part_bytes("xl/worksheets/sheet2.xml").decode()
        self.assertNotIn('<hyperlink ref="K2"', xml)
        self.assertIn("HYPERLINK(", inspect(self.x)["ledger_rows"][0]["_formulas"]["비고"])

    def test_adopt_resolves_paths_beside_mapping_and_reports_missing(self):
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]"}])
        d = self.tmp / "옛증빙"
        d.mkdir()
        (d / "a.pdf").write_bytes(b"a")
        plan = plan_adopt(self.x, {"a.pdf": 1, "없는파일.pdf": 1}, base_dir=d)
        self.assertEqual([Path(c["from"]) for c in plan["copies"]], [d / "a.pdf"])
        self.assertEqual([p["from"] for p in plan["problems"]], ["없는파일.pdf"])


class AnalyzeRobustTest(Base):
    def layout(self):
        return Layout.from_dict(inspect(self.x)["layout"])

    def test_asof_excludes_later_submissions(self):
        r = {"연번": 1, "세세목": "관내출장", "금액": 84000, "전표제출": "2026-11-01", "_formulas": {}}
        res = analyze(self.layout(), [r], date(2026, 3, 1), None)
        self.assertEqual(res["total"]["집행"], 0)

    def test_text_amount_is_reported_not_crash(self):
        r = {"연번": 1, "세세목": "관내출장", "금액": "12,000", "전표제출": "2026-03-02", "_formulas": {}}
        res = analyze(self.layout(), [r], date(2026, 10, 1), None)
        self.assertIn(("금액 오류", 1), [(c["유형"], c["연번"]) for c in res["checks"]])

    def test_blank_amount_is_reported(self):
        r = {"연번": 1, "세세목": "관내출장", "금액": None, "전표제출": "2026-03-02", "지급처": "코레일", "_formulas": {}}
        res = analyze(self.layout(), [r], date(2026, 10, 1), None)
        self.assertIn(("금액 오류", 1), [(c["유형"], c["연번"]) for c in res["checks"]])

    def test_number_in_date_column_does_not_break_inspect(self):
        self.rows([{"세세목": "관내출장", "금액": 1000, "전표제출": 20260312}])
        r = inspect(self.x)
        self.assertEqual(r["ledger_rows"][0]["전표제출"], 20260312)
        res = analyze(Layout.from_dict(r["layout"]), r["ledger_rows"], date(2026, 10, 1), None)
        self.assertIn(("날짜 오류", 1), [(c["유형"], c["연번"]) for c in res["checks"]])


class ApplyColumnsTest(Base):
    def item(self):
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        return {"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
                "지급방법": "카드", "세세목": MEAL, "근거": "식대", "확신": "높음"}

    def test_apply_without_optional_columns(self):
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("*", "결재일", "확인일"), ("*", "지급방법", "방법")])
        shutil.move(y, self.x)
        r = apply(self.x, [self.item()], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(r["count"], 1)

    def test_vat_mismatch_is_flagged_but_not_blocking(self):
        it = dict(self.item(), 공급가=70000, 부가세=7000)  # 봉사료 등으로 합계와 다름
        r = apply(self.x, [it], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(r["count"], 1)

    def test_apply_without_link_column_stops_clearly(self):
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("*", "비고", "메모")])
        shutil.move(y, self.x)
        with self.assertRaisesRegex(ValueError, "비고"):
            apply(self.x, [self.item()], on=date(2026, 12, 7), now=NOW)


class TemplateTest(unittest.TestCase):
    def test_every_line_has_rate_and_change_formulas(self):
        c = Book(T).cells("집행현황")
        for line in inspect(T)["layout"]["lines"]:
            for col in "IKLNO":
                ref = f"{col}{line['row']}"
                self.assertTrue(ref in c and c[ref].formula, ref)
        self.assertIn("IFERROR", c["O24"].formula)


class PrReviewTest(Base):
    """PR #44 리뷰 지적 재현."""

    def test_sync_rejects_candidate_with_other_trade_date(self):
        feb = self.expected(2, date(2026, 2, 25), "코레일", 33000)
        (self.tmp / feb).parent.mkdir(parents=True)
        (self.tmp / feb).write_bytes(b"feb")
        self.rows([{"세세목": MEAL, "금액": 33000, "지급처": "코레일", "내용": "1월 [거래 2026-01-25]"}])
        plan = plan_sync(self.x)
        self.assertEqual(plan["moves"], [])
        self.assertEqual(plan["missing"], [1])
        self.assertEqual(plan["orphans"], [feb])

    def test_relink_writes_link_for_found_file_without_link(self):
        rel = self.expected(1, date(2026, 3, 12), "가나식당", 84000)
        (self.tmp / rel).parent.mkdir(parents=True)
        (self.tmp / rel).write_bytes(b"r")
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]"}])
        plan = plan_sync(self.x)
        self.assertEqual([m["연번"] for m in plan["relinks"]], [1])
        self.assertEqual(apply_sync(self.x, plan, NOW)["relinked"], 1)
        self.assertEqual(link_of(inspect(self.x)["ledger_rows"][0]), rel)

    def test_ledger_without_serial_column_gets_row_number(self):
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("*", "연번", "번호")])
        shutil.move(y, self.x)
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        apply(self.x, [{"file": str(f), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
                        "지급방법": "카드", "세세목": MEAL, "근거": "식대", "확신": "높음"}], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(inspect(self.x)["ledger_rows"][0]["연번"], 1)
        plan_sync(self.x)
        analyze_cli.run(self.x, date(2026, 12, 7), None)

    def test_set_change_keeps_cached_value_of_unrelated_formula(self):
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("xl/worksheets/sheet1.xml", '<c r="E8" s="209"><v>380000000</v></c>',
                                  '<c r="E8" s="209"><f>190000000*2</f><v>380000000</v></c>')])
        shutil.move(y, self.x)
        line = inspect(self.x)["layout"]["lines"][0]
        set_change(self.x, {line["세세목"]: 100}, NOW)
        self.assertEqual(inspect(self.x)["layout"]["lines"][0]["예산"], 380000000)

    def test_table_totals_row_is_not_data_or_append_target(self):
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("xl/tables/table1.xml", 'ref="A1:K45"', 'ref="A1:K45" totalsRowCount="1"')])
        shutil.move(y, self.x)
        t = Book(self.x).tables()["집행내역"]
        self.assertEqual(t.last_row, 44)
        self.rows([{"세세목": MEAL, "금액": 1000 + i} for i in range(43)])
        with self.assertRaises(LayoutError):
            self.rows([{"세세목": MEAL, "금액": 5}])


class PrReview2Test(Base):
    """PR #44 2차 리뷰 지적 재현."""

    def test_unclassified_spending_counts_in_total(self):
        r = {"연번": 1, "세세목": "오타분류", "금액": 84000, "전표제출": "2026-03-02", "_formulas": {}}
        res = analyze(Layout.from_dict(inspect(self.x)["layout"]), [r], date(2026, 10, 1), None)
        self.assertEqual(res["total"]["집행"], 84000)
        self.assertEqual(res["total"]["미분류"], 84000)
        self.assertEqual(res["total"]["잔액"], res["total"]["예산"] - 84000)

    def test_broken_link_is_reported_even_if_repair_found(self):
        good = self.expected(1, date(2026, 3, 12), "가나식당", 84000)
        (self.tmp / good).parent.mkdir(parents=True)
        (self.tmp / good).write_bytes(b"r")
        old = "증빙/옛폴더/" + Path(good).name
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]",
                    "전표제출": date(2026, 3, 13), "비고": Formula(f'HYPERLINK("{old}","x")')}])
        res = analyze_cli.run(self.x, date(2026, 12, 7), None)
        self.assertIn(("증빙 누락", 1), [(c["유형"], c["연번"]) for c in res["checks"]])

    def test_sync_does_not_move_file_shared_by_two_rows(self):
        jan = self.expected(1, date(2026, 1, 25), "코레일", 33000)
        (self.tmp / jan).parent.mkdir(parents=True)
        (self.tmp / jan).write_bytes(b"jan")
        lk = Formula(f'HYPERLINK("{jan}","x")')
        self.rows([{"세세목": MEAL, "금액": 33000, "지급처": "코레일", "내용": "1월 [거래 2026-01-25]", "비고": lk},
                   {"세세목": MEAL, "금액": 33000, "지급처": "코레일", "내용": "2월 [거래 2026-02-25]", "비고": lk}])
        plan = plan_sync(self.x)
        self.assertEqual(plan["moves"], [])
        self.assertEqual(plan["conflicts"], [{"from": jan, "연번": [1, 2]}])
        apply_sync(self.x, plan, NOW)
        self.assertTrue((self.tmp / jan).exists())

    def test_extending_table_keeps_cells_beside_it(self):
        e = Editor(self.x)
        e.set_cells("집행내역", {"N46": "메모", "N45": "옆 메모"})
        e.save(self.x)
        self.rows([{"세세목": MEAL, "금액": 1000 + i} for i in range(45)])
        c = Book(self.x).cells("집행내역")
        self.assertEqual(c["N46"].value, "메모")
        self.assertEqual(c["E46"].value, 1044)
        self.assertNotIn("N47", c)  # 옆 칸 값은 새 행에 복사하지 않는다

    def test_1904_date_system_is_honoured(self):
        y = self.tmp / "y.xlsx"
        wb = Book(self.x).part_bytes("xl/workbook.xml").decode()
        old = re.search(r"<workbookPr\b[^>]*?/?>", wb).group(0)
        rewrite_xlsx(self.x, y, [("xl/workbook.xml", old, old.replace("<workbookPr", '<workbookPr date1904="1"', 1))])
        shutil.move(y, self.x)
        self.rows([{"세세목": MEAL, "금액": 1000, "전표제출": date(2026, 3, 12)}])
        self.assertEqual(Book(self.x).cells("집행내역")["G2"].value, 46093 - 1462)
        self.assertEqual(inspect(self.x)["ledger_rows"][0]["전표제출"], "2026-03-12")


class PrReview3Test(Base):
    """PR #44 3차 리뷰 지적 재현."""

    def test_submitted_expense_with_blank_category_is_counted_and_flagged(self):
        r = {"연번": 1, "세세목": None, "금액": 84000, "지급처": "가나식당", "전표제출": "2026-03-02", "_formulas": {}}
        res = analyze(Layout.from_dict(inspect(self.x)["layout"]), [r], date(2026, 10, 1), None)
        self.assertEqual(res["total"]["미분류"], 84000)
        self.assertEqual(res["total"]["집행"], 84000)
        self.assertIn(("세세목 미분류", 1), [(c["유형"], c["연번"]) for c in res["checks"]])

    def test_invalid_calendar_date_is_reported_not_crash(self):
        f = self.tmp / "증빙" / "receipt.pdf"
        f.parent.mkdir()
        f.write_bytes(b"r")
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "전표제출": "2026-02-30",
                    "비고": Formula('HYPERLINK("증빙/receipt.pdf","receipt.pdf")')}])
        res = analyze_cli.run(self.x, date(2026, 12, 7), None)
        self.assertIn(("날짜 오류", 1), [(c["유형"], c["연번"]) for c in res["checks"]])


class PrReview4Test(Base):
    """PR #44 4차 리뷰 지적 재현."""

    def test_sync_keeps_file_linked_from_row_with_blank_category(self):
        f = self.tmp / "증빙" / "receipt.pdf"
        f.parent.mkdir()
        f.write_bytes(b"r")
        self.rows([{"금액": 84000, "지급처": "가나식당", "전표제출": "2026-03-02",
                    "비고": Formula('HYPERLINK("증빙/receipt.pdf","receipt.pdf")')}])
        plan = plan_sync(self.x)
        self.assertEqual(plan["orphans"], [])
        apply_sync(self.x, plan, NOW)
        self.assertTrue(f.exists())

    def test_undated_duplicate_found_in_either_order(self):
        dated = {"연번": 1, "세세목": MEAL, "금액": 33000, "지급처": "코레일", "내용": "[거래 2026-01-25]",
                 "전표제출": "2026-01-26", "_formulas": {}}
        undated = {"연번": 2, "세세목": MEAL, "금액": 33000, "지급처": "코레일", "전표제출": "2026-01-26", "_formulas": {}}
        L = Layout.from_dict(inspect(self.x)["layout"])
        for rows in ([dated, undated], [undated, dated]):
            res = analyze(L, rows, date(2026, 10, 1), None)
            self.assertIn("중복 의심", [c["유형"] for c in res["checks"]], [r["연번"] for r in rows])

    def test_apply_without_payment_method_or_payee(self):
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        it = {"file": str(f), "거래일": "2026-03-12", "합계": 84000, "적요": "식대",
              "세세목": MEAL, "근거": "식대", "확신": "높음"}
        r = apply(self.x, [it], on=date(2026, 12, 7), now=NOW)
        self.assertEqual(r["count"], 1)


class PrReview5Test(Base):
    """PR #44 5차 리뷰 지적 재현."""

    def _undated_row_linking(self, target: str):
        f = self.tmp / "증빙" / "receipt.pdf"
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(b"r")
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당",
                    "비고": Formula(f'HYPERLINK("{target}","receipt.pdf")')}])
        return f

    def test_dot_slash_link_is_not_orphan(self):
        f = self._undated_row_linking("./증빙/receipt.pdf")
        plan = plan_sync(self.x)
        self.assertEqual(plan["orphans"], [])
        apply_sync(self.x, plan, NOW)
        self.assertTrue(f.exists())

    def test_absolute_link_inside_folder_is_not_orphan(self):
        f = self._undated_row_linking(str(self.tmp / "증빙" / "receipt.pdf").replace("\\", "/"))
        self.assertEqual(plan_sync(self.x)["orphans"], [])
        self.assertTrue(f.exists())

    def test_date_format_added_when_numfmts_is_self_closing(self):
        st = Book(self.x).part_bytes("xl/styles.xml").decode()
        block = re.search(r"<numFmts.*?</numFmts>", st, re.S).group(0)
        y = self.tmp / "y.xlsx"
        rewrite_xlsx(self.x, y, [("xl/styles.xml", block, '<numFmts count="0"/>')])
        shutil.move(y, self.x)
        e = Editor(self.x)
        e.set_cells("집행내역", {"Z2": date(2026, 3, 12)})
        e.save(self.x)
        b = Book(self.x)
        self.assertIn('formatCode="yyyy\-mm\-dd"', b.part_bytes("xl/styles.xml").decode())
        self.assertTrue(b.is_date_style(b.cells("집행내역")["Z2"].style))

    def test_append_skips_row_filled_by_formulas(self):
        e = Editor(self.x)
        e.set_cells("집행내역", {"D2": Formula('입력!B2'), "E2": Formula("입력!C2")})
        e.save(self.x)
        e = Editor(self.x)
        got = e.append_table_rows("집행내역", [{"세세목": MEAL, "금액": 5}])
        e.save(self.x)
        self.assertEqual(got, [3])
        self.assertEqual(Book(self.x).cells("집행내역")["D2"].formula, "입력!B2")


class PrReview6Test(Base):
    """PR #44 6차 리뷰 지적 재현."""

    def test_sheet_names_like_cell_refs_are_not_shifted(self):
        from xlsx_io import translate_formula
        self.assertEqual(translate_formula("'Q1'!$A$1+Q1!B2+A1", 1), "'Q1'!$A$1+Q1!B3+A2")

    def test_posix_file_url_keeps_leading_slash(self):
        y = self.tmp / "y.xlsx"
        self.rows([{"세세목": MEAL, "금액": 84000, "지급처": "가나식당", "내용": "식대 [거래 2026-03-12]"}])
        rel_t = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
        rewrite_xlsx(self.x, y, [
            ("xl/worksheets/sheet2.xml", "<pageMargins", '<hyperlinks><hyperlink ref="K2" r:id="rId9"/><hyperlink ref="K3" r:id="rId8"/></hyperlinks><pageMargins'),
            ("xl/worksheets/_rels/sheet2.xml.rels", "</Relationships>",
             f'<Relationship Id="rId9" Type="{rel_t}" Target="file:///tmp/project/a.pdf" TargetMode="External"/>'
             f'<Relationship Id="rId8" Type="{rel_t}" Target="file:///C:/project/b.pdf" TargetMode="External"/></Relationships>')])
        links = Book(y).hyperlinks("집행내역")
        self.assertEqual(links["K2"], "/tmp/project/a.pdf")
        self.assertEqual(links["K3"], "C:/project/b.pdf")

    def test_serial_text_is_escaped_in_html(self):
        bad = '<img src=x onerror="alert(1)">'
        r = {"연번": bad, "세세목": "관내출장", "금액": 1000, "_formulas": {}}
        res = analyze(Layout.from_dict(inspect(self.x)["layout"]), [r], date(2026, 10, 1), None)
        html = analyze_cli.render_html(res)
        self.assertNotIn(bad, html)
        self.assertIn("&lt;img", html)



class LinkSpaceTest(unittest.TestCase):
    def test_link_of_allows_space_after_paren(self):
        row = {"_formulas": {"비고": 'HYPERLINK( "증빙/receipt.pdf", "receipt.pdf")'}}
        self.assertEqual(link_of(row), "증빙/receipt.pdf")


class OccupiedLinkRowTest(Base):
    def test_append_skips_row_with_only_link_formula(self):
        self.rows([{"비고": Formula('HYPERLINK("old.pdf","old receipt")')}])
        self.rows([{"세세목": MEAL, "금액": 1000}])
        rows = inspect(self.x)["ledger_rows"]
        self.assertIn("old.pdf", rows[0]["_formulas"]["비고"])
        self.assertEqual((rows[1]["세세목"], rows[1]["금액"]), (MEAL, 1000))

    def test_append_skips_row_with_only_ctrl_k_link(self):
        y = self.tmp / "y.xlsx"
        rel_t = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
        rewrite_xlsx(self.x, y, [
            ("xl/worksheets/sheet2.xml", "<pageMargins", '<hyperlinks><hyperlink ref="K2" r:id="rId9"/></hyperlinks><pageMargins'),
            ("xl/worksheets/_rels/sheet2.xml.rels", "</Relationships>",
             f'<Relationship Id="rId9" Type="{rel_t}" Target="old.pdf" TargetMode="External"/></Relationships>')])
        shutil.move(y, self.x)
        self.assertEqual(self.rowsat(), [3])

    def rowsat(self):
        e = Editor(self.x)
        out = e.append_table_rows("집행내역", [{"세세목": MEAL, "금액": 1000}])
        e.save(self.x)
        return out

if __name__ == "__main__":
    unittest.main()
