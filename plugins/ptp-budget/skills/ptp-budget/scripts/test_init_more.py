"""0단계 고도화: 줄별 재원·검산·요약표 대조·예산근거 시트·계정표·다시 만들기·계획 비교·계획서 글 읽기. 값은 모두 가짜."""
import copy
import re
import shutil
import tempfile
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path

from append_rows import apply, set_change
from init_workbook import _carry_rows, check_setup, create, group_unmatched, learn_accounts, plan_diff, report
from inspect_workbook import inspect
from read_plan import budget_pages, extract_text
from xlsx_io import Book, Editor, Formula, LockedError, _parse_styles

from test_init import SETUP
from test_inspect import rewrite_xlsx

NOW = datetime(2026, 12, 7, 10, 0)


def with_funds(s):
    """줄마다 국비 60%·시비 40%."""
    s = copy.deepcopy(s)
    for x in s["비목표"]:
        x["재원"] = {"국비": x["예산"] * 6 // 10, "시비": x["예산"] * 4 // 10}
    return s


class LineFundTest(unittest.TestCase):
    def test_consistent_line_funds_pass(self):
        self.assertEqual(check_setup(with_funds(SETUP))["problems"], [])

    def test_line_funds_without_fund_table_make_the_table(self):
        s = with_funds(SETUP)
        del s["재원"]
        r = check_setup(s)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["funds"], {"국비": 60_000_000, "시비": 40_000_000})

    def test_line_sum_mismatch(self):
        s = with_funds(SETUP)
        s["비목표"][4]["재원"]["시비"] += 1000  # 회의비
        probs = " / ".join(check_setup(s)["problems"])
        self.assertIn("'회의비': 재원 합 2,001,000원 ≠ 예산 2,000,000원", probs)
        self.assertIn("재원 '시비' 줄 합계 40,001,000원 ≠ 재원표 40,000,000원", probs)

    def test_unknown_fund_key(self):
        s = with_funds(SETUP)
        s["비목표"][0]["재원"] = {"도비": 50_000_000}
        self.assertIn("재원표에 없는 재원 '도비'", " / ".join(check_setup(s)["problems"]))


class PlanTotalsTest(unittest.TestCase):
    def test_matching_totals(self):
        s = dict(SETUP, 검산={"합계": 100_000_000, "직접비": 65_000_000, "간접비/경비": 5_000_000})
        self.assertEqual(check_setup(s)["problems"], [])

    def test_mismatch_and_unknown(self):
        s = dict(SETUP, 검산={"간접비": 36_000_000, "없는비목": 1})
        probs = " / ".join(check_setup(s)["problems"])
        self.assertIn("검산 '간접비': 계획서 36,000,000원 ≠ 줄 합계 35,000,000원", probs)
        self.assertIn("검산 '없는비목': 비목표에 없음", probs)


class PlanTotalsWithFundsTest(unittest.TestCase):
    def test_fund_split_in_plan_totals(self):
        ok = dict(SETUP, 검산={"간접비": {"계": 35_000_000, "국비": 20_000_000, "시비": 15_000_000}})
        self.assertEqual(check_setup(ok)["problems"], [])
        bad = dict(SETUP, 검산={"간접비": {"계": 35_000_000, "국비": 21_000_000, "시비": 16_000_000}})
        self.assertIn("검산 '간접비': 재원 합 37,000,000원 ≠ 계 35,000,000원", " / ".join(check_setup(bad)["problems"]))


