"""xlsx 읽기·쓰기 (표준 라이브러리만).

읽기는 ElementTree로 하고, 쓰기(Editor)는 XML을 문자열 단위로 고친다.
ElementTree로 다시 쓰면 네임스페이스 접두사가 바뀌어 조건부 서식·데이터 유효성 확장(extLst)이
깨지므로, 손대는 부분만 바꾸고 나머지 바이트는 그대로 둔다.
"""
from __future__ import annotations

import os
import posixpath
import re
import shutil
import sys
import zipfile
from html import unescape
from urllib.parse import unquote
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}
R_ID = "{%s}id" % NS["r"]
EPOCH = date(1899, 12, 30)
EPOCH_1904 = date(1904, 1, 1)  # 날짜 체계 1904(workbookPr date1904="1")


# ---------- 작은 도우미 ----------

def col_to_idx(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - 64)
    return n


def idx_to_col(i: int) -> str:
    s = ""
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _file_url_path(t: str) -> str:
    """file:///C:/a → C:/a, file:///tmp/a → /tmp/a, file://서버/공유 → //서버/공유. 그 밖은 그대로."""
    if t.lower().startswith("file:///"):
        rest = t[8:]
        return rest if re.match(r"[A-Za-z]:", rest) else "/" + rest
    if t.lower().startswith("file://"):
        return t[5:]
    return t


def split_ref(ref: str) -> tuple[str, int]:
    m = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)", ref)
    if not m:
        raise ValueError(ref)
    return m.group(1), int(m.group(2))


_REF = re.compile(r"(?<![A-Za-z_\d.\]])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\d(A-Za-z_!])")  # 뒤에 ! 이면 시트 이름


def translate_formula(text: str, drow: int, dcol: int = 0) -> str:
    """상대 참조를 drow·dcol만큼 옮긴다. 문자열 상수·'시트 이름'·구조적 참조([...]) 안은 그대로 둔다."""
    if not drow and not dcol:
        return text
    out, depth = [], 0
    parts = re.split(r'("(?:[^"]|"")*"|\'(?:[^\']|\'\')*\')', text)
    for part in parts:
        if part.startswith(('"', "'")):
            out.append(part)
            continue
        buf, seg = [], ""
        for ch in part:
            if ch == "[":
                if depth == 0:
                    buf.append(_shift(seg, drow, dcol)); seg = ""
                depth += 1
                buf.append(ch)
            elif ch == "]":
                depth -= 1
                buf.append(ch)
            elif depth:
                buf.append(ch)
            else:
                seg += ch
        buf.append(_shift(seg, drow, dcol))
        out.append("".join(buf))
    return "".join(out)


def _shift(seg: str, drow: int, dcol: int) -> str:
    def rep(m):
        c = m.group(2) if m.group(1) else idx_to_col(col_to_idx(m.group(2)) + dcol)
        r = m.group(4) if m.group(3) else str(int(m.group(4)) + drow)
        return f"{m.group(1)}{c}{m.group(3)}{r}"
    return _REF.sub(rep, seg)


def date_to_serial(d: date, date1904: bool = False) -> int:
    return (d - (EPOCH_1904 if date1904 else EPOCH)).days


def serial_to_date(v: float, date1904: bool = False) -> date:
    return (EPOCH_1904 if date1904 else EPOCH) + timedelta(days=int(v))


_ANY_CELL = re.compile(r'<c r="([A-Z]+)\d+"[^>]*?(?:/>|>.*?</c>)', re.S)


def _merge_beside(new: str, old: str | None, lo: int, hi: int) -> str:
    """새 행에서는 표 열(lo~hi) 칸만, 원래 행에서는 표 밖 칸만 남겨 합친다."""
    def pick(xml, inside):
        return [m for m in _ANY_CELL.finditer(xml or "") if (lo <= col_to_idx(m.group(1)) <= hi) == inside]
    cells = sorted(pick(new, True) + pick(old, False), key=lambda m: col_to_idx(m.group(1)))
    head = re.sub(r'\sspans="[^"]*"', "", re.match(r"<row\b[^>]*?(?=/?>)", new).group(0))
    return head + ">" + "".join(m.group(0) for m in cells) + "</row>"


def _num(text: str):
    f = float(text)
    return int(f) if f.is_integer() else f


@dataclass
class Cell:
    ref: str
    value: str | int | float | None
    formula: str | None
    style: int | None


@dataclass
class Table:
    name: str
    sheet: str
    ref: str
    columns: list[str]
    header_row: int
    first_row: int
    last_row: int
    col_letters: dict[str, str] = field(default_factory=dict)
    part: str = ""
    totals: int = 0  # 요약 행(Total Row) 수. last_row 는 그 위 마지막 데이터 행


