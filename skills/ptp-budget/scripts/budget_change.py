#!/usr/bin/env python3
"""예산변경: 차수별 이력(요청·승인·반려)을 남기고, 승인되면 집행현황 예산액을 실제로 바꾼다.

  python budget_change.py request 사업비.xlsx [changes.json] [--사유 "행사 축소"] [--요청일 2026-12-08]
      changes.json = {"세세목": 변경 후 금액 | null}. 파일을 안 주면 지금 '예산변경(안)' 열에 적힌 값을 기록
  python budget_change.py approve 사업비.xlsx --승인일 2026-12-20 [--문서 "OO과-123"] [--재원 funds.json]
      funds.json = {"국비": 65000000, "시비": 40000000} (총액이 바뀌고 재원이 2가지 이상일 때)
  python budget_change.py reject 사업비.xlsx [--사유 "전담기관 반려"]
  python budget_change.py history 사업비.xlsx

이력은 같은 통합문서의 '예산변경이력' 시트. 0차(당초)는 처음 요청할 때 한 번 남긴다.
승인 = 예산액 칸을 변경 후 금액으로 + 예산변경(안) 칸 비움(소계·잔액·집행률·대시보드는 수식이라 따라 바뀜).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from init_workbook import _money  # noqa: E402
from inspect_workbook import inspect  # noqa: E402
from xlsx_io import Book, Editor, LayoutError, LockedError, backup, is_locked, locked_message, run_cli, split_ref  # noqa: E402

SHEET = "예산변경이력"
HEAD = ["차수", "상태", "요청일", "승인일", "문서번호", "사유", "비목", "세세목", "변경 전", "변경 후", "증감"]
MONEY = (9, 10, 11)
FUND_TEXT = re.compile(r"\(((?:[^()]|\([^()]*\))+)\)\s*([\d,.]+)\s*(백만원|천원|원)")  # (국비(산업부)) 처럼 괄호 한 겹까지
UNIT = {"백만원": 1_000_000, "천원": 1_000, "원": 1}


def history(xlsx: Path) -> list[dict]:
    """이력 시트의 줄(머리글 이름 → 값). 시트가 없으면 []."""
    book = Book(xlsx)
    if SHEET not in book.sheet_names():
        return []
    cells = book.cells(SHEET)
    by_row: dict[int, dict] = {}
    for ref, c in cells.items():
        col, r = split_ref(ref)
        if r == 1:
            continue
        i = ord(col) - 64
        if 1 <= i <= len(HEAD):
            by_row.setdefault(r, {})[HEAD[i - 1]] = c.value
    out = []
    for r in sorted(by_row):
        d = {k: by_row[r].get(k) for k in HEAD}
        d["차수"] = int(d["차수"]) if isinstance(d["차수"], (int, float)) else d["차수"]
        out.append(d)
    return out


def _rows(hist: list[dict]) -> list[list]:
    return [HEAD] + [[h.get(k) for k in HEAD] for h in hist]


def _iso(v, what: str) -> str:
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError:
        raise ValueError(f"{what}은(는) YYYY-MM-DD ({v!r})") from None


def _won(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) and v >= 0


def _pending(hist: list[dict]) -> int | None:
    req = [h["차수"] for h in hist if h["상태"] == "요청"]
    return max(req) if req else None


def _open(xlsx: Path) -> dict:
    xlsx = Path(xlsx)
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    r = inspect(xlsx)
    L = r["layout"]
    if "변경예산액" not in L["status_cols"]:
        raise LayoutError("집행현황에 예산변경(안) 열이 없습니다")
    return L


def _cats(L: dict) -> dict:
    return {c["세세목"]: c["비목"] for c in L["categories"]}


def _column(xlsx: Path, L: dict, skip=()) -> dict:
    """예산변경(안) 열의 원래 값 {세세목: 원 | None}. 손으로 적은 음수·소수·글자는 거절(inspect 는 소수를 잘라 읽음)."""
    cells = Book(xlsx).cells(L["status_sheet"])
    col = L["status_cols"]["변경예산액"]
    out, bad = {}, []
    for x in L["lines"]:
        c = cells.get(f"{col}{x['row']}")
        v = c.value if c else None
        if x["세세목"] in skip:
            continue
        if v is not None and not _won(v):
            bad.append(f"{x['세세목']}({v!r})")
        out[x["세세목"]] = None if v is None or not _won(v) else int(v)
    if bad:
        raise ValueError("예산변경(안) 칸은 0 이상의 원 단위 정수: " + ", ".join(bad))
    return out


def _save(xlsx: Path, now: datetime, cells: dict, sheet: str, hist: list[dict]) -> str:
    bak = backup(xlsx, now)
    e = Editor(xlsx)
    if cells:
        e.set_cells(sheet, cells)
    e.put_value_sheet(SHEET, _rows(hist), money_cols=MONEY)
    e.save(xlsx)
    return str(bak)


def request(xlsx: Path, changes: dict | None, now: datetime, 사유: str = "", 요청일: str | None = None) -> dict:
    """변경 요청 기록: changes 를 '예산변경(안)' 열에 쓰고(None 은 칸 비움), 열 전체를 n차 '요청' 줄로 남긴다.
    승인 전 다시 부르면 같은 차수를 바꿔 쓴다."""
    xlsx = Path(xlsx)
    L = _open(xlsx)
    lines = L["lines"]
    by = {x["세세목"]: x for x in lines}
    changes = dict(changes or {})
    unknown = [k for k in changes if k not in by]
    if unknown:
        raise ValueError("집행현황에 없는 세세목: " + ", ".join(unknown))
    bad = [k for k, v in changes.items() if v is not None and not _won(v)]
    if bad:
        raise ValueError("변경 후 금액은 0 이상의 원 단위 정수(지우려면 null): " + ", ".join(bad))
    plan = _column(xlsx, L, skip=changes)
    plan.update({k: None if v is None else int(v) for k, v in changes.items()})
    want = {k: v for k, v in plan.items() if v is not None and v != by[k]["예산"]}
    if not want:
        raise ValueError("예산이 바뀌는 세세목이 없음(예산변경(안) 열이 비었거나 예산액과 같음)")
    day = _iso(요청일 or now.date().isoformat(), "요청일")
    hist = history(xlsx)
    cats = _cats(L)
    if not any(h["차수"] == 0 for h in hist):
        hist = [dict.fromkeys(HEAD) | {"차수": 0, "상태": "당초", "요청일": day, "비목": cats.get(x["세세목"]),
                                       "세세목": x["세세목"], "변경 후": x["예산"]} for x in lines] + hist
    n = _pending(hist)
    if n is not None:
        hist = [h for h in hist if not (h["차수"] == n and h["상태"] == "요청")]
    else:
        n = max([h["차수"] for h in hist if isinstance(h["차수"], int)] + [0]) + 1
    for x in lines:
        k = x["세세목"]
        if k in want:
            hist.append(dict.fromkeys(HEAD) | {"차수": n, "상태": "요청", "요청일": day, "사유": 사유 or None,
                                               "비목": cats.get(k), "세세목": k, "변경 전": x["예산"],
                                               "변경 후": want[k], "증감": want[k] - x["예산"]})
    col = L["status_cols"]["변경예산액"]
    cells = {f"{col}{by[k]['row']}": v for k, v in changes.items()}
    bak = _save(xlsx, now, cells, L["status_sheet"], hist)
    before = sum(x["예산"] for x in lines)
    after = before + sum(v - by[k]["예산"] for k, v in want.items())
    return {"차수": n, "세세목": len(want), "총액": [before, after], "backup": bak}


def _fund_text(book: Book, sheet: str):
    """'- 사업비 : (국비) 60백만원, (시비) 40백만원' 칸 → (칸 주소, 앞부분, {재원: 금액})"""
    for ref, c in book.cells(sheet).items():
        if isinstance(c.value, str) and re.search(r"사업비\s*:", c.value):
            head = c.value[: re.search(r"사업비\s*:", c.value).end()]
            funds = {k: int(round(float(n.replace(",", "")) * UNIT[u])) for k, n, u in FUND_TEXT.findall(c.value)}
            return ref, head, funds
    return None, None, {}


def _fund_rows(book: Book, sheet: str, last_line: int, budget_col: str, names) -> dict:
    """집행현황 합계 아래 재원별 표: {재원: 예산 칸 주소}"""
    cells = book.cells(sheet)
    out = {}
    for ref, c in cells.items():
        col, r = split_ref(ref)
        if col == "A" and r > last_line and c.value in names and c.value not in out:
            out[c.value] = f"{budget_col}{r}"
    return out


def approve(xlsx: Path, now: datetime, 승인일: str, 문서: str = "", 재원: dict | None = None) -> dict:
    """대기 중인 요청을 승인: 예산액 = 변경 후, 예산변경(안) 칸 비움, 이력 '승인'. 총액이 바뀌면 재원 금액도 고친다."""
    xlsx = Path(xlsx)
    L = _open(xlsx)
    day = _iso(승인일, "승인일")
    hist = history(xlsx)
    n = _pending(hist)
    if n is None:
        raise ValueError("승인할 변경 요청이 없음 → 먼저 request 로 요청을 기록")
    req = {h["세세목"]: h for h in hist if h["차수"] == n and h["상태"] == "요청"}
    lines = L["lines"]
    by = {x["세세목"]: x for x in lines}
    now_plan = {k: v for k, v in _column(xlsx, L).items() if v is not None and v != by[k]["예산"]}
    asked = {k: h["변경 후"] for k, h in req.items()}
    stale = [k for k, h in req.items() if k not in by or by[k]["예산"] != h["변경 전"]]
    if now_plan != asked or stale:
        raise ValueError(f"예산변경(안)·예산액 열이 {n}차 요청 기록과 다름 → request 로 다시 요청 기록한 뒤 승인")
    before = sum(x["예산"] for x in lines)
    after = before + sum(v - by[k]["예산"] for k, v in asked.items())
    sheet, bcol, ccol = L["status_sheet"], L["status_cols"]["예산액"], L["status_cols"]["변경예산액"]
    cells = {}
    for k, v in asked.items():
        cells[f"{bcol}{by[k]['row']}"] = int(v)
        cells[f"{ccol}{by[k]['row']}"] = None
    book = Book(xlsx)
    ref, head, funds = _fund_text(book, sheet)
    new_funds = None
    if 재원:
        if funds and set(재원) != set(funds):
            raise ValueError(f"재원 이름이 사업비 문구와 다름: {', '.join(funds)} (받은 것: {', '.join(재원)})")
        if any(not _won(v) for v in 재원.values()):
            raise ValueError("재원 금액은 0 이상의 원 단위 정수")
        if sum(재원.values()) != after:
            raise ValueError(f"재원 합 {sum(재원.values()):,}원 ≠ 변경 후 총액 {after:,}원")
        new_funds = {k: int(v) for k, v in 재원.items()}
    elif after != before:
        if len(funds) > 1:
            raise ValueError(f"총액이 바뀜({before:,} → {after:,}원) → 재원별 금액을 --재원 으로 주세요 "
                             f"(예: {json.dumps({k: v for k, v in funds.items()}, ensure_ascii=False)})")
        new_funds = {next(iter(funds)): after} if funds else {}
    if new_funds is not None and ref:
        for k, cell in _fund_rows(book, sheet, max(x["row"] for x in lines), bcol, new_funds).items():
            cells[cell] = new_funds[k]
        money = ", ".join(f"({k}) {_money(v)}" for k, v in new_funds.items()) if new_funds else _money(after)
        cells[ref] = f"{head} {money}"
    for h in hist:
        if h["차수"] == n and h["상태"] == "요청":
            h.update({"상태": "승인", "승인일": day, "문서번호": 문서 or None})
    bak = _save(xlsx, now, cells, sheet, hist)
    return {"차수": n, "세세목": len(asked), "총액": [before, after], "재원": new_funds, "backup": bak}


def reject(xlsx: Path, now: datetime, 사유: str = "") -> dict:
    """대기 중인 요청을 반려: 이력 '반려'(사유 덧붙임), 그 세세목의 예산변경(안) 칸 비움. 예산액은 그대로."""
    xlsx = Path(xlsx)
    L = _open(xlsx)
    hist = history(xlsx)
    n = _pending(hist)
    if n is None:
        raise ValueError("반려할 변경 요청이 없음")
    by = {x["세세목"]: x for x in L["lines"]}
    col = L["status_cols"]["변경예산액"]
    cells = {}
    for h in hist:
        if h["차수"] == n and h["상태"] == "요청":
            h["상태"] = "반려"
            if 사유:
                h["사유"] = " / ".join(x for x in (h["사유"], f"반려: {사유}") if x)
            if h["세세목"] in by:
                cells[f"{col}{by[h['세세목']]['row']}"] = None
    bak = _save(xlsx, now, cells, L["status_sheet"], hist)
    return {"차수": n, "세세목": len(cells), "backup": bak}


def history_md(hist: list[dict]) -> str:
    out = ["| 차수 | 상태 | 요청일 | 승인일 | 문서번호 | 세세목 | 변경 전 | 변경 후 | 증감 | 사유 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    m = lambda v: f"{v:,}" if isinstance(v, (int, float)) else ""
    for h in hist:
        if h["차수"] == 0:
            continue
        out.append(f"| {h['차수']} | {h['상태']} | {h['요청일'] or ''} | {h['승인일'] or ''} | {h['문서번호'] or ''} | "
                   f"{h['세세목']} | {m(h['변경 전'])} | {m(h['변경 후'])} | {m(h['증감'])} | {h['사유'] or ''} |")
    return "\n".join(out)


def _json(p: str | None):
    return json.loads(Path(p).read_text(encoding="utf-8")) if p else None


def main() -> None:
    ap = argparse.ArgumentParser(description="예산변경 이력(요청·승인·반려)과 승인 반영")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("request", help="변경 요청 기록")
    q.add_argument("xlsx")
    q.add_argument("changes", nargs="?", help='{"세세목": 변경 후 금액 | null} (없으면 예산변경(안) 열을 기록)')
    q.add_argument("--사유", default="")
    q.add_argument("--요청일")
    a_ = sub.add_parser("approve", help="대기 중인 요청을 승인 반영")
    a_.add_argument("xlsx")
    a_.add_argument("--승인일", required=True)
    a_.add_argument("--문서", default="")
    a_.add_argument("--재원", help='{"국비": n, "시비": m} JSON 파일 (총액이 바뀔 때)')
    r_ = sub.add_parser("reject", help="대기 중인 요청을 반려")
    r_.add_argument("xlsx")
    r_.add_argument("--사유", default="")
    h_ = sub.add_parser("history", help="이력 보기")
    h_.add_argument("xlsx")
    a = ap.parse_args()
    x = Path(a.xlsx)
    try:
        if a.cmd == "request":
            res = request(x, _json(a.changes), datetime.now(), a.사유, a.요청일)
        elif a.cmd == "approve":
            res = approve(x, datetime.now(), a.승인일, a.문서, _json(a.재원))
        elif a.cmd == "reject":
            res = reject(x, datetime.now(), a.사유)
        else:
            print(history_md(history(x)))
            return
        print(json.dumps(res, ensure_ascii=False))
    except LockedError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    except (ValueError, LayoutError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run_cli(main)