class SummaryTableTest(unittest.TestCase):
    def test_same_structure_has_no_notes(self):
        summary = [{"비목": "직접비", "세목": "운영", "예산": 60_000_000}, {"비목": "직접비", "세목": "홍보", "예산": 5_000_000},
                   {"비목": "간접비", "세목": "인건비", "예산": 30_000_000}, {"비목": "간접비", "세목": "경비", "예산": 5_000_000}]
        r = check_setup(dict(SETUP, 요약표=summary))
        self.assertEqual((r["problems"], r["notes"]), ([], []))

    def test_different_split_is_a_note(self):
        summary = [{"비목": "직접비", "세목": "행사", "예산": 65_000_000},
                   {"비목": "간접비", "세목": "인건비", "예산": 30_000_000}, {"비목": "간접비", "세목": "경비", "예산": 5_000_000}]
        r = check_setup(dict(SETUP, 요약표=summary))
        self.assertEqual(r["problems"], [])
        self.assertIn("요약표 '직접비' 세목 구분이 다름: 요약표 행사 / 비목표 운영·홍보", " / ".join(r["notes"]))

    def test_report_shows_notes_and_auto_accounts(self):
        summary = [{"비목": "직접비", "세목": "행사", "예산": 65_000_000}, {"비목": "간접비", "세목": "인건비", "예산": 30_000_000},
                   {"비목": "간접비", "세목": "경비", "예산": 5_000_000}]
        s = dict(SETUP, 요약표=summary, 계정표={"회의비": "회의행사비"})
        text = report(s, check_setup(s))
        self.assertIn("표 차이(사용자 확인)", text)
        self.assertIn("재단계정 자동(계정표): 회의비 → 회의행사비", text)

    def test_different_category_total_is_a_problem(self):
        summary = [{"비목": "직접비", "세목": "운영", "예산": 70_000_000}, {"비목": "간접비", "세목": "경비", "예산": 30_000_000}]
        probs = " / ".join(check_setup(dict(SETUP, 요약표=summary))["problems"])
        self.assertIn("요약표 '직접비' 70,000,000원 ≠ 비목표 65,000,000원", probs)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.x = self.tmp / "사업비.xlsx"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class BasisSheetTest(Tmp):
    def test_basis_sheet_lists_lines_and_sources(self):
        create(dict(with_funds(SETUP), 출처="계획서.pdf"), self.x)
        b = Book(self.x)
        self.assertIn("예산근거", b.sheet_names())
        rows = {}
        for ref, c in b.cells("예산근거").items():
            rows.setdefault(int("".join(ch for ch in ref if ch.isdigit())), []).append(c.value)
        flat = [v for r in rows.values() for v in r]
        for v in ("세세목", "국비", "시비", "근거", "회의비", 1_200_000, "계획서 예산표", "계획서.pdf"):
            self.assertIn(v, flat)
        self.assertEqual(inspect(self.x)["formula_issues"], [])

    def test_basis_money_cells_use_thousands_format(self):
        create(with_funds(SETUP), self.x)
        b = Book(self.x)
        _, xfs = _parse_styles(b._parts["xl/styles.xml"])
        cells = b.cells("예산근거")
        head = [c.value for ref, c in cells.items() if ref.endswith("3")]
        money = {ref[0] for ref, c in cells.items() if ref.endswith("3") and c.value in ("예산", "국비", "시비")}
        self.assertEqual(len(money), 3, head)
        nums = [(ref, c) for ref, c in cells.items()
                if ref[0] in money and int(ref[1:]) > 3 and isinstance(c.value, (int, float))]
        self.assertTrue(nums)
        for ref, c in nums:
            self.assertIsNotNone(c.style, ref)
            self.assertEqual(xfs[c.style], 3, ref)  # 내장 서식 #,##0
        self.assertIsNone(cells["A4"].style)  # 순번은 그대로


class AccountsTest(Tmp):
    def test_learn_and_fill_accounts(self):
        s = copy.deepcopy(SETUP)
        s["비목표"][4]["재단계정"] = "회의행사비"
        s["비목표"][5]["재단계정"] = "여비교통비"
        create(s, self.x)
        table = learn_accounts(self.x)
        self.assertEqual(table, {"회의비": "회의행사비", "국내여비": "여비교통비"})
        s2 = copy.deepcopy(SETUP)
        s2["비목표"][4]["세세목"] = "회의 비"  # 띄어쓰기만 다름
        s2["계정표"] = table
        r = check_setup(s2)
        self.assertEqual(r["auto_accounts"], [("회의 비", "회의행사비"), ("국내여비", "여비교통비")])
        y = self.tmp / "새.xlsx"
        create(s2, y)
        self.assertEqual({x["세세목"]: x["계정"] for x in inspect(y)["layout"]["lines"]}["회의 비"], "회의행사비")