# ---------- 읽기 ----------

class Book:
    def __init__(self, path: Path | None = None, parts: dict[str, bytes] | None = None):
        self.path = Path(path) if path else None
        if parts is None:
            with zipfile.ZipFile(self.path) as z:
                parts = {n: z.read(n) for n in z.namelist()}
        self._parts = parts
        self._wb = ET.fromstring(self._parts["xl/workbook.xml"])
        rels = self._rels("xl/workbook.xml")
        self._sheet_parts: dict[str, str] = {}
        for s in self._wb.find("m:sheets", NS):
            self._sheet_parts[s.get("name")] = rels[s.get(R_ID)]
        self._strings = self._load_strings()
        pr = self._wb.find("m:workbookPr", NS)
        self.date1904 = pr is not None and pr.get("date1904") in ("1", "true")
        self._cells_cache: dict[str, dict[str, Cell]] = {}
        self._styles = None

    # 내부
    def _rels(self, part: str) -> dict[str, str]:
        d, b = posixpath.split(part)
        rp = posixpath.join(d, "_rels", b + ".rels")
        out = {}
        if rp not in self._parts:
            return out
        for r in ET.fromstring(self._parts[rp]):
            t = r.get("Target")
            if r.get("TargetMode") == "External":
                continue
            out[r.get("Id")] = posixpath.normpath(posixpath.join(d, t)) if not t.startswith("/") else t.lstrip("/")
        return out

    def hyperlinks(self, sheet: str) -> dict[str, str]:
        """하이퍼링크 메뉴(Ctrl+K)로 건 링크: {셀: 대상 경로}. 경로 구분자는 '/'."""
        part = self.sheet_part(sheet)
        d, b = posixpath.split(part)
        rp = posixpath.join(d, "_rels", b + ".rels")
        targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(self._parts[rp])} if rp in self._parts else {}
        out = {}
        for m in re.finditer(r"<hyperlink\s[^>]*>", self._parts[part].decode("utf-8")):
            ref = re.search(r'\sref="([A-Z]+\d+)"', m.group(0))
            rid = re.search(r'\sr:id="([^"]+)"', m.group(0))
            t = targets.get(rid.group(1)) if rid else None
            if ref and t:
                t = unquote(t).replace("\\", "/")
                out[ref.group(1)] = _file_url_path(t)
        return out

    def _load_strings(self) -> list[str]:
        p = "xl/sharedStrings.xml"
        if p not in self._parts:
            return []
        out = []
        for si in ET.fromstring(self._parts[p]).findall("m:si", NS):
            out.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"]) if not _in_phonetic(si, t)))
        return out

    def part_bytes(self, name: str) -> bytes:
        return self._parts[name]

    def sheet_part(self, sheet: str) -> str:
        return self._sheet_parts[sheet]

    # 공개
    def sheet_names(self) -> list[str]:
        return list(self._sheet_parts)

    def defined_names(self) -> dict[str, str]:
        dn = self._wb.find("m:definedNames", NS)
        return {} if dn is None else {d.get("name"): d.text for d in dn if d.get("localSheetId") is None}

    def cells(self, sheet: str) -> dict[str, Cell]:
        if sheet in self._cells_cache:
            return self._cells_cache[sheet]
        root = ET.fromstring(self._parts[self._sheet_parts[sheet]])
        shared: dict[str, tuple[str, str]] = {}
        out: dict[str, Cell] = {}
        for c in root.iter("{%s}c" % NS["m"]):
            ref = c.get("r")
            t = c.get("t")
            s = c.get("s")
            f = c.find("m:f", NS)
            formula = None
            if f is not None:
                if f.text:
                    formula = f.text
                    if f.get("t") == "shared" and f.get("si") is not None:
                        shared[f.get("si")] = (f.text, ref)
                elif f.get("t") == "shared" and f.get("si") in shared:
                    text, master = shared[f.get("si")]
                    (mc, mr), (cc, cr) = split_ref(master), split_ref(ref)
                    formula = translate_formula(text, cr - mr, col_to_idx(cc) - col_to_idx(mc))
            v = c.find("m:v", NS)
            value = None
            if t == "inlineStr":
                is_ = c.find("m:is", NS)
                value = "".join(x.text or "" for x in is_.iter("{%s}t" % NS["m"])) if is_ is not None else ""
            elif v is not None and v.text is not None:
                if t == "s":
                    value = self._strings[int(v.text)]
                elif t in ("str", "e"):
                    value = v.text
                elif t == "b":
                    value = v.text == "1"
                else:
                    value = _num(v.text)
            out[ref] = Cell(ref, value if value != "" else None, formula, int(s) if s else None)
        self._cells_cache[sheet] = out
        return out

    def tables(self) -> dict[str, Table]:
        out = {}
        for sheet, part in self._sheet_parts.items():
            for rid, target in self._rels(part).items():
                if "/tables/" not in target:
                    continue
                t = ET.fromstring(self._parts[target])
                ref = t.get("ref")
                a, b = ref.split(":")
                c1, r1 = split_ref(a)
                c2, r2 = split_ref(b)
                cols = [tc.get("name") for tc in t.find("m:tableColumns", NS)]
                letters = {name: idx_to_col(col_to_idx(c1) + i) for i, name in enumerate(cols)}
                hdr = int(t.get("headerRowCount", "1"))
                tot = int(t.get("totalsRowCount", "0"))
                out[t.get("name")] = Table(t.get("name"), sheet, ref, cols, r1, r1 + hdr, r2 - tot, letters, target, tot)
        return out

    def table_rows(self, name: str) -> list[dict]:
        t = self.tables()[name]
        cells = self.cells(t.sheet)
        rows = []
        for r in range(t.first_row, t.last_row + 1):
            row: dict = {"_row": r, "_formulas": {}}
            for col, letter in t.col_letters.items():
                c = cells.get(f"{letter}{r}")
                row[col] = c.value if c else None
                if c and c.formula is not None:
                    row["_formulas"][col] = c.formula
            rows.append(row)
        return rows

    def is_date_style(self, style: int | None) -> bool:
        if style is None:
            return False
        if self._styles is None:
            self._styles = _parse_styles(self._parts.get("xl/styles.xml", b""))
        fmts, xfs = self._styles
        if style >= len(xfs):
            return False
        fid = xfs[style]
        if 14 <= fid <= 22 or 45 <= fid <= 47 or 27 <= fid <= 36 or 50 <= fid <= 58:
            return True
        code = fmts.get(fid, "")
        code = re.sub(r'"[^"]*"|\[[^\]]*\]', "", code).lower()
        return bool(re.search(r"[yd]", code))


