"""
RCMS 집행 누적 엑셀 관리 스크립트
- 신규 파일 자동 생성, 기존 파일은 쓰기 전 백업
- 상세내역 시트에 행 추가 (중복 체크 포함)
- 비목별집계 시트 자동 갱신

사용법:
    python update_excel.py --file "C:/경로/RCMS집행.xlsx" --data-file entries.json
    python update_excel.py --file "C:/경로/RCMS집행.xlsx" --data-file entries.json --check   # 쓰지 않고 중복·누락만 확인
    python update_excel.py --file "C:/경로/RCMS집행.xlsx" --data '[{"비목":"연구재료비",...}]'

종료코드: 0 정상 / 1 입력 오류 / 2 엑셀 파일이 열려 있음
"""

import argparse
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from datetime import date, datetime

# Windows 콘솔(cp949)에서도 한글·기호 출력이 깨지거나 멈추지 않게 한다
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl이 설치되지 않았습니다. 먼저 설치하세요: python -m pip install openpyxl")
    sys.exit(1)


# ── 상수 ──────────────────────────────────────────────────────────────────────

DETAIL_SHEET = "상세내역"
SUMMARY_SHEET = "비목별집계"

DETAIL_HEADERS = [
    "등록일시", "PDF파일명", "비목", "항목명", "집행일자",
    "금액", "단가", "수량", "거래처", "담당자",
    "적요", "RCMS등록", "RCMS실패사유", "비고",
    # 1.1.0에서 추가 (기존 파일은 머리글만 덧붙임)
    "세목", "증빙구분", "공급가액", "부가세", "사업자번호", "승인번호",
]
COL = {h: i + 1 for i, h in enumerate(DETAIL_HEADERS)}
COL_WIDTHS = [16, 24, 12, 24, 12, 14, 12, 8, 20, 12, 30, 10, 24, 20, 14, 12, 14, 12, 14, 28]
NUMBER_COLS = ["금액", "단가", "수량", "공급가액", "부가세"]
RCMS_STATUS = ("성공", "실패", "수동처리", "등록대기")
REQUIRED = ("비목", "집행일자", "금액")
SKIP_IN_SUMMARY = ("실패", "등록대기")  # 집계에는 실제 등록된 건(성공·수동처리·빈칸)만

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(color="FFFFFF", bold=True)
SUCCESS_FONT = Font(color="00AA00", bold=True)
FAIL_FONT = Font(color="CC0000", bold=True)
PLAIN_FONT = Font()
BOLD_FONT = Font(bold=True)


# ── 값 정리 ──────────────────────────────────────────────────────────────────

