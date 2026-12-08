#!/usr/bin/env python3
"""증빙 폴더·파일명 자동 관리.

  python organize_evidence.py sync  사업비.xlsx [--apply]
  python organize_evidence.py adopt 사업비.xlsx 짝.json [--apply]

규칙
  - 폴더: 엑셀 옆 증빙/{비목순번}_{비목}/{세세목순번}_{세세목}/
  - 파일: {연번4}_{거래일}_{세세목}_{지급처}_{금액}.확장자
  - 행↔파일 연결은 집행내역 비고 열의 HYPERLINK("상대경로", "파일명")
  - 파일은 지우지 않는다. 엑셀에 없는 파일은 증빙/_미등록/ 으로 옮긴다
  - 모든 복사·이동은 증빙/_정리기록.csv 에 남는다
  - --apply 없이는 바뀔 목록만 보여 준다
짝.json(처음 도입): {"원래 파일 경로": 연번 또는 null} — 상대 경로는 짝.json 이 있는 폴더 기준
  - 증빙 폴더 밖에 있는 파일(링크가 가리키는 사용자 폴더 등)은 옮기지 않고 복사한다
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from budget_model import (EVIDENCE_ROOT, _has_data, LOG_NAME, UNREGISTERED, Layout, evidence_relpath,  # noqa: E402
                          link_of, slug, trade_date_of)
from inspect_workbook import inspect  # noqa: E402
from xlsx_io import Book, Editor, Formula, LockedError, backup, is_locked, locked_message, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _base(xlsx: Path) -> Path:
    return Path(xlsx).resolve().parent


def _norm(base: Path, link: str | None) -> str | None:
    """링크 표기(./증빙/a.pdf, 절대 경로 등)를 _all_files 와 같은 '증빙/a.pdf' 꼴로. 폴더 밖이면 절대 경로."""
    if not link:
        return None
    p = (base / link).resolve()
    try:
        return p.relative_to(base).as_posix()
    except ValueError:
        return p.as_posix()


def _free(base: Path, rel: PurePosixPath) -> PurePosixPath:
    """같은 이름이 있으면 _2, _3 … 을 붙인 상대 경로."""
    cand, k = rel, 2
    while (base / cand).exists():
        cand = rel.with_name(f"{rel.stem}_{k}{rel.suffix}")
        k += 1
    return cand


def _log(base: Path, now: datetime, action: str, src: str, dst: str, no) -> None:
    p = base / EVIDENCE_ROOT / LOG_NAME
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with open(p, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["일시", "동작", "원래 경로", "새 경로", "연번"])
        w.writerow([now.strftime("%Y-%m-%d %H:%M"), action, src, dst, "" if no is None else no])


MAX_LINK = 255  # 엑셀 수식 안 문자열 한 개의 최대 길이(HYPERLINK 경로)
MAX_PATH = 259  # Windows 전체 경로 한도(260자, 끝 문자 포함)
LONG_PATH = "증빙 경로가 너무 김"


def path_problem(base: Path, rel, margin: int = 0) -> str | None:
    """증빙 경로가 엑셀 링크(255자)나 Windows 경로(260자) 한도를 넘으면 사유를 돌려준다.
    margin: 같은 이름이 있을 때 붙는 _2 등을 감안한 여유."""
    n_rel, n_full = len(str(rel)) + margin, len(str(Path(base) / str(rel))) + margin
    if n_rel > MAX_LINK:
        return f"{LONG_PATH}({n_rel}자 > 엑셀 링크 한도 {MAX_LINK}자, 세세목·지급처 이름을 줄여야 함)"
    if n_full > MAX_PATH:
        return f"{LONG_PATH}({n_full}자 > Windows 한도 260자, 사업비 파일을 더 짧은 폴더로 옮겨야 함)"
    return None


def link_formula(rel: str | PurePosixPath, label: str | None = None) -> Formula:
    """HYPERLINK 수식. label 이 없으면 파일 이름을 보여 준다."""
    rel = str(rel)
    if len(rel.replace('"', '""')) > MAX_LINK:
        raise ValueError(f"증빙 경로가 {len(rel)}자라 엑셀 링크(HYPERLINK)에 넣을 수 없습니다(한도 {MAX_LINK}자): {rel}")
    label = (label or rel.rsplit("/", 1)[-1]).replace('"', '""')
    label = label if len(label) <= MAX_LINK else label[:MAX_LINK - 1] + "…"
    return Formula(f'HYPERLINK("{rel}","{label}")')


def register(xlsx: Path, src: Path, rel, now: datetime | None = None, no: int | None = None) -> PurePosixPath:
    """증빙 원본을 규칙 경로로 복사한다(원본은 그대로). 실제로 쓴 상대 경로를 돌려준다."""
    base = _base(xlsx)
    rel = _free(base, PurePosixPath(str(rel)))
    (base / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, base / rel)
    _log(base, now or datetime.now(), "등록", str(src), str(rel), no)
    return rel


def _expected(layout: Layout, row: dict, ext: str) -> PurePosixPath | None:
    cat = layout.category(row.get("세세목") or "")
    d = trade_date_of(row)
    if not cat or d is None or not isinstance(row.get("금액"), (int, float)):
        return None
    return evidence_relpath(cat, row["연번"], d, row.get("지급처") or "", int(row["금액"]), ext)


def _all_files(base: Path) -> list[str]:
    root = base / EVIDENCE_ROOT
    if not root.exists():
        return []
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(base).as_posix()
        if p.is_file() and not rel.startswith(f"{EVIDENCE_ROOT}/{UNREGISTERED}/") and p.name != LOG_NAME:
            out.append(rel)
    return out


def _same_evidence(f: str, cur: str | None, row: dict) -> bool:
    """깨진 링크의 파일 이름이 같거나, 파일명 끝이 _{지급처}_{금액}(_n) 인 파일."""
    name = PurePosixPath(f).name
    if cur and name == PurePosixPath(cur).name:
        return True
    if not isinstance(row.get("금액"), (int, float)):
        return False
    tail = f"_{slug(row.get('지급처') or '')}_{int(row['금액'])}"
    stem = PurePosixPath(f).stem
    if not (stem.endswith(tail) or re.sub(r"_\d+$", "", stem).endswith(tail)):
        return False
    m = re.match(r"(\d{4})_(\d{8})_", name)
    if not m:
        return True
    d = trade_date_of(row, fallback=False)  # 결재일·전표제출은 거래일이 아니므로 쓰지 않는다
    if d is not None:
        return m.group(2) == f"{d:%Y%m%d}"  # 다른 날 거래의 증빙은 받지 않는다
    return int(m.group(1)) == row["연번"]  # 날짜를 모르면 연번이 같아야 한다


def plan_sync(xlsx: Path) -> dict:
    base = _base(xlsx)
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    files = _all_files(base)
    filled = [row for row in r["ledger_rows"] if _has_data(row)]
    rows = [row for row in filled if row.get("세세목")]  # 세세목이 있어야 새 이름을 정할 수 있다
    # 1차: 지금 링크가 살아 있는 파일은 그 행의 것(세세목 빈 행 포함) → 다른 행 후보·미등록에서 뺀다
    links = {id(row): _norm(base, link_of(row)) for row in filled}
    alive = [links[id(row)] for row in filled if links[id(row)] and (base / links[id(row)]).is_file()]
    used: set[str] = set(alive)
    shared = {f for f in used if alive.count(f) > 1}  # 여러 행이 같은 파일 → 어느 행 것인지 사람이 정한다
    plan = {"moves": [], "missing": [], "orphans": [], "relinks": [], "broken": [],
            "conflicts": [{"from": f, "연번": [row.get("연번") for row in filled if links[id(row)] == f]} for f in sorted(shared)]}
    for row in rows:
        cur = links[id(row)]
        if cur in shared:
            continue
        if cur and not (base / cur).is_file():
            plan["broken"].append(row["연번"])  # 고칠 후보가 있어도 적용 전까지는 깨진 링크
        found = cur if cur and (base / cur).is_file() else None
        if not found:  # 깨진 링크·링크 없음: 같은 연번 또는 같은 지급처·금액 파일을 찾는다
            ext = PurePosixPath(cur).suffix if cur else ""
            exp = _expected(layout, row, ext) if ext else None
            if exp and (base / exp).is_file() and str(exp) not in used:
                found = str(exp)
            else:
                cands = [f for f in files if f not in used and _same_evidence(f, cur, row)]
                found = cands[0] if len(cands) == 1 else None
        if not found:
            plan["missing"].append(row["연번"])
            continue
        used.add(found)
        exp = _expected(layout, row, PurePosixPath(found).suffix)
        long = path_problem(base, exp, margin=4) if exp and str(exp) != found else None
        if long:  # 규칙 이름이 한도를 넘으면 옮기지 않고 알린다
            plan.setdefault("problems", []).append({"from": found, "연번": row["연번"], "이유": long})
            exp = None
            if found == cur:
                continue
        if exp and str(exp) != found:
            move = {"연번": row["연번"], "from": found, "to": str(exp)}
            if found not in files:  # 증빙 폴더 밖(사용자 폴더·네트워크) 파일은 옮기지 않고 복사
                move["copy"] = True
            plan["moves"].append(move)
        elif found != cur:
            plan["relinks"].append({"연번": row["연번"], "to": found})
    plan["orphans"] = [f for f in files if f not in used]
    return plan


def _row_cells(r: dict) -> dict[int, int]:
    return {row["연번"]: row["_row"] for row in r["ledger_rows"] if row.get("세세목")}


def _write_links(xlsx: Path, links: dict[int, str], now: datetime) -> None:
    if not links:
        return
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    r = inspect(xlsx)
    t = Book(xlsx).tables()[r["layout"]["ledger_table"]]
    col = t.col_letters[r["layout"]["ledger_cols"]["비고"]]
    rows = _row_cells(r)
    backup(xlsx, now)
    e = Editor(xlsx)
    cells = {f"{col}{rows[no]}": link_formula(rel) for no, rel in links.items()}
    e.drop_hyperlinks(t.sheet, cells)  # 하이퍼링크 메뉴로 건 옛 링크는 새 수식으로 바꾼다
    e.set_cells(t.sheet, cells)
    e.save(xlsx)


def apply_sync(xlsx: Path, plan: dict, now: datetime) -> dict:
    base = _base(xlsx)
    if is_locked(xlsx) and (plan["moves"] or plan["relinks"]):
        raise LockedError(locked_message(xlsx))
    links: dict[int, str] = {}
    for m in plan["moves"]:
        dst = _free(base, PurePosixPath(m["to"]))
        (base / dst).parent.mkdir(parents=True, exist_ok=True)
        if m.get("copy"):
            shutil.copy2(base / m["from"], base / dst)
            _log(base, now, "복사", m["from"], str(dst), m["연번"])
        else:
            shutil.move(str(base / m["from"]), str(base / dst))
            _log(base, now, "이동", m["from"], str(dst), m["연번"])
        links[m["연번"]] = str(dst)
    if plan["relinks"]:
        cur = {row["연번"]: link_of(row) for row in inspect(xlsx)["ledger_rows"] if row.get("세세목")}
        for m in plan["relinks"]:
            if (base / m["to"]).is_file():
                links[m["연번"]] = m["to"]
                _log(base, now, "링크 갱신", cur.get(m["연번"]) or "", m["to"], m["연번"])
    for f in plan["orphans"]:
        dst = _free(base, PurePosixPath(EVIDENCE_ROOT, UNREGISTERED, PurePosixPath(f).name))
        (base / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(base / f), str(base / dst))
        _log(base, now, "미등록 이동", f, str(dst), None)
    _write_links(xlsx, links, now)
    return {"moved": len(plan["moves"]), "relinked": len(links) - len(plan["moves"]), "unregistered": len(plan["orphans"])}


def plan_adopt(xlsx: Path, mapping: dict, base_dir: Path | None = None) -> dict:
    """mapping 의 상대 경로는 base_dir(짝.json 이 있는 폴더) 기준."""
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    rows = {row["연번"]: row for row in r["ledger_rows"] if row.get("세세목")}
    plan = {"copies": [], "unmatched": [], "problems": []}
    for name, no in mapping.items():
        src = str(Path(base_dir or Path.cwd()) / name) if not Path(name).is_absolute() else name
        if not Path(src).is_file():
            plan["problems"].append({"from": name, "연번": no, "이유": "파일 없음"})
            continue
        if no is None:
            plan["unmatched"].append(src)
            continue
        row = rows.get(int(no))
        exp = _expected(layout, row, Path(src).suffix) if row else None
        if not exp:
            plan["problems"].append({"from": src, "연번": no, "이유": "연번이 없거나 거래일·금액을 알 수 없음"})
            continue
        long = path_problem(_base(xlsx), exp, margin=4)
        if long:
            plan["problems"].append({"from": src, "연번": no, "이유": long})
            continue
        plan["copies"].append({"연번": int(no), "from": src, "to": str(exp)})
    return plan


def apply_adopt(xlsx: Path, plan: dict, now: datetime) -> dict:
    base = _base(xlsx)
    if is_locked(xlsx) and plan["copies"]:
        raise LockedError(locked_message(xlsx))
    links = {}
    for c in plan["copies"]:
        links[c["연번"]] = str(register(xlsx, Path(c["from"]), c["to"], now, c["연번"]))
    for src in plan["unmatched"]:
        dst = _free(base, PurePosixPath(EVIDENCE_ROOT, UNREGISTERED, Path(src).name))
        (base / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, base / dst)
        _log(base, now, "미등록 복사", src, str(dst), None)
    _write_links(xlsx, links, now)
    return {"copied": len(links), "unregistered": len(plan["unmatched"])}


def _print_plan(plan: dict) -> None:
    for k, title in [("moves", "이동"), ("copies", "복사")]:
        for m in plan.get(k, []):
            print(f"[{'복사' if m.get('copy') else title}] #{m['연번']}  {m['from']}  →  {m['to']}")
    for m in plan.get("relinks", []):
        print(f"[링크 갱신] #{m['연번']}  →  {m['to']}")
    for no in plan.get("missing", []):
        print(f"[증빙 누락] #{no}")
    for f in plan.get("orphans", []) + plan.get("unmatched", []):
        print(f"[미등록으로] {f}")
    for c in plan.get("conflicts", []):
        print(f"[확인 필요] {c['from']}: {'·'.join(f'#{n}' for n in c['연번'])}가 같은 파일을 가리킴 (옮기지 않음)")
    for p in plan.get("problems", []):
        print(f"[확인 필요] {p['from']} (#{p['연번']}): {p['이유']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="증빙 폴더·파일명 자동 관리")
    ap.add_argument("mode", choices=["sync", "adopt"])
    ap.add_argument("xlsx")
    ap.add_argument("mapping", nargs="?")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    x = Path(a.xlsx)
    if a.mode == "sync":
        plan = plan_sync(x)
    else:
        if not a.mapping:
            ap.error("adopt 에는 짝.json 이 필요합니다")
        plan = plan_adopt(x, json.loads(Path(a.mapping).read_text(encoding="utf-8")), Path(a.mapping).resolve().parent)
    _print_plan(plan)
    if not a.apply:
        print("(계획만 표시했습니다. 실행하려면 --apply)")
        return
    try:
        res = (apply_sync if a.mode == "sync" else apply_adopt)(x, plan, datetime.now())
    except LockedError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    run_cli(main)
