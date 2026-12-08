"""
RCMS 입력 전 짝 맞추기·점검, ptp-budget items.json 변환 (표준 라이브러리만 사용)

    python rcms_match.py match entries.json --cards cards.json --registered registered.json \
        [--map 항목대응.json] [--today 2026-12-09] [--late-days 7]
    python rcms_match.py budget-items entries.json --map 항목대응.json --out items.json [--only-success]

입력 파일 (모두 UTF-8 JSON 배열)
- entries.json   : 증빙 PDF에서 뽑은 건 (SKILL.md 3단계 형식 + 승인번호·예산과목)
- cards.json     : RCMS 카드사용 내역 표를 옮긴 것
                   {"승인번호","사용일자","가맹점","사용금액","공급금액","부가세액","상태"(미등록/동일과제등록/타과제등록),"분할등록가능"}
- registered.json: RCMS '연구비 이체 실행' 목록을 옮긴 것
                   {"등록일시","사용일자","진행상태","증빙구분","비목정보","사용금액","거래처명","품목"}
- 항목대응.json   : {"기관 예산과목": "RCMS 항목>세부항목"} 또는
                   {"기관 예산과목": {"rcms": "연구활동비>회의비", "세세목": "회의 식대 및 다과"}}
"""

import argparse
import json
import re
import sys
from datetime import date

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

from update_excel import to_date_text, to_int  # noqa: E402  같은 폴더

COMMON_TERMS = ["사업추진비", "회의비", "회의행사비", "다과", "식대", "중식", "석식", "간담회", "협의", "격려품",
                "출장비", "자문료", "강사료", "교육생", "운영", "연구활동비", "연구재료비"]
CARD_TYPES = ("카드", "연구비전용카드", "카드결제")


# ── 공통 ─────────────────────────────────────────────────────────────────────

def load(path):
    if not path:
        return []
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    return data if isinstance(data, (list, dict)) else []


def amount(x, *keys):
    for k in keys:
        try:
            v = to_int(x.get(k))
        except ValueError:
            v = None
        if v is not None:
            return v
    return None


def day(x, *keys):
    for k in keys:
        try:
            v = to_date_text(x.get(k))
        except ValueError:
            v = ""
        if v:
            return v
    return ""


def norm_name(s):
    """가맹점·거래처 비교용: 공백·괄호·(주)·전각 문자 제거."""
    s = str(s or "")
    s = s.replace("（", "(").replace("）", ")").replace("　", " ")
    s = re.sub(r"\(주\)|주식회사|㈜", "", s)
    return re.sub(r"[\s()\[\]·.,-]", "", s)


def names_match(a, b):
    a, b = norm_name(a), norm_name(b)
    return bool(a and b and (a in b or b in a))


def norm_approval(s):
    return re.sub(r"\D", "", str(s or ""))


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def typo_hints(text, terms):
    """'사업주친비' → '사업추진비?' 같은 글자 오타 의심. 같은 길이, 1~2글자 차이만."""
    hints = []
    for tok in re.findall(r"[가-힣]{3,}", str(text or "")):
        if tok in terms:
            continue
        for t in terms:
            if len(t) != len(tok):
                continue
            d = edit_distance(tok, t)
            if d == 1 or (d == 2 and len(t) >= 5):
                hints.append(f"'{tok}' → '{t}'?")
                break
    return hints


def load_map(path):
    raw = load(path) if path else {}
    out = {}
    for k, v in (raw.items() if isinstance(raw, dict) else []):
        if isinstance(v, str):
            out[k] = {"rcms": v, "세세목": None}
        elif isinstance(v, dict):
            out[k] = {"rcms": v.get("rcms"), "세세목": v.get("세세목")}
    return out


def suggest(entry, mapping):
    """예산과목(또는 비목·적요)에 대응표 키가 들어 있으면 그 값. 긴 키 우선."""
    hay = " ".join(str(entry.get(k) or "") for k in ("예산과목", "비목", "세목", "적요", "항목명"))
    for k in sorted(mapping, key=len, reverse=True):
        if k and k in hay:
            return k, mapping[k]
    return None, None


# ── match ────────────────────────────────────────────────────────────────────

