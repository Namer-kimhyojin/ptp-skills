#!/usr/bin/env python3
"""처음 시작: 사업계획서에서 뽑은 setup.json → 새 사업비 현황 엑셀.

  python init_workbook.py check    setup.json                    # 확인표(쓰지 않음)
  python init_workbook.py create   setup.json 사업비.xlsx         # 승인 후 만들기
  python init_workbook.py create   setup.json 사업비.xlsx --replace [--rename r.json]
                                   # 다시 만들기: 백업 후 집행내역·집행예정을 옮김
  python init_workbook.py diff     setup.json 사업비.xlsx [--rename r.json] [--out changes.json]
                                   # 새 계획 ↔ 현재 파일 → 예산변경(안)
  python init_workbook.py accounts 옛사업비.xlsx > 계정표.json    # 세세목 → 재단계정
  python init_workbook.py restyle  사업비.xlsx [--info 정보.json]   # 이미 쓰는 파일에 새 디자인(백업 후)
  python init_workbook.py google   setup.json 구글폴더             # 구글 시트판: 메뉴 스크립트·설치 안내

setup.json
  {"사업명": "OO 지원 사업", "사업기간": ["2026-03-01", "2026-12-31"], "연도": 2026,
   "재원": {"국비": 60000000, "시비": 40000000},
   "비목표": [{"비목": "직접비", "세목": "운영", "세세목": "행사 대행", "재단계정": "위탁용역비",
              "예산": 50000000, "재원": {"국비": 30000000, "시비": 20000000}, "근거": "계획서 p.12 예산표"}],
   "검산": {"합계": 100000000, "직접비": 65000000, "간접비/경비": 5000000},
   "요약표": [{"비목": "직접비", "세목": "운영", "예산": 60000000}],
   "계정표": {"회의비": "회의행사비"}, "출처": "사업계획서.pdf",
   "원장": "google", "사업정보": {"주관부서": "OO팀", "정산시스템": "e나라도움"}, "계정기준": "재단계정기준.json"}
- 필수: 사업명·사업기간·비목표(비목·세목·세세목·예산). 금액은 원 단위 정수
- 줄 재원: 계획서가 줄마다 재원을 나누면 적는다 → 줄 합 = 예산, 재원별 줄 합 = 재원표
- 검산: 계획서에 적힌 합계·비목 소계('비목/세목' 도 됨) → 줄 합계와 대조
  값을 {"계": n, "국비": a, "시비": b} 로 주면 계획서 표의 재원 나눔(a+b=n)도 검산
- 요약표: 계획서 앞쪽 요약 사업비 구성 → 비목 금액이 다르면 문제, 세목 나눔만 다르면 알림
- 계정표: 빈 재단계정을 채움(띄어쓰기·문장부호만 다른 이름도 같은 것으로)
- 원장: google(구글 시트+드라이브, 권장) | excel(엑셀 파일+PC 폴더). 다른 쪽 만들기 명령은 --also 없이는 거부
- 사업정보: 주관부서·담당자·전담기관·정산시스템·증빙규칙 등 → 확인표·대시보드(구글 요약) 머리에 보임
- 계정기준: 재단 자체 예산계정 목록 JSON(사용자 PC, accounts.py) → 기준에 없는 계정은 문제, 빈 계정은 추천
- 비목표 순서 = 집행현황 줄 순서 = 증빙 폴더 번호. 같은 비목은 붙여 적는다

만드는 것(assets/template.xlsx 기반)
- 집행현황: 제목·사업기간·사업비 문구, 비목별 세세목 줄 + 소계 + 합계(수식), 병합·조건부 서식·인쇄 범위
- 비고: 관항목 표(비목표), 재원 표
- 집행내역: 빈 표 + 거래일 열(항상), 재원구분 열(재원 2가지 이상)
- 지출분석: 연도
- 예산근거: 줄마다 예산·줄 재원·재단계정·근거, 출처 파일
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accounts  # noqa: E402
import design  # noqa: E402
from budget_model import LEDGER_KEYS, _has_data  # noqa: E402
from inspect_workbook import DATE_KEYS, inspect  # noqa: E402
from organize_evidence import link_formula  # noqa: E402
from xlsx_io import Book, Editor, Formula, LockedError, _esc, backup, col_to_idx, idx_to_col, is_locked, locked_message, split_ref, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.xlsx"
STATUS, LEDGER, CODES, SPEND, BASIS = "집행현황", "집행내역", "비고", "지출분석", "예산근거"
AUTO_COLS = ("연번", "비목", "세목")  # 새 표 수식이 채우는 열
FIRST = 8          # 집행현황 첫 세세목 줄
LEDGERS = {"google": "구글 시트+드라이브", "excel": "엑셀 파일+PC 폴더"}
SUMIFS_NAME = "집행 합계가 틀리게 잡히는 이름(=·<·> 로 시작, *·?·~ 포함) → 그 글자를 빼거나 바꾸기"


def _breaks_sumifs(v) -> bool:
    """집행 합계 SUMIFS(엑셀·구글 모두)가 =·<·> 를 비교 기호로, *·?·~ 를 와일드카드로 읽는 이름."""
    t = str(v or "")
    return bool(re.match(r"\s*[=<>]", t) or re.search(r"[*?~]", t))


UNASSIGNED_FUND = "재원 미지정"  # budget_model.UNASSIGNED 와 같은 말
MAX_FUNDS = 4      # 비고 시트 재원 표 자리(F4:F7)


def _date(v) -> date | None:
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        return None


def _is_won(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def check_setup(s: dict) -> dict:
    """빠진 값·합계 불일치 등을 찾는다. problems 가 비어야 만들 수 있다."""
    problems = []
    if not str(s.get("사업명") or "").strip():
        problems.append("사업명 없음")
    p = s.get("사업기간") or []
    start, end = (_date(p[0]), _date(p[1])) if len(p) == 2 else (None, None)
    if not (start and end):
        problems.append('사업기간 없음 또는 형식 오류 (예: ["2026-03-01", "2026-12-31"])')
    elif start > end:
        problems.append("사업기간 시작일이 종료일보다 늦음")
    lines = [dict(x) for x in s.get("비목표") or []]
    if not lines:
        problems.append("비목표 없음")
    auto_accounts = _fill_accounts(lines, s.get("계정표"))
    ledger = s.get("원장")
    if ledger is not None and not (isinstance(ledger, str) and ledger in LEDGERS):
        problems.append(f"원장은 google 또는 excel (지금: {ledger!r})")
        ledger = None
    info = s.get("사업정보") or {}
    if not isinstance(info, dict):
        problems.append(f"사업정보는 {{이름: 값}} 모양 (지금: {info!r})")
        info = {}
    account_notes = _check_accounts(lines, s.get("계정기준"), problems)
    by_cat: dict[str, int] = {}
    for i, x in enumerate(lines, 1):
        name = x.get("세세목") or f"{i}번 줄"
        if not all(str(x.get(k) or "").strip() for k in ("비목", "세목", "세세목")):
            problems.append(f"{i}번 줄: 비목·세목·세세목 중 빈 칸")
        if _breaks_sumifs(x.get("세세목")):
            problems.append(f"{i}번 줄 '{name}': {SUMIFS_NAME}")
        if _breaks_sumifs(x.get("재단계정")):  # 재단계정별 표도 SUMIFS(계정) 로 더한다
            problems.append(f"{i}번 줄 '{name}': 재단계정 '{x['재단계정']}': {SUMIFS_NAME}")
        if re.search(r"소계|합\s*계", str(x.get("세세목") or "")):
            problems.append(f"{i}번 줄 '{name}': 소계·합계 줄은 비목표에서 뺀다")
        if not _is_won(x.get("예산")):
            problems.append(f"{i}번 줄 '{name}': 예산이 원 단위 양의 정수가 아님 ({x.get('예산')!r})")
        else:
            by_cat[x["비목"]] = by_cat.get(x["비목"], 0) + x["예산"]
    for name, n in Counter(x.get("세세목") for x in lines if x.get("세세목")).items():
        if n > 1:
            problems.append(f"세세목 중복: {name} ({n}번)")
    order = [x.get("비목") for x in lines]
    runs = [k for i, k in enumerate(order) if i == 0 or order[i - 1] != k]
    for k, n in Counter(runs).items():
        if n > 1:
            problems.append(f"비목 '{k}' 줄이 떨어져 있음 → 같은 비목끼리 붙여 적기")
    total = sum(by_cat.values())
    funds = s.get("재원") or {}
    if not funds and any(x.get("재원") for x in lines):  # 재원표 없이 줄별 재원만 → 줄 합으로 재원표를 만든다
        for x in lines:
            for k, v in (x.get("재원") or {}).items():
                if isinstance(v, int) and not isinstance(v, bool):
                    funds[k] = funds.get(k, 0) + v
    for k in funds:  # 줄 합으로 만든 재원표도 같은 검사(재원별 집행도 SUMIFS 로 더한다)
        if _breaks_sumifs(k):
            problems.append(f"재원 '{k}': {SUMIFS_NAME}")
    if len(funds) > MAX_FUNDS:
        problems.append(f"재원은 {MAX_FUNDS}가지까지 ({len(funds)}가지)")
    bad = [k for k, v in funds.items() if not _is_won(v)]
    for k in bad:
        problems.append(f"재원 '{k}': 금액이 원 단위 양의 정수가 아님 ({funds[k]!r})")
    fund_total = sum(v for v in funds.values() if _is_won(v))
    if funds and not bad and fund_total != total:
        problems.append(f"재원 합계 {fund_total:,}원 ≠ 예산 합계 {total:,}원")
    problems += _check_line_funds(lines, funds)
    problems += _check_totals(s.get("검산") or {}, lines, by_cat, total)
    p2, notes = _check_summary(s.get("요약표") or [], lines, by_cat)
    return {"lines": lines, "by_비목": by_cat, "total": total, "funds": funds,
            "fund_total": fund_total, "problems": problems + p2, "notes": notes,
            "auto_accounts": auto_accounts, "line_funds": any(x.get("재원") for x in lines),
            "ledger": ledger, "info": dict(info), "account_notes": account_notes}


def _check_accounts(lines: list[dict], src, problems: list[str]) -> list[str]:
    """재단계정 기준이 있으면: 기준에 없는 계정은 문제, 빈 계정은 추천(사용자 확인). 반환 = 추천 알림."""
    if not src:
        return []
    try:
        std = accounts.load(src)
    except ValueError as e:
        problems.append(f"재단계정 기준을 읽지 못함: {e}")
        return []
    names = {accounts.norm(x["이름"]) for x in std}
    notes = []
    for i, x in enumerate(lines, 1):
        acc, name = x.get("재단계정"), x.get("세세목") or f"{i}번 줄"
        if acc and accounts.norm(acc) not in names:
            problems.append(f"{i}번 줄 '{name}': 재단계정 '{acc}' 이(가) 재단 기준에 없음")
        elif not acc and x.get("세세목"):
            c = accounts.suggest(x["세세목"], std)
            notes.append(f"{i}번 줄 '{name}': 재단계정 비어 있음 → " + (f"추천: {', '.join(c)}" if c else "추천 없음(기준에서 고르기)"))
    return notes


def _other_ledger(chk: dict, mine: str, also: bool) -> None:
    """원장을 하나로: setup.json 원장이 다른 쪽이면 만들지 않는다(also=True 면 둘 다 쓰기로 한 것)."""
    want = chk.get("ledger")
    if want and want != mine and not also:
        cmd = "google" if want == "google" else "create"
        raise ValueError(f"이 사업은 {'구글' if want == 'google' else '엑셀'} 원장입니다(setup.json 원장: {LEDGERS[want]}) "
                         f"→ {cmd} 명령을 쓰세요. 그래도 {'엑셀' if mine == 'excel' else '구글'}판을 따로 두려면 --also")


def _fill_accounts(lines: list[dict], table) -> list[tuple[str, str]]:
    """재단계정이 빈 줄을 계정표({세세목: 계정})로 채운다. 띄어쓰기·문장부호만 다른 이름도 같은 것으로 본다."""
    if not table:
        return []
    if isinstance(table, str):
        table = json.loads(Path(table).read_text(encoding="utf-8"))
    by_norm = {accounts.norm(k): v for k, v in table.items()}
    out = []
    for x in lines:
        acc = by_norm.get(accounts.norm(x.get("세세목")))
        if not x.get("재단계정") and acc:
            x["재단계정"] = acc
            out.append((x["세세목"], acc))
    return out


def _check_line_funds(lines: list[dict], funds: dict) -> list[str]:
    """줄마다 재원 나눔({"국비": n, "시비": m})이 있으면: 줄 합 = 예산, 재원별 줄 합 = 재원표."""
    if not any(x.get("재원") for x in lines):
        return []
    out = []
    if not all(x.get("재원") for x in lines):
        out.append("줄별 재원이 일부 줄에만 있음 → 모든 줄에 적거나 모두 뺀다")
    for i, x in enumerate(lines, 1):
        lf = x.get("재원") or {}
        name = x.get("세세목") or f"{i}번 줄"
        for k, v in lf.items():
            if funds and k not in funds:
                out.append(f"재원표에 없는 재원 '{k}' ({name})")
            if not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
                out.append(f"{i}번 줄 '{name}': 재원 '{k}' 금액이 원 단위 정수가 아님 ({v!r})")
        sm = sum(v for v in lf.values() if isinstance(v, int))
        if lf and _is_won(x.get("예산")) and sm != x["예산"]:
            out.append(f"{i}번 줄 '{name}': 재원 합 {sm:,}원 ≠ 예산 {x['예산']:,}원")
    for k, v in funds.items():
        col = sum(x.get("재원", {}).get(k, 0) for x in lines if isinstance(x.get("재원", {}).get(k, 0), int))
        if _is_won(v) and col != v:
            out.append(f"재원 '{k}' 줄 합계 {col:,}원 ≠ 재원표 {v:,}원")
    return out


def _check_totals(plan: dict, lines: list[dict], by_cat: dict, total: int) -> list[str]:
    """검산: 계획서에 적힌 합계·비목 소계·'비목/세목' 소계와 줄 합계 비교."""
    out = []
    for k, v in plan.items():
        if isinstance(v, dict):  # {"계": n, "도비": a, "시비": b} — 계획서 표 안의 재원 나눔도 맞는지
            parts = sum(x for f, x in v.items() if f != "계" and isinstance(x, int))
            if "계" in v and parts and parts != v["계"]:
                out.append(f"검산 '{k}': 재원 합 {parts:,}원 ≠ 계 {v['계']:,}원")
            v = v.get("계", parts)
        if k == "합계":
            got = total
        elif "/" in k:
            b, m = k.split("/", 1)
            hit = [x["예산"] for x in lines if x.get("비목") == b and x.get("세목") == m and _is_won(x.get("예산"))]
            got = sum(hit) if hit else None
        else:
            got = by_cat.get(k)
        if got is None:
            out.append(f"검산 '{k}': 비목표에 없음")
        elif got != v:
            out.append(f"검산 '{k}': 계획서 {v:,}원 ≠ 줄 합계 {got:,}원")
    return out


def _check_summary(summary: list[dict], lines: list[dict], by_cat: dict) -> tuple[list[str], list[str]]:
    """요약표(계획서 앞쪽 요약 사업비 구성)와 비목표 대조. 비목 금액 차이 = 문제, 세목 나눔만 다름 = 알림."""
    if not summary:
        return [], []
    problems, notes = [], []
    s_cat: dict[str, int] = {}
    s_sub: dict[str, dict[str, int]] = {}
    for r in summary:
        s_cat[r["비목"]] = s_cat.get(r["비목"], 0) + r["예산"]
        s_sub.setdefault(r["비목"], {})[r["세목"]] = s_sub.get(r["비목"], {}).get(r["세목"], 0) + r["예산"]
    l_sub: dict[str, dict[str, int]] = {}
    for x in lines:
        if _is_won(x.get("예산")):
            d = l_sub.setdefault(x.get("비목"), {})
            d[x.get("세목")] = d.get(x.get("세목"), 0) + x["예산"]
    for b in list(dict.fromkeys(list(s_cat) + list(by_cat))):
        sv, lv = s_cat.get(b, 0), by_cat.get(b, 0)
        if sv != lv:
            problems.append(f"요약표 '{b}' {sv:,}원 ≠ 비목표 {lv:,}원")
            continue
        if set(s_sub[b]) != set(l_sub.get(b, {})):  # 줄 순서만 다른 것은 같은 구분으로 보고 금액을 대조한다
            notes.append(f"요약표 '{b}' 세목 구분이 다름: 요약표 {'·'.join(s_sub[b])} / 비목표 {'·'.join(l_sub.get(b, {}))}"
                         " → 어느 쪽으로 할지 사용자 확인")
        else:
            for m, v in s_sub[b].items():
                if l_sub[b][m] != v:
                    problems.append(f"요약표 '{b}/{m}' {v:,}원 ≠ 비목표 {l_sub[b][m]:,}원")
    return problems, notes


# ---------- 쓰기 도우미 ----------

def _money(v: int) -> str:
    return f"{v // 1_000_000:,}백만원" if v % 1_000_000 == 0 else f"{v:,}원"


def _months(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + b.month - a.month + 1


def _cell(ref: str, style: int | None, value=None, formula: str | None = None) -> str:
    s = f' s="{style}"' if style is not None else ""
    if formula is not None:
        return f'<c r="{ref}"{s}><f>{_esc(formula)}</f></c>'
    if value is None or value == "":
        return f'<c r="{ref}"{s}/>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"{s}><v>{value}</v></c>'
    return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{_esc(str(value))}</t></is></c>'


def _row_styles(xml: str, r: int) -> dict[str, int]:
    m = re.search(r'<row r="%d"[^>]*>(.*?)</row>' % r, xml, re.S)
    return {c: int(s) for c, s in re.findall(r'<c r="([A-Z]+)\d+" s="(\d+)"', m.group(1))} if m else {}


def _set_row(xml: str, r: int, cells: dict[str, str], drop: set[str], new_attrs: str) -> str:
    """r행에서 drop 열 칸을 지우고 cells({열: 칸 XML})를 열 순서대로 넣는다. 행이 없으면 만든다."""
    m = re.search(r'<row r="%d"(?:\s[^>]*?)?(?:/>|>.*?</row>)' % r, xml, re.S)
    if m:
        head = re.match(r"<row\b[^>]*?(?=/?>)", m.group(0)).group(0)
        inner = re.search(r">(.*)</row>$", m.group(0), re.S)
        inner = inner.group(1) if inner and not m.group(0).endswith("/>") else ""
    else:
        head, inner = f'<row r="{r}"{new_attrs}', ""
    old = {c: x for x, c in ((x, re.match(r'<c r="([A-Z]+)', x).group(1))
                             for x in re.findall(r'<c r="[A-Z]+\d+"(?:\s[^>]*?)?(?:/>|>.*?</c>)', inner, re.S))}
    for c in drop:
        old.pop(c, None)
    old.update(cells)
    body = "".join(old[c] for c in sorted(old, key=col_to_idx))
    row = f"{head}>{body}</row>"
    if m:
        return xml[: m.start()] + row + xml[m.end():]
    pos = xml.index("</sheetData>")
    for rm in re.finditer(r'<row r="(\d+)"', xml):
        if int(rm.group(1)) > r:
            pos = rm.start()
            break
    return xml[:pos] + row + xml[pos:]


# ---------- 시트별 ----------

def _status_rows(lines: list[dict], xml: str) -> tuple[str, list[str], int]:
    """집행현황 8행부터의 행 XML, 병합 목록, 합계 행 번호."""
    st_first, st_cont, st_new_sub = _row_styles(xml, 8), _row_styles(xml, 9), _row_styles(xml, 10)
    st_sub, st_total = _row_styles(xml, 17), _row_styles(xml, 24)
    groups: list[list[dict]] = []
    for x in lines:
        if groups and groups[-1][0]["비목"] == x["비목"]:
            groups[-1].append(x)
        else:
            groups.append([x])
    total = FIRST + sum(len(g) + 1 for g in groups)
    rows, merges, subs = [], [], []
    attrs = ' spans="1:15" ht="21.75" customHeight="1"'
    r = FIRST
    for g in groups:
        a = r
        run_start = r
        for i, x in enumerate(g):
            new_sub = i == 0 or g[i - 1]["세목"] != x["세목"]
            if new_sub and i:
                if r - 1 > run_start:
                    merges.append(f"B{run_start}:B{r - 1}")
                run_start = r
            st = st_first if i == 0 else st_new_sub if new_sub else st_cont
            E, M = f"E{r}", f"M{r}"
            cells = [
                _cell(f"A{r}", st.get("A"), g[0]["비목"] if i == 0 else None),
                _cell(f"B{r}", st.get("B"), x["세목"] if new_sub else None),
                _cell(f"C{r}", st.get("C"), x["세세목"]),
                _cell(f"D{r}", st.get("D"), x.get("재단계정") or None),
                _cell(E, st.get("E"), x["예산"]),
                _cell(f"F{r}", st.get("F"), formula=f"{E}/$E${total}"),
                _cell(f"G{r}", st.get("G"), formula=f'SUMIFS(집행내역[금액],집행내역[세세목],C{r},집행내역[전표제출],"<>")'),
                _cell(f"H{r}", st.get("H"), formula=f"{E}-G{r}"),
                _cell(f"I{r}", st.get("I"), formula=f"IFERROR(G{r}/{E},0)"),
                _cell(f"J{r}", st.get("J")),
                _cell(f"K{r}", st.get("K"), formula=f"H{r}-J{r}"),
                _cell(f"L{r}", st.get("L"), formula=f"IFERROR((G{r}+J{r})/{E},0)"),
                _cell(M, st.get("M")),
                _cell(f"N{r}", st.get("N"), formula=f'IF({M}="",{E},{M})-G{r}-J{r}'),
                _cell(f"O{r}", st.get("O"), formula=f'IFERROR(G{r}/IF({M}="",{E},{M}),0)'),
            ]
            rows.append(f'<row r="{r}"{attrs}>{"".join(cells)}</row>')
            r += 1
        if r - 1 > run_start:
            merges.append(f"B{run_start}:B{r - 1}")
        b, s = r - 1, r
        sm = lambda c: f"SUM({c}{a}:{c}{b})"
        cells = [
            _cell(f"A{s}", st_sub.get("A")), _cell(f"B{s}", st_sub.get("B"), f"{g[0]['비목']} 소계"),
            _cell(f"C{s}", st_sub.get("C")), _cell(f"D{s}", st_sub.get("D")),
            _cell(f"E{s}", st_sub.get("E"), formula=sm("E")),
            _cell(f"F{s}", st_sub.get("F"), formula=f"E{s}/$E${total}"),
            _cell(f"G{s}", st_sub.get("G"), formula=sm("G")),
            _cell(f"H{s}", st_sub.get("H"), formula=f"E{s}-G{s}"),
            _cell(f"I{s}", st_sub.get("I"), formula=f"IFERROR(G{s}/E{s},0)"),
            _cell(f"J{s}", st_sub.get("J"), formula=sm("J")),
            _cell(f"K{s}", st_sub.get("K"), formula=f"H{s}-J{s}"),
            _cell(f"L{s}", st_sub.get("L"), formula=f"IFERROR((G{s}+J{s})/E{s},0)"),
            _cell(f"M{s}", st_sub.get("M"), formula=f'SUMPRODUCT((M{a}:M{b}="")*E{a}:E{b})+SUM(M{a}:M{b})'),
            _cell(f"N{s}", st_sub.get("N"), formula=sm("N")),
            _cell(f"O{s}", st_sub.get("O"), formula=f"IFERROR(G{s}/M{s},0)"),
        ]
        rows.append(f'<row r="{s}"{attrs}>{"".join(cells)}</row>')
        merges += [f"A{a}:A{s}", f"B{s}:D{s}"]
        subs.append(s)
        r = s + 1
    t = total
    add = lambda c: "+".join(f"{c}{s}" for s in subs)
    cells = [
        _cell(f"A{t}", st_total.get("A"), "합 계"), _cell(f"B{t}", st_total.get("B")),
        _cell(f"C{t}", st_total.get("C")), _cell(f"D{t}", st_total.get("D")),
        _cell(f"E{t}", st_total.get("E"), formula=add("E")),
        _cell(f"F{t}", st_total.get("F"), formula=f"E{t}/$E${t}"),
        _cell(f"G{t}", st_total.get("G"), formula=add("G")),
        _cell(f"H{t}", st_total.get("H"), formula=f"E{t}-G{t}"),
        _cell(f"I{t}", st_total.get("I"), formula=f"IFERROR(G{t}/E{t},0)"),
        _cell(f"J{t}", st_total.get("J"), formula=add("J")),
        _cell(f"K{t}", st_total.get("K"), formula=f"H{t}-J{t}"),
        _cell(f"L{t}", st_total.get("L"), formula=f"IFERROR((G{t}+J{t})/E{t},0)"),
        _cell(f"M{t}", st_total.get("M"), formula=add("M")),
        _cell(f"N{t}", st_total.get("N"), formula=add("N")),
        _cell(f"O{t}", st_total.get("O"), formula=f"IFERROR(G{t}/M{t},0)"),
    ]
    rows.append(f'<row r="{t}"{attrs}>{"".join(cells)}</row>')
    rows.append(f'<row r="{t + 1}"{attrs}>{_cell(f"M{t + 1}", 116, formula=f"E{t}-M{t}")}</row>')
    merges.append(f"A{t}:C{t}")
    return "".join(rows), merges, t


def _fund_rows(chk: dict, xml: str, t: int) -> tuple[str, list[str], int]:
    """재원 2가지 이상: 합계(t행) 아래 재원별 현황. 집행 = 집행 건마다 적은 재원구분으로 더함(전표제출한 건).
    모양은 양식의 머리글(7행)·세세목 줄(9행)·합계 줄(24행)을 따른다. 반환 = 행 XML, 병합, 마지막 행(없으면 t)."""
    funds = chk["funds"]
    if len(funds) < 2:
        return "", [], t
    head, line, tot = _row_styles(xml, 7), _row_styles(xml, 9), _row_styles(xml, 24)
    attrs = ' spans="1:15" ht="21.75" customHeight="1"'
    label, h = t + 2, t + 3
    rows = [f'<row r="{label}"{attrs}>{_cell(f"A{label}", None, "■ 재원별 현황 (집행 건마다 적은 재원구분 기준)")}</row>']
    names = {"A": "재원", "E": "예산액", "F": "비율(%)", "G": "집행액", "H": "집행잔액", "I": "집행율(%)"}
    # A:D 는 한 칸으로 합친다 → 네 칸 모두 A 모양(테두리가 끊기지 않게)
    sty = lambda st, c: st.get("A") if c in "BCD" else st.get(c)
    rows.append(f'<row r="{h}"{attrs}>' + "".join(_cell(f"{c}{h}", sty(head, c), names.get(c)) for c in "ABCDEFGHI") + "</row>")
    merges = [f"A{h}:D{h}"]
    sumifs = lambda crit: f'SUMIFS(집행내역[금액],집행내역[재원구분],{crit},집행내역[전표제출],"<>")'
    z = h + len(funds) + 2  # 합계 행
    r = h + 1
    for k, v in funds.items():
        cells = [_cell(f"A{r}", line.get("A"), k), *(_cell(f"{c}{r}", sty(line, c)) for c in "BCD"),
                 _cell(f"E{r}", line.get("E"), v), _cell(f"F{r}", line.get("F"), formula=f"E{r}/$E${z}"),
                 _cell(f"G{r}", line.get("G"), formula=sumifs(f"A{r}")),
                 _cell(f"H{r}", line.get("H"), formula=f"E{r}-G{r}"),
                 _cell(f"I{r}", line.get("I"), formula=f"IFERROR(G{r}/E{r},0)")]
        rows.append(f'<row r="{r}"{attrs}>{"".join(cells)}</row>')
        merges.append(f"A{r}:D{r}")
        r += 1
    last_fund, u = r - 1, r
    cells = [_cell(f"A{u}", line.get("A"), UNASSIGNED_FUND), *(_cell(f"{c}{u}", sty(line, c)) for c in "BCDEF"),
             _cell(f"G{u}", line.get("G"),
                   formula='SUMIFS(집행내역[금액],집행내역[재원구분],"",집행내역[세세목],"<>",집행내역[전표제출],"<>")'),
             _cell(f"H{u}", line.get("H")), _cell(f"I{u}", line.get("I"))]
    rows.append(f'<row r="{u}"{attrs}>{"".join(cells)}</row>')
    merges.append(f"A{u}:D{u}")
    cells = [_cell(f"A{z}", tot.get("A"), "합 계"), *(_cell(f"{c}{z}", sty(tot, c)) for c in "BCD"),
             _cell(f"E{z}", tot.get("E"), formula=f"SUM(E{h + 1}:E{last_fund})"),
             _cell(f"F{z}", tot.get("F"), formula=f"E{z}/$E${z}"),
             _cell(f"G{z}", tot.get("G"), formula=f"SUM(G{h + 1}:G{u})"),
             _cell(f"H{z}", tot.get("H"), formula=f"E{z}-G{z}"),
             _cell(f"I{z}", tot.get("I"), formula=f"IFERROR(G{z}/E{z},0)")]
    rows.append(f'<row r="{z}"{attrs}>{"".join(cells)}</row>')
    merges.append(f"A{z}:D{z}")
    return "".join(rows), merges, z


def _header_texts(setup: dict, chk: dict) -> dict:
    """집행현황 맨 위 제목·사업기간·사업비 문구(inspect 가 사업기간 문구를 읽는다)."""
    start, end = _date(setup["사업기간"][0]), _date(setup["사업기간"][1])
    year = int(setup.get("연도") or start.year)
    funds = chk["funds"]
    money = ", ".join(f"({k}) {_money(v)}" for k, v in funds.items()) if funds else _money(chk["total"])
    return {"연도": year, "제목": f"■ {setup['사업명'].strip()} ({year}년도)",
            "기간문구": f"       - 사업기간 : {start.year}. {start.month}. {start.day}. ~ {end.year}. {end.month}. {end.day}. "
                     f"({_months(start, end)}개월)",
            "사업비문구": f"       - 사업비 : {money}"}


def _write_status(ed: Editor, setup: dict, chk: dict) -> int:
    part = ed._book().sheet_part(STATUS)
    xml = ed._get(part)
    rows, merges, t = _status_rows(chk["lines"], xml)
    frows, fmerges, end = _fund_rows(chk, xml, t)
    rows, merges = rows + frows, merges + fmerges
    i, j = xml.index("<sheetData>"), xml.index("</sheetData>")
    keep = [m.group(0) for m in re.finditer(r'<row r="(\d+)"(?:\s[^>]*?)?(?:/>|>.*?</row>)', xml[i:j], re.S)
            if int(m.group(1)) < FIRST]
    xml = xml[: i + len("<sheetData>")] + "".join(keep) + rows + xml[j:]
    head = [m for m in re.findall(r'<mergeCell ref="([^"]+)"/>', xml) if split_ref(m.split(":")[-1])[1] < FIRST]
    allm = head + merges
    xml = re.sub(r"<mergeCells\b.*?</mergeCells>",
                 f'<mergeCells count="{len(allm)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in allm) + "</mergeCells>",
                 xml, count=1, flags=re.S)
    k = xml.index("</sheetData>")
    tail = re.sub(r"\b([A-O])8:([A-O])24\b", lambda m: f"{m.group(1)}8:{m.group(2)}{t}", xml[k:])
    tail = re.sub(r"<ignoredErrors>.*?</ignoredErrors>",
                  '<ignoredErrors><ignoredError sqref="A5:L7" formula="1"/>'
                  f'<ignoredError sqref="A{FIRST}:O{end}" formula="1" evalError="1"/></ignoredErrors>', tail, flags=re.S)
    xml = xml[:k] + tail
    if end > t:  # 인쇄할 때 재원 표가 두 쪽에 걸치지 않게 그 앞에서 쪽을 나눈다
        brk = f'<rowBreaks count="1" manualBreakCount="1"><brk id="{t + 1}" max="16383" man="1"/></rowBreaks>'
        xml = re.sub(r"<rowBreaks\b.*?</rowBreaks>|<rowBreaks\b[^>]*/>", "", xml, flags=re.S)
        # 자리: pageSetup·headerFooter 바로 뒤(그 뒤 drawing·tableParts·extLst 보다 앞)
        at = max((x.end() for x in re.finditer(r"</headerFooter>|<headerFooter\b[^>]*/>|<pageSetup\b[^>]*/>|<pageMargins\b[^>]*/>", xml)),
                 default=None)
        if at is not None:
            xml = xml[:at] + brk + xml[at:]
    ed._put(part, Editor._fix_dimension(xml))

    head = _header_texts(setup, chk)
    ed.set_cells(STATUS, {"A1": head["제목"], "A3": head["기간문구"], "A4": head["사업비문구"]})
    year = head["연도"]
    wb = ed._get("xl/workbook.xml")
    ed._put("xl/workbook.xml", re.sub(r"(집행현황!\$A\$1:\$L\$)\d+", rf"\g<1>{end}", wb))  # 인쇄 범위: 재원 표까지
    return year


def _write_codes(ed: Editor, chk: dict) -> int:
    """비고 시트: 관항목 표(A:D)와 재원 표(F). 반환 = 관항목 마지막 행."""
    book = ed._book()
    part = book.sheet_part(CODES)
    xml = ed._get(part)
    st = _row_styles(xml, 5)
    lines = chk["lines"]
    last = 3 + len(lines)
    old_last = split_ref(book.tables()["관항목"].ref.split(":")[1])[1]
    attrs = ' spans="1:6" ht="20.25" customHeight="1"'
    for r in range(4, max(last, old_last) + 1):
        x = lines[r - 4] if r <= last else None
        cells = {} if x is None else {
            "A": _cell(f"A{r}", st.get("A"), x["세세목"]), "B": _cell(f"B{r}", st.get("B"), x["비목"]),
            "C": _cell(f"C{r}", st.get("C"), x["세목"]), "D": _cell(f"D{r}", st.get("D"), x["세세목"]),
        }
        xml = _set_row(xml, r, cells, {"A", "B", "C", "D"}, attrs)
    funds = list(chk["funds"]) or [None]
    fst = _row_styles(xml, 4).get("F")
    for r in range(4, 4 + MAX_FUNDS):
        i = r - 4
        cells = {"F": _cell(f"F{r}", fst, funds[i])} if i < len(funds) else {}
        xml = _set_row(xml, r, cells, {"F"}, attrs)
    ed._put(part, Editor._fix_dimension(xml))

    tables = book.tables()
    t = tables["관항목"]
    tx = re.sub(r"<sortState\b.*?</sortState>", "", ed._get(t.part), flags=re.S)
    ed._put(t.part, tx.replace(f'ref="{t.ref}"', f'ref="A3:D{last}"'))
    t = tables["재원"]
    ed._put(t.part, ed._get(t.part).replace(f'ref="{t.ref}"', f'ref="F3:F{3 + len(funds)}"'))
    return last


def _write_ledger(ed: Editor, chk: dict, codes_last: int) -> None:
    """집행내역 표에 거래일(항상)·재원구분(재원 2가지 이상) 열을 붙이고 세세목 목록 상자 범위를 맞춘다."""
    book = ed._book()
    t = book.tables()[LEDGER]
    part = book.sheet_part(LEDGER)
    xml = ed._get(part)
    add = [("거래일", "H")] + ([("재원구분", "J")] if len(chk["funds"]) >= 2 else [])
    end = col_to_idx(split_ref(t.ref.split(":")[1])[0])
    letters = [idx_to_col(end + i + 1) for i in range(len(add))]
    new_end = letters[-1]
    for r in range(t.header_row, t.last_row + 1):
        st = _row_styles(xml, r)
        cells = {L: _cell(f"{L}{r}", st.get(src), name if r == t.header_row else None)
                 for (name, src), L in zip(add, letters)}
        xml = _set_row(xml, r, cells, set(), "")
        xml = re.sub(r'(<row r="%d"[^>]*?\sspans=")1:\d+"' % r, rf'\g<1>1:{end + len(add)}"', xml, count=1)
    xml = xml.replace("비고!$D$4:$D$17", f"비고!$D$4:$D${codes_last}")
    fund_at = [i for i, (n, _) in enumerate(add) if n == "재원구분"]
    if fund_at:
        n_f = 3 + len(chk["funds"])
        dv = ('<x14:dataValidation type="list" allowBlank="1" showInputMessage="1" showErrorMessage="1">'
              f"<x14:formula1><xm:f>비고!$F$4:$F${n_f}</xm:f></x14:formula1>"
              f"<xm:sqref>{letters[fund_at[0]]}{t.first_row}:{letters[fund_at[0]]}{t.last_row}</xm:sqref></x14:dataValidation>")
        xml = re.sub(r'<x14:dataValidations count="(\d+)"', lambda m: f'<x14:dataValidations count="{int(m.group(1)) + 1}"', xml)
        xml = xml.replace("</x14:dataValidations>", dv + "</x14:dataValidations>", 1)
    ed._put(part, Editor._fix_dimension(xml))

    tx = ed._get(t.part)
    new_ref = f"{t.ref.split(':')[0]}:{new_end}{split_ref(t.ref.split(':')[1])[1]}"
    tx = tx.replace(f'ref="{t.ref}"', f'ref="{new_ref}"')
    nid = 1 + max(int(x) for x in re.findall(r'<tableColumn id="(\d+)"', tx))
    cols = "".join(f'<tableColumn id="{nid + i}" name="{name}"/>' for i, (name, _) in enumerate(add))
    n = len(re.findall(r"<tableColumn\b", tx)) + len(add)
    tx = re.sub(r'<tableColumns count="\d+">', f'<tableColumns count="{n}">', tx)
    ed._put(t.part, tx.replace("</tableColumns>", cols + "</tableColumns>"))


def _write_basis(ed: Editor, setup: dict, chk: dict) -> None:
    """예산근거 시트: 줄마다 예산·재원 나눔·재단계정·근거, 맨 위에 출처 파일."""
    fund_keys = list(chk["funds"]) if chk["line_funds"] else []
    rows = [["출처", setup.get("출처") or ""], [],
            ["순번", "비목", "세목", "세세목", "예산", *fund_keys, "재단계정", "근거"]]
    for i, x in enumerate(chk["lines"], 1):
        lf = x.get("재원") or {}
        rows.append([i, x["비목"], x["세목"], x["세세목"], x["예산"], *[lf.get(k, 0) for k in fund_keys],
                     x.get("재단계정") or "", x.get("근거") or ""])
    rows.append(["합계", "", "", "", chk["total"],
                 *[sum((x.get("재원") or {}).get(k, 0) for x in chk["lines"]) for k in fund_keys]])
    ed.put_value_sheet(BASIS, rows, money_cols=tuple(range(5, 6 + len(fund_keys))))  # 예산·재원 열


def _build(setup: dict, chk: dict) -> tuple[Editor, int]:
    ed = Editor(TEMPLATE)
    year = _write_status(ed, setup, chk)
    codes_last = _write_codes(ed, chk)
    _write_ledger(ed, chk, codes_last)
    ed.set_cells(SPEND, {"D1": year})
    _write_basis(ed, setup, chk)
    return ed, year


GOOGLE_DIR = Path(__file__).resolve().parent.parent / "google"


def google_project(setup: dict, chk: dict) -> dict:
    """구글판 스크립트에 넣을 사업 정보(PROJECT). 시트 모양은 google/sheets.js 가 만든다."""
    head = _header_texts(setup, chk)
    codes = Book(TEMPLATE).cells(CODES)
    pay = [codes[f"F{r}"].value for r in range(10, 14)  # 양식의 지급방법 목록(엑셀판 집행내역 목록 상자와 같음)
           if f"F{r}" in codes and codes[f"F{r}"].value not in (None, "")]
    return {"사업명": setup["사업명"].strip(), "연도": head["연도"], "기간": [str(x) for x in setup["사업기간"]],
            "제목": head["제목"], "기간문구": head["기간문구"], "사업비문구": head["사업비문구"],
            "사업정보": chk["info"], "재원": list(chk["funds"]), "재원예산": dict(chk["funds"]), "지급방법": pay, "출처": setup.get("출처") or "", "줄재원": bool(chk["line_funds"]),
            "lines": [{"비목": x["비목"], "세목": x["세목"], "세세목": x["세세목"], "재단계정": x.get("재단계정") or "",
                       "예산": x["예산"], "재원": x.get("재원") or {}, "근거": x.get("근거") or ""} for x in chk["lines"]]}


def create_google(setup: dict, out_dir: Path, also: bool = False) -> dict:
    """구글 시트판: 빈 구글 시트에 붙여넣을 사업비메뉴.gs(사업 정보 내장)와 구글_설치안내.md. 엑셀은 만들지 않는다.
    '사업비 > 처음 설정'이 시트(요약·집행현황·집행내역·예산근거·_구성)를 새로 만든다."""
    import build_gas  # noqa: PLC0415

    chk = check_setup(setup)
    if chk["problems"]:
        raise ValueError("setup.json 확인 필요:\n- " + "\n- ".join(chk["problems"]))
    _other_ledger(chk, "google", also)
    out_dir = Path(out_dir)
    gs, guide = out_dir / "사업비메뉴.gs", out_dir / "구글_설치안내.md"
    have = [p.name for p in (gs, guide) if p.exists()]
    if have:
        raise FileExistsError(f"{out_dir} 에 이미 있습니다: {', '.join(have)} → 다른 폴더를 주세요")
    out_dir.mkdir(parents=True, exist_ok=True)
    build_gas.write(gs, google_project(setup, chk))
    guide.write_text((GOOGLE_DIR / "install-guide.md").read_text(encoding="utf-8").replace("{사업명}", setup["사업명"].strip()),
                     encoding="utf-8")
    return {"gas": str(gs), "guide": str(guide), "lines": len(chk["lines"]), "total": chk["total"]}


def _outside_refs(formula: str, sheets: set[str]) -> bool:
    """수식이 새 파일에 없는 시트나 다른 통합문서를 참조하는가(문자열 안은 보지 않는다)."""
    f = re.sub(r'"[^"]*"', "", formula)
    if re.search(r"\[[^\]]*\][^\s'!(),=+\-*/&<>:;{}\[\]^%]*!", f):  # [1]Sheet!A1 (표 열 참조 표[열]은 제외)
        return True
    for quoted, bare in re.findall(r"'((?:[^']|'')+)'!|([^\s'!(),=+\-*/&<>:;{}\[\]^%]+)!", f):
        if (quoted.replace("''", "'") if quoted else bare) not in sheets:
            return True
    return False


_CELL_REF = re.compile(r"(?<![A-Za-z_\d.\]])\$?[A-Z]{1,3}\$?\d+(?![\d(A-Za-z_\[])")


def _cell_refs(formula: str) -> bool:
    """A1 같은 칸 참조가 있는가(문자열·표 참조 표[열]은 빼고) — 행이 옮겨지면 다른 칸을 가리킨다."""
    return bool(_CELL_REF.search(re.sub(r"\[[^\]]*\]", "", re.sub(r'"[^"]*"', "", formula))))


_TABLE_REF = re.compile(r"(?<![\w.\]!])([^\W\d][\w.]*)\[")


def _lost_tables(formula: str, tables: set[str] | None) -> bool:
    """표[열] 참조 중 새 파일에 없는 표가 있는가(tables=None 이면 보지 않음)."""
    if tables is None:
        return False
    return any(t not in tables for t in _TABLE_REF.findall(re.sub(r'"[^"]*"', "", formula)))


def _carry_rows(old: dict, rename: dict, sheets: set[str], tables: set[str] | None = None) -> list[dict]:
    """기존 집행내역 행 → 새 표에 쓸 값(표준 열 이름). 연번·비목·세목은 새 표 수식이 채운다.
    새 파일(sheets·tables)에 없는 시트·표·칸(A1) 참조 수식은 저장된 값으로 옮기고, 값도 없으면 멈춘다."""
    rows = []
    for r in old["ledger_rows"]:
        if not _has_data(r):
            continue
        d = {}
        for k in LEDGER_KEYS:
            if k in AUTO_COLS:
                continue
            f = r["_formulas"].get(k)
            if f is not None and (_outside_refs(f, sheets) or _cell_refs(f) or _lost_tables(f, tables)):
                if r.get(k) in (None, ""):
                    raise ValueError(f"집행내역 {r['_row']}행 '{k}' 수식({f})이 새 파일에서 옮겨지는 칸·없는 시트를 참조하고 "
                                     "저장된 값도 없어 멈춤(원래 파일 그대로) → 엑셀에서 열어 저장한 뒤 다시")
                f = None
            v = Formula(f) if f is not None else r.get(k)
            if k == "세세목" and isinstance(v, str):
                v = rename.get(v, v)
            if k in DATE_KEYS and isinstance(v, str) and _date(v):
                v = _date(v)
            if k == "비고" and f is None and r.get("_hyperlink"):  # Ctrl+K 링크: 보이는 글은 이름으로 두고 링크도 옮긴다
                v = link_formula(r["_hyperlink"], str(v) if v not in (None, "") else None)
            if v not in (None, ""):
                d[k] = v
        rows.append(d)
    return rows


def create(setup: dict, out: Path, replace: bool = False, rename: dict | None = None,
           now: datetime | None = None, also: bool = False) -> dict:
    """새 현황 파일. replace=True 면 기존 파일을 백업/ 에 남기고 다시 만든 뒤 집행내역·집행예정을 옮긴다
    (rename = {"옛 세세목": "새 세세목"})."""
    out = Path(out)
    rename = rename or {}
    old = None
    if out.exists():
        if not replace:
            raise FileExistsError(f"{out} 이(가) 이미 있습니다. 다시 만들려면 --replace(기존 집행내역을 옮김)를 주세요")
        if is_locked(out):
            raise LockedError(locked_message(out))
        old = inspect(out)
    chk = check_setup(setup)
    if chk["problems"]:
        raise ValueError("setup.json 확인 필요:\n- " + "\n- ".join(chk["problems"]))
    _other_ledger(chk, "excel", also)
    ed, year = _build(setup, chk)
    res = {"path": str(out), "lines": len(chk["lines"]), "total": chk["total"], "year": year,
           "backup": None, "map_backup": None, "carried": 0, "unmatched": [], "dropped_changes": False, "dropped_planned": []}
    if old is None:
        out.parent.mkdir(parents=True, exist_ok=True)
        ed.save(out)
        design.apply(out, chk["info"])
        return res

    now = now or datetime.now()
    bak = backup(out, now)
    res["backup"] = str(bak)
    mp = out.with_name(out.stem + ".map.json")  # 옛 양식의 머리글 대응표: 새 파일은 표준 이름이라 맞지 않는다
    map_bak = None
    try:
        if mp.is_file():
            map_bak = bak.parent / f"{out.stem}.map_{now:%Y%m%d-%H%M}.json"
            shutil.move(mp, map_bak)
            res["map_backup"] = str(map_bak)
        ed.save(out)
        new = inspect(out, {})
        cols = new["layout"]["ledger_cols"]
        nb = Book(out)
        carry = _carry_rows(old, rename, set(nb.sheet_names()), set(nb.tables()))
        lost = sorted({k for d in carry for k in d if k not in cols})
        if lost:
            hint = " → setup 재원을 2가지 이상 적으면 재원구분 열이 생긴다" if "재원구분" in lost else ""
            raise ValueError("새 파일에 옮길 열이 없어 멈춤(원래 파일 그대로): " + ", ".join(lost) + hint)
        writes = [{cols[k]: v for k, v in d.items()} for d in carry]
        e = Editor(out)
        if writes:
            e.append_table_rows(new["layout"]["ledger_table"], writes)
        L = new["layout"]
        planned: dict[str, int] = {}  # 두 세세목을 하나로 합치면 집행예정도 더한다
        for x in old["layout"]["lines"]:
            if x["집행예정"]:
                k = rename.get(x["세세목"], x["세세목"])
                planned[k] = planned.get(k, 0) + x["집행예정"]
        col = L["status_cols"].get("집행예정")
        cells = {f"{col}{x['row']}": planned[x["세세목"]] for x in L["lines"] if col and x["세세목"] in planned}
        placed = {x["세세목"] for x in L["lines"]} if col else set()
        res["dropped_planned"] = [{"세세목": k, "집행예정": v} for k, v in planned.items() if k not in placed]
        if cells:
            e.set_cells(L["status_sheet"], cells)
        e.save(out)
        design.apply(out, chk["info"])
        res["dropped_changes"] = any(x["변경예산"] is not None for x in old["layout"]["lines"])
        after = [r for r in inspect(out, {})["ledger_rows"] if _has_data(r)]
        money = lambda rows: sum(r.get("금액") for r in rows if isinstance(r.get("금액"), (int, float)))
        if len(after) != len(carry) or money(after) != money([r for r in old["ledger_rows"] if _has_data(r)]):
            raise RuntimeError(f"옮긴 집행내역이 맞지 않습니다(전 {len(carry)}건, 후 {len(after)}건)")
        known = {c["세세목"] for c in new["layout"]["categories"]}
        res["carried"] = len(after)
        res["unmatched"] = [{"연번": r.get("연번"), "세세목": r.get("세세목"), "금액": r.get("금액")}
                            for r in after if r.get("세세목") not in known]
    except Exception:
        shutil.copy2(bak, out)  # 되돌림
        if map_bak and map_bak.exists():
            shutil.move(map_bak, mp)
        res.pop("map_backup", None)
        raise
    return res


def restyle_file(xlsx: Path, now: datetime | None = None, info: dict | None = None) -> dict:
    """이미 쓰는 현황 파일에 새 디자인(팔레트·대시보드)을 입힌다. 백업 후 같은 파일에 쓴다(집행내역 값은 그대로)."""
    xlsx = Path(xlsx)
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    before = inspect(xlsx)["ledger_rows"]
    bak = backup(xlsx, now or datetime.now())
    try:
        design.apply(xlsx, info)
        if inspect(xlsx)["ledger_rows"] != before:
            raise RuntimeError("디자인을 입히는 사이 집행내역이 달라졌습니다")
    except Exception:
        shutil.copy2(bak, xlsx)  # 실패하면 원래 파일로 되돌린다
        raise
    return {"path": str(xlsx), "backup": str(bak)}


def group_unmatched(rows: list[dict]) -> list[tuple[str, int, int, list]]:
    """세세목 다시 지정할 행 → (세세목, 건수, 금액 합, 연번 목록), 처음 나온 순서."""
    out: dict[str, list] = {}
    for r in rows:
        g = out.setdefault(r["세세목"], [r["세세목"], 0, 0, []])
        g[1] += 1
        g[2] += r["금액"] if isinstance(r.get("금액"), (int, float)) else 0
        g[3].append(r["연번"])
    return [tuple(g) for g in out.values()]


def learn_accounts(xlsx: Path) -> dict[str, str]:
    """기존 현황 파일의 세세목 → 재단계정 표(다음 사업 setup.json 의 "계정표"로 쓴다)."""
    return {x["세세목"]: x["계정"] for x in inspect(Path(xlsx))["layout"]["lines"] if x["계정"]}


def plan_diff(setup: dict, xlsx: Path, rename: dict | None = None) -> dict:
    """새 계획(setup) ↔ 현재 현황 파일. changes = 예산변경(안) 열에 넣을 {현재 세세목: 변경 후 금액}."""
    rename = rename or {}
    inv = {v: k for k, v in rename.items()}
    lines = inspect(Path(xlsx))["layout"]["lines"]
    cur = {x["세세목"]: x["예산"] for x in lines}
    prev = {x["세세목"]: x["변경예산"] for x in lines if x.get("변경예산") is not None}  # 앞선 변경(안)
    new: dict[str, int] = {}
    added = []
    for x in setup.get("비목표") or []:
        name = inv.get(x["세세목"], x["세세목"])
        if name in cur:
            new[name] = x["예산"]
        else:
            added.append((x["세세목"], x["예산"]))
    # 당초와 다른 것 + 앞선 변경(안)이 남아 있는데 새 계획과 다른 것(당초로 되돌림 포함) → 열 전체가 새 계획이 된다
    changes = {k: new.get(k, 0) for k in cur if new.get(k, 0) != cur[k] or (k in prev and prev[k] != new.get(k, 0))}
    return {"changes": changes, "added": added, "removed": [k for k in cur if k not in new],
            "current": cur, "total_before": sum(cur.values()),
            "total_after": sum(new.values()) + sum(v for _, v in added)}


def diff_md(d: dict) -> str:
    out = ["| 세세목 | 현재 | 새 계획 | 증감 |", "|---|---:|---:|---:|"]
    for k, v in d["changes"].items():
        out.append(f"| {k} | {d['current'][k]:,} | {v:,} | {v - d['current'][k]:+,} |")
    for k, v in d["added"]:
        out.append(f"| {k} (새 세세목) | 0 | {v:,} | {v:+,} |")
    out.append(f"\n합계: {d['total_before']:,}원 → {d['total_after']:,}원 ({d['total_after'] - d['total_before']:+,})")
    if d["added"]:
        out.append("새 세세목은 예산변경(안) 열에 넣을 줄이 없음 → 집행 전이면 create --replace, 집행 중이면 변경 승인 후 다시 만들기")
    if not d["changes"] and not d["added"]:
        out.append("바뀐 금액 없음")
    return "\n".join(out)


# ---------- 출력 ----------

def report(setup: dict, chk: dict) -> str:
    out = ["| # | 비목 | 세목 | 세세목 | 예산 | 근거 |", "|---|---|---|---|---:|---|"]
    for i, x in enumerate(chk["lines"], 1):
        v = x.get("예산")
        out.append(f"| {i} | {x.get('비목') or ''} | {x.get('세목') or ''} | {x.get('세세목') or ''} | "
                   f"{f'{v:,}' if _is_won(v) else repr(v)} | {x.get('근거') or ''} |")
    p = setup.get("사업기간") or ["?", "?"]
    out += ["", f"사업: {setup.get('사업명') or '(없음)'} · 사업기간 {p[0]} ~ {p[-1]}",
            "비목 소계: " + ", ".join(f"{k} {v:,}원" for k, v in chk["by_비목"].items()),
            f"합계: {chk['total']:,}원"]
    if chk["funds"]:
        out.append("재원: " + ", ".join(f"{k} {v:,}원" for k, v in chk["funds"].items() if _is_won(v))
                   + f" = {chk['fund_total']:,}원")
    if chk["auto_accounts"]:
        out.append("재단계정 자동(계정표): " + ", ".join(f"{a} → {b}" for a, b in chk["auto_accounts"]))
    out.append("원장: " + (LEDGERS[chk["ledger"]] if chk.get("ledger") in LEDGERS
                          else "정하지 않음 → 구글 시트+드라이브(권장)·엑셀 파일+PC 폴더 중 하나를 묻기"))
    if chk.get("info"):
        out.append("사업정보: " + " · ".join(f"{k} {v}" for k, v in chk["info"].items() if v not in (None, "")))
    if chk.get("account_notes"):
        out.append("재단계정 추천(사용자 확인):\n- " + "\n- ".join(chk["account_notes"]))
    if chk["notes"]:
        out.append("표 차이(사용자 확인):\n- " + "\n- ".join(chk["notes"]))
    out.append("확인 필요:\n- " + "\n- ".join(chk["problems"]) if chk["problems"] else "확인 필요: 없음")
    return "\n".join(out)


def _json(path: str | None) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else {}


def main() -> None:
    ap = argparse.ArgumentParser(description="새 사업비 현황 엑셀 만들기")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="확인표(쓰지 않음)")
    c.add_argument("setup")
    k = sub.add_parser("create", help="승인 후 만들기")
    k.add_argument("setup")
    k.add_argument("xlsx")
    k.add_argument("--replace", action="store_true", help="기존 파일을 백업하고 다시 만들어 집행내역을 옮김")
    k.add_argument("--rename", help='세세목 이름 바꿈 JSON {"옛 이름": "새 이름"}')
    k.add_argument("--also", action="store_true", help="원장이 구글인 사업에도 엑셀판을 따로 만든다(권하지 않음)")
    o = sub.add_parser("google", help="구글 시트판: 빈 구글 시트에 붙여넣을 메뉴 스크립트·설치 안내")
    o.add_argument("setup")
    o.add_argument("folder", help="사업비메뉴.gs·구글_설치안내.md 를 둘 폴더")
    o.add_argument("--also", action="store_true", help="원장이 엑셀인 사업에도 구글판을 따로 만든다(권하지 않음)")
    d = sub.add_parser("diff", help="새 계획 ↔ 현재 파일 → 예산변경(안)")
    d.add_argument("setup")
    d.add_argument("xlsx")
    d.add_argument("--rename")
    d.add_argument("--out", help="changes.json 저장(append_rows.py set-change 입력)")
    g = sub.add_parser("accounts", help="기존 파일의 세세목 → 재단계정 표")
    g.add_argument("xlsx")
    y = sub.add_parser("restyle", help="이미 쓰는 파일에 새 디자인(팔레트·대시보드), 백업 후")
    y.add_argument("xlsx")
    y.add_argument("--info", help='사업정보 JSON 파일 {"주관부서": …} (대시보드 머리에 보임)')
    a = ap.parse_args()
    if a.cmd == "restyle":
        try:
            r = restyle_file(Path(a.xlsx), info=_json(a.info).get("사업정보", _json(a.info)) if a.info else None)
        except LockedError as e:
            print(e, file=sys.stderr)
            sys.exit(2)
        print(f"디자인 입힘: {r['path']} · 백업 {r['backup']}")
        return
    if a.cmd == "accounts":
        print(json.dumps(learn_accounts(Path(a.xlsx)), ensure_ascii=False, indent=1))
        return
    setup = json.loads(Path(a.setup).read_text(encoding="utf-8"))
    std = setup.get("계정기준")
    if isinstance(std, str) and not Path(std).is_absolute():  # setup.json 옆 파일 기준
        setup["계정기준"] = str(Path(a.setup).resolve().parent / std)
    if a.cmd == "check":
        chk = check_setup(setup)
        print(report(setup, chk))
        sys.exit(1 if chk["problems"] else 0)
    if a.cmd == "google":
        try:
            r = create_google(setup, Path(a.folder), also=a.also)
        except (FileExistsError, ValueError) as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        print(f"메뉴 스크립트: {r['gas']} · 세세목 {r['lines']}개 · 합계 {r['total']:,}원")
        print(f"설치 안내: {r['guide']} (빈 구글 시트에 붙여넣고 '사업비 > 처음 설정')")
        return
    if a.cmd == "diff":
        r = plan_diff(setup, Path(a.xlsx), _json(a.rename))
        print(diff_md(r))
        if a.out and r["changes"]:
            Path(a.out).write_text(json.dumps(r["changes"], ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"저장: {a.out} → 승인 후 python append_rows.py set-change {a.xlsx} {a.out}")
        return
    try:
        r = create(setup, Path(a.xlsx), replace=a.replace, rename=_json(a.rename), also=a.also)
    except LockedError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    except (FileExistsError, ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    print(f"만듦: {r['path']} · 세세목 {r['lines']}개 · 합계 {r['total']:,}원 · {r['year']}년도")
    if r["backup"]:
        print(f"백업: {r['backup']} · 옮긴 집행내역 {r['carried']}건")
        if r["map_backup"]:
            print(f"옛 머리글 대응표는 새 파일에 맞지 않아 옮김: {r['map_backup']}")
        for name, n, amt, nos in group_unmatched(r["unmatched"]):
            more = f" 외 {len(nos) - 10}" if len(nos) > 10 else ""
            print(f"세세목 다시 지정 필요: '{name}' {n}건 {amt:,}원 (연번 {'·'.join(map(str, nos[:10]))}{more})")
        for x in r["dropped_planned"]:
            print(f"집행예정 옮기지 못함: '{x['세세목']}' {x['집행예정']:,}원 → 새 세세목에 직접 적거나 --rename 으로 짝지어 다시 실행")
        if r["dropped_changes"]:
            print("옛 예산변경(안) 값은 옮기지 않음(새 계획이 기준)")


if __name__ == "__main__":
    run_cli(main)
