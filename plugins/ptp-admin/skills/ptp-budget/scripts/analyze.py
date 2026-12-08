#!/usr/bin/env python3
"""사업비 집행·변경·정산 분석.

  python analyze.py 사업비.xlsx [--asof YYYY-MM-DD] [--move-limit 0.2]
                    [--json 결과.json] [--html 대시보드.html] [--write-sheets]

  --write-sheets  백업 후 '분석_집행현황'·'분석_변경대비'(변경안이 있을 때)·'점검결과' 시트를 값으로 기록
  --html          인터넷 없이 열리는 대시보드 한 장
  --move-limit    사업 지침의 비목 간 변경 승인 기준(예: 0.2 = 비목 예산의 20%). 없으면 '지침 확인 필요'
집행액 = 집행내역 중 전표제출 날짜가 있는 행의 금액 합.
"""
from __future__ import annotations

import argparse
import html as H
import json
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from budget_model import UNASSIGNED, Layout, analyze  # noqa: E402
from inspect_workbook import inspect  # noqa: E402
from organize_evidence import plan_sync  # noqa: E402
from xlsx_io import Book, Editor, LayoutError, LockedError, backup, is_locked, locked_message, run_cli  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BLUE, BLUE2, RED, INK, MUTED, LINE = "#005BAC", "#4A9BE8", "#D63B32", "#111827", "#56718F", "#E3E9F0"


def run(xlsx: Path, asof: date, move_limit: float | None) -> dict:
    r = inspect(xlsx)
    layout = Layout.from_dict(r["layout"])
    ev = plan_sync(xlsx)
    return analyze(layout, r["ledger_rows"], asof, move_limit, evidence=ev, formula_issues=r["formula_issues"])


def pct(v) -> str:
    return "-" if v is None else f"{v * 100:.1f}%"


# ---------- 엑셀 시트 ----------

def sheets(res: dict) -> dict[str, list[list]]:
    head = [f"기준일 {res['asof']}"]
    s1 = [head, ["비목", "세목", "세세목", "예산", "집행", "잔액", "집행률", "집행예정", "예상잔액", "예상집행률"]]
    for x in res["lines"]:
        s1.append([x["비목"], x["세목"], x["세세목"], x["예산"], x["집행"], x["잔액"], x["집행률"],
                   x["집행예정"], x["예상잔액"], x["예상집행률"]])
    s1.append([])
    s1.append(["비목별", "", "", "예산", "집행", "잔액", "집행률"])
    for g in res["by_비목"]:
        s1.append([g["비목"], "", "", g["예산"], g["집행"], g["잔액"], g["집행률"]])
    t = res["total"]
    if t.get("미분류"):
        s1.append(["(세세목 미분류)", "", "", 0, t["미분류"], -t["미분류"], None])
    s1.append(["합계", "", "", t["예산"], t["집행"], t["잔액"], t["집행률"], t["집행예정"], "", t["예상집행률"]])
    if res.get("by_fund"):  # 집행 건마다 적은 재원구분으로 더함(전표제출한 건)
        s1.append([])
        s1.append(["재원별", "집행", "비율"])
        for k, v in _funds(res):
            s1.append([k, v, _rate(v, t["집행"])])
    if res["warnings"]:
        s1.append([])
        s1.append(["경고", "세세목", "내용"])
        for w in res["warnings"]:
            s1.append([w["level"], w["세세목"], w["msg"]])
    out = {"분석_집행현황": s1}
    ch = res["change"]
    if ch:
        s2 = [head, ["비목", "세세목", "당초", "변경", "증감", "증감률", "변경후잔액"]]
        for x in ch["lines"]:
            s2.append([x["비목"], x["세세목"], x["당초"], x["변경"], x["증감"], x["증감률"], x["변경후잔액"]])
        s2.append(["합계", "", ch["total_before"], ch["total_after"], ch["total_after"] - ch["total_before"]])
        s2.append([])
        s2.append(["비목", "이동 합계", "승인"])
        for b, mv in ch["moves_by_비목"].items():
            s2.append([b, mv, ch["approval"][b]])
        if not ch["total_match"]:
            s2.append(["※ 변경 전후 총액이 다릅니다"])
        out["분석_변경대비"] = s2
    s3 = [head, ["유형", "연번", "내용", "고칠 방법"]]
    for c in res["checks"]:
        s3.append([c["유형"], c["연번"], c["내용"], c["고칠 방법"]])
    if not res["checks"]:
        s3.append(["문제 없음"])
    out["점검결과"] = s3
    return out


