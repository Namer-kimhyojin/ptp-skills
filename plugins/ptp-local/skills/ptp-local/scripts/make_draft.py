#!/usr/bin/env python3
"""build.py가 만든 summary.json으로 시내출장비 지급 기안문(HWPX)을 만든다."""
import argparse, json, re, sys, zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SECTION, PREVIEW = 'Contents/section0.xml', 'Preview/PrvText.txt'
won = lambda n: f'{n:,}'
wide = lambda s: sum(2 if ord(c) > 0x2000 else 1 for c in s)


def korean(n):
    """480000 → 사십팔만 (공문서 관례대로 '일십', '일만'의 일을 적는다)"""
    if n == 0:
        return '영'
    out = ''
    for i, big in enumerate(['', '만', '억', '조']):
        g = n // 10000 ** i % 10000
        if g:
            out = ''.join('일이삼사오육칠팔구'[int(c) - 1] + k for c, k in zip(f'{g:04d}', ['천', '백', '십', '']) if c != '0') + big + out
    return out


# ── 표 만들기 (글자·문단·테두리 번호는 양식 header.xml의 것)
CENTER, LEFT, RIGHT = 2, 17, 18   # 문단 모양
HEAD_CHAR, CHAR = 12, 13          # 글자 모양


def total_field(fid, text):
    """합계 칸: 한글의 블록 합계와 같은 계산식 필드(=SUM(ABOVE)). 표를 고친 뒤 F9로 다시 계산된다."""
    return (f'<hp:ctrl><hp:fieldBegin id="{fid}" type="FORMULA" name="" editable="0" dirty="0" zorder="-1" fieldid="627469685">'
            '<hp:parameters cnt="5" name=""><hp:integerParam name="Prop">8</hp:integerParam>'
            f'<hp:stringParam name="Command">=SUM(ABOVE)??%g,;;{text}</hp:stringParam><hp:stringParam name="Formula">=SUM(ABOVE)</hp:stringParam>'
            f'<hp:stringParam name="ResultFormat">%g,</hp:stringParam><hp:stringParam name="LastResult">{text}</hp:stringParam>'
            f'</hp:parameters></hp:fieldBegin></hp:ctrl><hp:t>{text}</hp:t><hp:ctrl><hp:fieldEnd beginIDRef="{fid}" fieldid="627469685"/></hp:ctrl>')


def cell(col, row, w, h, text, border, char=CHAR, para=CENTER, cols=1, rows=1, head=0, side=510, field=0):
    ps = ''.join(f'<hp:p id="0" paraPrIDRef="{para}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="{char}">'
                 + (total_field(field, t) if field else f'<hp:t>{escape(t)}</hp:t>') + '</hp:run></hp:p>' for t in text.split('\n'))
    return (f'<hp:tc name="" header="{head}" hasMargin="{int(side != 510)}" protect="0" editable="0" dirty="0" borderFillIDRef="{border}">'
            '<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'{ps}</hp:subList><hp:cellAddr colAddr="{col}" rowAddr="{row}"/><hp:cellSpan colSpan="{cols}" rowSpan="{rows}"/>'
            f'<hp:cellSz width="{w}" height="{h}"/><hp:cellMargin left="{side}" right="{side}" top="141" bottom="141"/></hp:tc>')


def table(tid, z, widths, heights, rows, inline):
    """inline=0이면 표가 쪽 경계에서 나뉘고 제목 행이 다음 쪽에 되풀이된다."""
    return (f'<hp:tbl id="{tid}" zOrder="{z}" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
            f'pageBreak="CELL" repeatHeader="1" rowCnt="{len(rows)}" colCnt="{len(widths)}" cellSpacing="0" borderFillIDRef="3" noAdjust="0">'
            f'<hp:sz width="{sum(widths)}" widthRelTo="ABSOLUTE" height="{sum(heights)}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="{inline}" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            '<hp:outMargin left="0" right="0" top="141" bottom="425"/><hp:inMargin left="510" right="510" top="141" bottom="141"/>'
            + ''.join(f'<hp:tr>{"".join(r)}</hp:tr>' for r in rows) + '</hp:tbl>')


WIDTH = 48180  # 본문 폭


LINE, HEAD_ROW, BUDGET_ROW, GAP = 1920, 3404, 1904, 566  # 본문 한 줄, 세부내역 제목 행, 예산 행, 표 바깥 여백
PAGE, TOP = 74977, 26077                                  # 본문 높이, 1쪽에서 세부내역 표가 시작하는 높이