class ReplaceTest(Tmp):
    def _register(self):
        create(SETUP, self.x)
        f = self.tmp / "a.pdf"
        f.write_bytes(b"a")
        items = [{"file": str(f), "거래일": "2026-08-26", "지급처": "가나카페", "합계": 55000, "적요": "다과",
                  "지급방법": "카드", "세세목": "회의비", "재원": "국비", "근거": "다과", "확신": "높음"},
                 {"file": str(f), "거래일": "2026-09-01", "지급처": "다라역", "합계": 8000, "적요": "출장",
                  "지급방법": "카드", "세세목": "국내여비", "재원": "시비", "근거": "출장", "확신": "높음", "force": True}]
        apply(self.x, items, on=date(2026, 9, 2), now=NOW)
        e = Editor(self.x)
        row = {x["세세목"]: x["row"] for x in inspect(self.x)["layout"]["lines"]}["회의비"]
        e.set_cells("집행현황", {f"J{row}": 300000})
        e.save(self.x)

    def test_replace_keeps_ledger_and_reports_unmatched(self):
        self._register()
        before = [r for r in inspect(self.x)["ledger_rows"] if r.get("세세목")]
        s2 = copy.deepcopy(SETUP)
        s2["비목표"][4]["세세목"] = "회의 경비"
        s2["비목표"][4]["예산"] = 5_000_000
        del s2["비목표"][5]  # 국내여비 삭제
        res = create(s2, self.x, replace=True, rename={"회의비": "회의 경비"}, now=NOW)
        self.assertTrue(Path(res["backup"]).is_file())
        self.assertEqual(res["carried"], 2)
        self.assertEqual(res["unmatched"], [{"연번": 2, "세세목": "국내여비", "금액": 8000}])
        r = inspect(self.x)
        rows = [x for x in r["ledger_rows"] if x.get("세세목")]
        self.assertEqual([x["세세목"] for x in rows], ["회의 경비", "국내여비"])
        for k in ("금액", "거래일", "전표제출", "재원구분", "지급처", "내용"):
            self.assertEqual([x[k] for x in rows], [x[k] for x in before], k)
        self.assertIn("HYPERLINK", rows[0]["_formulas"]["비고"])
        line = {x["세세목"]: x for x in r["layout"]["lines"]}["회의 경비"]
        self.assertEqual((line["예산"], line["집행예정"]), (5_000_000, 300000))

    def _payee_formula(self, cached):
        """첫 집행 행 지급처 = 입력!A1 (cached 가 있으면 저장값도)."""
        self._register()
        r = inspect(self.x)
        L = r["layout"]
        col = Book(self.x).tables()[L["ledger_table"]].col_letters[L["ledger_cols"]["지급처"]]
        ref = f"{col}{r['ledger_rows'][0]['_row']}"
        e = Editor(self.x)
        e.put_value_sheet("입력", [["코레일"]])
        e.set_cells("집행내역", {ref: Formula("입력!A1")})
        e.save(self.x)
        if cached:
            with zipfile.ZipFile(self.x) as z:
                parts = {n: z.read(n) for n in z.namelist()}
            for n, b in parts.items():
                if n.startswith("xl/worksheets/"):
                    parts[n] = re.sub(r'(<c r="%s"[^>]*)><f>입력!A1</f></c>' % ref,
                                      r'\1 t="str"><f>입력!A1</f><v>코레일</v></c>', b.decode("utf-8")).encode("utf-8")
            with zipfile.ZipFile(self.x, "w") as z:
                for n, b in parts.items():
                    z.writestr(n, b)

    def test_replace_keeps_value_of_formula_on_dropped_sheet(self):
        self._payee_formula(cached=True)
        create(SETUP, self.x, replace=True, now=NOW)
        row = [x for x in inspect(self.x)["ledger_rows"] if x.get("세세목")][0]
        self.assertEqual(row["지급처"], "코레일")
        self.assertNotIn("지급처", row["_formulas"])

    def test_replace_refuses_formula_on_dropped_sheet_without_value(self):
        self._payee_formula(cached=False)
        before = self.x.read_bytes()
        with self.assertRaises(ValueError):
            create(SETUP, self.x, replace=True, now=NOW)
        self.assertEqual(self.x.read_bytes(), before)

    def test_carry_keeps_ctrl_k_link_with_label(self):
        old = {"ledger_rows": [{"_row": 5, "_formulas": {}, "세세목": "회의비", "금액": 1000,
                                "비고": "영수증.pdf", "_hyperlink": "증빙/a.pdf"}]}
        v = _carry_rows(old, {}, set())[0]["비고"]
        self.assertIsInstance(v, Formula)
        self.assertEqual(v.text, 'HYPERLINK("증빙/a.pdf","영수증.pdf")')

    def test_carry_materializes_cell_reference_formulas(self):
        row = {"_row": 3, "세세목": "회의비", "금액": 1000, "내용": "코레일", "지급처": "코레일",
               "_formulas": {"지급처": "F3", "금액": "집행내역[@금액]*1"}}
        d = _carry_rows({"ledger_rows": [row]}, {}, {"집행내역"})[0]
        self.assertEqual(d["지급처"], "코레일")          # 행이 옮겨지면 F3 이 빈 칸을 가리키므로 값으로
        self.assertIsInstance(d["금액"], Formula)         # 같은 행 표 참조는 그대로
        row2 = dict(row, 지급처=None)
        with self.assertRaises(ValueError):
            _carry_rows({"ledger_rows": [row2]}, {}, {"집행내역"})

    def test_carry_materializes_other_table_references(self):
        row = {"_row": 3, "세세목": "회의비", "금액": 1000, "지급처": "코레일",
               "_formulas": {"지급처": "OldLedger[@내용]", "금액": "집행내역[@금액]*1"}}
        d = _carry_rows({"ledger_rows": [row]}, {}, {"집행내역"}, {"집행내역"})[0]
        self.assertEqual(d["지급처"], "코레일")          # 새 파일에 없는 표 → 저장된 값으로
        self.assertIsInstance(d["금액"], Formula)         # 새 파일에도 있는 표는 그대로
        with self.assertRaises(ValueError):
            _carry_rows({"ledger_rows": [dict(row, 지급처=None)]}, {}, {"집행내역"}, {"집행내역"})

    def test_link_formula_only_row_has_data(self):
        from budget_model import _has_data
        self.assertTrue(_has_data({"_formulas": {"비고": 'HYPERLINK("증빙/a.pdf","a.pdf")'}}))
        self.assertFalse(_has_data({"_formulas": {"연번": "ROW()-4"}}))

    def test_replace_refuses_open_file(self):
        create(SETUP, self.x)
        (self.tmp / f"~${self.x.name}").write_bytes(b"")
        with self.assertRaises(LockedError):
            create(SETUP, self.x, replace=True, now=NOW)

    def test_replace_old_file_with_header_map(self):
        """옛 파일이 대응표(map.json)로 읽히던 양식이어도 전표제출 등을 잃지 않고, 대응표는 백업으로 옮긴다."""
        self._register()
        old = self.tmp / "old.xlsx"
        rewrite_xlsx(self.x, old, [("*", "전표제출", "RCMS등록")])
        shutil.move(old, self.x)
        mp = self.tmp / "사업비.map.json"
        mp.write_text('{"전표제출": "RCMS등록"}', encoding="utf-8")
        self.assertEqual(inspect(self.x)["ledger_rows"][0]["전표제출"], "2026-09-02")
        res = create(SETUP, self.x, replace=True, now=NOW)
        self.assertFalse(mp.exists())
        self.assertTrue(Path(res["map_backup"]).is_file())
        rows = [x for x in inspect(self.x)["ledger_rows"] if x.get("세세목")]
        self.assertEqual([x["전표제출"] for x in rows], ["2026-09-02", "2026-09-02"])

    def test_replace_refuses_to_lose_a_column(self):
        """새 파일에 옮길 열이 없으면(재원 1가지 → 재원구분 열 없음) 멈추고 원래 파일을 그대로 둔다."""
        self._register()
        before = self.x.read_bytes()
        with self.assertRaises(ValueError) as cm:
            create(dict(SETUP, 재원={"국비": 100_000_000}), self.x, replace=True, now=NOW)
        self.assertIn("재원구분", str(cm.exception))
        self.assertEqual(self.x.read_bytes(), before)

    def test_unmatched_grouped(self):
        rows = [{"연번": 1, "세세목": "가", "금액": 100}, {"연번": 2, "세세목": "나", "금액": 50},
                {"연번": 3, "세세목": "가", "금액": 200}]
        self.assertEqual(group_unmatched(rows), [("가", 2, 300, [1, 3]), ("나", 1, 50, [2])])