def to_int(value):
    """'150,000원', '₩150000', 150000.0 → 150000. 빈 값은 None. 숫자가 아니면 ValueError."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError(f"숫자가 아닙니다: {value!r}")
    if isinstance(value, (int, float)):
        if float(value) != int(value):
            raise ValueError(f"원 단위 정수가 아닙니다: {value!r}")
        return int(value)
    s = re.sub(r"[,\s원₩]", "", str(value))
    if not re.fullmatch(r"-?\d+", s):
        raise ValueError(f"숫자가 아닙니다: {value!r}")
    return int(s)


def to_date_text(value):
    """날짜를 'YYYY-MM-DD' 문자열로. 2026.5.20 / 2026/05/20 / datetime 모두 받는다."""
    if value is None or value == "":
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.isoformat()
    s = str(value).strip()
    m = re.fullmatch(r"(\d{4})\s*[-./년]\s*(\d{1,2})\s*[-./월]\s*(\d{1,2})\s*[.일]?(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?", s)
    if not m:
        raise ValueError(f"날짜 형식이 아닙니다: {value!r} (예: 2026-05-20)")
    y, mo, d = map(int, m.groups())
    return date(y, mo, d).isoformat()


def normalize(entry):
    """입력 1건을 검사·정리한다. (정리된 dict, 오류 목록)"""
    e = dict(entry)
    errors = []
    for k in REQUIRED:
        if e.get(k) in (None, ""):
            errors.append(f"{k} 없음")
    for k in NUMBER_COLS:
        try:
            e[k] = to_int(e.get(k))
        except ValueError as exc:
            errors.append(f"{k}: {exc}")
            e[k] = None
    try:
        e["집행일자"] = to_date_text(e.get("집행일자"))
    except ValueError as exc:
        errors.append(str(exc))
    if e.get("금액") is not None and e["금액"] <= 0:
        errors.append("금액이 0 이하")
    sup, vat, amt = e.get("공급가액"), e.get("부가세"), e.get("금액")
    if sup is not None and vat is not None and amt is not None and sup + vat != amt:
        e["경고"] = f"공급가액+부가세({sup + vat:,}) ≠ 금액({amt:,}) — 부가세 환급 기관이면 금액을 공급가액으로 적었는지 확인"
    status = e.get("RCMS등록", "")
    if status and status not in RCMS_STATUS:
        errors.append(f"RCMS등록 값은 {'/'.join(RCMS_STATUS)} 중 하나")
    return e, errors


def dup_key(pdf_name, exec_date, amount):
    try:
        d = to_date_text(exec_date)
    except ValueError:
        d = str(exec_date or "")
    try:
        a = to_int(amount)
    except ValueError:
        a = amount
    return (str(pdf_name or "").strip(), d, a)


# ── 워크북 ───────────────────────────────────────────────────────────────────

def _style_header(ws, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(1, c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22


def _write_detail_headers(ws):
    for i, h in enumerate(DETAIL_HEADERS, 1):
        ws.cell(1, i, h)
        ws.column_dimensions[get_column_letter(i)].width = COL_WIDTHS[i - 1]
    _style_header(ws, len(DETAIL_HEADERS))
    ws.freeze_panes = "A2"


def ensure_detail_headers(ws):
    """옛 파일(14열)은 뒤에 새 머리글을 덧붙인다. 머리글이 다르면 멈춘다."""
    if ws.max_row == 1 and all(c.value is None for c in ws[1]):
        _write_detail_headers(ws)
        return
    current = [ws.cell(1, i).value for i in range(1, len(DETAIL_HEADERS) + 1)]
    for i, h in enumerate(DETAIL_HEADERS):
        if current[i] is None:
            ws.cell(1, i + 1, h)
            ws.column_dimensions[get_column_letter(i + 1)].width = COL_WIDTHS[i]
        elif current[i] != h:
            raise SystemExit(
                f"오류: '{DETAIL_SHEET}' 시트 {get_column_letter(i + 1)}1 머리글이 '{current[i]}'입니다"
                f"(예상 '{h}'). 이 스크립트가 만든 파일이 아니면 새 파일 경로를 주세요."
            )
    _style_header(ws, len(DETAIL_HEADERS))


def _write_summary_headers(ws):
    for i, h in enumerate(["비목", "집행건수", "집행금액합계", "최근집행일"], 1):
        ws.cell(1, i, h)
    _style_header(ws, 4)
    for col, w in zip("ABCD", [16, 10, 16, 14]):
        ws.column_dimensions[col].width = w


def create_workbook():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = DETAIL_SHEET
    _write_detail_headers(ws)
    _write_summary_headers(wb.create_sheet(SUMMARY_SHEET))
    return wb


def open_workbook(path):
    if not os.path.exists(path):
        return create_workbook(), True
    wb = openpyxl.load_workbook(path)
    if DETAIL_SHEET not in wb.sheetnames:
        _write_detail_headers(wb.create_sheet(DETAIL_SHEET, 0))
    else:
        ensure_detail_headers(wb[DETAIL_SHEET])
    if SUMMARY_SHEET not in wb.sheetnames:
        _write_summary_headers(wb.create_sheet(SUMMARY_SHEET))
    return wb, False


def existing_keys(ws):
    keys = {}
    for r in range(2, ws.max_row + 1):
        pdf = ws.cell(r, COL["PDF파일명"]).value
        d = ws.cell(r, COL["집행일자"]).value
        a = ws.cell(r, COL["금액"]).value
        if pdf is None and d is None and a is None:
            continue
        keys.setdefault(dup_key(pdf, d, a), r)
    return keys


def append_entry(ws, e, registered_at):
    r = ws.max_row + 1
    values = {h: e.get(h) for h in DETAIL_HEADERS}
    values["등록일시"] = e.get("등록일시") or registered_at
    for h, v in values.items():
        ws.cell(r, COL[h], "" if v is None and h not in NUMBER_COLS else v)
    status = ws.cell(r, COL["RCMS등록"])
    if status.value == "성공":
        status.font = SUCCESS_FONT
    elif status.value == "실패":
        status.font = FAIL_FONT
    for h in NUMBER_COLS:
        ws.cell(r, COL[h]).number_format = "#,##0"
    return r


def rebuild_summary(wb):
    """비목별집계 시트를 상세내역 기준으로 다시 쓴다. 기존 비목 순서는 유지."""
    ws_d, ws_s = wb[DETAIL_SHEET], wb[SUMMARY_SHEET]

    order = []
    for r in range(2, ws_s.max_row + 1):
        v = ws_s.cell(r, 1).value
        if v and v != "합계":
            order.append(v)

    totals, counts, last = defaultdict(int), defaultdict(int), defaultdict(str)
    for r in range(2, ws_d.max_row + 1):
        bimok = ws_d.cell(r, COL["비목"]).value
        if not bimok or ws_d.cell(r, COL["RCMS등록"]).value in SKIP_IN_SUMMARY:
            continue
        try:
            amount = to_int(ws_d.cell(r, COL["금액"]).value) or 0
        except ValueError:
            amount = 0
        try:
            d = to_date_text(ws_d.cell(r, COL["집행일자"]).value)
        except ValueError:
            d = ""
        totals[bimok] += amount
        counts[bimok] += 1
        last[bimok] = max(last[bimok], d)

    if ws_s.max_row > 1:
        ws_s.delete_rows(2, ws_s.max_row - 1)

    r = 2
    for bimok in dict.fromkeys(order + list(totals)):
        if bimok not in totals:
            continue
        ws_s.cell(r, 1, bimok)
        ws_s.cell(r, 2, counts[bimok])
        ws_s.cell(r, 3, totals[bimok]).number_format = "#,##0"
        ws_s.cell(r, 4, last[bimok])
        r += 1
    ws_s.cell(r, 1, "합계").font = BOLD_FONT
    ws_s.cell(r, 2, sum(counts.values())).font = BOLD_FONT
    c = ws_s.cell(r, 3, sum(totals.values()))
    c.number_format = "#,##0"
    c.font = BOLD_FONT
    return sum(counts.values()), sum(totals.values())


def backup(path, now):
    folder = os.path.join(os.path.dirname(os.path.abspath(path)), "백업")
    os.makedirs(folder, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    dst = os.path.join(folder, f"{stem}_{now:%Y%m%d-%H%M%S}.xlsx")
    shutil.copy2(path, dst)
    return dst


def check_writable(path):
    """엑셀에서 열려 있으면(Windows 잠금) 종료코드 2."""
    if not os.path.exists(path):
        return
    lock = os.path.join(os.path.dirname(os.path.abspath(path)), "~$" + os.path.basename(path))
    try:
        with open(path, "r+b"):
            pass
    except PermissionError:
        print("엑셀에서 파일을 닫은 뒤 다시 실행하세요")
        sys.exit(2)
    if os.path.exists(lock):
        print("엑셀에서 파일을 닫은 뒤 다시 실행하세요 (잠금 파일 ~$ 가 남아 있으면 엑셀을 닫은 뒤 지우세요)")
        sys.exit(2)


# ── 메인 ─────────────────────────────────────────────────────────────────────

def run(file_path, entries, check_only=False, now=None):
    now = now or datetime.now()
    registered_at = now.strftime("%Y-%m-%d %H:%M")
    if not check_only:
        check_writable(file_path)
    wb, is_new = open_workbook(file_path)
    ws = wb[DETAIL_SHEET]
    keys = existing_keys(ws)

    result = {"추가": [], "중복": [], "오류": [], "경고": []}
    for i, raw in enumerate(entries, 1):
        e, errors = normalize(raw)
        label = f"#{i} {e.get('항목명') or e.get('적요') or ''} / {e.get('집행일자')} / " + (
            f"{e['금액']:,}원" if isinstance(e.get("금액"), int) else f"{raw.get('금액')}")
        if errors:
            result["오류"].append(f"{label} — {', '.join(errors)}")
            continue
        k = dup_key(e.get("PDF파일명"), e["집행일자"], e["금액"])
        if k in keys and not raw.get("force"):
            where = f"{keys[k]}행" if isinstance(keys[k], int) else keys[k]
            result["중복"].append(f"{label} — 기존 {where}와 PDF파일명·집행일자·금액 같음")
            continue
        if e.get("경고"):
            result["경고"].append(f"{label} — {e['경고']}")
        keys[k] = f"이번 #{i}"
        if not check_only:
            append_entry(ws, e, registered_at)
        result["추가"].append(label)

    mode = "확인만(쓰지 않음)" if check_only else ("신규 파일" if is_new else "기존 파일")
    print(f"{mode}: {file_path}")
    labels = {"추가": "+ 추가 예정" if check_only else "+ 추가", "중복": "= 중복 건너뜀",
              "오류": "! 오류(쓰지 않음)", "경고": "? 확인 필요"}
    for title, tag in labels.items():
        for line in result[title]:
            print(f"  {tag}: {line}")

    if check_only:
        print(f"\n추가 예정 {len(result['추가'])}건 / 중복 {len(result['중복'])}건 / 오류 {len(result['오류'])}건")
        return result

    if result["추가"] or is_new:
        bak = None if is_new else backup(file_path, now)
        n, total = rebuild_summary(wb)
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        wb.save(file_path)
        print(f"\n저장 완료: {file_path}" + (f" (백업: {bak})" if bak else ""))
        print(f"  누적 {n}건 · 합계 {total:,}원")
    else:
        print("\n추가할 건이 없어 파일을 바꾸지 않았습니다.")
    print(f"  추가 {len(result['추가'])}건 / 중복 건너뜀 {len(result['중복'])}건 / 오류 {len(result['오류'])}건")
    return result


def main():
    parser = argparse.ArgumentParser(description="RCMS 집행 엑셀 누적 관리")
    parser.add_argument("--file", required=True, help="엑셀 파일 경로 (.xlsx)")
    parser.add_argument("--data", help="JSON 배열 문자열")
    parser.add_argument("--data-file", help="JSON 배열 파일 경로 (Windows에서는 이쪽을 권장)")
    parser.add_argument("--check", action="store_true", help="쓰지 않고 중복·누락만 확인")
    args = parser.parse_args()

    try:
        if args.data:
            entries = json.loads(args.data)
        elif args.data_file:
            with open(args.data_file, "r", encoding="utf-8-sig") as f:
                entries = json.load(f)
        else:
            print("오류: --data 또는 --data-file 중 하나를 지정하세요.")
            sys.exit(1)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"오류: JSON을 읽지 못했습니다 — {exc}")
        sys.exit(1)

    if isinstance(entries, dict):
        entries = [entries]
    if not isinstance(entries, list) or not all(isinstance(x, dict) for x in entries):
        print("오류: JSON은 객체 배열이어야 합니다.")
        sys.exit(1)

    result = run(args.file, entries, check_only=args.check)
    if result["오류"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
