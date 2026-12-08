"""엑셀 디자인: 팔레트(restyle)·대시보드·차트. 값은 모두 가짜."""
import copy
import re
import shutil
import tempfile
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path

import design
from append_rows import apply
from init_workbook import create, restyle_file
from inspect_workbook import inspect
from test_init import SETUP
from xlsx_io import Book, Editor

T = Path(__file__).resolve().parent.parent / "assets" / "template.xlsx"
NOW = datetime(2026, 12, 8, 10, 0)


def part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8")


def names(path):
    with zipfile.ZipFile(path) as z:
        return z.namelist()


def xf_of(path, sheet, ref):
    """셀 서식 → (채움 색, 글꼴 XML, 테두리 XML)"""
    b = Book(path)
    sx = part(path, b.sheet_part(sheet))
    st = int(re.search(r'<c r="%s"[^>]*? s="(\d+)"' % ref, sx).group(1))
    s = part(path, "xl/styles.xml")
    xf = re.findall(r"<xf\b[^>]*?(?:/>|>.*?</xf>)", re.search(r"<cellXfs.*?</cellXfs>", s, re.S).group(0), re.S)[st]
    get = lambda tag: re.findall(rf"<{tag}\b[^>]*?(?:/>|>.*?</{tag}>)", re.search(rf"<{tag}s\b.*?</{tag}s>", s, re.S).group(0), re.S)
    fill = get("fill")[int(re.search(r'fillId="(\d+)"', xf).group(1))]
    m = re.search(r'fgColor rgb="(\w+)"', fill)
    return (m.group(1) if m else fill, get("font")[int(re.search(r'fontId="(\d+)"', xf).group(1))],
            get("border")[int(re.search(r'borderId="(\d+)"', xf).group(1))])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def tpl(self):
        x = self.tmp / "t.xlsx"
        shutil.copy(T, x)
        return x

    def made(self, **kw):
        s = copy.deepcopy(SETUP)
        s.update(kw)
        x = self.tmp / "m.xlsx"
        create(s, x)
        return x


class RestyleTest(Base):
    def test_restyle_removes_yellow(self):
        x = self.tpl()
        design.apply(x)
        self.assertNotIn("FFFFFF00", part(x, "xl/styles.xml"))
        fill, font, _ = xf_of(x, "집행현황", "A24")
        self.assertEqual(fill, "FFD9D9D9")
        self.assertIn("<b/>", font)

    def test_restyle_by_color_not_index(self):
        x = self.tpl()  # 엑셀이 다시 저장해 채움 순서가 바뀐 파일: 앞에 채움 하나를 끼워 번호를 민다
        with zipfile.ZipFile(x) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        s = parts["xl/styles.xml"].decode("utf-8")
        s = re.sub(r'fillId="(\d+)"', lambda m: f'fillId="{int(m.group(1)) + 1 if int(m.group(1)) >= 2 else m.group(1)}"', s)
        s = s.replace('<fill><patternFill patternType="gray125"/></fill>',
                      '<fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid">'
                      '<fgColor rgb="FF123456"/></patternFill></fill>', 1)
        s = re.sub(r'<fills count="(\d+)"', lambda m: f'<fills count="{int(m.group(1)) + 1}"', s)
        parts["xl/styles.xml"] = s.encode("utf-8")
        with zipfile.ZipFile(x, "w") as z:
            for n, v in parts.items():
                z.writestr(n, v)
        design.apply(x)
        self.assertNotIn("FFFFFF00", part(x, "xl/styles.xml"))
        self.assertIn("FF123456", part(x, "xl/styles.xml"))  # 모르는 색은 그대로
        self.assertEqual(xf_of(x, "집행현황", "A24")[0], "FFD9D9D9")
        self.assertEqual(xf_of(x, "집행현황", "E6")[0], design.NAVY)

    def test_total_row_bold_top_border(self):
        x = self.tpl()
        design.apply(x)
        _, _, border = xf_of(x, "집행현황", "E24")
        self.assertRegex(border, r'<top style="medium"')

    def test_header_white_on_navy(self):
        x = self.tpl()
        design.apply(x)
        fill, font, _ = xf_of(x, "집행현황", "A8")  # 비목 열(청록이던 칸)
        self.assertEqual(fill, design.NAVY)
        self.assertRegex(font, r'theme="0"|rgb="FFFFFFFF"')

    def test_databar_light(self):
        x = self.tpl()
        design.apply(x)
        bars = re.findall(r"<dataBar>.*?</dataBar>", part(x, Book(x).sheet_part("집행현황")), re.S)
        self.assertTrue(bars)
        for b in bars:
            self.assertRegex(b, r'<color rgb="FF(B4C7E7|D9D9D9)"/>')

    def test_ledger_prints_one_page_wide(self):
        x = self.tpl()
        design.apply(x)
        sx = part(x, Book(x).sheet_part("집행내역"))
        self.assertRegex(sx, r'<pageSetup[^>]*orientation="landscape"')
        self.assertRegex(sx, r'<pageSetup[^>]*fitToWidth="1"[^>]*fitToHeight="0"')
        self.assertIn('fitToPage="1"', sx)
        wb = part(x, "xl/workbook.xml")
        i = Book(x).sheet_names().index("집행내역")
        self.assertRegex(wb, r'<definedName name="_xlnm.Print_Titles" localSheetId="%d">집행내역!\$\d+:\$\d+</definedName>' % i)

    def test_restyle_idempotent(self):
        x = self.made()
        once = {n: part(x, n) for n in names(x) if n.endswith(".xml")}
        design.apply(x)
        twice = {n: part(x, n) for n in names(x) if n.endswith(".xml")}
        self.assertEqual(sorted(once), sorted(twice))
        self.assertEqual(once["xl/styles.xml"], twice["xl/styles.xml"])
        self.assertEqual(Book(x).sheet_names().count("대시보드"), 1)


