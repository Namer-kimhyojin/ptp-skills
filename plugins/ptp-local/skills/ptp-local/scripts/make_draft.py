#!/usr/bin/env python3
"""build.py가 만든 summary.json으로 시내출장비 지급 기안문(HWP)을 만든다."""
import argparse, json, struct, sys
from copy import deepcopy
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hwpio import Ole, pack_records, unpack_records

ROOT = Path(__file__).resolve().parent.parent
PARA, TEXT, SHAPE, SEG, CTRL, LIST, TABLE = 66, 67, 68, 69, 71, 72, 77
u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]
p16 = lambda b, o, v: struct.pack_into('<H', b, o, v)
p32 = lambda b, o, v: struct.pack_into('<I', b, o, v)
enc = lambda s: s.encode('utf-16le')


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


def split(b):
    """문단 글을 (앞 제어문자, 글, 뒤 제어문자+문단끝)으로 나눈다. 제어문자는 8글자(16바이트)."""
    i = 0
    while u16(b, i) < 32 and u16(b, i) not in (0, 10, 13):
        i += 16
    j = i
    while u16(b, j) >= 32:
        j += 2
    return b[:i], b[i:j].decode('utf-16le'), b[j:]


def set_text(recs, k, text):
    """k번째 TEXT 레코드의 글만 바꾸고 문단 글자 수를 맞춘다."""
    pre, _, post = split(recs[k][2])
    recs[k][2] = bytearray(pre + enc(text) + post)
    head = recs[k - 1][2]; assert recs[k - 1][0] == PARA
    p32(head, 0, u32(head, 0) & 0x80000000 | len(recs[k][2]) // 2)
    return len(pre) // 2


def find_text(recs, start):
    for k, (t, _, d) in enumerate(recs):
        if t == TEXT and split(d)[1].strip().startswith(start):
            return k
    raise SystemExit(f'기안문 양식에서 "{start}" 문단을 찾지 못함')


def table_span(recs, near):
    """near 뒤에서 처음 나오는 표의 (CTRL 위치, TABLE 위치, 끝)."""
    c = next(k for k in range(near, len(recs)) if recs[k][0] == CTRL and recs[k][2][:4] == b' lbt')
    lv = recs[c][1]
    e = next(k for k in range(c + 1, len(recs) + 1) if k == len(recs) or recs[k][1] <= lv)
    return c, next(k for k in range(c, e) if recs[k][0] == TABLE), e


def cells_of(recs, t, e):
    out, lv = [], recs[t][1]
    for r in recs[t + 1:e]:
        if r[0] == LIST and r[1] == lv:
            out.append([])
        out[-1].append(r)
    return {(u16(c[0][2], 8), u16(c[0][2], 10)): c for c in out}


def cell(src, col, row, text=None, width=None, height=None, rowspan=None):
    c = deepcopy(src); h = c[0][2]
    p16(h, 8, col); p16(h, 10, row)
    if rowspan:
        p16(h, 14, rowspan)
    if height:
        p32(h, 20, height)
    if width:
        p32(h, 16, width); p32(h, 34, width)
        for r in c:
            if r[0] == SEG:
                p32(r[2], 28, (width - u16(h, 24) - u16(h, 26)) & ~1)
    if text is not None:
        k = next(i for i, r in enumerate(c) if r[0] == TEXT); set_text(c, k, text)
        for r in c:  # 합계 칸은 계산식 필드: 저장된 계산값도 바꾼다
            if r[0] == CTRL and r[2][:4] == b'umf%':
                n = u16(r[2], 9); cmd = r[2][11:11 + 2 * n].decode('utf-16le')
                cmd = cmd[:cmd.rindex(';') + 1] + text
                r[2] = bytearray(r[2][:9] + struct.pack('<H', len(cmd)) + enc(cmd) + r[2][11 + 2 * n:])
    return c


def two_lines(c, h):
    """칸 높이를 두 줄로 늘리고 줄 위치 정보를 비워 한글이 열 때 다시 계산하게 한다."""
    p32(c[0][2], 20, h)
    k = next(i for i, r in enumerate(c) if r[0] == SEG)
    p16(c[k - 3][2], 16, 0); assert c[k - 3][0] == PARA
    del c[k]


def rebuild(recs, c, t, e, new, rows):
    old = recs[t][2]; n = u16(old, 4)
    body = bytearray(old[:18] + struct.pack(f'<{len(rows)}H', *rows) + old[18 + 2 * n:])
    p16(body, 4, len(rows)); p16(body, 6, max(u16(x[0][2], 8) + u16(x[0][2], 12) for x in new))
    recs[t][2] = body
    recs[t + 1:e] = [r for x in new for r in x]


def fill(recs, s):
    team, total = s['team'], s['total']
    a, b = date.fromisoformat(s['start']), date.fromisoformat(s['end'])
    if a.year != b.year:
        m1, m2 = f'{a.year}년 {a.month}월', f'{b.year}년 {b.month}월'
    else:
        m1, m2 = f'{a.month}월', f'{b.month}월'
    span = lambda j: m1 if (a.year, a.month) == (b.year, b.month) else m1 + j + m2
    won = lambda n: f'{n:,}'

    # 제목(머리표 '제  목' 다음 글), 첫 문장
    k = find_text(recs, '제  목')
    k = next(i for i in range(k + 1, len(recs)) if recs[i][0] == TEXT)
    set_text(recs, k, f'{team} {span("~")} 시내출장비 지급')
    set_text(recs, next(i for i in range(k + 1, len(recs)) if recs[i][0] == TEXT),
             f'{team} {span("~")} 시내출장비를 다음과 같이 지급하고자 합니다.')

    # 1. 지급총액: 금액만 굵은 글자 모양
    k = find_text(recs, '1. 지급총액'); label, amt = '1. 지급총액 : ', f'금{won(total)}원'
    set_text(recs, k, f'{label}{amt}(금{korean(total)}원)')
    sh = recs[k + 1][2]; p32(sh, 8, len(label)); p32(sh, 16, len(label) + len(amt))

    # 2. 세부내역: 사람 수만큼 열을 늘리거나 줄이고 폭을 고르게 나눈다
    c, t, e = table_span(recs, find_text(recs, '2. 세부내역')); g = cells_of(recs, t, e)
    last = max(x for x, _ in g); people = s['people']; n = len(people)
    room = sum(u32(g[x, 0][0][2], 16) for x in range(2, last + 1)); w = room // (n + 1)
    row0, row1 = [g[0, 0], g[1, 0]], [g[1, 1]]
    for i, (name, amount) in enumerate(people):
        row0.append(cell(g[2, 0], i + 2, 0, name, w)); row1.append(cell(g[2, 1], i + 2, 1, won(amount), w))
    wl = room - w * n
    row0.append(cell(g[last, 0], n + 2, 0, None, wl)); row1.append(cell(g[last, 1], n + 2, 1, won(total), wl))
    rebuild(recs, c, t, e, row0 + row1, [len(row0), len(row1)])

    # 3. 예산과목: 예산 수만큼 행을 늘리거나 줄인다
    c, t, e = table_span(recs, find_text(recs, '3. 예산과목')); g = cells_of(recs, t, e)
    lr = max(y for _, y in g); bud = s['budgets']; m = len(bud); h = u32(g[1, 1][0][2], 20)
    new, rows, hs = [g[0, 0], g[1, 0], g[2, 0]], [3], []
    for i, (name, amount) in enumerate(bud, 1):
        r = [cell(g[1, 1], 1, i, name), cell(g[2, 1], 2, i, won(amount))]
        if len(name) > 20:  # 긴 사업명은 양식의 작은 글자 모양(11번)
            p32(next(x for x in r[0] if x[0] == SHAPE)[2], 4, 11)
        hs.append(h)
        if sum(2 if ord(ch) > 0x2000 else 1 for ch in name) > 42:  # 한 줄에 안 들어가면 두 줄 높이
            hs[-1] = h * 18 // 10
            two_lines(r[0], hs[-1]); p32(r[1][0][2], 20, hs[-1])
        if i == 1:
            r.insert(0, cell(g[0, 1], 0, 1, None, None, h * m, m)); label = r[0]
        new += r; rows.append(len(r))
    p32(label[0][2], 20, sum(hs))
    new += [cell(g[0, lr], 0, m + 1), cell(g[2, lr], 2, m + 1, won(total))]; rows.append(2)
    rebuild(recs, c, t, e, new, rows)
    delta = sum(hs) - h * (lr - 1)
    if delta:  # 표 높이가 바뀐 만큼 줄 위치 정보를 맞춘다
        p32(recs[c][2], 20, u32(recs[c][2], 20) + delta)
        seg = next(k for k in range(c, 0, -1) if recs[k][0] == SEG)
        d = recs[seg][2]; hh = u32(d, 8) + delta
        p32(d, 8, hh); p32(d, 12, hh); p32(d, 16, hh * 85 // 100)
        for r in recs[c + 1:]:
            if r[0] == SEG and r[1] == 1:
                for o in range(0, len(r[2]), 36):
                    p32(r[2], o + 4, u32(r[2], o + 4) + delta)

    # 붙임
    k = find_text(recs, '붙임.'); text = f'붙임. {team} {span("-")} 시내출장비 상세내역 1부.  끝.'
    set_text(recs, k, text); p32(recs[k + 1][2], 8, len(text))


def preview(recs):
    out = []
    for t, l, d in recs:
        if t == TEXT:
            x = split(d)[1]
            out.append(x if l <= 1 else f'<{x}>')
    return '\r\n'.join(out) + '\r\n'


def main():
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('summary'); ap.add_argument('out')
    ap.add_argument('--template', default=str(ROOT / 'assets/draft_template.hwp'))
    a = ap.parse_args()
    s = json.loads(Path(a.summary).read_text(encoding='utf-8'))
    if not (sum(v for _, v in s['people']) == sum(v for _, v in s['budgets']) == s['total']):
        sys.exit('출장자 합계, 예산 합계, 총액이 서로 다름')
    if len(s['people']) > 9:
        print('알림: 출장자가 9명을 넘어 세부내역 표 칸이 좁다. 한글에서 글자 크기를 확인할 것')
    ole = Ole(a.template); recs = unpack_records(ole['Section0'])
    fill(recs, s)
    ole['Section0'] = pack_records(recs)
    ole['PrvText'] = enc(preview(recs))[:2046]
    ole.save(a.out)
    print('\n'.join(x for x in preview(recs).split('\r\n') if x.strip()))


if __name__ == '__main__':
    main()
