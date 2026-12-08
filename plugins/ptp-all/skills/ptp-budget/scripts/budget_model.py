"""사업비 모델: 양식 구조, 증빙 경로 규칙, 중복 판단, 분석 계산 (파일 입출력 없음)."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import PurePosixPath

LEDGER_KEYS = ["연번", "비목", "세목", "세세목", "금액", "내용", "거래일", "전표제출", "결재일", "지급방법", "지급처",
               "재원구분", "비고"]  # 거래일·재원구분은 양식에 있을 때만 쓴다
LEDGER_ALIASES = {"거래일": ("사용일자", "거래일자")}  # 대응표 없이도 알아보는 다른 이름
PAY_METHODS = ["세금계산서", "계좌이체", "카드", "지로"]


@dataclass
class Category:
    세세목: str
    세목: str
    비목: str
    비목순번: int
    세세목순번: int


@dataclass
class BudgetLine:
    세세목: str
    계정: str
    예산: int
    집행예정: int
    변경예산: int | None
    row: int


@dataclass
class Layout:
    title: str
    period: tuple[date, date] | None
    categories: list[Category]
    lines: list[BudgetLine]
    ledger_table: str
    status_sheet: str
    status_cols: dict[str, str]
    ledger_cols: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["period"] = [x.isoformat() for x in self.period] if self.period else None
        return d

    @staticmethod
    def from_dict(d: dict) -> "Layout":
        p = d.get("period")
        return Layout(
            title=d["title"],
            period=(date.fromisoformat(p[0]), date.fromisoformat(p[1])) if p else None,
            categories=[Category(**c) for c in d["categories"]],
            lines=[BudgetLine(**x) for x in d["lines"]],
            ledger_table=d["ledger_table"],
            status_sheet=d["status_sheet"],
            status_cols=d["status_cols"],
            ledger_cols=d.get("ledger_cols", {}),
        )

    def category(self, 세세목: str) -> Category | None:
        for c in self.categories:
            if c.세세목 == 세세목:
                return c
        return None


def build_categories(rows: list[dict]) -> list[Category]:
    """관항목 표 행(비목·세목·세세목) → 순번이 붙은 Category 목록. 순번은 표 등장 순서."""
    out, bi_order, si_count = [], {}, {}
    for r in rows:
        ssm, sm, bm = r.get("세세목"), r.get("세목"), r.get("비목")
        if not ssm or not bm:
            continue
        if bm not in bi_order:
            bi_order[bm] = len(bi_order) + 1
            si_count[bm] = 0
        si_count[bm] += 1
        out.append(Category(str(ssm), str(sm or ""), str(bm), bi_order[bm], si_count[bm]))
    return out


# ---------- 증빙 경로 규칙 ----------

EVIDENCE_ROOT = "증빙"
UNREGISTERED = "_미등록"
LOG_NAME = "_정리기록.csv"
_COMPANY = re.compile(r"\(주\)|㈜|주식회사|\(유\)|유한회사|\(재\)|\(사\)")


def safe_folder(name: str) -> str:
    s = str(name).replace("/", "·")
    s = re.sub(r'[\\:*?"<>|]', "", s)
    return re.sub(r"\s+", " ", s).strip()


def slug(name: str, maxlen: int = 20) -> str:
    s = _COMPANY.sub("", str(name or ""))
    s = re.sub(r"[^0-9A-Za-z가-힣]", "", s)
    return s[:maxlen]


def payee_key(name) -> str:
    """중복 비교용 지급처 이름(slug 와 같게 다듬되 자르지 않는다 — 앞 20자가 같은 다른 업체를 구별)."""
    return slug(name, maxlen=10**6)


def evidence_relpath(cat: Category, 연번: int, 거래일: date, 지급처: str, 금액: int, ext: str) -> PurePosixPath:
    folder = PurePosixPath(EVIDENCE_ROOT, f"{cat.비목순번}_{safe_folder(cat.비목)}",
                           f"{cat.세세목순번:02d}_{safe_folder(cat.세세목)}")
    name = f"{int(연번):04d}_{거래일:%Y%m%d}_{slug(cat.세세목)}_{slug(지급처)}_{int(금액)}{ext.lower()}"
    return folder / name


_TAG = re.compile(r"\[거래 (\d{4}-\d{2}-\d{2})\]")
RECEIPT_TAG = re.compile(r"\[접수 (R\d{4,})\]")  # 구글폼 접수번호(내용 열에 남겨 두 번 등록을 막는다)


def receipt_nos(rows: list[dict]) -> dict[str, int | None]:
    """집행내역 내용 열의 [접수 R0001] → 그 행의 연번."""
    out = {}
    for r in rows:
        for m in RECEIPT_TAG.finditer(str(r.get("내용") or "")):
            out[m.group(1)] = r.get("연번")
    return out
_LINK = re.compile(r'HYPERLINK\(\s*"([^"]*)"', re.I)
_LINK_DATE = re.compile(r"(?:^|/)\d{4}_(\d{8})_")


def link_of(row: dict) -> str | None:
    f = (row.get("_formulas") or {}).get("비고") or ""
    m = _LINK.search(f)
    if m:
        return m.group(1).replace("\\", "/")
    return row.get("_hyperlink")  # 하이퍼링크 메뉴(Ctrl+K)로 건 링크


def _to_date(s: str) -> date | None:
    """YYYY-MM-DD 또는 YYYYMMDD. 달력에 없는 날(예: 2026-02-30)은 None."""
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})", str(s))
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    except ValueError:
        return None


def trade_date_of(row: dict, fallback: bool = True) -> date | None:
    """거래일: 거래일(사용일자) 열 → 내용의 [거래 YYYY-MM-DD] → 비고 링크 파일명 → (fallback이면) 결재일 → 전표제출."""
    if isinstance(row.get("거래일"), str) and _to_date(row["거래일"]):
        return _to_date(row["거래일"])
    m = _TAG.search(str(row.get("내용") or ""))
    if m and _to_date(m.group(1)):
        return _to_date(m.group(1))
    lk = link_of(row)
    m = _LINK_DATE.search(lk or "")
    if m and _to_date(m.group(1)):
        return _to_date(m.group(1))
    if not fallback:
        return None
    for k in ("결재일", "전표제출"):
        v = row.get(k)
        if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) and _to_date(v):
            return _to_date(v)
    return None


# ---------- 중복 판단 ----------

def _amount(v) -> int | None:
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def find_duplicates(existing: list[dict], new: list[dict]) -> dict[int, str]:
    """new 인덱스 → '중복 의심(…)'. 기준: 지급처(회사 표기 제외)+금액+거래일.
    기존 행의 거래일을 모르면 지급처+금액만 비교해 '일자 미상'으로 표시한다."""
    out: dict[int, str] = {}
    known, undated, dated_any = {}, {}, {}
    for row in existing:
        amt = _amount(row.get("금액"))
        if amt is None or not row.get("지급처"):
            continue
        d = trade_date_of(row, fallback=False)
        if d:
            known.setdefault((payee_key(row["지급처"]), amt, d), row.get("연번"))
            dated_any.setdefault((payee_key(row["지급처"]), amt), row.get("연번"))
        else:
            undated.setdefault((payee_key(row["지급처"]), amt), row.get("연번"))
    seen: dict[tuple, int] = {}
    for i, it in enumerate(new):
        amt = _amount(it.get("합계"))
        try:
            d = date.fromisoformat(str(it.get("거래일")))
        except ValueError:
            d = None
        if amt is None or not it.get("지급처"):
            continue
        k = (payee_key(it["지급처"]), amt, d)
        if d and k in known:
            out[i] = f"중복 의심(기존 #{known[k]})"
        elif k[:2] in undated:
            out[i] = f"중복 의심(일자 미상, 기존 #{undated[k[:2]]})"
        elif not d and k[:2] in dated_any:  # 이번 건의 거래일을 모르면 지급처+금액만 비교
            out[i] = f"중복 의심(일자 미상, 기존 #{dated_any[k[:2]]})"
        elif k in seen:
            out[i] = f"중복 의심(이번 #{seen[k] + 1})"
        seen.setdefault(k, i)
    return out


# ---------- 분석 ----------

UNASSIGNED = "재원 미지정"
SLOW_GAP = 0.2  # 집행률이 사업기간 경과율보다 20%p 이상 낮으면 '집행 부진'

FIXES = {
    "전표제출 없음": "전표를 제출했으면 전표제출 날짜를 적는다(날짜가 있어야 집행액에 잡힘)",
    "증빙 링크 없음": "증빙 파일을 주고 등록하거나 '증빙 정리'로 짝을 맞춘다",
    "증빙 누락": "링크된 파일이 없다. 증빙을 다시 넣고 '증빙 정리'를 실행한다",
    "링크 중복": "여러 행이 같은 증빙 파일을 가리킨다. 맞는 행에만 두고 다른 행은 제 증빙으로 바꾼다",
    "미등록 증빙": "어느 집행 건의 증빙인지 알려 주면 연결하고, 아니면 _미등록에 둔다",
    "중복 의심": "같은 지출을 두 번 넣었는지 확인하고 하나를 지운다",
    "세세목 미분류": "비고 시트 비목표에 있는 세세목으로 고친다",
    "예산 초과": "예산 변경(안)을 만들거나 다른 세세목으로 옮긴다",
    "재원 미지정": "이 건을 쓴 재원(국비·시비 등)을 재원구분 칸에 적는다(비면 재원별 집행에 안 잡힘)",
    "금액 오류": "금액 칸을 숫자로 고친다(쉼표·'원'이 든 글자는 집행액에 잡히지 않음)",
    "날짜 오류": "날짜 칸을 엑셀 날짜(예: 2026-03-12)로 고친다",
    "양식 수식 오류": "수식을 고친다(점검 내용 참고). 고치기 전 집계는 틀릴 수 있다",
}


def _rate(a: int, b: int) -> float | None:
    return a / b if b else None


def _is_submitted(v) -> bool:
    return v not in (None, "")


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _iso(v) -> bool:
    return isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) is not None and _to_date(v) is not None


_DATA_KEYS = ("세세목", "금액", "내용", "거래일", "전표제출", "결재일", "지급처", "비고")


def _has_data(r: dict) -> bool:
    """빈 양식 행(수식 열만 있는 행)이 아닌 실제 집행 행."""
    return any(r.get(k) not in (None, "") for k in _DATA_KEYS) or bool(link_of(r))  # 캐시 값 없는 HYPERLINK 수식 행도 포함


def counts_as_spent(r: dict, asof: date) -> bool:
    """기준일 집행액에 들어가는 행: 금액이 숫자이고, 전표를 냈고, 기준일 뒤에 낸 전표가 아님."""
    if not _is_num(r.get("금액")) or not _is_submitted(r.get("전표제출")):
        return False
    return not (_iso(r["전표제출"]) and str(r["전표제출"]) > asof.isoformat())


def analyze(layout: Layout, rows: list[dict], asof: date, move_limit: float | None,
            evidence: dict | None = None, formula_issues: list[dict] | None = None) -> dict:
    cats = {c.세세목: c for c in layout.categories}
    spent: dict[str, int] = {}
    monthly: dict[str, int] = {}
    by_method: dict[str, int] = {}
    has_fund = "재원구분" in layout.ledger_cols  # 재원이 2가지 이상인 파일만 재원구분 열이 있다
    by_fund: dict[str, int] = {}
    for r in rows:
        amt = r.get("금액")
        if not counts_as_spent(r, asof):
            continue  # 세세목이 빈 집행도 넣는다(총괄에서 미분류로 잡힘)
        key = r.get("세세목") or ""
        spent[key] = spent.get(key, 0) + int(amt)
        sub = str(r["전표제출"])
        if _iso(sub):
            monthly[sub[:7]] = monthly.get(sub[:7], 0) + int(amt)
        if r.get("지급방법"):
            by_method[r["지급방법"]] = by_method.get(r["지급방법"], 0) + int(amt)
        if has_fund:  # 집행 건마다 적은 재원으로 더한다(빈 칸은 '재원 미지정')
            f = str(r.get("재원구분") or "").strip() or UNASSIGNED
            by_fund[f] = by_fund.get(f, 0) + int(amt)

    elapsed = None
    if layout.period:
        s, e = layout.period
        elapsed = max(0.0, min(1.0, ((asof - s).days + 1) / ((e - s).days + 1)))

    lines, warnings = [], []
    for l in layout.lines:
        c = cats.get(l.세세목)
        x = {"세세목": l.세세목, "세목": c.세목 if c else "", "비목": c.비목 if c else "", "예산": l.예산,
             "집행": spent.get(l.세세목, 0), "집행예정": l.집행예정}
        x["잔액"] = x["예산"] - x["집행"]
        x["예상잔액"] = x["잔액"] - x["집행예정"]
        x["집행률"] = _rate(x["집행"], x["예산"])
        x["예상집행률"] = _rate(x["집행"] + x["집행예정"], x["예산"])
        lines.append(x)
        if x["집행"] > x["예산"]:
            warnings.append({"level": "높음", "세세목": l.세세목, "msg": f"예산 초과 {x['집행'] - x['예산']:,}원"})
        elif x["예상잔액"] < 0:
            warnings.append({"level": "주의", "세세목": l.세세목, "msg": f"부족 예상 {-x['예상잔액']:,}원 (집행예정 포함)"})
        if elapsed is not None and x["집행률"] is not None and elapsed - x["집행률"] > SLOW_GAP:
            warnings.append({"level": "주의", "세세목": l.세세목,
                             "msg": f"집행 부진 {x['집행률']:.0%} (기간 경과 {elapsed:.0%})"})

    def roll(key: str) -> list[dict]:
        out: dict[str, dict] = {}
        for x in lines:
            g = out.setdefault(x[key], {key: x[key], "예산": 0, "집행": 0, "집행예정": 0})
            for k in ("예산", "집행", "집행예정"):
                g[k] += x[k]
        for g in out.values():
            g["잔액"] = g["예산"] - g["집행"]
            g["집행률"] = _rate(g["집행"], g["예산"])
        return list(out.values())

    total = {k: sum(x[k] for x in lines) for k in ("예산", "집행", "집행예정")}
    names = {l.세세목 for l in layout.lines}
    total["미분류"] = sum(v for k, v in spent.items() if k not in names)  # 비목표에 없는 세세목 집행
    total["집행"] += total["미분류"]
    if total["미분류"]:
        warnings.append({"level": "높음", "세세목": "(미분류)",
                         "msg": f"세세목 미분류 집행 {total['미분류']:,}원 (총괄 집행에는 포함)"})
    total["잔액"] = total["예산"] - total["집행"]
    total["집행률"] = _rate(total["집행"], total["예산"])
    total["예상집행률"] = _rate(total["집행"] + total["집행예정"], total["예산"])

    return {
        "asof": asof.isoformat(), "elapsed": elapsed, "title": layout.title,
        "period": [d.isoformat() for d in layout.period] if layout.period else None,
        "lines": lines, "by_세목": roll("세목"), "by_비목": roll("비목"), "total": total,
        "monthly": dict(sorted(monthly.items())), "by_method": by_method, "by_fund": by_fund, "warnings": warnings,
        "change": _change(layout, lines, move_limit),
        "checks": _checks(layout, rows, lines, evidence or {}, formula_issues or []),
    }


def _change(layout: Layout, lines: list[dict], move_limit: float | None) -> dict | None:
    if all(l.변경예산 is None for l in layout.lines):
        return None
    by = {x["세세목"]: x for x in lines}
    out, warns, moves, base = [], [], {}, {}
    for l in layout.lines:
        x = by[l.세세목]
        new = l.변경예산 if l.변경예산 is not None else l.예산
        d = {"세세목": l.세세목, "비목": x["비목"], "당초": l.예산, "변경": new, "증감": new - l.예산,
             "증감률": _rate(new - l.예산, l.예산), "변경후잔액": new - x["집행"] - x["집행예정"]}
        out.append(d)
        moves[x["비목"]] = moves.get(x["비목"], 0) + d["증감"]
        base[x["비목"]] = base.get(x["비목"], 0) + l.예산
        if d["변경후잔액"] < 0:
            warns.append({"level": "높음", "세세목": l.세세목,
                          "msg": f"변경 후 부족 {-d['변경후잔액']:,}원 (집행+집행예정이 변경 예산보다 큼)"})
    approval = {}
    for b, mv in moves.items():
        if mv == 0:
            touched = any(d["증감"] for d in out if d["비목"] == b)
            approval[b] = "비목 내 조정" if touched else "변경 없음"
        elif move_limit is None:
            approval[b] = "지침 확인 필요"
        else:
            approval[b] = "승인 필요" if abs(mv) > move_limit * base[b] else "범위 내"
    return {"lines": out, "total_match": sum(x["변경"] for x in out) == sum(x["당초"] for x in out),
            "total_before": sum(x["당초"] for x in out), "total_after": sum(x["변경"] for x in out),
            "moves_by_비목": moves, "approval": approval, "move_limit": move_limit, "warnings": warns}


def _checks(layout: Layout, rows: list[dict], lines: list[dict], evidence: dict, issues: list[dict]) -> list[dict]:
    out = []

    def add(kind, no, text):
        out.append({"유형": kind, "연번": no, "내용": text, "고칠 방법": FIXES[kind]})

    missing = set(evidence.get("missing", [])) | set(evidence.get("broken", []))
    used = [r for r in rows if _has_data(r)]
    for i, r in enumerate(used):
        no = r.get("연번")
        amt = r.get("금액")
        desc = f"{r.get('지급처') or ''} {f'{int(amt):,}' if _is_num(amt) else (amt or 0)}원".strip()
        if amt not in (None, "") and not _is_num(amt):
            add("금액 오류", no, f"{desc} (숫자가 아닌 글자)")
        elif amt in (None, ""):
            add("금액 오류", no, f"{desc} (금액 빈 칸 → 집행액에 안 잡힘)")
        for k in ("거래일", "전표제출", "결재일"):
            if r.get(k) not in (None, "") and not _iso(r.get(k)):
                add("날짜 오류", no, f"{k} '{r.get(k)}'")
        if not _is_submitted(r.get("전표제출")):
            add("전표제출 없음", no, desc)
        if not link_of(r):
            add("증빙 링크 없음", no, desc)
        elif no in missing:
            add("증빙 누락", no, f"{desc} → {link_of(r)}")
        if "재원구분" in layout.ledger_cols and not str(r.get("재원구분") or "").strip():
            add("재원 미지정", no, desc)
        if not r.get("세세목"):
            add("세세목 미분류", no, f"{desc} (세세목 빈 칸)")
        elif r["세세목"] not in {c.세세목 for c in layout.categories}:
            add("세세목 미분류", no, f"'{r['세세목']}'")
        d = trade_date_of(r, fallback=False)
        item = {"지급처": r.get("지급처"), "합계": r.get("금액"), "거래일": d.isoformat() if d else ""}
        dup = find_duplicates(used[:i], [item])
        if dup:
            add("중복 의심", no, f"{desc} — {dup[0]}")
    for f in evidence.get("orphans", []):
        add("미등록 증빙", None, f)
    for c in evidence.get("conflicts", []):
        add("링크 중복", None, f"{'·'.join(f'#{n}' for n in c['연번'])} → {c['from']}")
    for x in lines:
        if x["집행"] > x["예산"]:
            add("예산 초과", None, f"{x['세세목']} {x['집행'] - x['예산']:,}원 초과")
    for i in issues:
        add("양식 수식 오류", None, f"{i['sheet']}!{i['cell']} {i['detail']}")
    return out