class DashboardTest(Base):
    def test_dashboard_first_sheet_and_print_area_still_status(self):
        x = self.made()
        sheets = Book(x).sheet_names()
        self.assertEqual(sheets[0], "대시보드")
        wb = part(x, "xl/workbook.xml")
        m = re.search(r'<definedName name="_xlnm.Print_Area" localSheetId="(\d+)">집행현황!', wb)
        self.assertEqual(int(m.group(1)), sheets.index("집행현황"))
        self.assertIn('activeTab="0"', wb)
        self.assertEqual(inspect(x)["layout"]["status_sheet"], "집행현황")  # 다른 명령이 그대로 읽는다

    def test_dashboard_two_charts_with_funds(self):
        x = self.made()
        charts = [n for n in names(x) if re.match(r"xl/charts/chart\d+\.xml$", n)]
        self.assertEqual(len(charts), 2)
        text = " ".join(str(c.value) for c in Book(x).cells("대시보드").values())
        self.assertIn("▣ 비목별 예산 대비 집행", text)
        self.assertIn("▣ 재원별 예산 대비 집행", text)
        self.assertIn("국비", text)
        ct = part(x, "[Content_Types].xml")
        self.assertEqual(ct.count("drawingml.chart+xml"), 2)

    def test_dashboard_one_chart_single_fund(self):
        x = self.made(재원={"국비": 100_000_000})
        self.assertEqual(len([n for n in names(x) if re.match(r"xl/charts/chart\d+\.xml$", n)]), 1)
        text = " ".join(str(c.value) for c in Book(x).cells("대시보드").values())
        self.assertNotIn("재원별", text)

    def test_cards_point_at_status_total(self):
        x = self.made()
        L = inspect(x)["layout"]
        f = {k: c.formula for k, c in Book(x).cells("대시보드").items() if c.formula}
        t = max(r["row"] for r in L["lines"]) + 2  # 마지막 세세목 다음 소계, 그 다음 합계
        self.assertIn(f"집행현황!$E${t}", " ".join(f.values()))
        self.assertIn(f"집행현황!$G${t}", " ".join(f.values()))

    def test_account_table_when_accounts(self):
        s = copy.deepcopy(SETUP)
        s["비목표"][0]["재단계정"] = "위탁용역비"
        s["비목표"][4]["재단계정"] = "회의행사비"
        x = self.tmp / "a.xlsx"
        create(s, x)
        cells = Book(x).cells("대시보드")
        text = " ".join(str(c.value) for c in cells.values())
        self.assertIn("▣ 재단계정별 집행", text)
        self.assertIn("회의행사비", text)
        self.assertTrue(any("SUMIFS(집행현황!$G" in (c.formula or "") for c in cells.values()))

    def test_info_line(self):
        x = self.tmp / "i.xlsx"
        create(dict(SETUP, 사업정보={"주관부서": "OO팀", "정산시스템": "e나라도움"}), x)
        text = " ".join(str(c.value) for c in Book(x).cells("대시보드").values())
        self.assertIn("주관부서 OO팀 · 정산시스템 e나라도움", text)

    def test_restyle_cli_backs_up_and_keeps_rows(self):
        x = self.made()
        ev = self.tmp / "e.pdf"
        ev.write_bytes(b"%PDF-1.4")
        apply(x, [{"file": str(ev), "거래일": "2026-03-12", "지급처": "가나식당", "합계": 84000, "적요": "식대",
                   "지급방법": "카드", "세세목": "회의비", "재원": "국비", "확신": "높음"}], date(2026, 3, 13), NOW)
        before = inspect(x)["ledger_rows"]
        r = restyle_file(x, now=NOW)
        self.assertTrue(Path(r["backup"]).is_file())
        self.assertEqual(inspect(x)["ledger_rows"], before)
        self.assertEqual(Book(x).sheet_names().count("대시보드"), 1)