# 시트별 숫자 서식(1부터 센 열): 금액은 천 단위 쉼표, 비율은 %
FORMATS = {"분석_집행현황": {"money_cols": (4, 5, 6, 8, 9), "pct_cols": (7, 10)},
           "분석_변경대비": {"money_cols": (2, 3, 4, 5, 7), "pct_cols": (6,)}}


def _ours(book: Book, name: str) -> bool:
    """이 스크립트가 쓴 시트인지(A1이 '기준일 …'). 사용자가 같은 이름으로 만든 시트는 덮어쓰지 않는다."""
    a1 = book.cells(name).get("A1")
    return a1 is not None and isinstance(a1.value, str) and a1.value.startswith("기준일 ")


def write_sheets(xlsx: Path, res: dict) -> Path:
    if is_locked(xlsx):
        raise LockedError(locked_message(xlsx))
    book = Book(xlsx)
    out = sheets(res)
    if "분석_변경대비" not in out and "분석_변경대비" in book.sheet_names():  # 지난번 변경안 표가 남지 않게
        out["분석_변경대비"] = [[f"기준일 {res['asof']}"], ["변경(안) 없음 — 집행현황 예산변경(안) 열이 비어 있습니다"]]
    taken = [n for n in out if n in book.sheet_names() and not _ours(book, n)]
    if taken:
        raise LayoutError("같은 이름의 시트가 이미 있어 덮어쓰지 않았습니다: " + ", ".join(taken)
                          + ". 그 시트 이름을 바꾼 뒤 다시 실행하세요")
    bak = backup(xlsx, datetime.now())
    e = Editor(xlsx)
    for name, rows in out.items():
        e.put_value_sheet(name, rows, **FORMATS.get(name, {}))
    e.save(xlsx)
    return bak


# ---------- HTML ----------

def _money(v: int) -> str:
    return f"{v:,}"


def _short(v: int) -> str:
    if abs(v) >= 100_000_000:
        return f"{v / 100_000_000:.1f}억".replace(".0억", "억")
    if abs(v) >= 10_000:
        return f"{v / 10_000:,.0f}만"
    return f"{v:,}"


def bars_svg(res: dict) -> str:
    """세세목별 집행률(집행 + 집행예정) 가로 막대. 100% 기준, 기간 경과선."""
    rows = res["lines"]
    lw, w, bh, gap = 190, 420, 14, 14
    top = 22
    h = top + len(rows) * (bh + gap) + 6
    scale = lambda v: max(0.0, min(v, 1.2)) / 1.2 * w
    out = [f'<svg class="chart" viewBox="0 0 {lw + w + 70} {h}" role="img" aria-label="세세목별 집행률">']
    for t in (0, 0.5, 1.0):
        x = lw + scale(t)
        out.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{h - 4}" stroke="{LINE}" stroke-width="1"/>')
        out.append(f'<text x="{x:.1f}" y="{top - 10}" class="tick" text-anchor="middle">{int(t * 100)}%</text>')
    if res["elapsed"] is not None:
        x = lw + scale(res["elapsed"])
        out.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{h - 4}" stroke="{MUTED}" stroke-width="1.5"/>')
        out.append(f'<text x="{x + 4:.1f}" y="{h - 6}" class="tick">기간 경과 {res["elapsed"] * 100:.0f}%</text>')
    for i, x in enumerate(rows):
        y = top + i * (bh + gap)
        name = H.escape(x["세세목"])
        out.append(f'<text x="{lw - 10}" y="{y + bh - 3}" class="lab" text-anchor="end">{name}</text>')
        r1 = x["집행률"] or 0
        r2 = (x["예상집행률"] or 0)
        w1, w2 = scale(r1), scale(r2)
        tip = H.escape(f"{x['세세목']} · 예산 {_money(x['예산'])}원 · 집행 {_money(x['집행'])}원({pct(x['집행률'])})"
                       f" · 집행예정 {_money(x['집행예정'])}원")
        out.append(f'<g class="mark" data-tip="{tip}"><rect x="{lw}" y="{y - 4}" width="{w + 60}" height="{bh + 8}" fill="transparent"/>')
        if w2 > w1 + 2:
            out.append(f'<rect x="{lw + w1 + (2 if w1 else 0):.1f}" y="{y}" width="{max(w2 - w1 - (2 if w1 else 0), 0):.1f}" '
                       f'height="{bh}" rx="3" fill="{BLUE2}"/>')
        if w1 > 0:
            out.append(f'<rect x="{lw}" y="{y}" width="{w1:.1f}" height="{bh}" rx="3" fill="{BLUE}"/>')
        over = x["집행"] > x["예산"]
        label = pct(x["집행률"]) + (" 초과" if over else "")
        out.append(f'<text x="{lw + max(w1, w2) + 6:.1f}" y="{y + bh - 3}" class="val{" bad" if over else ""}">{label}</text></g>')
    out.append("</svg>")
    return "".join(out)