def match(entries, cards, registered, mapping, today, late_days=7):
    terms = list(dict.fromkeys(COMMON_TERMS + list(mapping) +
                               [p for v in mapping.values() for p in str(v.get("rcms") or "").split(">")]))
    used_cards = set()
    rows = []
    for i, e in enumerate(entries, 1):
        amt = amount(e, "금액", "합계")
        d = day(e, "집행일자", "거래일")
        vendor = e.get("거래처") or e.get("지급처")
        kind = str(e.get("증빙구분") or "")
        status, card = "", None
        notes = []

        # 2. RCMS에 이미 등록된 건?
        dup = next((r for r in registered
                    if amount(r, "사용금액") == amt and day(r, "사용일자") == d and (
                        names_match(r.get("거래처명"), vendor) or not r.get("거래처명"))), None)

        # 1. 카드 짝
        is_card = any(t in kind for t in CARD_TYPES)
        if is_card and not cards:
            status = "카드 내역 미확인"
            notes.append("RCMS 카드사용 내역(cards.json)을 먼저 읽어 오기")
        elif is_card:
            ap = norm_approval(e.get("승인번호"))
            cand = [c for c in cards if ap and norm_approval(c.get("승인번호")) == ap]
            if not cand:  # 승인번호가 없거나 안 맞으면 날짜+금액+가맹점으로만 '후보' 표시
                cand = [c for c in cards if day(c, "사용일자") == d and amount(c, "사용금액") == amt
                        and names_match(c.get("가맹점"), vendor)]
                if cand:
                    notes.append("승인번호로 못 찾음 — 날짜·금액·가맹점이 같은 줄을 후보로 둠, 확인 필요")
            if cand:
                card = cand[0]
                used_cards.add(id(card))
                if amount(card, "사용금액") != amt:
                    status = "금액 다름"
                    notes.append(f"카드 {amount(card, '사용금액'):,} ≠ 증빙 {amt:,}")
                elif day(card, "사용일자") != d:
                    status = "날짜 다름"
                    notes.append(f"카드 {day(card, '사용일자')} ≠ 증빙 {d}")
                elif card.get("상태") in ("동일과제등록", "타과제등록") and not card.get("분할등록가능"):
                    status = "이미 등록"
                    notes.append(f"카드 내역 {card.get('상태')}")
                else:
                    status = "짝 찾음"
                    sup, vat = amount(card, "공급금액"), amount(card, "부가세액")
                    if sup is not None and e.get("공급가액") is not None and amount(e, "공급가액") != sup:
                        notes.append(f"공급금액 카드 {sup:,} / 증빙 {amount(e, '공급가액'):,}")
            else:
                status = "카드 내역 없음"
                notes.append("다른 카드·지난 연차·매입 전일 수 있음. 다른 줄로 대신 등록하지 않음")
        else:
            status = "입력 대상"

        if dup:
            status = "이미 등록"
            notes.append(f"RCMS 목록 {dup.get('등록일시') or ''} {dup.get('진행상태') or ''}".strip())

        # 4. 항목 추천
        key, m = suggest(e, mapping)
        rec = m["rcms"] if m else None
        if not rec:
            notes.append("항목 대응 없음 — 사용자에게 묻고 항목대응.json에 추가")

        # 3. 품목 오타
        item = e.get("품목") or e.get("항목명") or e.get("적요")
        for h in typo_hints(item, terms):
            notes.append(f"품목 오타 의심 {h}")

        rows.append({"#": i, "파일": e.get("PDF파일명") or e.get("file") or "", "사용일자": d, "거래처": vendor,
                     "금액": amt, "승인번호": e.get("승인번호") or "", "추천 항목": rec or "", "근거": key or "",
                     "품목": item or "", "상태": status, "메모": "; ".join(notes)})

    # 5. 증빙 없는 미등록 카드 건 · 오래된 건
    leftovers = []
    for c in cards:
        if id(c) in used_cards or c.get("상태") not in (None, "", "미등록"):
            continue
        d = day(c, "사용일자")
        late = (date.fromisoformat(today) - date.fromisoformat(d)).days if d else None
        leftovers.append({"승인번호": c.get("승인번호"), "사용일자": d, "가맹점": c.get("가맹점"),
                          "금액": amount(c, "사용금액"), "경과일": late,
                          "경고": "오래됨 — 결제일 전일까지 등록, 넘기면 지연사유서" if late is not None and late >= late_days else ""})

    # 3. 이미 등록된 품목 오타
    reg_typos = []
    for r in registered:
        for h in typo_hints(r.get("품목"), terms):
            reg_typos.append(f"{r.get('사용일자') or r.get('등록일시')} {r.get('거래처명') or ''} 품목 '{r.get('품목')}' {h}")

    return {"건": rows, "증빙 없는 미등록 카드": leftovers, "등록된 품목 오타 의심": reg_typos}


