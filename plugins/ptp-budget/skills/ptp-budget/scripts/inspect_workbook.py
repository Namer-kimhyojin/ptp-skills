#!/usr/bin/env python3
"""사업비 엑셀 양식 인식 → JSON.

  python inspect_workbook.py 사업비.xlsx [--map map.json] [--summary]

찾는 것
  - 비목표(관항목): 열에 세세목·비목·세목이 있는 표
  - 집행내역(원장): 열에 세세목·금액이 있는 표
  - 집행현황: 표 밖에 '세세목' 머리글과 다음 줄 '예산액'이 있는 시트
  - 사업기간: '사업기간 : 2026. 1. 1. ~ 2026. 12. 31.' 형식 문구
  - 수식 오류: VLOOKUP 근사 일치, #REF!, 합계·소계 숫자 고정, 소계 이름 불일치
머리글 이름이 다른 양식은 엑셀 옆 <파일명>.map.json 에 {"표준 이름": "양식의 이름"}을 둔다
(--map 으로 다른 파일을 줄 수도 있다). 등록·정리·분석 명령도 같은 파일을 읽는다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from budget_model import LEDGER_ALIASES, LEDGER_KEYS, BudgetLine, Layout, build_categories  # noqa: E402
from xlsx_io import Book, col_to_idx, idx_to_col, serial_to_date, split_ref, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PERIOD = re.compile(r"사업기간\s*:\s*(\d{4})\.\s*(\d+)\.\s*(\d+)\.?\s*~\s*(\d{4})\.\s*(\d+)\.\s*(\d+)")
DATE_KEYS = ("거래일", "전표제출", "결재일")


def _int(v) -> int:
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def inspect(path: Path, mapping: dict | None = None) -> dict:
    path = Path(path)
    if mapping is None:  # 엑셀 옆 <파일명>.map.json 이 있으면 모든 명령이 그 대응표를 쓴다
        mp = path.with_name(path.stem + ".map.json")
        mapping = json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else {}
    name = lambda k: mapping.get(k, k)  # 표준 이름 → 양식 이름
    book = Book(path)
    tables = book.tables()

    cat_t = next((t for t in tables.values() if {name("세세목"), name("비목"), name("세목")} <= set(t.columns)
                  and name("금액") not in t.columns), None)
    led_t = next((t for t in tables.values() if {name("세세목"), name("금액")} <= set(t.columns)), None)
    if not cat_t or not led_t:
        raise SystemExit("비목표(세세목·비목·세목 열) 또는 집행내역 표(세세목·금액 열)를 찾지 못했습니다. 엑셀 옆 <파일명>.map.json 에 열 이름 대응을 적어 주세요(references/workbook-format.md).")
    std = lambda rows: [{k: r.get(name(k)) for k in ("세세목", "세목", "비목")} for r in rows]
    categories = build_categories(std(book.table_rows(cat_t.name)))
    known = {c.세세목 for c in categories}

    # 집행현황 시트
    status_sheet, cols, hdr = None, {}, None
    in_table = {(t.sheet, r) for t in tables.values() for r in range(t.header_row, t.last_row + 1)}
    for sheet in book.sheet_names():
        cells = book.cells(sheet)
        for ref, c in cells.items():
            if c.value != name("세세목"):
                continue
            col, r = split_ref(ref)
            if (sheet, r) in in_table:
                continue
            below = {k: v.value for k, v in cells.items() if split_ref(k)[1] == r + 1}
            if name("예산액") not in below.values():
                continue
            status_sheet, hdr = sheet, r
            cols["세세목"] = col
            top = {split_ref(k)[0]: v.value for k, v in cells.items() if split_ref(k)[1] == r and v.value}

            def group(letter: str) -> str:
                i = col_to_idx(letter)
                while i >= 1:
                    if idx_to_col(i) in top:
                        return str(top[idx_to_col(i)])
                    i -= 1
                return ""
            for k, v in sorted(below.items(), key=lambda kv: col_to_idx(split_ref(kv[0])[0])):
                letter = split_ref(k)[0]
                if v == name("예산액"):
                    key = "변경예산액" if "변경" in group(letter) else "예산액"
                    cols.setdefault(key, letter)
                elif v == name("집행예정"):
                    cols.setdefault("집행예정", letter)
            for letter, v in top.items():
                if v == name("재단계정"):
                    cols.setdefault("계정", letter)
            break
        if status_sheet:
            break
    if not status_sheet or "예산액" not in cols:
        raise SystemExit("집행현황 시트(세세목·예산액 머리글)를 찾지 못했습니다. 엑셀 옆 <파일명>.map.json 에 열 이름 대응을 적어 주세요(references/workbook-format.md).")

    scells = book.cells(status_sheet)
    lines = []
    max_row = max(split_ref(k)[1] for k in scells)
    for r in range(hdr + 2, max_row + 1):
        c = scells.get(f'{cols["세세목"]}{r}')
        if not c or c.value not in known:
            continue
        g = lambda key: scells.get(f"{cols[key]}{r}") if key in cols else None
        chg = g("변경예산액")
        lines.append(BudgetLine(
            세세목=c.value,
            계정=str(g("계정").value) if g("계정") and g("계정").value else "",
            예산=_int(g("예산액").value if g("예산액") else 0),
            집행예정=_int(g("집행예정").value if g("집행예정") else 0),
            변경예산=_int(chg.value) if chg and isinstance(chg.value, (int, float)) else None,
            row=r,
        ))

    title, period = "", None
    for sheet in book.sheet_names():
        for c in book.cells(sheet).values():
            if not isinstance(c.value, str):
                continue
            m = PERIOD.search(c.value)
            if m and not period:
                y1, m1, d1, y2, m2, d2 = map(int, m.groups())
                period = (date(y1, m1, d1), date(y2, m2, d2))
            if not title and sheet == status_sheet and c.value.strip().startswith("■"):
                title = c.value.strip().lstrip("■").strip()
    if not title:
        a1 = scells.get("A1")
        title = str(a1.value).strip() if a1 and a1.value else path.stem

    ledger_cols = {}
    for k in LEDGER_KEYS:
        found = [n for n in (name(k),) + (() if k in mapping else LEDGER_ALIASES.get(k, ())) if n in led_t.columns]
        if found:
            ledger_cols[k] = found[0]
    layout = Layout(title, period, categories, lines, led_t.name, status_sheet, cols, ledger_cols)

    ledger_rows = []
    links = book.hyperlinks(led_t.sheet) if "비고" in ledger_cols else {}
    link_col = led_t.col_letters.get(ledger_cols.get("비고"))
    for row in book.table_rows(led_t.name):
        out = {"_row": row["_row"], "_formulas": {k: row["_formulas"][v] for k, v in ledger_cols.items() if v in row["_formulas"]}}
        if link_col and f"{link_col}{row['_row']}" in links:
            out["_hyperlink"] = links[f"{link_col}{row['_row']}"]
        for k, v in ledger_cols.items():
            val = row.get(v)
            if k in DATE_KEYS and isinstance(val, (int, float)) and 1 <= val <= 80000:
                val = serial_to_date(val, book.date1904).isoformat()  # 그 밖의 숫자(예: 20260312)는 그대로 두고 점검에서 알린다
            out[k] = val
        if out.get("연번") is None and ("연번" in out["_formulas"] or "연번" not in ledger_cols):  # 연번 열이 없으면 표 안 순번
            out["연번"] = row["_row"] - led_t.header_row
        cat = layout.category(out.get("세세목")) if out.get("세세목") else None
        if cat:  # 수식 캐시가 없어도 비목·세목을 채운다
            out["비목"], out["세목"] = cat.비목, cat.세목
        ledger_rows.append(out)

    return {"layout": layout.to_dict(), "ledger_rows": ledger_rows,
            "formula_issues": find_formula_issues(book, layout)}


# ---------- 수식 오류 ----------

def _vlookup_args(f: str) -> list[int]:
    """수식 안 VLOOKUP마다 최상위 인수 개수."""
    out = []
    for m in re.finditer(r"VLOOKUP\(", f):
        depth, n, i, q = 1, 1, m.end(), False
        while i < len(f) and depth:
            ch = f[i]
            if ch == '"':
                q = not q
            elif not q:
                if ch in "([":
                    depth += 1
                elif ch in ")]":
                    depth -= 1
                elif ch == "," and depth == 1:
                    n += 1
            i += 1
        out.append(n)
    return out


_TOTAL_LABEL = re.compile(r".{0,20}?(?:합\s*계|소\s*계)(?:\s*\(.*\))?")  # 예: 합계, 총 합계, 인건비 소계, 합계(A+B)


def find_formula_issues(book: Book, layout: Layout) -> list[dict]:
    issues, seen = [], set()
    tables = book.tables()

    def add(sheet, cell, kind, detail):
        key = (sheet, re.sub(r"\d+", "", cell), kind) if kind == "vlookup_approx" else (sheet, cell, kind)
        if key not in seen:
            seen.add(key)
            issues.append({"sheet": sheet, "cell": cell, "kind": kind, "detail": detail})

    for sheet in book.sheet_names():
        cells = book.cells(sheet)
        for ref, c in sorted(cells.items(), key=lambda kv: (split_ref(kv[0])[1], col_to_idx(split_ref(kv[0])[0]))):
            f = c.formula or ""
            if any(n == 3 for n in _vlookup_args(f)):
                add(sheet, ref, "vlookup_approx", "VLOOKUP에 FALSE(정확히 일치)가 없어 엉뚱한 값을 찾을 수 있음")
            if "#REF!" in f:  # 원인 수식만(연쇄된 오류값은 빼고)
                add(sheet, ref, "ref_error", "참조가 끊긴 수식(#REF!)")
        xml = book.part_bytes(book.sheet_part(sheet)).decode("utf-8")
        for m in re.finditer(r"<x14:dataValidation\b.*?<xm:f>([^<]*#REF![^<]*)</xm:f>.*?<xm:sqref>([^<]*)</xm:sqref>", xml, re.S):
            add(sheet, m.group(2), "ref_error", f"데이터 유효성 목록 참조가 끊김({m.group(1)})")

        # 합계·소계 행의 숫자 고정. 칸 하나가 통째로 'OO 합계'·'소계' 같은 이름표인 행만 본다
        # (내용에 '합계'가 든 집행 행을 합계 행으로 오인하지 않게, 표 데이터 행은 빼고)
        in_table = {r for t in tables.values() if t.sheet == sheet for r in range(t.first_row, t.last_row + 1)}
        rows: dict[int, dict] = {}
        for ref, c in cells.items():
            col, r = split_ref(ref)
            rows.setdefault(r, {})[col] = c
        for r, rc in sorted(rows.items()):
            if r in in_table or not any(isinstance(c.value, str) and _TOTAL_LABEL.fullmatch(c.value.strip())
                                        for c in rc.values()):
                continue
            has_f = any(c.formula for c in rc.values())
            for col, c in sorted(rc.items(), key=lambda kv: col_to_idx(kv[0])):
                if has_f and not c.formula and isinstance(c.value, (int, float)) and not isinstance(c.value, bool):
                    add(sheet, f"{col}{r}", "hardcoded_total", f"합계·소계 칸에 수식 대신 숫자({c.value:,})가 들어 있음")

    # 소계 이름 불일치 (집행현황)
    cells = book.cells(layout.status_sheet)
    by_row = {l.row: l for l in layout.lines}
    group: list[str] = []
    for r in range(min(by_row, default=0), max(by_row, default=0) + 2):
        if r in by_row:
            cat = layout.category(by_row[r].세세목)
            if cat:
                group.append(cat.비목)
            continue
        for ref, c in cells.items():
            if split_ref(ref)[1] == r and isinstance(c.value, str) and c.value.strip().endswith("소계"):
                name = c.value.strip()[:-2].strip()
                if group and name not in group:
                    add(layout.status_sheet, ref, "label_mismatch", f"'{c.value}' 아래 비목은 {sorted(set(group))[0]}")
                group = []
    return issues


def summary(r: dict) -> str:
    L = r["layout"]
    p = L["period"]
    issues = r["formula_issues"]
    used = [x for x in r["ledger_rows"] if x.get("세세목")]
    return "\n".join([
        f"사업: {L['title']}" + (f" ({p[0]} ~ {p[1]})" if p else " (사업기간 문구 없음)"),
        f"예산: 세세목 {len(L['lines'])}개, 합계 {sum(x['예산'] for x in L['lines']):,}원",
        f"집행내역: {len(used)}건 등록, 빈 줄 {len(r['ledger_rows']) - len(used)}개",
        "변경(안): " + ("있음" if any(x["변경예산"] is not None for x in L["lines"]) else "없음"),
        "양식 오류: " + (", ".join(f"{i['sheet']}!{i['cell']} {i['detail']}" for i in issues) if issues else "없음"),
    ])


def main() -> None:
    ap = argparse.ArgumentParser(description="사업비 엑셀 양식 인식")
    ap.add_argument("xlsx")
    ap.add_argument("--map", help="열 이름 대응 JSON 파일")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    mapping = json.loads(Path(a.map).read_text(encoding="utf-8")) if a.map else None
    r = inspect(Path(a.xlsx), mapping)
    print(summary(r) if a.summary else json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    run_cli(main)