def budget_rows(s):
    return [BUDGET_ROW + LINE * (-(-wide(b['name']) // 48) - 1) for b in s['budgets']]


def budget_height(s):
    return sum(budget_rows(s)) + 2 * BUDGET_ROW + GAP


def flow(s, h):
    """줄 높이가 h일 때 세부내역 표가 끝나는 높이와, 여러 쪽이면 마지막 쪽에 놓이는 줄 수."""
    y, k, split = TOP + HEAD_ROW, 0, False
    for _ in range(len(s['people']) + 1):
        if y + h > PAGE - 600:  # 600: 한글 조판과의 오차 여유
            y, k, split = HEAD_ROW, 0, True  # 다음 쪽: 제목 행 반복
        y += h; k += 1
    return y, k if split else None


def row_height(s):
    """줄 높이를 줄여 전체가 1쪽에 담기면 그만큼 줄인다. 그래도 넘치면 읽기 좋은 높이로 여러 쪽."""
    h = (PAGE - TOP - GAP - HEAD_ROW - budget_height(s) - 7 * LINE) // (len(s['people']) + 1)
    if h >= 1500:
        return min(h, 1948)
    # 합계 줄만 다음 쪽에 남지 않게 높이를 고른다
    return next((h for h in range(1750, 1499, -10) if (flow(s, h)[1] or 9) >= 3), 1750)


def budget_on_new_page(s):
    """예산과목 제목과 표가 세부내역이 끝난 쪽에 함께 들어가지 않으면 다음 쪽에서 시작한다."""
    y = flow(s, row_height(s))[0] + GAP + LINE  # '※' 줄까지
    if y > PAGE:
        y = LINE
    return int(len(s['budgets']) <= 12 and y + 3 * LINE + budget_height(s) > PAGE)


def people_table(s):
    """세부내역: 한 사람이 한 줄. 소속이 여럿이면 소속 칸을 넣는다(쪽이 넘어가도 읽히게 합치지 않음)."""
    people, rate = s['people'], s['rate']
    many = len({p['dept'] for p in people}) > 1
    unit = lambda n: f'({n // 10000}만 원)' if n % 10000 == 0 else f'({won(n)}원)'
    t = f"{rate['hours']:g}"
    cols = [('연번', 4200)] + ([('소속', 12200)] if many else []) + [('성  명', 8200 if many else 13980),
            (f'{t}시간 미만\n{unit(rate["under"])}', 6700 if many else 9500), (f'{t}시간 이상\n{unit(rate["over"])}', 6700 if many else 9500)]
    widths = [w for _, w in cols]; widths.append(WIDTH - sum(widths))
    head, h = HEAD_ROW, row_height(s)
    rows = [[cell(i, 0, w, head, x, 7, HEAD_CHAR, head=1) for i, (x, w) in enumerate(zip([c for c, _ in cols] + ['지급액'], widths))]]
    side = 1100 if many else 1700
    for r, p in enumerate(people, 1):
        c, line = 0, [cell(0, r, widths[0], h, str(r), 3)]
        if many:
            c = 1; line.append(cell(1, r, widths[1], h, p['dept'], 3))
        for x in (p['name'], str(p['under'] or '-'), str(p['over'] or '-')):
            c += 1; line.append(cell(c, r, widths[c], h, x, 3))
        line.append(cell(c + 1, r, widths[-1], h, won(p['amount']), 3, para=RIGHT, side=side))
        rows.append(line)
    n, k = len(people) + 1, len(widths)
    rows.append([cell(0, n, sum(widths[:k - 3]), h, f'합  계 ({len(people)}명)', 7, HEAD_CHAR, cols=k - 3)]
                + [cell(k - 3 + i, n, widths[k - 3 + i], h, str(sum(p[f] for p in people)), 7, HEAD_CHAR) for i, f in enumerate(('under', 'over'))]
                + [cell(k - 1, n, widths[-1], h, won(s['total']), 7, HEAD_CHAR, para=RIGHT, side=side, field=1236686458)])
    return table(1236686457, 5, widths, [head] + [h] * n, rows, 0)


def budget_table(s):
    """예산과목: 예산 하나가 한 줄. 긴 사업명은 칸 안에서 줄을 바꾼다."""
    widths = [8200, 29280]; widths.append(WIDTH - sum(widths)); bud = s['budgets']; m = len(bud)
    hs = budget_rows(s)
    rows = [[cell(i, 0, w, BUDGET_ROW, x, 7, HEAD_CHAR, head=1) for i, (x, w) in enumerate(zip(('구 분', '내 용', '금 액'), widths))]]
    for r, (b, h) in enumerate(zip(bud, hs), 1):
        rows.append(([cell(0, r, widths[0], sum(hs), '예산과목', 3, rows=m)] if r == 1 else [])
                    + [cell(1, r, widths[1], h, b['name'], 3), cell(2, r, widths[2], h, won(b['amount']), 3, para=RIGHT, side=1100)])
    rows.append([cell(0, m + 1, widths[0] + widths[1], BUDGET_ROW, '합  계', 7, HEAD_CHAR, cols=2),
                 cell(2, m + 1, widths[2], BUDGET_ROW, won(s['total']), 7, HEAD_CHAR, para=RIGHT, side=1100, field=1236686460)])
    return table(1236686459, 6, widths, [BUDGET_ROW] + hs + [BUDGET_ROW], rows, int(m <= 12))


def values(s):
    a, b = date.fromisoformat(s['start']), date.fromisoformat(s['end'])
    if a.year != b.year:
        m1, m2 = f'{a.year}년 {a.month}월', f'{b.year}년 {b.month}월'
    else:
        m1, m2 = f'{a.month}월', f'{b.month}월'
    span = lambda j: m1 if (a.year, a.month) == (b.year, b.month) else m1 + j + m2
    text = {'제목': f"{s['team']} {span('~')} 시내출장비 지급",
            '본문': f"{s['team']} {span('~')} 시내출장비를 다음과 같이 지급하고자 합니다.",
            '지급총액': f"금{won(s['total'])}원", '한글금액': f"금{korean(s['total'])}원",
            '붙임': f"붙임. {s['team']} {span('-')} 시내출장비 상세내역 1부.  끝."}
    return {k: escape(v) for k, v in text.items()} | {'세부내역표': people_table(s), '예산과목표': budget_table(s), '예산쪽나눔': str(budget_on_new_page(s))}


def check(s):
    r = s['rate']
    for p in s['people']:
        if p['under'] * r['under'] + p['over'] * r['over'] != p['amount']:
            sys.exit(f"{p['name']}: 출장일수로 계산한 금액과 지급액이 다름")
    if not (sum(p['amount'] for p in s['people']) == sum(b['amount'] for b in s['budgets']) == s['total']):
        sys.exit('출장자 합계, 예산 합계, 총액이 서로 다름')


def plain(xml):
    """기안문의 글을 문단·표 줄 단위로 뽑는다(미리보기와 화면 확인용)."""
    out = []
    xml = re.sub(r'<hp:tr>(.*?)</hp:tr>', lambda m: '<hp:p >' + ' | '.join(' '.join(re.findall(r'<hp:t>(.*?)</hp:t>', c)) for c in m[1].split('</hp:tc>')[:-1]).join(('<hp:t>', '</hp:t>')) + '</hp:p><hp:p >', xml, flags=re.S)
    for p in re.split(r'<hp:p ', xml)[1:]:
        t = ''.join(re.findall(r'<hp:t>(.*?)</hp:t>', p, re.S))
        if t.strip():
            out.append(t.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    return '\r\n'.join(out)


def main():
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('summary'); ap.add_argument('out')
    ap.add_argument('--template', default=str(ROOT / 'assets/draft_template.hwpx'))
    a = ap.parse_args()
    if not a.out.lower().endswith('.hwpx'):
        ap.error('저장할 이름은 .hwpx로 끝나야 함')
    s = json.loads(Path(a.summary).read_text(encoding='utf-8'))
    check(s); v = values(s)
    with zipfile.ZipFile(a.template) as z:
        parts = [(i, z.read(i)) for i in z.infolist()]
    xml = next(d for i, d in parts if i.filename == SECTION).decode('utf-8')
    missing = [k for k in v if '{{%s}}' % k not in xml]
    if missing:
        sys.exit(f"양식에 자리표시가 없음: {', '.join(missing)}")
    xml = re.sub(r'\{\{(\S+?)\}\}', lambda m: v[m[1]], xml); text = plain(xml)
    with zipfile.ZipFile(a.out, 'w') as z:  # mimetype은 압축하지 않은 첫 항목이어야 한다
        for i, d in parts:
            z.writestr(i, {SECTION: xml.encode('utf-8'), PREVIEW: text[:1000].encode('utf-8')}.get(i.filename, d))
    print(text.replace('\r\n', '\n'))


if __name__ == '__main__':
    main()