def print_match(res):
    print("| # | 파일 | 사용일자 | 거래처 | 금액 | 승인번호 | 추천 항목 | 품목 | 상태 | 메모 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in res["건"]:
        a = f"{r['금액']:,}" if isinstance(r["금액"], int) else ""
        print(f"| {r['#']} | {r['파일']} | {r['사용일자']} | {r['거래처'] or ''} | {a} | {r['승인번호']} | "
              f"{r['추천 항목']} | {r['품목']} | {r['상태']} | {r['메모']} |")
    counts = {}
    for r in res["건"]:
        counts[r["상태"]] = counts.get(r["상태"], 0) + 1
    print("\n요약: " + " · ".join(f"{k} {v}건" for k, v in counts.items()))
    if res["증빙 없는 미등록 카드"]:
        print("\n증빙 없는 미등록 카드 내역:")
        for c in sorted(res["증빙 없는 미등록 카드"], key=lambda x: x["사용일자"]):
            a = f"{c['금액']:,}원" if isinstance(c["금액"], int) else ""
            print(f"  - {c['사용일자']} {c['가맹점']} {a} (승인 {c['승인번호']}, {c['경과일']}일 경과) {c['경고']}")
    if res["등록된 품목 오타 의심"]:
        print("\n이미 등록된 건의 품목 오타 의심(RCMS에서 수정 여부는 사용자 판단):")
        for t in res["등록된 품목 오타 의심"]:
            print(f"  - {t}")


# ── budget-items (7) ─────────────────────────────────────────────────────────

PAY = {"전자세금계산서": "세금계산서", "계산서": "세금계산서", "카드": "카드", "연구비전용카드": "카드",
       "카드결제": "카드", "현금영수증": "계좌이체", "기타": "계좌이체"}


def budget_items(entries, mapping, only_success=False):
    items, problems = [], []
    for i, e in enumerate(entries, 1):
        if only_success and e.get("RCMS등록") not in ("성공", "수동처리"):
            continue
        key, m = suggest(e, mapping)
        sesemok = (m or {}).get("세세목")
        item = {
            "file": e.get("file") or e.get("PDF파일명") or "",
            "거래일": day(e, "집행일자", "거래일") or None,
            "지급처": e.get("거래처") or e.get("지급처"),
            "공급가": amount(e, "공급가액", "공급가"),
            "부가세": amount(e, "부가세"),
            "합계": amount(e, "금액", "합계"),
            "적요": e.get("품목") or e.get("항목명") or e.get("적요") or "",
            "지급방법": PAY.get(str(e.get("증빙구분") or ""), None),
            "세세목": sesemok,
            "근거": f"RCMS 등록 {e.get('RCMS등록') or ''} · 예산과목 {key or e.get('예산과목') or '?'}".strip(),
            "확신": "높음" if sesemok else "낮음",
        }
        if e.get("예산과목"):
            item["예산과목"] = e["예산과목"]
        if not sesemok:
            problems.append(f"#{i} 세세목 없음 — 항목대응.json에 '세세목'을 적거나 items.json에 직접 적기")
        items.append(item)
    return items, problems


def main():
    ap = argparse.ArgumentParser(description="RCMS 짝 맞추기·점검 / ptp-budget 변환")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("match")
    m.add_argument("entries")
    m.add_argument("--cards")
    m.add_argument("--registered")
    m.add_argument("--map")
    m.add_argument("--today", default=date.today().isoformat())
    m.add_argument("--late-days", type=int, default=7)
    m.add_argument("--json", help="결과를 JSON으로도 저장")
    b = sub.add_parser("budget-items")
    b.add_argument("entries")
    b.add_argument("--map")
    b.add_argument("--out", required=True)
    b.add_argument("--only-success", action="store_true", help="RCMS등록이 성공·수동처리인 건만")
    a = ap.parse_args()

    try:
        entries = load(a.entries)
        mapping = load_map(a.map)
        if a.cmd == "match":
            res = match(entries, load(a.cards), load(a.registered), mapping, a.today, a.late_days)
            print_match(res)
            if a.json:
                with open(a.json, "w", encoding="utf-8") as f:
                    json.dump(res, f, ensure_ascii=False, indent=1)
        else:
            items, problems = budget_items(entries, mapping, a.only_success)
            with open(a.out, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=1)
            print(f"items.json {len(items)}건: {a.out}")
            for p in problems:
                print(f"  ? {p}")
            print("다음: ptp-budget  python scripts/append_rows.py check <사업비.xlsx> <items.json>")
    except (OSError, json.JSONDecodeError) as exc:
        print(f"오류: 파일을 읽지 못했습니다 — {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