def rewrite(path, fn):
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    fn(parts)
    with zipfile.ZipFile(path, "w") as z:
        for n, v in parts.items():
            z.writestr(n, v)


def edit_part(parts, name, fn):
    parts[name] = fn(parts[name].decode("utf-8")).encode("utf-8")


class ReviewFixTest(Base):
    def test_self_closing_dxfs_and_numfmts(self):
        x = self.tpl()  # 엑셀은 조건부 서식 서식이 없으면 <dxfs count="0"/> 로 저장한다
        rewrite(x, lambda p: edit_part(p, "xl/styles.xml", lambda s: re.sub(
            r"<numFmts\b.*?</numFmts>", '<numFmts count="0"/>', re.sub(r"<dxfs\b.*?</dxfs>", '<dxfs count="0"/>', s, flags=re.S),
            flags=re.S)))
        design.apply(x)
        st = part(x, "xl/styles.xml")
        self.assertRegex(st, r'<dxfs count="1"><dxf>')
        self.assertIn('formatCode="0.0%"', st)

    def test_missing_dxfs_section_created(self):
        x = self.tpl()  # dxfs 목록 자체가 없는 파일
        rewrite(x, lambda p: edit_part(p, "xl/styles.xml", lambda s: re.sub(r"<dxfs\b.*?</dxfs>", "", s, flags=re.S)))
        design.apply(x)
        st = part(x, "xl/styles.xml")
        self.assertRegex(st, r'</cellStyles><dxfs count="1"><dxf>')

    def test_active_tab_follows_dashboard(self):
        x = self.made()
        rewrite(x, lambda p: edit_part(p, "xl/workbook.xml", lambda s: re.sub(  # 사용자가 대시보드를 뒤로 옮김
            r'(<sheet name="대시보드"[^>]*/>)(.*?)(</sheets>)', r"\2\1\3", s, flags=re.S)))
        design.apply(x)
        i = Book(x).sheet_names().index("대시보드")
        self.assertNotEqual(i, 0)
        self.assertIn(f'activeTab="{i}"', part(x, "xl/workbook.xml"))

    def test_sheet_names_that_need_quotes(self):
        for n in ("2026집행현황", "AB12", "집행 현황", "집행현황"):
            q = design._q(n)
            self.assertEqual(q.startswith("'"), n != "집행현황", n)

    def test_defined_names_after_external_references(self):
        wb = ('<workbook><sheets><sheet name="a" sheetId="1" r:id="rId1"/></sheets>'
              '<externalReferences><externalReference r:id="rId9"/></externalReferences><calcPr/></workbook>')
        out = design._defined_name(wb, "_xlnm.Print_Titles", 0, "a!$1:$1")
        self.assertIn("</externalReferences><definedNames>", out)
        out2 = design._defined_name(wb.replace("<calcPr/>", "<definedNames/><calcPr/>"), "_xlnm.Print_Titles", 0, "a!$1:$1")
        self.assertEqual(out2.count("<definedNames"), 1)

    def test_light_remaps_kept_without_dark_or_total(self):
        st = ('<styleSheet><fonts count="1"><font><sz val="10"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill>'
              '<fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor theme="2"/></patternFill></fill>'
              '</fills><borders count="1"><border/></borders><cellXfs count="1"><xf fillId="2" fontId="0" borderId="0"/></cellXfs></styleSheet>')
        self.assertIn(design.SUB, design.restyle_styles(st))

    def test_rebuild_drops_chart_rels(self):
        x = self.made()
        rewrite(x, lambda p: p.__setitem__("xl/charts/_rels/chart2.xml.rels", b'<?xml version="1.0"?><Relationships '
                b'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'))
        design.apply(x)
        self.assertNotIn("xl/charts/_rels/chart2.xml.rels", names(x))

    def test_user_dashboard_sheet_kept(self):
        x = self.tpl()  # 사용자가 직접 만든 '대시보드' 시트가 있는 파일
        ed = Editor(x)
        ed.put_value_sheet("대시보드", [["내가 만든 표"], [123]])
        ed.save(x)
        design.apply(x)
        design.apply(x)
        sheets = Book(x).sheet_names()
        self.assertEqual(sheets[0], design.SHEET2)
        self.assertEqual(sheets.count(design.SHEET2), 1)
        self.assertEqual(Book(x).cells("대시보드")["A1"].value, "내가 만든 표")

    def test_font_children_in_excel_order(self):
        f = design._font_variant('<font><sz val="10"/><name val="X"/></font>', bold=True, color="FF112233")
        self.assertEqual(f, '<font><b/><sz val="10"/><color rgb="FF112233"/><name val="X"/></font>')


if __name__ == "__main__":
    unittest.main()
