#!/usr/bin/env python3
"""증빙 → 집행내역 일괄 등록.

  python append_rows.py check      사업비.xlsx items.json            확인표만 출력(쓰지 않음)
  python append_rows.py apply      사업비.xlsx items.json [--date YYYY-MM-DD]
  python append_rows.py set-change 사업비.xlsx changes.json          예산변경(안) 열 기록

items.json 항목(받는 주체 1곳 = 1행 = 증빙 파일 1개, 한 PDF 를 나눌 때는 split_evidence.py 먼저):
  {"file","거래일","지급처","공급가","부가세","합계","적요","지급방법","세세목","재원","예산과목","근거","확신","force",
   "접수번호","폼"}
  - 접수번호·폼: 구글폼 접수분(form_intake.py items). 폼 = 제출자가 적은 값 → 증빙에서 읽은 값과 다르면 확인 필요,
    접수번호는 내용 열에 [접수 R0001]로 남아 같은 접수를 두 번 등록하지 않는다
  - 재원: 양식에 재원구분 열이 있을 때(예: 국비·시비). 빠지면 확인 필요
  - 지급방법: 세금계산서·계좌이체·카드·지로 / 확신: 높음·낮음 / force: 중복 의심을 그대로 등록(같은 접수번호 중복은 force로도 막음)
  - 예산과목: 지출결의서에 찍힌 재단 계정(있으면). 집행현황 재단계정과 다르면 확인 필요
  - file 이 상대 경로면 items.json 이 있는 폴더 기준
새 행: 금액=합계, 전표제출=결재일=등록일(기본 오늘), 거래일(사용일자) 열=거래일, 재원구분 열=재원,
      내용='적요 [거래 날짜] (공급가 n / 부가세 m)' (거래일 열이 있으면 [거래 날짜]는 생략),
      비고=증빙 파일 링크. 쓰기 전 백업/ 폴더에 원본을 남긴다. 엑셀이 열려 있으면 종료코드 2.
changes.json: {"세세목": 변경 예산액, ...}  (값을 null 로 주면 그 세세목의 변경(안)을 지운다)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accounts  # noqa: E402
from budget_model import PAY_METHODS, Layout, evidence_relpath, find_duplicates, payee_key, receipt_nos  # noqa: E402
from inspect_workbook import inspect  # noqa: E402
from organize_evidence import LONG_PATH, link_formula, path_problem, register  # noqa: E402
from xlsx_io import Book, Editor, LayoutError, LockedError, backup, is_locked, locked_message, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass



NO_NOTE = "내용 열 없음 — 접수번호를 남길 곳이 없어 같은 접수를 두 번 등록할 수 있음(열을 추가하거나 .map.json 에 대응을 적어 주세요)"
NO_SUBMIT = "전표제출 열 없음(열을 추가하거나 .map.json 에 대응을 적어 주세요)"  # 없으면 등록해도 집행액에 안 잡힌다
HARD = {"합계(원 단위 정수)", "거래일(YYYY-MM-DD)", "증빙 파일", LONG_PATH, NO_SUBMIT, NO_NOTE}  # 이 사유가 있으면 쓰지 않는다(나머지는 확인 필요 표시만)


def _problems(it: dict) -> list[str]:
    p = []
    if not isinstance(it.get("합계"), int) or isinstance(it.get("합계"), bool) or it["합계"] <= 0:
        p.append("합계(원 단위 정수)")
    try:
        date.fromisoformat(str(it.get("거래일")))
    except ValueError:
        p.append("거래일(YYYY-MM-DD)")
    if not it.get("지급처"):
        p.append("지급처")
    if it.get("지급방법") not in PAY_METHODS:
        p.append("지급방법(" + "·".join(PAY_METHODS) + ")")
    if not it.get("file") or not Path(it["file"]).is_file():
        p.append("증빙 파일")
    for a, b in (("공급가", "부가세"),):
        if isinstance(it.get(a), int) and isinstance(it.get(b), int) and isinstance(it.get("합계"), int) \
                and it[a] + it[b] != it["합계"]:
            p.append("공급가+부가세≠합계")
    diff = _form_diff(it)
    if diff:
        p.append("폼 입력과 다름(" + "·".join(diff) + ")")
    return p


def _form_diff(it: dict) -> list[str]:
    """구글폼에 제출자가 적은 값(it['폼'])과 증빙에서 읽은 값이 다른 칸."""
    f = it.get("폼")
    if not isinstance(f, dict):
        return []
    out = []
    for k in ("거래일", "합계", "세세목", "지급방법"):
        if f.get(k) not in (None, "") and it.get(k) not in (None, "") and f[k] != it[k]:
            out.append(k)
    if f.get("지급처") and it.get("지급처") and payee_key(f["지급처"]) != payee_key(it["지급처"]):
        out.append("지급처")
    return out


def check(xlsx: Path, items: list[dict]) -> list[dict]:
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    dups = find_duplicates(r["ledger_rows"], items)
    done = receipt_nos(r["ledger_rows"])
    seen: dict[str, int] = {}
    for i, it in enumerate(items):
        no = it.get("접수번호")
        if not no:
            continue
        if no in done:
            dups[i] = f"중복 의심(기존 #{done[no] or '?'} 접수 {no})"
        elif no in seen:
            dups[i] = f"중복 의심(이번 #{seen[no] + 1} 접수 {no})"
        else:
            seen[no] = i
    by_file: dict[str, list[int]] = {}  # 입금 주체마다 증빙도 따로: 한 파일을 여러 행이 쓰면 쪽을 나누라고 알린다
    for i, it in enumerate(items):
        if it.get("file"):
            by_file.setdefault(str(Path(it["file"]).resolve()).lower(), []).append(i)
    out = []
    for i, it in enumerate(items):
        probs = _problems(it)
        if it.get("file"):
            others = [j + 1 for j in by_file[str(Path(it["file"]).resolve()).lower()] if j != i]
            if others:
                probs.append("증빙 파일을 " + "·".join(f"#{j}" for j in others) + " 와 같이 씀 → pages 로 나누기")
        if "전표제출" not in layout.ledger_cols:
            probs.append(NO_SUBMIT)
        if it.get("접수번호") and "내용" not in layout.ledger_cols:
            probs.append(NO_NOTE)
        if "재원구분" in layout.ledger_cols and not it.get("재원"):
            probs.append("재원(국비·시비 등)")
        acc = next((x.계정 for x in layout.lines if x.세세목 == it.get("세세목")), "")
        if it.get("예산과목") and acc and accounts.norm(it["예산과목"]) != accounts.norm(acc):
            probs.append(f"증빙 예산과목 '{it['예산과목']}' ≠ 재단계정 '{acc}'")
        cat = layout.category(it.get("세세목") or "")
        if cat and "합계(원 단위 정수)" not in probs and "거래일(YYYY-MM-DD)" not in probs and it.get("file"):
            rel = evidence_relpath(cat, 9999, date.fromisoformat(it["거래일"]), it.get("지급처") or "", it["합계"],
                                   Path(it["file"]).suffix)  # 연번 자리는 늘 네 자리
            if path_problem(Path(xlsx).resolve().parent, rel, margin=4):
                probs.append(LONG_PATH)
        if not layout.category(it.get("세세목") or ""):
            state = "세세목 없음"
        elif i in dups:
            state = dups[i]
        elif probs or it.get("확신") != "높음":
            state = "확인 필요"
        else:
            state = "정상"
        reason = ", ".join(probs) if probs else ("확신 낮음(근거 확인)" if it.get("확신") != "높음" else "")
        out.append({**it, "상태": state, "사유": reason})
    return out


def _content(it: dict, tag: bool = True) -> str:
    """tag: 거래일 열이 없는 양식이면 내용에 [거래 날짜]를 남겨 나중에 거래일을 알 수 있게 한다."""
    s = f"{it.get('적요') or ''}" + (f" [거래 {it['거래일']}]" if tag else "")
    s = s.strip()
    if isinstance(it.get("공급가"), int) and isinstance(it.get("부가세"), int):
        s += f" (공급가 {it['공급가']} / 부가세 {it['부가세']})"
    if it.get("접수번호"):
        s += f" [접수 {it['접수번호']}]"
    return s.strip()


def apply(xlsx: Path, items: list[dict], on: date, now: datetime) -> dict:
    xlsx = Path(xlsx)
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    checked = check(xlsx, items)
    blocked = [f"#{i + 1} {c['상태']}" for i, c in enumerate(checked)
               if c["상태"] == "세세목 없음" or (c["상태"].startswith("중복") and (not c.get("force") or "접수 R" in c["상태"]))]
    hard = [f"#{i + 1} {c['사유']}" for i, c in enumerate(checked)
            if set(c["사유"].split(", ")) & HARD]
    if blocked or hard:
        raise ValueError("등록하지 않았습니다: " + "; ".join(blocked + hard))
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    cols = layout.ledger_cols
    if "비고" not in cols:
        raise ValueError("집행내역 표에 '비고' 열이 없어 증빙 링크를 걸 수 없습니다. 열을 추가하거나 .map.json 에 대응을 적어 주세요")
    bak = backup(xlsx, now)
    try:
        e = Editor(xlsx)
        rows = e.append_table_rows(layout.ledger_table, [
            {cols[k]: v for k, v in {"세세목": it["세세목"], "금액": it["합계"], "내용": _content(it, "거래일" not in cols),
                                     "거래일": date.fromisoformat(it["거래일"]), "전표제출": on, "결재일": on,
                                     "지급방법": it.get("지급방법"), "지급처": it.get("지급처"),
                                     "재원구분": it.get("재원")}.items()
             if k in cols}  # 양식에 있는 열만 채운다
            for it in items])
        t = Book(xlsx).tables()[layout.ledger_table]
        hdr = t.header_row
        links = {}
        for it, row in zip(items, rows):
            no = row - hdr
            rel = evidence_relpath(layout.category(it["세세목"]), no, date.fromisoformat(it["거래일"]),
                                   it.get("지급처") or "", it["합계"], Path(it["file"]).suffix)
            real = register(xlsx, Path(it["file"]), rel, now, no)
            links[f"{t.col_letters[cols['비고']]}{row}"] = link_formula(real)
        e.set_cells(t.sheet, links)
        e.save(xlsx)
        after = {x["_row"]: x for x in inspect(xlsx)["ledger_rows"]}
        got = [after[n] for n in rows]
        total = sum(x["금액"] or 0 for x in got)
        if len(got) != len(items) or total != sum(it["합계"] for it in items) or any(not x["세세목"] for x in got):
            raise RuntimeError("저장 후 대조가 맞지 않습니다")
    except Exception:
        shutil.copy2(bak, xlsx)  # 엑셀은 백업으로 되돌림
        raise
    return {"rows": rows, "count": len(rows), "sum": total, "backup": str(bak),
            "first_no": rows[0] - hdr if rows else None}


def set_change(xlsx: Path, changes: dict[str, int], now: datetime) -> dict:
    xlsx = Path(xlsx)
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    r = inspect(xlsx)
    L = r["layout"]
    col = L["status_cols"].get("변경예산액")
    if not col:
        raise LayoutError("집행현황에 예산변경(안) 열이 없습니다")
    rows = {x["세세목"]: x["row"] for x in L["lines"]}
    unknown = [k for k in changes if k not in rows]
    if unknown:
        raise ValueError("집행현황에 없는 세세목: " + ", ".join(unknown))
    bad = [k for k, v in changes.items()
           if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or v < 0)]
    if bad:
        raise ValueError("변경 예산액은 0 이상의 원 단위 정수(지우려면 null)여야 합니다: " + ", ".join(bad))
    bak = backup(xlsx, now)
    e = Editor(xlsx)
    e.set_cells(L["status_sheet"], {f"{col}{rows[k]}": None if v is None else int(v) for k, v in changes.items()})
    e.save(xlsx)
    return {"changed": sum(v is not None for v in changes.values()),
            "cleared": sum(v is None for v in changes.values()), "backup": str(bak)}


def table_md(checked: list[dict]) -> str:
    lines = ["| # | 증빙 | 거래일 | 지급처 | 금액 | 세세목 | 근거 | 상태 |", "|---|---|---|---|---|---|---|---|"]
    for i, c in enumerate(checked, 1):
        amt = f"{c['합계']:,}" if isinstance(c.get("합계"), int) else str(c.get("합계"))
        state = c["상태"] + (f" ({c['사유']})" if c["사유"] and c["상태"] == "확인 필요" else "")
        lines.append(f"| {i} | {Path(str(c.get('file'))).name} | {c.get('거래일')} | {c.get('지급처')} | {amt} | "
                     f"{c.get('세세목')} | {c.get('근거') or ''} | {state} |")
    return "\n".join(lines)


def _load_items(p: Path) -> list[dict]:
    items = json.loads(p.read_text(encoding="utf-8"))
    for it in items:
        if it.get("file") and not Path(it["file"]).is_absolute():
            it["file"] = str((p.parent / it["file"]).resolve())
    return items


def main() -> None:
    ap = argparse.ArgumentParser(description="증빙 → 집행내역 일괄 등록")
    ap.add_argument("mode", choices=["check", "apply", "set-change"])
    ap.add_argument("xlsx")
    ap.add_argument("data")
    ap.add_argument("--date", help="전표제출·결재일 (기본 오늘)")
    a = ap.parse_args()
    x, d = Path(a.xlsx), Path(a.data)
    try:
        if a.mode == "check":
            c = check(x, _load_items(d))
            print(table_md(c))
            print(f"\n합계 {sum(i['합계'] for i in c if isinstance(i.get('합계'), int)):,}원 / {len(c)}건")
        elif a.mode == "apply":
            on = date.fromisoformat(a.date) if a.date else date.today()
            res = apply(x, _load_items(d), on, datetime.now())
            print(json.dumps(res, ensure_ascii=False))
        else:
            res = set_change(x, json.loads(d.read_text(encoding="utf-8")), datetime.now())
            print(json.dumps(res, ensure_ascii=False))
    except LockedError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    except (ValueError, LayoutError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run_cli(main)