class DiffTest(Tmp):
    def test_diff_to_changes(self):
        create(SETUP, self.x)
        s2 = copy.deepcopy(SETUP)
        s2["비목표"][4]["예산"] = 3_000_000          # 회의비 2백만 → 3백만
        del s2["비목표"][5]                            # 국내여비 삭제
        s2["비목표"].append({"비목": "간접비", "세목": "경비", "세세목": "홍보 영상", "예산": 2_000_000})
        d = plan_diff(s2, self.x)
        self.assertEqual(d["changes"], {"회의비": 3_000_000, "국내여비": 0})
        self.assertEqual(d["added"], [("홍보 영상", 2_000_000)])
        self.assertEqual(d["total_before"], 100_000_000)
        self.assertEqual(d["total_after"], 100_000_000)  # +1백만 −3백만 +2백만

    def test_diff_resets_superseded_change(self):
        create(SETUP, self.x)
        set_change(self.x, {"회의비": 3_000_000}, NOW)   # 앞선 변경(안)
        s2 = copy.deepcopy(SETUP)
        s2["비목표"][5]["예산"] = 4_000_000               # 새 계획: 회의비는 당초대로, 국내여비만 바꿈
        s2["비목표"][3]["예산"] = 29_000_000
        d = plan_diff(s2, self.x)
        self.assertEqual(d["changes"], {"참여인력 인건비": 29_000_000, "회의비": 2_000_000, "국내여비": 4_000_000})

    def test_diff_with_rename(self):
        create(SETUP, self.x)
        s2 = copy.deepcopy(SETUP)
        s2["비목표"][4].update(세세목="회의 경비", 예산=2_500_000)
        d = plan_diff(s2, self.x, rename={"회의비": "회의 경비"})
        self.assertEqual((d["changes"], d["added"]), ({"회의비": 2_500_000}, []))


class ReadPlanTest(Tmp):
    def _zip(self, name, part, xml):
        p = self.tmp / name
        with zipfile.ZipFile(p, "w") as z:
            z.writestr(part, xml)
        return p

    def test_hwpx_text(self):
        p = self._zip("a.hwpx", "Contents/section0.xml",
                      '<s xmlns:hp="x"><hp:p><hp:t>사업비 편성</hp:t></hp:p><hp:p><hp:t>(단위 : 천원)</hp:t></hp:p></s>')
        pages = extract_text(p)
        self.assertIn("사업비 편성", pages[0])
        self.assertEqual(budget_pages(pages), [1])

    def test_docx_text(self):
        p = self._zip("a.docx", "word/document.xml",
                      '<w:document xmlns:w="x"><w:p><w:r><w:t>예산 총괄표</w:t></w:r></w:p></w:document>')
        self.assertIn("예산 총괄표", extract_text(p)[0])

    def test_unknown_format(self):
        p = self.tmp / "a.txt"
        p.write_text("x", encoding="utf-8")
        with self.assertRaises(ValueError):
            extract_text(p)


if __name__ == "__main__":
    unittest.main()
