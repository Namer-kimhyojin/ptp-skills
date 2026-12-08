#!/usr/bin/env python3
"""구글폼 접수함 ↔ 사업비 엑셀 잇기, 영수증 한꺼번에 읽기 준비.

  python form_intake.py sheet 사업비.xlsx --out 예산.csv [--asof YYYY-MM-DD]
      구글 시트 '예산' 탭에 붙일 CSV(세세목별 예산·엑셀 집행·등록된 접수번호)
  python form_intake.py items 응답.csv 영수증폴더 --out items.json [--xlsx 사업비.xlsx]
      폼 응답(CSV) + 내려받은 영수증 → items.json 초안(접수 1건 = 1항목, 폼 값은 '폼'에 보관)
      --xlsx 를 주면 이미 등록된 접수번호는 건너뛴다
  python form_intake.py scan 영수증폴더 --out items.json
      폼 없이 받은 영수증 묶음 → 파일마다 빈 항목(값은 증빙을 읽어 채운다)

items 초안의 값은 제출자가 폼에 적은 값이다. 증빙을 읽어 고치기 전에는 확신 '낮음'으로 둔다.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from budget_model import PAY_METHODS, RECEIPT_TAG, Layout, analyze, counts_as_spent, receipt_nos  # noqa: E402
from inspect_workbook import inspect  # noqa: E402
from xlsx_io import LayoutError, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RECEIPT_EXT = {".jpg", ".jpeg", ".png", ".pdf", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp"}
NO_RE = re.compile(r"^R\d{4,}$")

# 폼 질문 제목(assets/google-form/접수함.gs 와 같게). 사용자가 제목을 조금 바꿔도 찾도록 앞부분으로 맞춘다.
FIELDS = {
    "접수번호": ("접수번호",),
    "거래일": ("사용일", "거래일", "사용일자"),
    "지급처": ("지급처", "사용처", "가맹점"),
    "합계": ("금액",),
    "세세목": ("세세목",),
    "지급방법": ("지급방법", "결제방법"),
    "적요": ("사용 내용", "사용내용", "내용", "적요"),
    "영수증": ("영수증", "증빙"),
    "제출자": ("이메일", "제출자", "Email Address"),
    "타임스탬프": ("타임스탬프", "Timestamp"),
}


# ---------- 예산 탭 CSV ----------

def budget_rows(xlsx: Path, asof: date) -> list[list]:
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    res = analyze(layout, r["ledger_rows"], asof, None)
    by_cat: dict[str, list[str]] = {}
    for row in r["ledger_rows"]:
        if not counts_as_spent(row, asof):
            continue  # 엑셀집행에 안 들어간 접수는 알림에서 미등록으로 계속 센다
        for m in RECEIPT_TAG.finditer(str(row.get("내용") or "")):
            by_cat.setdefault(row.get("세세목") or "", []).append(m.group(1))
    out = [["비목", "세목", "세세목", "예산", "엑셀집행", "기준일", "등록접수번호"]]
    for x in res["lines"]:
        out.append([x["비목"], x["세목"], x["세세목"], x["예산"], x["집행"], asof.isoformat(),
                    ",".join(sorted(by_cat.get(x["세세목"], [])))])
    return out


def write_csv(rows: list[list], out: Path) -> None:
    with open(out, "w", encoding="utf-8-sig", newline="") as f:  # 구글 시트·엑셀 모두 한글이 깨지지 않게 BOM
        csv.writer(f).writerows(rows)


# ---------- 폼 응답 → items ----------

def _col(header: list[str], key: str) -> int | None:
    names = FIELDS[key]
    for i, h in enumerate(header):
        h2 = h.strip()
        if any(h2 == n or h2.startswith(n) for n in names):
            return i
    return None


def parse_date(s: str) -> str | None:
    """구글폼 CSV의 날짜(언어 설정에 따라 '2026. 3. 12'·'2026-03-12'·'3/12/2026')를 YYYY-MM-DD 로."""
    s = (s or "").strip()
    m = re.match(r"^(\d{4})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})", s)  # 미국식 월/일/연
        if not m:
            return None
        mo, d, y = map(int, m.groups())
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def parse_amount(s: str) -> int | None:
    digits = re.sub(r"[^\d]", "", s or "")
    return int(digits) if digits and int(digits) > 0 else None


def find_files(folder: Path, no: str) -> list[Path]:
    """앱스 스크립트가 붙인 이름 'R0007_원래이름.jpg' 로 영수증을 찾는다(하위 폴더 포함)."""
    return sorted(p for p in folder.rglob(f"{no}_*") if p.is_file())


def read_responses(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError("응답 CSV가 비어 있습니다")
    return rows[0], rows[1:]


def form_items(responses: Path, folder: Path, done: set[str] | None = None) -> dict:
    header, rows = read_responses(responses)
    col = {k: _col(header, k) for k in FIELDS}
    missing = [k for k in ("접수번호", "거래일", "지급처", "합계", "세세목") if col[k] is None]
    if missing:
        raise ValueError("응답 CSV에서 열을 찾지 못했습니다: " + ", ".join(missing)
                         + " — 폼 질문 제목이 references/google-form.md 와 같은지 확인하세요")
    get = lambda r, k: (r[col[k]].strip() if col[k] is not None and col[k] < len(r) else "")  # noqa: E731
    items, skipped, notes = [], [], []
    for n, r in enumerate(rows, 2):
        if not any(c.strip() for c in r):
            continue
        no = get(r, "접수번호")
        if not NO_RE.match(no):
            notes.append(f"{n}행: 접수번호 없음(앱스 스크립트 트리거가 꺼져 있었던 접수) — 건너뜀")
            continue
        if done and no in done:
            skipped.append(no)
            continue
        files = find_files(folder, no)
        pay = get(r, "지급방법")
        form = {"거래일": parse_date(get(r, "거래일")), "지급처": get(r, "지급처") or None,
                "합계": parse_amount(get(r, "합계")), "세세목": get(r, "세세목") or None,
                "지급방법": pay if pay in PAY_METHODS else None}
        it = {"접수번호": no, "file": str(files[0].resolve()) if files else None, **form,
              "적요": get(r, "적요") or None, "근거": "폼 입력(증빙 확인 전)", "확신": "낮음", "폼": form}
        if get(r, "제출자"):
            it["제출자"] = get(r, "제출자")
        if len(files) > 1:
            it["추가파일"] = [str(p.resolve()) for p in files[1:]]
            notes.append(f"{no}: 영수증 {len(files)}개 — 지급 증빙 1개를 file 로 두고 나머지는 같은 건 보관용인지 확인")
        if not files:
            notes.append(f"{no}: 영수증 파일 없음 — 폴더를 다시 내려받거나 제출자에게 요청")
        items.append(it)
    return {"items": items, "skipped": skipped, "notes": notes}


def scan_items(folder: Path) -> list[dict]:
    files = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in RECEIPT_EXT
                   and not any(part.startswith((".", "_")) for part in p.relative_to(folder).parts))
    return [{"file": str(p.resolve()), "거래일": None, "지급처": None, "공급가": None, "부가세": None, "합계": None,
             "적요": None, "지급방법": None, "세세목": None, "근거": None, "확신": "낮음"} for p in files]


def main() -> None:
    ap = argparse.ArgumentParser(description="구글폼 접수함 ↔ 사업비 엑셀")
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("sheet")
    s.add_argument("xlsx")
    s.add_argument("--out", required=True)
    s.add_argument("--asof")
    i = sub.add_parser("items")
    i.add_argument("responses")
    i.add_argument("folder")
    i.add_argument("--out", required=True)
    i.add_argument("--xlsx")
    c = sub.add_parser("scan")
    c.add_argument("folder")
    c.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        if a.mode == "sheet":
            asof = date.fromisoformat(a.asof) if a.asof else date.today()
            rows = budget_rows(Path(a.xlsx), asof)
            write_csv(rows, Path(a.out))
            print(f"예산 탭 CSV: {a.out} · 세세목 {len(rows) - 1}개 · 기준일 {asof.isoformat()}")
        elif a.mode == "items":
            folder = Path(a.folder)
            if not folder.is_dir():
                raise ValueError(f"영수증 폴더가 없습니다: {folder}")
            done = set(receipt_nos(inspect(Path(a.xlsx))["ledger_rows"])) if a.xlsx else None
            res = form_items(Path(a.responses), folder, done)
            Path(a.out).write_text(json.dumps(res["items"], ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"items 초안: {a.out} · 접수 {len(res['items'])}건"
                  + (f" · 이미 등록되어 건너뜀 {len(res['skipped'])}건" if res["skipped"] else ""))
            for n in res["notes"]:
                print("- " + n)
        else:
            items = scan_items(Path(a.folder))
            Path(a.out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"items 틀: {a.out} · 영수증 {len(items)}개")
    except (ValueError, LayoutError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run_cli(main)