def _in_phonetic(si, t) -> bool:
    for rph in si.findall("m:rPh", NS):
        if any(x is t for x in rph.iter()):
            return True
    return False


def _parse_styles(data: bytes):
    if not data:
        return {}, []
    root = ET.fromstring(data)
    fmts = {}
    nf = root.find("m:numFmts", NS)
    if nf is not None:
        for f in nf:
            fmts[int(f.get("numFmtId"))] = f.get("formatCode", "")
    xfs = [int(x.get("numFmtId", "0")) for x in root.find("m:cellXfs", NS)]
    return fmts, xfs


# ---------- 쓰기 ----------

class LayoutError(Exception):
    """양식 구조 때문에 안전하게 쓸 수 없을 때."""


class LockedError(Exception):
    """엑셀에서 파일이 열려 있을 때."""


def run_cli(main) -> None:
    """스크립트 진입점. 예상 못 한 오류도 traceback 대신 한 줄 안내로 끝낸다(PTP_DEBUG=1 이면 traceback).
    종료코드: 0 성공, 1 오류, 2 엑셀이 열려 있음."""
    try:
        main()
    except (SystemExit, KeyboardInterrupt):
        raise
    except Exception as e:
        if os.environ.get("PTP_DEBUG"):
            raise
        if isinstance(e, LockedError):
            print(e, file=sys.stderr)
            sys.exit(2)
        if isinstance(e, zipfile.BadZipFile):
            msg = "엑셀(.xlsx) 파일이 아니거나 손상된 파일입니다. 엑셀에서 열어 .xlsx로 다시 저장해 주세요"
        elif isinstance(e, FileNotFoundError):
            msg = f"파일을 찾을 수 없습니다: {e.filename or e}"
        elif isinstance(e, (ValueError, LayoutError, RuntimeError)):
            msg = str(e)
        else:
            msg = f"처리하지 못했습니다({type(e).__name__}: {e}). 같은 파일로 PTP_DEBUG=1 을 붙여 다시 실행하면 자세한 위치가 나옵니다"
        print(msg, file=sys.stderr)
        sys.exit(1)


@dataclass
class Formula:
    text: str  # 등호 없이


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


_ROW_RE = r'<row r="%d"(?:\s[^>]*?)?(?:/>|>.*?</row>)'
_CELL_RE = r'<c r="%s"(?:\s[^>]*?)?(?:/>|>.*?</c>)'