def _nice(v: int) -> int:
    """축 최댓값을 1·2·5 × 10^k 로 올림."""
    if v <= 0:
        return 1
    k = 10 ** (len(str(int(v))) - 1)
    for f in (1, 2, 5, 10):
        if v <= f * k:
            return f * k
    return 10 * k


def months_svg(res: dict) -> str:
    m = res["monthly"]
    if not m:
        return '<p class="empty">전표제출 날짜가 있는 집행이 아직 없습니다.</p>'
    keys = list(m)
    mx = _nice(max(m.values()))
    lw, w, h, top = 56, max(260, len(keys) * 44), 180, 16
    bw = 22
    step = w / len(keys)
    y0 = h - 24
    sc = lambda v: (y0 - top) * v / mx
    out = [f'<svg class="chart" viewBox="0 0 {lw + w + 10} {h}" role="img" aria-label="월별 집행액">']
    for t in (0, 0.5, 1):
        y = y0 - sc(mx * t)
        out.append(f'<line x1="{lw}" y1="{y:.1f}" x2="{lw + w}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1"/>')
        out.append(f'<text x="{lw - 6}" y="{y + 4:.1f}" class="tick" text-anchor="end">{_short(int(mx * t))}</text>')
    for i, k in enumerate(keys):
        x = lw + i * step + (step - bw) / 2
        bh = sc(m[k])
        tip = H.escape(f"{k} · {_money(m[k])}원")
        out.append(f'<g class="mark" data-tip="{tip}"><rect x="{lw + i * step:.1f}" y="{top}" width="{step:.1f}" '
                   f'height="{y0 - top}" fill="transparent"/>')
        out.append(f'<path d="M{x:.1f},{y0} V{y0 - bh + 4:.1f} Q{x:.1f},{y0 - bh:.1f} {x + 4:.1f},{y0 - bh:.1f} '
                   f'H{x + bw - 4:.1f} Q{x + bw:.1f},{y0 - bh:.1f} {x + bw:.1f},{y0 - bh + 4:.1f} V{y0} Z" fill="{BLUE}"/>')
        if m[k] == max(m.values()):
            out.append(f'<text x="{x + bw / 2:.1f}" y="{y0 - bh - 5:.1f}" class="val" text-anchor="middle">{_short(m[k])}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{h - 8}" class="tick" text-anchor="middle">{int(k[5:])}월</text></g>')
    out.append("</svg>")
    return "".join(out)


def _table(head: list[str], rows: list[list], num: set[int] = frozenset()) -> str:
    th = "".join(f'<th class="{"n" if i in num else ""}">{H.escape(h)}</th>' for i, h in enumerate(head))
    body = []
    for r in rows:
        tds = "".join(f'<td class="{"n" if i in num else ""}">{v}</td>' for i, v in enumerate(r))
        body.append(f"<tr>{tds}</tr>")
    return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def _funds(res: dict) -> list[tuple[str, int]]:
    """재원별 집행: 재원 순서대로, '재원 미지정'은 맨 끝."""
    f = res.get("by_fund") or {}
    return [(k, v) for k, v in f.items() if k != UNASSIGNED] + ([(UNASSIGNED, f[UNASSIGNED])] if UNASSIGNED in f else [])


def _rate(v: int, whole: int):
    return v / whole if whole else None


