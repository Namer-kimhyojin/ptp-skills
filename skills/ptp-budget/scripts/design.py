#!/usr/bin/env python3
"""엑셀 현황 파일 디자인: 한 팔레트(restyle) + 맨 앞 대시보드(카드·표·차트).

  design.apply(사업비.xlsx, info)   팔레트 바꾸기 → 대시보드 만들기(있으면 바꿔 씀) → 저장
init_workbook.py create 가 만들 때 부르고, 이미 쓰는 파일은 init_workbook.py restyle 로 백업 후 부른다.

팔레트(구글판과 같음): 남색 머리글 · 보조 머리글 연남색 · 소계 연회색 · 합계 회색 + 굵게 + 굵은 위선 ·
입력 칸 연노랑 · 경고만 빨강. 채움은 번호가 아니라 색 값으로 찾는다(엑셀이 다시 저장해 순서가 바뀌어도).
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from inspect_workbook import inspect
from xlsx_io import Book, Editor, Formula, _esc, col_to_idx, idx_to_col, split_ref

NAVY, LIGHT, SUB, TOTAL = "FF1F3A5F", "FFDCE6F1", "FFF2F2F2", "FFD9D9D9"
BAR, BAR2, MID, WHITE, MUTED, LINE, RED = "FFB4C7E7", "FFD9D9D9", "FF9DB3D3", "FFFFFFFF", "FF595959", "FFBFBFBF", "FFC00000"
SHEET = "대시보드"
SHEET2 = "사업비 대시보드"  # 사용자가 만든 '대시보드' 시트가 이미 있으면 이 이름

# (rgb) 또는 (theme, tint 소수 둘째 자리) → 새 색
FILL_MAP = {
    ("rgb", "FFFFFF00"): TOTAL,                       # 노란 합계 줄
    ("rgb", "FF0070C0"): NAVY, ("rgb", "FFFFC000"): BAR,
    ("theme", "3", None): NAVY, ("theme", "3", -0.25): NAVY, ("theme", "3", -0.5): NAVY,   # 제목 띠·머리글
    ("theme", "4", -0.25): NAVY, ("theme", "4", -0.5): NAVY,
    ("theme", "5", -0.25): NAVY,                      # 빨간 예상집행 머리글
    ("theme", "6", -0.5): NAVY,
    ("theme", "8", None): NAVY,                       # 청록 비목 열
    ("theme", "4", 0.8): LIGHT, ("theme", "5", 0.8): LIGHT, ("theme", "6", 0.8): LIGHT, ("theme", "6", 0.6): LIGHT,
    ("theme", "6", 0.4): BAR,
    ("theme", "2", None): SUB,                        # 황토 바탕
}
MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT_DRAWING = "application/vnd.openxmlformats-officedocument.drawing+xml"
CT_CHART = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"


# --- styles.xml 도우미
def _section(st: str, tag: str):
    """<tags count>…</tags> 의 (match, 항목 목록)"""
    m = re.search(rf"<{tag}s\b[^>]*>(.*?)</{tag}s>", st, re.S)
    items = re.findall(rf"<{tag}\b[^>]*?/>|<{tag}\b[^>]*?>.*?</{tag}>", m.group(1), re.S) if m else []
    return m, items


def _put_section(st: str, tag: str, items: list[str]) -> str:
    m, _ = _section(st, tag)
    head = re.sub(r'count="\d+"', f'count="{len(items)}"', re.match(rf"<{tag}s\b[^>]*>", m.group(0)).group(0))
    return st[: m.start()] + head + "".join(items) + f"</{tag}s>" + st[m.end():]


def _key(fill: str):
    m = re.search(r"<fgColor\b([^>]*)/?>", fill)
    if not m or "solid" not in fill:
        return None
    a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    if "rgb" in a:
        return ("rgb", a["rgb"].upper())
    if "theme" in a:
        t = round(float(a["tint"]), 2) if "tint" in a else None
        return ("theme", a["theme"], t or None)
    return None


def _solid(rgb: str) -> str:
    return f'<fill><patternFill patternType="solid"><fgColor rgb="{rgb}"/><bgColor indexed="64"/></patternFill></fill>'


def _attr(xml: str, name: str) -> int | None:
    m = re.search(rf'\s{name}="(\d+)"', xml)
    return int(m.group(1)) if m else None


def _set_attr(xml: str, name: str, v) -> str:
    if re.search(rf'\s{name}="[^"]*"', xml):
        return re.sub(rf'\s{name}="[^"]*"', f' {name}="{v}"', xml, count=1)
    return re.sub(r"^<(\w+)", rf'<\1 {name}="{v}"', xml, count=1)


FONT_ORDER = ["b", "i", "strike", "condense", "extend", "outline", "shadow", "u", "vertAlign", "sz", "color", "name",
              "family", "charset", "scheme"]


def _font_variant(font: str, white=False, bold=False, color: str | None = None) -> str:
    """글꼴 자식을 엑셀이 저장하는 순서로 다시 쓴다(엑셀이 다시 저장해도 같은 글꼴로 찾게)."""
    hm = re.match(r"<font\b[^>]*?/?>", font)
    head = hm.group(0).replace("/>", ">")
    items = [m.group(0) for m in re.finditer(r"<(\w+)\b[^>]*?/>|<(\w+)\b[^>]*?>.*?</\2>", font[hm.end():], re.S)]
    tag = lambda x: re.match(r"<(\w+)", x).group(1)
    if white or color:
        items = [x for x in items if tag(x) != "color"] + [f'<color rgb="{color or WHITE}"/>']
    if bold:
        items = [x for x in items if tag(x) != "b"] + ["<b/>"]
    order = lambda x: FONT_ORDER.index(tag(x)) if tag(x) in FONT_ORDER else len(FONT_ORDER)
    return head + "".join(sorted(items, key=order)) + "</font>"


def _top_medium(border: str) -> str:
    top = f'<top style="medium"><color rgb="{NAVY}"/></top>'
    if border.endswith("/>"):
        return f"<border><left/><right/>{top}<bottom/><diagonal/></border>"
    if re.search(r"<top\b", border):
        return re.sub(r"<top\b[^>]*?/>|<top\b[^>]*?>.*?</top>", top, border, count=1, flags=re.S)
    m = re.search(r"</right>|<right\b[^>]*/>", border)
    return border[: m.end()] + top + border[m.end():] if m else border.replace(">", ">" + top, 1)


def restyle_styles(st: str) -> str:
    """채움 색을 팔레트로, 남색 칸 글자는 흰색, 합계(노랑이던) 칸은 굵게 + 굵은 위선."""
    _, fills = _section(st, "fill")
    dark, total, changed = set(), set(), False
    for i, f in enumerate(fills):
        new = FILL_MAP.get(_key(f) or ())
        if not new:
            continue
        changed = True
        if new == NAVY:
            dark.add(i)
        if new == TOTAL:
            total.add(i)
        fills[i] = _solid(new)
    if changed:
        st = _put_section(st, "fill", fills)
    if not (dark or total):
        return st
    _, fonts = _section(st, "font")
    _, borders = _section(st, "border")
    m = re.search(r"<cellXfs\b[^>]*>(.*?)</cellXfs>", st, re.S)
    xfs = re.findall(r"<xf\b[^>]*?/>|<xf\b[^>]*?>.*?</xf>", m.group(1), re.S)
    cache: dict = {}

    def variant(kind, i, make, items):
        k = (kind, i)
        if k not in cache:
            new = make(items[i])
            if new in items:
                cache[k] = items.index(new)
            else:
                items.append(new)
                cache[k] = len(items) - 1
        return cache[k]

    for j, x in enumerate(xfs):
        fid = _attr(x, "fillId")
        if fid in dark:
            x = _set_attr(_set_attr(x, "fontId", variant("w", _attr(x, "fontId") or 0, lambda f: _font_variant(f, white=True), fonts)),
                          "applyFont", 1)
        elif fid in total:
            x = _set_attr(_set_attr(x, "fontId", variant("b", _attr(x, "fontId") or 0, lambda f: _font_variant(f, bold=True), fonts)),
                          "applyFont", 1)
            x = _set_attr(_set_attr(x, "borderId", variant("t", _attr(x, "borderId") or 0, _top_medium, borders)),
                          "applyBorder", 1)
        xfs[j] = x
    st = st[: m.start()] + re.sub(r'count="\d+"', f'count="{len(xfs)}"', re.match(r"<cellXfs\b[^>]*>", m.group(0)).group(0)) \
        + "".join(xfs) + "</cellXfs>" + st[m.end():]
    st = _put_section(st, "font", fonts)
    return _put_section(st, "border", borders)


def restyle_sheet(xml: str) -> str:
    """데이터 막대를 연한 색으로(숫자를 가리지 않게): 파랑 계열 → 연파랑, 나머지 → 연회색."""
    keep = (f'rgb="{BAR}"', f'rgb="{BAR2}"')

    def recolor(tag):
        def f(c):
            x = c.group(0)
            if any(k in x for k in keep):
                return x
            blue = 'theme="4"' in x or 'theme="8"' in x
            return f'<{tag} rgb="{BAR if blue else BAR2}"/>'
        return f
    xml = re.sub(r"<dataBar>.*?</dataBar>",
                 lambda m: re.sub(r"<color\b[^>]*/>", recolor("color"), m.group(0)), xml, flags=re.S)
    return re.sub(r"<x14:dataBar\b.*?</x14:dataBar>",
                  lambda m: re.sub(r"<x14:fillColor\b[^>]*/>", recolor("x14:fillColor"), m.group(0)), xml, flags=re.S)


def _print_wide(xml: str) -> str:
    """가로 1쪽 맞춤(세로는 쪽 수 제한 없음), 가로 방향."""
    rid = re.search(r'<pageSetup\b[^>]*?(\sr:id="[^"]*")', xml)
    ps = f'<pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"{rid.group(1) if rid else ""}/>'
    if "<pageSetup" in xml:
        xml = re.sub(r"<pageSetup\b[^>]*/>", ps, xml, count=1)
    else:
        m = re.search(r"<pageMargins\b[^>]*/>", xml)
        if m:
            xml = xml[: m.end()] + ps + xml[m.end():]
        else:
            m = re.search(r"<headerFooter|<rowBreaks|<drawing|<legacyDrawing|<tableParts|<extLst|</worksheet>", xml)
            xml = xml[: m.start()] + '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/>' \
                + ps + xml[m.start():]
    if re.search(r"<sheetPr\b[^>]*/>", xml):
        xml = re.sub(r"<sheetPr\b([^>]*)/>", r'<sheetPr\1><pageSetUpPr fitToPage="1"/></sheetPr>', xml, count=1)
    elif "<sheetPr" in xml:
        if "<pageSetUpPr" in xml:
            xml = re.sub(r"<pageSetUpPr\b[^>]*/>", '<pageSetUpPr fitToPage="1"/>', xml, count=1)
        else:
            xml = xml.replace("</sheetPr>", '<pageSetUpPr fitToPage="1"/></sheetPr>', 1)
    else:
        m = re.search(r"<worksheet\b[^>]*>", xml)
        xml = xml[: m.end()] + '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>' + xml[m.end():]
    return xml


def _q(name: str) -> str:
    """수식 속 시트 이름: 숫자로 시작하거나 칸 주소(AB12·R1C1)처럼 보이면 따옴표."""
    plain = re.fullmatch(r"[^\W\d]\w*", name) and not re.fullmatch(r"[A-Za-z]{1,3}\d+|[Rr]\d*[Cc]\d*", name)
    return name if plain else "'" + name.replace("'", "''") + "'"


def _defined_name(wb: str, name: str, local: int, value: str) -> str:
    dn = f'<definedName name="{name}" localSheetId="{local}">{_esc(value)}</definedName>'
    pat = rf'<definedName name="{re.escape(name)}" localSheetId="{local}">.*?</definedName>'
    if re.search(pat, wb):
        return re.sub(pat, dn, wb, count=1)
    if re.search(r"<definedNames\s*/>", wb):
        return re.sub(r"<definedNames\s*/>", "<definedNames>" + dn + "</definedNames>", wb, count=1)
    if "<definedNames>" in wb:
        return wb.replace("<definedNames>", "<definedNames>" + dn, 1)
    # 순서: sheets, functionGroups, externalReferences, definedNames …
    m = None
    for t in ("externalReferences", "functionGroups", "sheets"):
        m = re.search(rf"</{t}>|<{t}\b[^>]*/>", wb)
        if m:
            break
    return wb[: m.end()] + "<definedNames>" + dn + "</definedNames>" + wb[m.end():]


def _open_empty(st: str) -> str:
    """엑셀은 빈 목록을 <dxfs count="0"/> 로 저장한다 → 열고 닫는 꼴로(항목을 넣을 수 있게)."""
    return re.sub(r"<(numFmts|fonts|fills|borders|cellXfs|dxfs)\b([^>]*?)\s*/>", r"<\1\2></\1>", st)


def restyle(ed: Editor, layout: dict) -> None:
    ed._put("xl/styles.xml", restyle_styles(_open_empty(ed._get("xl/styles.xml"))))
    book = ed._book()
    for s in book.sheet_names():
        p = book.sheet_part(s)
        ed._put(p, restyle_sheet(ed._get(p)))
    t = book.tables().get(layout["ledger_table"])
    if t:
        p = book.sheet_part(t.sheet)
        ed._put(p, _print_wide(ed._get(p)))
        i = book.sheet_names().index(t.sheet)
        ed._put("xl/workbook.xml", _defined_name(ed._get("xl/workbook.xml"), "_xlnm.Print_Titles", i,
                                                 f"{_q(t.sheet)}!${t.header_row}:${t.header_row}"))


# --- 대시보드
class _Styles:
    """대시보드 칸 서식: 같은 서식이 이미 있으면 그 번호(두 번 돌려도 styles.xml 이 늘지 않게)."""

    def __init__(self, ed: Editor, base_font: str):
        self.ed, self.base = ed, base_font
        self.memo: dict = {}

    def _find_or_add(self, tag: str, item: str) -> int:
        st = _open_empty(self.ed._get("xl/styles.xml"))
        if tag == "dxf" and "<dxfs" not in st:  # 순서: … cellXfs, cellStyles, dxfs, tableStyles …
            m = re.search(r"</cellStyles>|<cellStyles\b[^>]*/>", st) or re.search(r"</cellXfs>", st)
            st = st[: m.end()] + '<dxfs count="0"></dxfs>' + st[m.end():]
        if tag == "xf":
            m = re.search(r"<cellXfs\b[^>]*>(.*?)</cellXfs>", st, re.S)
            items = re.findall(r"<xf\b[^>]*?/>|<xf\b[^>]*?>.*?</xf>", m.group(1), re.S)
            if item in items:
                return items.index(item)
            items.append(item)
            st = st[: m.start()] + f'<cellXfs count="{len(items)}">' + "".join(items) + "</cellXfs>" + st[m.end():]
        else:
            _, items = _section(st, tag)
            if item in items:
                return items.index(item)
            items.append(item)
            st = _put_section(st, tag, items)
        self.ed._put("xl/styles.xml", st)
        return len(items) - 1

    def numfmt(self, code: str) -> int:
        if code == "#,##0":
            return 3
        st = self.ed._get("xl/styles.xml")
        for m in re.finditer(r'<numFmt numFmtId="(\d+)" formatCode="([^"]*)"\s*/>', st):
            if m.group(2) == _esc(code):
                return int(m.group(1))
        ids = [int(x) for x in re.findall(r'<numFmt numFmtId="(\d+)"', st)]
        nid = max(ids + [175]) + 1
        nf = f'<numFmt numFmtId="{nid}" formatCode="{_esc(code)}"/>'
        st = _open_empty(st)
        if "<numFmts" in st:
            st = re.sub(r'<numFmts count="(\d+)">', lambda m: f'<numFmts count="{int(m.group(1)) + 1}">', st, count=1)
            st = st.replace("</numFmts>", nf + "</numFmts>", 1)
        else:
            st = re.sub(r"(<styleSheet[^>]*>)", r'\1<numFmts count="1">' + nf + "</numFmts>", st, count=1)
        self.ed._put("xl/styles.xml", st)
        return nid

    def get(self, sz=10, b=False, color: str | None = None, fill: str | None = None, border: str | None = None,
            fmt: str | None = None, h="left", indent=0) -> int:
        k = (sz, b, color, fill, border, fmt, h, indent)
        if k in self.memo:
            return self.memo[k]
        f = re.sub(r'<sz val="[^"]*"/>', f'<sz val="{sz}"/>', self.base)
        f = re.sub(r"<b\b[^>]*/>", "", f)
        f = _font_variant(f, bold=b, color=color) if (b or color) else f
        font = self._find_or_add("font", f)
        fill_id = self._find_or_add("fill", _solid(fill)) if fill else 0
        line = f'<color rgb="{LINE}"/>'
        bx = {None: "<border><left/><right/><top/><bottom/><diagonal/></border>",
              "box": f'<border><left style="thin">{line}</left><right style="thin">{line}</right>'
                     f'<top style="thin">{line}</top><bottom style="thin">{line}</bottom><diagonal/></border>',
              "row": f'<border><left/><right/><top/><bottom style="thin"><color rgb="{TOTAL}"/></bottom><diagonal/></border>',
              "total": f'<border><left/><right/><top style="medium"><color rgb="{NAVY}"/></top>'
                       f'<bottom style="thin">{line}</bottom><diagonal/></border>'}[border]
        bid = self._find_or_add("border", bx)
        nid = self.numfmt(fmt) if fmt else 0
        ind = f' indent="{indent}"' if indent else ""
        xf = (f'<xf numFmtId="{nid}" fontId="{font}" fillId="{fill_id}" borderId="{bid}" xfId="0" applyNumberFormat="1" '
              f'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
              f'<alignment horizontal="{h}" vertical="center"{ind}/></xf>')
        self.memo[k] = self._find_or_add("xf", xf)
        return self.memo[k]

    def dxf_red(self) -> int:
        return self._find_or_add("dxf", f'<dxf><font><b/><color rgb="{RED}"/></font></dxf>')


def _status_facts(book: Book, L: dict) -> dict:
    """집행현황에서 대시보드가 가리킬 칸: 예산·집행 열, 세세목 줄, 합계 줄, 재원별 예산 칸."""
    S = L["status_sheet"]
    cells = book.cells(S)
    lines = L["lines"]
    first, last = min(x["row"] for x in lines), max(x["row"] for x in lines)
    budget = L["status_cols"]["예산액"]
    spent = next((split_ref(k)[0] for k, c in sorted(cells.items(), key=lambda kv: col_to_idx(split_ref(kv[0])[0]))
                  if split_ref(k)[1] == first - 1 and c.value == "집행액"), idx_to_col(col_to_idx(budget) + 2))
    max_row = max(split_ref(k)[1] for k in cells)
    total = next((r for r in range(last + 1, max_row + 1)
                  if any(re.fullmatch(r"합\s*계", str((cells.get(f"{c}{r}") or type("", (), {"value": ""})).value or "").strip())
                         for c in "ABCD")), None)
    return {"sheet": S, "first": first, "last": last, "budget": budget, "spent": spent, "total": total,
            "cells": cells, "max_row": max_row}


def _fund_budgets(book: Book, F: dict, funds: list[str]) -> dict:
    """재원별 예산: 집행현황 합계 아래 재원별 표의 예산 칸(참조), 없으면 '사업비 : (국비) 60백만원' 문구(값)."""
    out = {}
    cells, S = F["cells"], _q(F["sheet"])
    if F["total"]:
        for r in range(F["total"] + 1, F["max_row"] + 1):
            a = cells.get(f"A{r}")
            if a and a.value in funds and a.value not in out:
                out[a.value] = Formula(f"{S}!${F['budget']}${r}")
    if len(out) == len(funds):
        return out
    unit = {"백만원": 1_000_000, "천원": 1_000, "원": 1}
    for c in cells.values():
        if isinstance(c.value, str) and "사업비" in c.value:
            for k, n, u in re.findall(r"\(([^)]+)\)\s*([\d,.]+)\s*(백만원|천원|원)", c.value):
                if k in funds and k not in out:
                    out[k] = int(round(float(n.replace(",", "")) * unit[u]))
    return out


def _chart_xml(title: str, cat: str, series: list[tuple[str, str, str]]) -> str:
    """묶은 가로 막대. series = [(이름 칸, 값 범위, 색)]"""
    sers = "".join(
        f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:strRef><c:f>{_esc(name)}</c:f></c:strRef></c:tx>'
        f'<c:spPr><a:solidFill><a:srgbClr val="{color[2:]}"/></a:solidFill></c:spPr><c:invertIfNegative val="0"/>'
        f'<c:cat><c:strRef><c:f>{_esc(cat)}</c:f></c:strRef></c:cat>'
        f'<c:val><c:numRef><c:f>{_esc(val)}</c:f></c:numRef></c:val></c:ser>'
        for i, (name, val, color) in enumerate(series))
    grey = lambda c: f'<a:ln><a:solidFill><a:srgbClr val="{c}"/></a:solidFill></a:ln>'
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            f'xmlns:r="{REL_NS}"><c:roundedCorners val="0"/><c:chart>'
            f'<c:title><c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr sz="1100" b="1"/></a:pPr><a:r>'
            f'<a:rPr lang="ko-KR" sz="1100" b="1"><a:solidFill><a:srgbClr val="{NAVY[2:]}"/></a:solidFill></a:rPr>'
            f'<a:t>{_esc(title)}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>'
            '<c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>'
            f'<c:barChart><c:barDir val="bar"/><c:grouping val="clustered"/><c:varyColors val="0"/>{sers}'
            '<c:gapWidth val="60"/><c:axId val="5001"/><c:axId val="5002"/></c:barChart>'
            '<c:catAx><c:axId val="5001"/><c:scaling><c:orientation val="maxMin"/></c:scaling><c:delete val="0"/>'
            '<c:axPos val="l"/><c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/>'
            f'<c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr>{grey("BFBFBF")}</c:spPr>'
            '<c:crossAx val="5002"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/>'
            '<c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
            '<c:valAx><c:axId val="5002"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
            f'<c:axPos val="b"/><c:majorGridlines><c:spPr>{grey("E7E6E6")}</c:spPr></c:majorGridlines>'
            '<c:numFmt formatCode="#,##0,,&quot;백만&quot;" sourceLinked="0"/><c:majorTickMark val="none"/>'
            '<c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>'
            '<c:crossAx val="5001"/><c:crosses val="max"/><c:crossBetween val="between"/></c:valAx>'
            '</c:plotArea><c:legend><c:legendPos val="b"/><c:overlay val="0"/></c:legend><c:plotVisOnly val="1"/>'
            '<c:dispBlanksAs val="gap"/></c:chart><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
            '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="900"><a:solidFill><a:srgbClr val="404040"/>'
            '</a:solidFill></a:defRPr></a:pPr><a:endParaRPr lang="ko-KR"/></a:p></c:txPr></c:chartSpace>')


def _anchor(i: int, rid: str, col: int, row: int, rows: int) -> str:
    pos = lambda c, r: (f"<xdr:col>{c}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{r}</xdr:row><xdr:rowOff>0</xdr:rowOff>")
    return (f'<xdr:twoCellAnchor editAs="oneCell"><xdr:from>{pos(col, row)}</xdr:from><xdr:to>{pos(col + 7, row + rows)}</xdr:to>'
            f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{i + 2}" name="차트 {i + 1}"/>'
            '<xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
            f'<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:r="{REL_NS}" r:id="{rid}"/>'
            '</a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>')


def _free(ed: Editor, fmt: str) -> str:
    k = 1
    while fmt.format(k) in ed._parts:
        k += 1
    return fmt.format(k)


def _rels_of(part: str) -> str:
    d, b = part.rsplit("/", 1)
    return f"{d}/_rels/{b}.rels"


def _drop_part(ed: Editor, name: str) -> None:
    if name in ed._parts:
        del ed._parts[name]
        ed._order.remove(name)
    ed._put("[Content_Types].xml", re.sub(rf'<Override PartName="/{re.escape(name)}"[^>]*/>', "", ed._get("[Content_Types].xml")))


def _drop_drawing(ed: Editor, sheet_part: str) -> None:
    """옛 대시보드의 그림·차트를 지운다(다시 만들 때 두 벌이 되지 않게)."""
    rels = _rels_of(sheet_part)
    if rels not in ed._parts:
        return
    for t in re.findall(r'Target="\.\./drawings/([^"]+)"', ed._get(rels)):
        dp = f"xl/drawings/{t}"
        drels = _rels_of(dp)
        if drels in ed._parts:
            for c in re.findall(r'Target="\.\./charts/([^"]+)"', ed._get(drels)):
                _drop_part(ed, f"xl/charts/{c}")
                _drop_part(ed, _rels_of(f"xl/charts/{c}"))
            _drop_part(ed, drels)
        _drop_part(ed, dp)
    _drop_part(ed, rels)


def _ct(ed: Editor, part: str, ctype: str) -> None:
    ct = ed._get("[Content_Types].xml")
    if f'PartName="/{part}"' not in ct:
        ed._put("[Content_Types].xml", ct.replace("</Types>", f'<Override PartName="/{part}" ContentType="{ctype}"/></Types>'))


def _dash_name(ed: Editor) -> str:
    """이 스킬이 만든 대시보드(남색 탭)가 있으면 그 이름, 없으면 비어 있는 이름(사용자 시트는 덮어쓰지 않음)."""
    book = ed._book()
    names = book.sheet_names()
    ours = lambda n: f'<tabColor rgb="{NAVY}"/>' in ed._get(book.sheet_part(n))
    for n in (SHEET, SHEET2):
        if n in names and ours(n):
            return n
    return next(n for n in (SHEET, SHEET2) if n not in names)


def add_dashboard(ed: Editor, L: dict, info: dict | None = None) -> None:
    book = ed._book()
    dash = _dash_name(ed)
    F = _status_facts(book, L)
    S, B, G, a, z = _q(F["sheet"]), F["budget"], F["spent"], F["first"], F["last"]
    body_style = Editor._style_of(re.search(r'<c r="%s%d"[^>]*?/?>' % (B, a), ed._get(book.sheet_part(F["sheet"]))).group(0)) \
        if re.search(r'<c r="%s%d"' % (B, a), ed._get(book.sheet_part(F["sheet"]))) else 0
    st = ed._get("xl/styles.xml")
    m = re.search(r"<cellXfs\b[^>]*>(.*?)</cellXfs>", st, re.S)
    xfs = re.findall(r"<xf\b[^>]*?/>|<xf\b[^>]*?>.*?</xf>", m.group(1), re.S)
    _, fonts = _section(st, "font")
    base = fonts[_attr(xfs[body_style or 0], "fontId") or 0]
    base = re.sub(r"<color\b[^>]*/>", "", base)
    Y = _Styles(ed, base)
    money, pct = "#,##0", "0.0%"
    th = Y.get(b=True, color=WHITE, fill=NAVY, border="box", h="center")
    td = Y.get(border="row", indent=1)
    tdm = Y.get(border="row", fmt=money, h="right")
    tdp = Y.get(border="row", fmt=pct, h="right")
    tt = Y.get(b=True, fill=TOTAL, border="total", indent=1)
    ttm = Y.get(b=True, fill=TOTAL, border="total", fmt=money, h="right")
    ttp = Y.get(b=True, fill=TOTAL, border="total", fmt=pct, h="right")
    sec = Y.get(sz=11, b=True, color=NAVY)
    cells: dict[int, list] = {}
    put = lambda r, c, v, s: cells.setdefault(r, []).append((c, v, s))

    title = L.get("title") or ""
    put(1, "A", f"■ {title}", Y.get(sz=16, b=True, color=WHITE, fill=NAVY, indent=1))
    for c in "BCDE":
        put(1, c, None, Y.get(sz=16, b=True, color=WHITE, fill=NAVY))
    p = L.get("period")
    d0, d1 = (date.fromisoformat(p[0]), date.fromisoformat(p[1])) if p else (None, None)
    when = f"사업기간 {d0.year}. {d0.month}. {d0.day}. ~ {d1.year}. {d1.month}. {d1.day}. · " if d0 else ""
    put(2, "A", Formula(f'"{when}기준일 "&TEXT(TODAY(),"yyyy-mm-dd")'), Y.get(color=MUTED))
    if info:
        put(3, "A", " · ".join(f"{k} {v}" for k, v in info.items() if v not in (None, "")), Y.get(color=MUTED))

    lab = Y.get(sz=9, color=MUTED, fill=LIGHT, border="box", h="center")
    cm = Y.get(sz=14, b=True, color=NAVY, border="box", fmt=money, h="center")
    cp = Y.get(sz=14, b=True, color=NAVY, border="box", fmt=pct, h="center")
    for c, t in zip("ABCDE", ("총 예산", "집행", "잔액", "집행률", "기간 경과율")):
        put(5, c, t, lab)

    rows = {}
    for cat in L["categories"]:
        rows.setdefault(cat["비목"], [])
    for x in L["lines"]:
        cat = next((c for c in L["categories"] if c["세세목"] == x["세세목"]), None)
        if cat:
            rows[cat["비목"]].append(x["row"])

    def ref_sum(col, rs):
        runs, i, rs = [], 0, sorted(rs)
        while i < len(rs):
            j = i
            while j + 1 < len(rs) and rs[j + 1] == rs[j] + 1:
                j += 1
            runs.append(f"{S}!${col}${rs[i]}" + (f":${col}${rs[j]}" if j > i else ""))
            i = j + 1
        return Formula("SUM(" + ",".join(runs) + ")")

    r0 = 8
    put(r0, "A", "▣ 비목별 예산 대비 집행", sec)
    for c, t in zip("ABCDE", ("비목", "예산", "집행", "잔액", "집행률")):
        put(r0 + 1, c, t, th)
    r = r0 + 2
    for name, rs in rows.items():
        if not rs:
            continue
        put(r, "A", name, td)
        put(r, "B", ref_sum(B, rs), tdm)
        put(r, "C", ref_sum(G, rs), tdm)
        put(r, "D", Formula(f"B{r}-C{r}"), tdm)
        put(r, "E", Formula(f"IFERROR(C{r}/B{r},0)"), tdp)
        r += 1
    c1, c2 = r0 + 2, r - 1
    put(r, "A", "합계", tt)
    put(r, "B", Formula(f"SUM(B{c1}:B{c2})"), ttm)
    put(r, "C", Formula(f"SUM(C{c1}:C{c2})"), ttm)
    put(r, "D", Formula(f"B{r}-C{r}"), ttm)
    put(r, "E", Formula(f"IFERROR(C{r}/B{r},0)"), ttp)
    tot1 = r
    me = _q(dash)
    charts = [("비목별 예산 대비 집행", f"{me}!$A${c1}:$A${c2}",
               [(f"{me}!$B${r0 + 1}", f"{me}!$B${c1}:$B${c2}", MID), (f"{me}!$C${r0 + 1}", f"{me}!$C${c1}:$C${c2}", NAVY)],
               r0 - 1, max(14, c2 - r0 + 4))]
    t = F["total"]
    put(6, "A", Formula(f"{S}!${B}${t}") if t else Formula(f"B{tot1}"), cm)
    put(6, "B", Formula(f"{S}!${G}${t}") if t else Formula(f"C{tot1}"), cm)
    put(6, "C", Formula("A6-B6"), cm)
    put(6, "D", Formula("IFERROR(B6/A6,0)"), cp)
    put(6, "E", Formula(f"MAX(0,MIN(1,(TODAY()-DATE({d0.year},{d0.month},{d0.day})+1)/"
                        f"(DATE({d1.year},{d1.month},{d1.day})-DATE({d0.year},{d0.month},{d0.day})+1)))") if d0 else None, cp)
    r = max(tot1 + 3, r0 + 16)

    T, LC = L["ledger_table"], L["ledger_cols"]
    col = lambda k: f"{T}[{LC[k]}]"
    ft = book.tables().get("재원")
    funds = [str(v) for v in (row.get(list(ft.columns)[0]) for row in book.table_rows("재원"))
             if v not in (None, "")] if ft else []
    if "재원구분" in LC and len(funds) >= 2 and "금액" in LC:
        plan = _fund_budgets(book, F, funds)
        sub = f',{col("전표제출")},"<>"' if "전표제출" in LC else ""
        r0 = r
        put(r0, "A", "▣ 재원별 예산 대비 집행", sec)
        for c, tx in zip("ABCDE", ("재원", "예산", "집행", "잔액", "집행률")):
            put(r0 + 1, c, tx, th)
        r = r0 + 2
        for k in funds:
            put(r, "A", k, td)
            put(r, "B", plan.get(k), tdm)
            put(r, "C", Formula(f'SUMIFS({col("금액")},{col("재원구분")},A{r}{sub})'), tdm)
            put(r, "D", Formula(f"B{r}-C{r}"), tdm)
            put(r, "E", Formula(f"IFERROR(C{r}/B{r},0)"), tdp)
            r += 1
        c1, c2 = r0 + 2, r - 1
        put(r, "A", "재원 미지정", Y.get(border="row", indent=1, color=MUTED))
        sm = f',{col("세세목")},"<>"' if "세세목" in LC else ""
        put(r, "C", Formula(f'SUMIFS({col("금액")},{col("재원구분")},""{sm}{sub})'), tdm)
        for c in "BDE":
            put(r, c, None, td)
        r += 1
        put(r, "A", "합계", tt)
        put(r, "B", Formula(f"SUM(B{c1}:B{c2})"), ttm)
        put(r, "C", Formula(f"SUM(C{c1}:C{r - 1})"), ttm)
        put(r, "D", Formula(f"B{r}-C{r}"), ttm)
        put(r, "E", Formula(f"IFERROR(C{r}/B{r},0)"), ttp)
        charts.append(("재원별 예산 대비 집행", f"{me}!$A${c1}:$A${c2}",
                       [(f"{me}!$B${r0 + 1}", f"{me}!$B${c1}:$B${c2}", MID), (f"{me}!$C${r0 + 1}", f"{me}!$C${c1}:$C${c2}", NAVY)],
                       r0 - 1, 14))
        r = max(r + 3, r0 + 16)

    acc_col = L["status_cols"].get("계정")
    accs = list(dict.fromkeys(x["계정"] for x in L["lines"] if x.get("계정")))
    if acc_col and accs:
        r0 = r
        put(r0, "A", "▣ 재단계정별 집행", sec)
        for c, tx in zip("ABCDE", ("재단계정", "예산", "집행", "잔액", "집행률")):
            put(r0 + 1, c, tx, th)
        r = r0 + 2
        rng = lambda c: f"{S}!${c}${a}:${c}${z}"
        for k in accs:
            put(r, "A", k, td)
            put(r, "B", Formula(f"SUMIFS({rng(B)},{rng(acc_col)},A{r})"), tdm)
            put(r, "C", Formula(f"SUMIFS({rng(G)},{rng(acc_col)},A{r})"), tdm)
            put(r, "D", Formula(f"B{r}-C{r}"), tdm)
            put(r, "E", Formula(f"IFERROR(C{r}/B{r},0)"), tdp)
            r += 1
        r += 2

    r0 = r
    put(r0, "A", "▣ 점검", sec)
    put(r0 + 1, "A", "항목", th)
    put(r0 + 1, "B", "건수", th)
    warn = [("예산 초과 세세목", Formula("+".join(f"({S}!${G}${x['row']}>{S}!${B}${x['row']})" for x in L["lines"])))]
    if "세세목" in LC and "전표제출" in LC:
        warn.append(("전표 미제출 건", Formula(f'COUNTIFS({col("세세목")},"<>",{col("전표제출")},"")')))
    if "세세목" in LC and "비고" in LC:
        warn.append(("증빙 링크 없는 건", Formula(f'COUNTIFS({col("세세목")},"<>",{col("비고")},"")')))
    if "세세목" in LC and "재원구분" in LC and len(funds) >= 2:
        warn.append(("재원 미지정 건", Formula(f'COUNTIFS({col("세세목")},"<>",{col("재원구분")},"")')))
    wc = Y.get(border="row", fmt=money, h="center", b=True)
    for i, (tx, f) in enumerate(warn):
        put(r0 + 2 + i, "A", tx, td)
        put(r0 + 2 + i, "B", f, wc)
    w1, w2 = r0 + 2, r0 + 1 + len(warn)
    last = w2

    red = Y.dxf_red()
    sx = []
    for rr in sorted(cells):
        ht = ' ht="32" customHeight="1"' if rr == 1 else ' ht="30" customHeight="1"' if rr == 6 else ""
        cs = "".join(ed._cell_xml(f"{c}{rr}", s, v, ed._book()) for c, v, s in sorted(cells[rr], key=lambda t: col_to_idx(t[0])))
        sx.append(f'<row r="{rr}"{ht}>{cs}</row>')
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<worksheet xmlns="{MAIN_NS}" xmlns:r="{REL_NS}"><sheetPr><tabColor rgb="{NAVY}"/><pageSetUpPr fitToPage="1"/></sheetPr>'
           f'<dimension ref="A1:N{last}"/><sheetViews><sheetView showGridLines="0" workbookViewId="0"/></sheetViews>'
           '<sheetFormatPr defaultRowHeight="16.5"/>'
           '<cols><col min="1" max="1" width="26" customWidth="1"/><col min="2" max="5" width="16" customWidth="1"/>'
           '<col min="6" max="6" width="3" customWidth="1"/><col min="7" max="14" width="10" customWidth="1"/></cols>'
           f'<sheetData>{"".join(sx)}</sheetData><mergeCells count="1"><mergeCell ref="A1:E1"/></mergeCells>'
           f'<conditionalFormatting sqref="B{w1}:B{w2}"><cfRule type="cellIs" dxfId="{red}" priority="1" operator="greaterThan">'
           '<formula>0</formula></cfRule></conditionalFormatting>'
           '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/>'
           '<pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="1"/>'
           '<drawing r:id="rId1"/></worksheet>')

    names = ed._book().sheet_names()
    if dash in names:
        sp = ed._book().sheet_part(dash)
        _drop_drawing(ed, sp)
        ed._put(sp, xml)
    else:
        sp = ed.add_sheet(dash, xml, first=True)
    dp = _free(ed, "xl/drawings/drawing{}.xml")
    ed._put(_rels_of(sp), '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{REL_NS}/drawing" Target="../drawings/{dp.rsplit("/", 1)[1]}"/></Relationships>')
    anchors, drels = [], []
    for i, (title_, cat, series, row, h) in enumerate(charts):
        cp_ = _free(ed, "xl/charts/chart{}.xml")
        ed._put(cp_, _chart_xml(title_, cat, series))
        _ct(ed, cp_, CT_CHART)
        drels.append(f'<Relationship Id="rId{i + 1}" Type="{REL_NS}/chart" Target="../charts/{cp_.rsplit("/", 1)[1]}"/>')
        anchors.append(_anchor(i, f"rId{i + 1}", 6, row, h))
    ed._put(dp, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">{"".join(anchors)}</xdr:wsDr>')
    _ct(ed, dp, CT_DRAWING)
    ed._put(_rels_of(dp), '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(drels)}</Relationships>')
    wb = ed._get("xl/workbook.xml")
    i = ed._book().sheet_names().index(dash)
    if re.search(r'activeTab="\d+"', wb):
        wb = re.sub(r'activeTab="\d+"', f'activeTab="{i}"', wb)
    elif i:
        wb = re.sub(r"<workbookView\b", f'<workbookView activeTab="{i}"', wb, count=1)
    ed._put("xl/workbook.xml", wb)
    for s in ed._book().sheet_names():
        p = ed._book().sheet_part(s)
        x = ed._get(p)
        x2 = re.sub(r'\stabSelected="1"', "", x)
        if s == dash:
            x2 = x2.replace('<sheetView ', '<sheetView tabSelected="1" ', 1)
        if x2 != x:
            ed._put(p, x2)


def apply(path: Path, info: dict | None = None) -> None:
    """팔레트 + 대시보드를 입혀 같은 파일에 저장한다(호출하는 쪽이 백업·잠김 확인)."""
    path = Path(path)
    L = inspect(path)["layout"]
    ed = Editor(path)
    restyle(ed, L)
    add_dashboard(ed, L, info)
    ed.save(path)