def backup(path: Path, now: datetime) -> Path:
    path = Path(path)
    d = path.parent / "백업"
    d.mkdir(exist_ok=True)
    base = f"{path.stem}_{now:%Y%m%d-%H%M}"
    dst, k = d / f"{base}{path.suffix}", 2
    while dst.exists():
        dst, k = d / f"{base}-{k}{path.suffix}", k + 1
    shutil.copy2(path, dst)
    return dst


def _owner_file(path: Path) -> Path:
    return path.parent / f"~${path.name}"  # 엑셀이 파일을 여는 동안 만드는 잠금 파일


def _open_denied(path: Path) -> bool:
    try:
        with open(path, "r+b"):
            return False
    except PermissionError:
        return True


def is_locked(path: Path) -> bool:
    path = Path(path)
    return _owner_file(path).exists() or _open_denied(path)


def locked_message(path: Path) -> str:
    """잠김 안내. 엑셀이 비정상 종료돼 잠금 파일(~$…)만 남은 경우 지우는 방법까지 알려 준다."""
    path = Path(path)
    msg = "엑셀에서 파일을 닫은 뒤 다시 실행하세요"
    owner = _owner_file(path)
    if owner.exists() and not _open_denied(path):
        msg += (f". 엑셀을 이미 닫았다면 같은 폴더에 남은 잠금 파일 '{owner.name}'(숨김 파일일 수 있음)을 "
                "지운 뒤 다시 실행하세요")
    return msg