def render_html(res: dict) -> str:
    t = res["total"]
    e = H.escape
    period = f"{res['period'][0]} ~ {res['period'][1]}" if res["period"] else "사업기간 미기재"
    tiles = [("예산", f"{_money(t['예산'])}원", ""), ("집행", f"{_money(t['집행'])}원", f"집행률 {pct(t['집행률'])}" + (f" · 미분류 {_money(t['미분류'])}원 포함" if t.get("미분류") else "")),
             ("잔액", f"{_money(t['잔액'])}원", ""),
             ("집행예정 포함", pct(t["예상집행률"]), f"집행예정 {_money(t['집행예정'])}원")]
    if res["elapsed"] is not None:
        tiles.append(("기간 경과", pct(res["elapsed"]), period))
    tiles_html = "".join(f'<div class="tile"><span>{a}</span><b>{b}</b><small>{c}</small></div>' for a, b, c in tiles)
    warns = res["warnings"] + (res["change"]["warnings"] if res["change"] else [])
    warns = sorted(warns, key=lambda w: w["level"] != "높음")
    warn_html = "".join(f'<li class="{"hi" if w["level"] == "높음" else "mid"}"><i aria-hidden="true">!</i>'
                        f'<b>{e(w["level"])}</b> {e(w["세세목"])} — {e(w["msg"])}</li>' for w in warns) \
        or '<li class="ok">경고 없음</li>'
    lines_rows = [[e(x["비목"]), e(x["세세목"]), _money(x["예산"]), _money(x["집행"]), _money(x["잔액"]), pct(x["집행률"]),
                   _money(x["집행예정"]), pct(x["예상집행률"])] for x in res["lines"]]
    lines_rows.append(["<b>합계</b>", "", _money(t["예산"]), _money(t["집행"]), _money(t["잔액"]), pct(t["집행률"]),
                       _money(t["집행예정"]), pct(t["예상집행률"])])
    method = " · ".join(f"{e(k)} {_money(v)}원" for k, v in sorted(res["by_method"].items(), key=lambda kv: -kv[1])) or "-"
    fund_html = ""
    if res.get("by_fund"):
        frows = [[("<span class=bad>" + e(k) + "</span>") if k == UNASSIGNED else e(k), _money(v), pct(_rate(v, t["집행"]))]
                 for k, v in _funds(res)]
        fund_html = ('<section><h2>재원별 집행</h2><p class="note">집행 건마다 적은 재원구분으로 더함 · '
                     '재원 미지정은 재원구분 칸이 빈 건</p>' + _table(["재원", "집행", "비율"], frows, {1, 2}) + "</section>")
    ch_html = ""
    ch = res["change"]
    if ch:
        rows = [[e(x["비목"]), e(x["세세목"]), _money(x["당초"]), _money(x["변경"]),
                 f'{"+" if x["증감"] > 0 else ""}{_money(x["증감"])}', _money(x["변경후잔액"])]
                for x in ch["lines"] if x["증감"]]
        appr = " · ".join(f"{e(b)}: {e(a)}" for b, a in ch["approval"].items())
        ch_html = (f'<section><h2>사업비 변경(안)</h2><p class="note">변경 전 {_money(ch["total_before"])}원 → 변경 후 '
                   f'{_money(ch["total_after"])}원 {"(총액 일치)" if ch["total_match"] else "<b class=bad>총액 불일치</b>"}'
                   f' · 승인: {appr}</p>'
                   + _table(["비목", "세세목", "당초", "변경", "증감", "변경 후 잔액"], rows, {2, 3, 4, 5}) + "</section>")
    checks = res["checks"]
    ck_html = _table(["유형", "연번", "내용", "고칠 방법"],
                     [[e(c["유형"]), "" if c["연번"] is None else e(str(c["연번"])), e(c["내용"]), e(c["고칠 방법"])] for c in checks]) \
        if checks else '<p class="empty">점검에서 찾은 문제가 없습니다.</p>'
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(res['title'])} 사업비 현황 ({res['asof']})</title>
<style>
:root{{--blue:{BLUE};--blue2:{BLUE2};--red:{RED};--ink:{INK};--muted:{MUTED};--line:{LINE};--bg:#F6F8FB}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 "Pretendard Variable",Pretendard,"Noto Sans KR","Malgun Gothic",sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:32px 24px 56px}}
header h1{{font-size:24px;margin:0 0 4px;letter-spacing:-.01em}}header p{{margin:0;color:var(--muted)}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:24px 0}}
.tile{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:2px}}
.tile span{{color:var(--muted);font-size:13px}}.tile b{{font-size:20px;font-variant-numeric:tabular-nums}}.tile small{{color:var(--muted)}}
section{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin-top:16px}}
h2{{font-size:16px;margin:0 0 12px}}.grid{{display:grid;grid-template-columns:3fr 2fr;gap:16px}}.grid section{{margin-top:0}}
.legend{{display:flex;gap:16px;color:var(--muted);font-size:12px;margin:-4px 0 8px}}.legend i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
.chart{{width:100%;height:auto;display:block}}.chart text{{font-family:inherit}}.tick{{fill:var(--muted);font-size:11px}}.lab{{fill:var(--ink);font-size:12px}}
.val{{fill:var(--ink);font-size:11px;font-variant-numeric:tabular-nums}}.val.bad{{fill:var(--red);font-weight:600}}
.mark:hover rect[fill="{BLUE}"],.mark:hover path{{opacity:.85}}
ul.warn{{list-style:none;margin:0;padding:0}}ul.warn li{{padding:7px 0;border-bottom:1px solid var(--line)}}ul.warn li:last-child{{border:0}}
ul.warn i{{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;font-style:normal;font-size:12px;font-weight:700;color:#fff;margin-right:8px}}
li.hi i{{background:var(--red)}}li.mid i{{background:#B85A06}}li.ok{{color:var(--muted)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{color:var(--muted);font-weight:600;background:#FAFBFD}}th.n,td.n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.note{{color:var(--muted);margin:-4px 0 10px}}.bad{{color:var(--red)}}.empty{{color:var(--muted);margin:0}}
#tip{{position:fixed;pointer-events:none;background:var(--ink);color:#fff;font-size:12px;padding:6px 9px;border-radius:6px;opacity:0;transition:opacity .1s;max-width:320px}}
@media (max-width:760px){{.grid{{grid-template-columns:1fr}}}}
@media print{{body{{background:#fff}}section,.tile{{break-inside:avoid}}#tip{{display:none}}}}
</style></head><body><main>
<header><h1>{e(res['title'])}</h1><p>사업비 집행 현황 · 기준일 {res['asof']} · 사업기간 {period}</p></header>
<div class="tiles">{tiles_html}</div>
<section><h2>세세목별 집행률</h2><div class="legend"><span><i style="background:{BLUE}"></i>집행</span><span><i style="background:{BLUE2}"></i>집행예정</span><span>세로선: 기간 경과</span></div>{bars_svg(res)}</section>
<div class="grid" style="margin-top:16px"><section><h2>월별 집행액 (전표제출 기준)</h2>{months_svg(res)}<p class="note" style="margin:8px 0 0">지급방법: {method}</p></section>
<section><h2>경고</h2><ul class="warn">{warn_html}</ul></section></div>
{fund_html}
{ch_html}
<section><h2>정산 점검 ({len(checks)}건)</h2>{ck_html}</section>
<section><h2>세세목별 표</h2>{_table(["비목", "세세목", "예산", "집행", "잔액", "집행률", "집행예정", "예상 집행률"], lines_rows, {2, 3, 4, 5, 6, 7})}</section>
</main><div id="tip" role="tooltip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.mark').forEach(g=>{{
 g.addEventListener('mousemove',ev=>{{tip.textContent=g.dataset.tip;tip.style.opacity=1;
  tip.style.left=Math.min(ev.clientX+12,innerWidth-330)+'px';tip.style.top=(ev.clientY+14)+'px'}});
 g.addEventListener('mouseleave',()=>tip.style.opacity=0)}});
</script></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="사업비 집행·변경·정산 분석")
    ap.add_argument("xlsx")
    ap.add_argument("--asof", help="기준일 YYYY-MM-DD (기본 오늘)")
    ap.add_argument("--move-limit", type=float)
    ap.add_argument("--json")
    ap.add_argument("--html")
    ap.add_argument("--write-sheets", action="store_true")
    a = ap.parse_args()
    x = Path(a.xlsx)
    asof = date.fromisoformat(a.asof) if a.asof else date.today()
    res = run(x, asof, a.move_limit)
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.html:
        Path(a.html).write_text(render_html(res), encoding="utf-8")
    if a.write_sheets:
        try:
            bak = write_sheets(x, res)
        except LockedError as err:
            print(err, file=sys.stderr)
            sys.exit(2)
        print(f"시트 기록 완료 (백업: {bak})")
    t = res["total"]
    print(f"예산 {t['예산']:,}원 · 집행 {t['집행']:,}원({pct(t['집행률'])}) · 잔액 {t['잔액']:,}원 · "
          f"경고 {len(res['warnings'])}건 · 점검 {len(res['checks'])}건" + (" · 변경(안) 있음" if res["change"] else ""))


if __name__ == "__main__":
    run_cli(main)
