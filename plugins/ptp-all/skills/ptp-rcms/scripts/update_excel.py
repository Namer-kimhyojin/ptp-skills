"""
RCMS 예산집행 누적 엑셀 관리 스크립트
- 신규 파일 자동 생성
- 상세내역 시트에 행 추가 (중복 체크 포함)
- 비목별집계 시트 자동 갱신

사용법:
    python update_excel.py --file "C:/경로/예산관리.xlsx" --data '[{"비목":"재료비",...}]'
    python update_excel.py --file "C:/경로/예산관리.xlsx" --data-file entries.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, numbers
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
    "적요", "RCMS등록", "RCMS실패사유", "비고"
]

HEADER_FILL   = PatternFill("solid", fgColor="1F3864")
HEADER_FONT   = Font(color="FFFFFF", bold=True)
SUCCESS_FONT  = Font(color="00AA00", bold=True)
FAIL_FONT     = Font(color="CC0000", bold=True)


# ── 헬퍼 ─────────────────────────────────────────────────────────────────────

def create_workbook():
    """빈 워크북 생성 및 시트 초기화."""
    wb = openpyxl.Workbook()

    # 상세내역 시트
    ws_detail = wb.active
    ws_detail.title = DETAIL_SHEET
    _write_detail_headers(ws_detail)

    # 비목별집계 시트
    ws_summary = wb.create_sheet(SUMMARY_SHEET)
    _write_summary_headers(ws_summary)

    return wb


def _write_detail_headers(ws):
    ws.append(DETAIL_HEADERS)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22

    col_widths = [16, 24, 12, 24, 12, 14, 12, 8, 20, 12, 30, 10, 24, 20]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _write_summary_headers(ws):
    headers = ["비목", "집행건수", "집행금액합계", "최근집행일"]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
    for col, w in zip(["A", "B", "C", "D"], [16, 10, 16, 14]):
        ws.column_dimensions[col].width = w


def is_duplicate(ws_detail, pdf_name: str, exec_date: str, amount) -> bool:
    """PDF파일명 + 집행일자 + 금액이 모두 같은 행이 있으면 중복."""
    for row in ws_detail.iter_rows(min_row=2, values_only=True):
        if row[1] == pdf_name and str(row[4]) == str(exec_date) and row[5] == amount:
            return True
    return False


def append_entry(ws_detail, entry: dict, registered_at: str):
    """상세내역 시트에 1행 추가."""
    row_data = [
        registered_at,
        entry.get("PDF파일명", ""),
        entry.get("비목", ""),
        entry.get("항목명", ""),
        entry.get("집행일자", ""),
        entry.get("금액", 0),
        entry.get("단가", None),
        entry.get("수량", None),
        entry.get("거래처", ""),
        entry.get("담당자", ""),
        entry.get("적요", ""),
        entry.get("RCMS등록", ""),
        entry.get("RCMS실패사유", ""),
        entry.get("비고", ""),
    ]
    ws_detail.append(row_data)

    # RCMS등록 셀 색상
    last_row = ws_detail.max_row
    rcms_cell = ws_detail.cell(last_row, 12)
    if rcms_cell.value == "성공":
        rcms_cell.font = SUCCESS_FONT
    elif rcms_cell.value == "실패":
        rcms_cell.font = FAIL_FONT

    # 금액 숫자 서식
    for col in [6, 7, 8]:
        cell = ws_detail.cell(last_row, col)
        if cell.value is not None:
            cell.number_format = "#,##0"


def rebuild_summary(wb):
    """비목별집계 시트를 상세내역 기준으로 재계산."""
    ws_detail  = wb[DETAIL_SHEET]
    ws_summary = wb[SUMMARY_SHEET]

    # 기존 데이터 행 삭제 (헤더 제외)
    for row in list(ws_summary.iter_rows(min_row=2)):
        for cell in row:
            cell.value = None

    # 비목별 집계
    from collections import defaultdict
    totals   = defaultdict(int)
    counts   = defaultdict(int)
    max_date = defaultdict(str)

    for row in ws_detail.iter_rows(min_row=2, values_only=True):
        if not row[2]:  # 비목 없으면 건너뜀
            continue
        bimok  = row[2]
        amount = row[5] or 0
        date   = str(row[4]) if row[4] else ""

        totals[bimok]  += amount
        counts[bimok]  += 1
        if date > max_date[bimok]:
            max_date[bimok] = date

    # 기존 비목 순서 유지하면서 갱신
    existing_bimoks = []
    for row in ws_summary.iter_rows(min_row=2):
        val = row[0].value
        if val:
            existing_bimoks.append(val)

    all_bimoks = list(dict.fromkeys(existing_bimoks + list(totals.keys())))

    write_row = 2
    grand_total = 0
    for bimok in all_bimoks:
        if bimok not in totals:
            continue
        ws_summary.cell(write_row, 1, bimok)
        ws_summary.cell(write_row, 2, counts[bimok])
        total_cell = ws_summary.cell(write_row, 3, totals[bimok])
        total_cell.number_format = "#,##0"
        ws_summary.cell(write_row, 4, max_date.get(bimok, ""))
        grand_total += totals[bimok]
        write_row += 1

    # 합계 행
    ws_summary.cell(write_row, 1, "합계")
    ws_summary.cell(write_row, 1).font = Font(bold=True)
    grand_cell = ws_summary.cell(write_row, 3, grand_total)
    grand_cell.number_format = "#,##0"
    grand_cell.font = Font(bold=True)
    ws_summary.cell(write_row, 2, sum(counts.values())).font = Font(bold=True)


# ── 메인 ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="RCMS 예산집행 엑셀 누적 관리")
    parser.add_argument("--file",      required=True, help="엑셀 파일 경로 (.xlsx)")
    parser.add_argument("--data",      help="JSON 배열 문자열")
    parser.add_argument("--data-file", help="JSON 배열 파일 경로")
    args = parser.parse_args()

    # 데이터 로드
    if args.data:
        entries = json.loads(args.data)
    elif args.data_file:
        with open(args.data_file, "r", encoding="utf-8") as f:
            entries = json.load(f)
    else:
        print("오류: --data 또는 --data-file 중 하나를 지정하세요.")
        sys.exit(1)

    if isinstance(entries, dict):
        entries = [entries]

    # 워크북 열기 또는 신규 생성
    file_path = args.file
    if os.path.exists(file_path):
        wb = openpyxl.load_workbook(file_path)
        if DETAIL_SHEET not in wb.sheetnames:
            ws = wb.create_sheet(DETAIL_SHEET, 0)
            _write_detail_headers(ws)
        if SUMMARY_SHEET not in wb.sheetnames:
            ws = wb.create_sheet(SUMMARY_SHEET)
            _write_summary_headers(ws)
        print(f"기존 파일 열기: {file_path}")
    else:
        wb = create_workbook()
        print(f"신규 파일 생성: {file_path}")

    ws_detail = wb[DETAIL_SHEET]
    registered_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    added = 0
    skipped = 0

    for entry in entries:
        pdf_name  = entry.get("PDF파일명", "")
        exec_date = entry.get("집행일자", "")
        amount    = entry.get("금액", 0)

        if is_duplicate(ws_detail, pdf_name, exec_date, amount):
            print(f"  ⏭  중복 건너뜀: {entry.get('항목명','')} / {exec_date} / {amount:,}원")
            skipped += 1
            continue

        append_entry(ws_detail, entry, registered_at)
        print(f"  ✅ 추가: {entry.get('항목명','')} / {exec_date} / {amount:,}원")
        added += 1

    rebuild_summary(wb)

    # 저장 (디렉토리 없으면 생성)
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    wb.save(file_path)

    print(f"\n저장 완료: {file_path}")
    print(f"  추가 {added}건 / 중복 건너뜀 {skipped}건")


if __name__ == "__main__":
    main()