class Editor:
    def __init__(self, src: Path):
        self.src = Path(src)
        with zipfile.ZipFile(self.src) as z:
            self._infos = {i.filename: i for i in z.infolist()}
            self._order = [i.filename for i in z.infolist()]
            self._parts = {n: z.read(n) for n in self._order}
        self._date_styles: dict[int | None, int] = {}

    # --- 상태 도우미
    def _book(self) -> Book:
        return Book(parts=self._parts)

    def _get(self, n: str) -> str:
        return self._parts[n].decode("utf-8")

    def _put(self, n: str, s: str) -> None:
        if n not in self._parts:
            self._order.append(n)
        self._parts[n] = s.encode("utf-8")

    # --- 셀 XML
    def _ensure_date_style(self, base: int | None) -> int:
        if base in self._date_styles:
            return self._date_styles[base]
        st = self._get("xl/styles.xml")
        fmt_id = None
        for m in re.finditer(r'<numFmt numFmtId="(\d+)" formatCode="([^"]*)"\s*/>', st):
            if m.group(2) in ("yyyy\\-mm\\-dd", "yyyy-mm-dd"):
                fmt_id = int(m.group(1))
        if fmt_id is None:
            ids = [int(x) for x in re.findall(r'<numFmt numFmtId="(\d+)"', st)]
            fmt_id = max(ids + [175]) + 1
            nf = f'<numFmt numFmtId="{fmt_id}" formatCode="yyyy\\-mm\\-dd"/>'
            st = re.sub(r"<numFmts\b[^>]*/>", '<numFmts count="0"></numFmts>', st, count=1)  # 빈 목록도 넣을 수 있게
            if "<numFmts" in st:
                st = re.sub(r'<numFmts count="(\d+)">', lambda m: f'<numFmts count="{int(m.group(1)) + 1}">', st, count=1)
                st = st.replace("</numFmts>", nf + "</numFmts>", 1)
            else:
                st = re.sub(r"(<styleSheet[^>]*>)", r'\1<numFmts count="1">' + nf + "</numFmts>", st, count=1)
        self._put("xl/styles.xml", st)
        idx = self._add_xf(base, fmt_id)
        self._date_styles[base] = idx
        return idx

    def _add_xf(self, base: int | None, fmt_id: int) -> int:
        """base 셀 서식을 본떠 숫자 서식만 fmt_id 로 바꾼 서식을 하나 더한다."""
        st = self._get("xl/styles.xml")
        m = re.search(r"<cellXfs count=\"(\d+)\">(.*?)</cellXfs>", st, re.S)
        xfs = re.findall(r"<xf\b[^>]*?(?:/>|>.*?</xf>)", m.group(2), re.S)
        src = xfs[base] if base is not None and base < len(xfs) else xfs[0]
        new = re.sub(r'numFmtId="\d+"', f'numFmtId="{fmt_id}"', src, count=1)
        if "numFmtId=" not in new:
            new = new.replace("<xf ", f'<xf numFmtId="{fmt_id}" ', 1)
        new = new.replace(' applyNumberFormat="0"', "")
        if "applyNumberFormat" not in new:
            new = new.replace("<xf ", '<xf applyNumberFormat="1" ', 1)
        idx = len(xfs)
        st = st[: m.start()] + f'<cellXfs count="{idx + 1}">' + m.group(2) + new + "</cellXfs>" + st[m.end():]
        self._put("xl/styles.xml", st)
        return idx

    def _cell_xml(self, ref: str, style: int | None, value, book: Book) -> str:
        if isinstance(value, datetime):
            value = value.date()
        if isinstance(value, date):
            if not book.is_date_style(style):
                style = self._ensure_date_style(style)
                book._styles = None
            value = date_to_serial(value, book.date1904)
        s = f' s="{style}"' if style is not None else ""
        if value is None:
            return f'<c r="{ref}"{s}/>'
        if isinstance(value, Formula):
            return f'<c r="{ref}"{s}><f>{_esc(value.text)}</f></c>'
        if isinstance(value, bool):
            return f'<c r="{ref}"{s} t="b"><v>{int(value)}</v></c>'
        if isinstance(value, (int, float)):
            return f'<c r="{ref}"{s}><v>{value}</v></c>'
        text = str(value)
        return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{_esc(text)}</t></is></c>'

    @staticmethod
    def _style_of(cellxml: str | None) -> int | None:
        if not cellxml:
            return None
        m = re.search(r'\ss="(\d+)"', cellxml.split(">", 1)[0])
        return int(m.group(1)) if m else None

    def _put_in_row(self, rowxml: str, ref: str, value, book: Book) -> str:
        m = re.search(_CELL_RE % ref, rowxml, re.S)
        if m:
            return rowxml[: m.start()] + self._cell_xml(ref, self._style_of(m.group(0)), value, book) + rowxml[m.end():]
        col = col_to_idx(split_ref(ref)[0])
        if rowxml.endswith("/>"):
            rowxml = rowxml[:-2] + "></row>"
        pos = rowxml.index("</row>")
        for cm in re.finditer(r'<c r="([A-Z]+)\d+"', rowxml):
            if col_to_idx(cm.group(1)) > col:
                pos = cm.start()
                break
        return rowxml[:pos] + self._cell_xml(ref, None, value, book) + rowxml[pos:]

    @staticmethod
    def _strip_cached(rowxml: str, refs=None) -> str:
        """수식 캐시(<v>)를 지운다. refs가 있으면 그 셀을 참조하는 수식만(다른 수식 값은 읽을 수 있게 둔다)."""
        if refs:
            pats = []
            for ref in refs:
                c, r = split_ref(ref)
                pats.append(rf"(?<![A-Z$])\$?{c}\$?{r}(?!\d)|(?<![A-Z$])\$?{c}:\$?{c}(?![A-Z])")
            hit = re.compile("|".join(pats))

            def one(m: re.Match) -> str:
                f = re.search(r"<f[^>]*>(.*?)</f>", m.group(0), re.S)
                return Editor._strip_cached(m.group(0)) if f and hit.search(f.group(1)) else m.group(0)
            return re.sub(r"<c [^>]*(?<!/)>(?:(?!</c>).)*?<f[^>]*>.*?</f>.*?</c>", one, rowxml, flags=re.S)
        rowxml = re.sub(r'(<c [^>]*?) t="(?:str|e|b)"([^>]*>(?:<f[^>]*/>|<f[^>]*>.*?</f>))<v>.*?</v>', r"\1\2", rowxml)
        rowxml = re.sub(r"(<f[^>]*/>|<f[^>]*>.*?</f>)(?:<v>.*?</v>|<v/>)", r"\1", rowxml)
        return rowxml

    def _replace_row(self, xml: str, r: int, rowxml: str) -> str:
        m = re.search(_ROW_RE % r, xml, re.S)
        if m:
            return xml[: m.start()] + rowxml + xml[m.end():]
        sd_open = re.search(r"<sheetData\s*/>", xml)
        if sd_open:
            return xml[: sd_open.start()] + "<sheetData>" + rowxml + "</sheetData>" + xml[sd_open.end():]
        pos = xml.index("</sheetData>")
        for rm in re.finditer(r'<row r="(\d+)"', xml):
            if int(rm.group(1)) > r:
                pos = rm.start()
                break
        return xml[:pos] + rowxml + xml[pos:]

    @staticmethod
    def _row_xml(xml: str, r: int) -> str | None:
        m = re.search(_ROW_RE % r, xml, re.S)
        return m.group(0) if m else None

    @staticmethod
    def _unshare(xml: str, refs) -> str:
        """refs 가운데 공유 수식(shared formula)의 기준 칸이 있으면, 그 묶음의 다른 칸을 각자 수식으로 풀어 둔다.
        기준 칸을 덮어써도 나머지 칸의 수식이 사라지지 않게."""
        for ref in refs:
            m = re.search(_CELL_RE % ref, xml, re.S)
            fm = re.search(r'<f\b([^>]*)>(.*?)</f>', m.group(0), re.S) if m else None
            if not fm or 't="shared"' not in fm.group(1):
                continue
            si = re.search(r'\ssi="(\d+)"', fm.group(1))
            if not si:
                continue
            text, (mc, mr) = unescape(fm.group(2)), split_ref(ref)
            pat = re.compile(r'<f\b[^>]*\bt="shared"[^>]*\bsi="%s"[^>]*?(?:/>|>.*?</f>)|'
                             r'<f\b[^>]*\bsi="%s"[^>]*\bt="shared"[^>]*?(?:/>|>.*?</f>)' % (si.group(1), si.group(1)), re.S)

            def one(cm: re.Match) -> str:
                cc, cr = split_ref(cm.group(1))
                f = translate_formula(text, cr - mr, col_to_idx(cc) - col_to_idx(mc))
                return pat.sub(lambda _: f"<f>{_esc(f)}</f>", cm.group(0))
            xml = re.sub(r'<c r="([A-Z]+\d+)"(?:\s[^>]*?)?(?:/>|>.*?</c>)',
                         lambda cm: one(cm) if pat.search(cm.group(0)) else cm.group(0), xml, flags=re.S)
        return xml

    # --- 공개
    def set_cells(self, sheet: str, values: dict) -> None:
        book = self._book()
        part = book.sheet_part(sheet)
        xml = self._unshare(self._get(part), values)
        by_row: dict[int, list] = {}
        for ref, v in values.items():
            by_row.setdefault(split_ref(ref)[1], []).append((ref, v))
        for r, items in by_row.items():
            rowxml = self._row_xml(xml, r) or f'<row r="{r}"></row>'
            for ref, v in sorted(items, key=lambda x: col_to_idx(split_ref(x[0])[0])):
                rowxml = self._put_in_row(rowxml, ref, v, book)
            xml = self._replace_row(xml, r, self._strip_cached(rowxml, [ref for ref, _ in items]))
        self._put(part, self._fix_dimension(xml))

    def drop_hyperlinks(self, sheet: str, refs) -> None:
        """셀에 걸린 하이퍼링크(Ctrl+K)를 지운다. HYPERLINK 수식으로 바꿀 때 옛 링크가 이기지 않도록."""
        part = self._book().sheet_part(sheet)
        xml = self._get(part)
        for ref in refs:
            xml = re.sub(r'<hyperlink\s[^>]*ref="%s"[^>]*/>' % ref, "", xml)
        xml = re.sub(r"<hyperlinks>\s*</hyperlinks>|<hyperlinks/>", "", xml)
        self._put(part, xml)

    def append_table_rows(self, table: str, rows: list[dict]) -> list[int]:
        book = self._book()
        t = book.tables()[table]
        existing = book.table_rows(table)
        formula_cols = {c for row in existing for c in row["_formulas"]}
        write_cols = {c for data in rows for c in data} & set(t.columns)
        # 차 있는 행: 새로 쓸 칸 또는 자동 수식 열(모든 행에 수식, 예: 연번·비목)이 아닌 칸에 값·수식이 있거나
        # 칸에 하이퍼링크(Ctrl+K)가 걸린 행. 비고(증빙 링크)는 나중에 쓰이므로 write_cols 에 없어도 본다
        auto = {c for c in t.columns if existing and all(c in row["_formulas"] for row in existing)} - write_cols
        letters = {t.col_letters[c] for c in t.columns}
        linked = {int(r) for col, r in re.findall(r'<hyperlink\s[^>]*?ref="([A-Z]+)(\d+)"', self._get(book.sheet_part(t.sheet)))
                  if col in letters}
        used = [i for i, row in enumerate(existing)
                if row["_row"] in linked
                or any(row[c] not in (None, "") or c in row["_formulas"] for c in set(t.columns) - auto)]
        free = [row["_row"] for row in existing[(used[-1] + 1 if used else 0):]]
        targets = free[: len(rows)]
        extra = len(rows) - len(targets)
        part = book.sheet_part(t.sheet)
        xml = self._get(part)
        cells = book.cells(t.sheet)
        c_lo, c_hi = col_to_idx(t.col_letters[t.columns[0]]), col_to_idx(t.col_letters[t.columns[-1]])
        if extra and t.totals:
            raise LayoutError(f"'{table}' 표에 요약 행이 있어 늘릴 수 없습니다. 엑셀 [표 디자인] → '요약 행'을 끈 뒤 다시 실행하세요")
        if extra:
            for ref, c in cells.items():
                col, r = split_ref(ref)
                if r > t.last_row and c_lo <= col_to_idx(col) <= c_hi and (c.value not in (None, "") or c.formula):
                    raise LayoutError(f"{t.sheet} 시트 {ref}에 값이 있어 '{table}' 표를 아래로 늘릴 수 없습니다")
            tmpl = self._row_xml(xml, t.last_row)
            for k in range(1, extra + 1):
                r = t.last_row + k
                new = re.sub(r'^<row r="\d+"', f'<row r="{r}"', tmpl)
                new = re.sub(r'(<c r="[A-Z]+)\d+"', lambda m: f'{m.group(1)}{r}"', new)
                for col, letter in t.col_letters.items():
                    ref = f"{letter}{r}"
                    src = cells.get(f"{letter}{t.last_row}")
                    if col in formula_cols and src and src.formula is not None:
                        f = translate_formula(src.formula, k)
                        cm = re.search(_CELL_RE % ref, new, re.S)
                        style = self._style_of(cm.group(0)) if cm else None
                        cx = f'<c r="{ref}"' + (f' s="{style}"' if style is not None else "") + f"><f>{_esc(f)}</f></c>"
                        new = new[: cm.start()] + cx + new[cm.end():] if cm else self._put_in_row(new, ref, Formula(f), book)
                    else:
                        new = self._put_in_row(new, ref, None, book)
                xml = self._replace_row(xml, r, _merge_beside(new, self._row_xml(xml, r), c_lo, c_hi))
                targets.append(r)
            new_last = t.last_row + extra
            self._extend_ranges(t, new_last)
            xml = self._extend_sqrefs(xml, t, new_last)
        xml = self._unshare(xml, [f"{t.col_letters[c]}{r}" for r, data in zip(targets, rows) for c in data
                                  if c in t.col_letters])
        for r, data in zip(targets, rows):
            rowxml = self._row_xml(xml, r) or f'<row r="{r}"></row>'
            for col, v in data.items():
                if col not in t.col_letters:
                    raise KeyError(f"'{table}' 표에 '{col}' 열이 없습니다")
                rowxml = self._put_in_row(rowxml, f"{t.col_letters[col]}{r}", v, book)
            xml = self._replace_row(xml, r, self._strip_cached(rowxml))
        self._put(part, self._fix_dimension(xml))
        return targets

    def _extend_ranges(self, t: Table, new_last: int) -> None:
        x = self._get(t.part)
        a = t.ref.split(":")[0]
        end_col = split_ref(t.ref.split(":")[1])[0]
        new_ref = f"{a}:{end_col}{new_last}"
        x = x.replace(f'ref="{t.ref}"', f'ref="{new_ref}"')
        self._put(t.part, x)

    @staticmethod
    def _extend_sqrefs(xml: str, t: Table, new_last: int) -> str:
        c_lo, c_hi = col_to_idx(split_ref(t.ref.split(":")[0])[0]), col_to_idx(split_ref(t.ref.split(":")[1])[0])

        def fix_range(rng: str) -> str:
            m = re.fullmatch(r"([A-Z]+)(\d+):([A-Z]+)(\d+)", rng)
            if m and int(m.group(4)) == t.last_row and int(m.group(2)) <= t.first_row + 1 \
                    and c_lo <= col_to_idx(m.group(1)) and col_to_idx(m.group(3)) <= c_hi:
                return f"{m.group(1)}{m.group(2)}:{m.group(3)}{new_last}"
            return rng

        fix = lambda s: " ".join(fix_range(x) for x in s.split(" "))
        xml = re.sub(r'sqref="([^"]*)"', lambda m: f'sqref="{fix(m.group(1))}"', xml)
        return re.sub(r"<xm:sqref>([^<]*)</xm:sqref>", lambda m: f"<xm:sqref>{fix(m.group(1))}</xm:sqref>", xml)

    @staticmethod
    def _fix_dimension(xml: str) -> str:
        refs = re.findall(r'<c r="([A-Z]+)(\d+)"', xml)
        if not refs:
            return xml
        rows = [int(r) for _, r in refs]
        cols = [col_to_idx(c) for c, _ in refs]
        dim = f"{idx_to_col(min(cols))}{min(rows)}:{idx_to_col(max(cols))}{max(rows)}"
        if "<dimension " in xml:
            return re.sub(r'<dimension ref="[^"]*"/>', f'<dimension ref="{dim}"/>', xml, count=1)
        return xml

    def put_value_sheet(self, name: str, rows: list[list], money_cols: tuple[int, ...] = (),
                        pct_cols: tuple[int, ...] = ()) -> None:
        """값만 있는 시트. money_cols(1부터 센 열)의 숫자는 천 단위 쉼표(#,##0), pct_cols 는 백분율(0.00%)."""
        money = self._add_xf(None, 3) if money_cols else None
        pct = self._add_xf(None, 10) if pct_cols else None
        book = self._book()
        body = []

        def style(j, v):
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                return None
            return money if j in money_cols else pct if j in pct_cols else None

        for i, row in enumerate(rows, 1):
            cells = "".join(self._cell_xml(f"{idx_to_col(j)}{i}", style(j, v), v, book)
                            for j, v in enumerate(row, 1) if v not in (None, ""))
            body.append(f'<row r="{i}">{cells}</row>')
        width = max((len(r) for r in rows), default=1)
        xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
               f'<worksheet xmlns="{NS["m"]}" xmlns:r="{NS["r"]}">'
               f'<sheetViews><sheetView workbookViewId="0"/></sheetViews>'
               f'<cols><col min="1" max="{width}" width="16" customWidth="1"/></cols>'
               f'<sheetData>{"".join(body)}</sheetData></worksheet>')
        if name in book.sheet_names():
            part = book.sheet_part(name)
            rels = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
            if rels in self._parts:
                del self._parts[rels]
                self._order.remove(rels)
            self._put(part, xml)
            return
        self.add_sheet(name, xml)

    def add_sheet(self, name: str, xml: str, first: bool = False) -> str:
        """새 시트 부분을 더하고 통합문서에 등록한다. first=True 면 맨 앞(인쇄 범위 등 localSheetId 를 하나씩 민다)."""
        k = 1
        while f"xl/worksheets/sheet{k}.xml" in self._parts:
            k += 1
        part = f"xl/worksheets/sheet{k}.xml"
        self._put(part, xml)
        rels = self._get("xl/_rels/workbook.xml.rels")
        rid = 1 + max(int(x) for x in re.findall(r'Id="rId(\d+)"', rels))
        rels = rels.replace("</Relationships>",
                            f'<Relationship Id="rId{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                            f'relationships/worksheet" Target="worksheets/sheet{k}.xml"/></Relationships>')
        self._put("xl/_rels/workbook.xml.rels", rels)
        wb = self._get("xl/workbook.xml")
        sid = 1 + max(int(x) for x in re.findall(r'sheetId="(\d+)"', wb))
        tag = f'<sheet name="{_esc(name)}" sheetId="{sid}" r:id="rId{rid}"/>'
        if first:
            wb = wb.replace("<sheets>", "<sheets>" + tag, 1)
            wb = re.sub(r'localSheetId="(\d+)"', lambda m: f'localSheetId="{int(m.group(1)) + 1}"', wb)
        else:
            wb = wb.replace("</sheets>", tag + "</sheets>")
        self._put("xl/workbook.xml", wb)
        ct = self._get("[Content_Types].xml")
        ct = ct.replace("</Types>", f'<Override PartName="/{part}" ContentType="application/vnd.openxmlformats-'
                                    f'officedocument.spreadsheetml.worksheet+xml"/></Types>')
        self._put("[Content_Types].xml", ct)
        return part

    def save(self, dst: Path) -> None:
        wb = self._get("xl/workbook.xml")
        if "fullCalcOnLoad" not in wb:
            if "<calcPr" in wb:
                wb = re.sub(r"<calcPr\b", '<calcPr fullCalcOnLoad="1"', wb, count=1)
            else:
                wb = wb.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
                wb = re.sub(r'(<calcPr fullCalcOnLoad="1"/>)(</workbook>)', r"\1\2", wb)
            self._put("xl/workbook.xml", wb)
        if "xl/calcChain.xml" in self._parts:
            del self._parts["xl/calcChain.xml"]
            self._order.remove("xl/calcChain.xml")
            self._put("xl/_rels/workbook.xml.rels",
                      re.sub(r"<Relationship [^>]*calcChain[^>]*/>", "", self._get("xl/_rels/workbook.xml.rels")))
            self._put("[Content_Types].xml",
                      re.sub(r'<Override PartName="/xl/calcChain.xml"[^>]*/>', "", self._get("[Content_Types].xml")))
        dst = Path(dst)
        tmp = dst.with_name(dst.name + ".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for n in self._order:
                info = self._infos.get(n)
                if info is not None:
                    zi = zipfile.ZipInfo(n, date_time=info.date_time)
                    zi.compress_type = info.compress_type
                    zi.external_attr = info.external_attr
                    z.writestr(zi, self._parts[n])
                else:
                    z.writestr(n, self._parts[n])
        tmp.replace(dst)
