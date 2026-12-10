"""레이아웃 자산뱅크 도구: 쪽 배치를 고르고, 내용을 채워 쪽 마크업을 만들고, 모음 화면을 만든다.

배치는 assets/layouts/bank.html에 있다(설명은 references/layouts.md). 배치 하나 = 뼈대(제목 자리) + 본문 부품.

  python deck_layout.py list [--struct 대조] [--orient portrait]          배치 목록
  python deck_layout.py show <배치>                                       틀과 예시 값(JSON)을 보여 준다
  python deck_layout.py pick --struct 과정 [--n 4] [--deck 덱.html] [--page 5] [--orient portrait] [-k 3] [--seed 7]
                                                                          알맞은 배치 후보(덱에서 이미 쓴 배치·바로 앞 쪽 뼈대는 피함)
  python deck_layout.py fill 쪽.json [-o 쪽.html] [--org "기관 · 자료"] [--start 3] [--total 12]
                                                                          내용(JSON, {"layout":"vs",…} 하나 또는 목록)을 채워 sheet-wrap을 만든다
  python deck_layout.py gallery [-o layouts.html] [--orient portrait] [--style "--blue:#2E7D4F;--accent:#E8A33D"] [--density 1]
                                                                          모든 배치를 예시 값으로 채운 모음(시안 화면)
  python deck_layout.py concepts [-o concepts.html] [--style ...]        컨셉 4종(보고형·잡지형·무대형·타일형) 미리보기
  --concept report|magazine|stage|tile(또는 보고형 등)  pick은 그 컨셉의 배치·뼈대를 앞에, gallery는 그 컨셉의 언어로 그 배치만
  --lang lg-swiss 등                                       fill·gallery에서 쪽에 디자인 언어 클래스를 붙인다
  python deck_layout.py doc                                               references/layouts.md의 배치 표를 다시 쓴다

쪽 JSON의 키는 배치마다 다르다(show로 예시를 본다). 모든 배치에 공통: h2(결론 문장, <em> 허용), section(섹션 번호),
name(섹션 이름), context(머리글 오른쪽 맥락, 선택), density(1~4, 선택), notes(발표 스크립트, 선택).
"""
import html, json, pathlib, random, re, sys

sys.dont_write_bytecode = True
SK = pathlib.Path(__file__).resolve().parent.parent
BANK = SK / 'assets' / 'layouts' / 'bank.html'
CONCEPTS = json.loads((SK / 'assets' / 'concepts.json').read_text(encoding='utf-8'))['concepts']
STRUCTS = ['하나', '수치', '나열', '대조', '과정', '확장', '설명']
FRAMES = {'': '제목 위', 'ly-side': '왼쪽 제목 단', 'ly-band': '색 띠 단', 'ly-cap': '머리 띠', 'ly-center': '가운데',
          'ly-foot': '아래 제목', 'ly-media': '반쪽 그림(오른쪽)', 'ly-media left': '반쪽 그림(왼쪽)'}
SIZE = {'landscape': ('297mm', '210mm'), 'portrait': ('210mm', '297mm')}


def load():
    t = BANK.read_text(encoding='utf-8')
    out = []
    for m in re.finditer(r'<template\s([^>]*)>(.*?)</template>', t, re.S):
        a = dict(re.findall(r'data-([a-z]+)="([^"]*)"', m.group(1)))
        body = m.group(2)
        s = re.search(r'<script type="application/json">(.*?)</script>', body, re.S)
        a['sample'] = json.loads(s.group(1)) if s else {}
        a['body'] = (body[:s.start()] + body[s.end():]).strip() if s else body.strip()
        lo, _, hi = a.get('n', '1').partition('-')
        a['lo'], a['hi'] = int(lo), int(hi or lo)
        out.append(a)
    return out


def get(bank, i):
    for b in bank:
        if b['id'] == i: return b
    sys.exit('배치 "%s"가 없습니다. list로 이름을 확인하세요.' % i)


# ---------- 틀 채우기 ----------
def look(stack, k):
    if k == '.': return stack[-1]
    if '@n' in k:
        v = look(stack, k.split('@')[0]); return len(v) if isinstance(v, list) else 0
    for c in reversed(stack):
        if isinstance(c, dict) and k in c: return c[k]
    return None


SEC = re.compile(r'\{\{([#^])\s*([\w.@-]+)\s*\}\}(.*?)\{\{/\s*\2\s*\}\}', re.S)


def render(t, stack):
    def sec(m):
        kind, k, inner = m.groups(); v = look(stack, k)
        if kind == '^': return '' if v else render(inner, stack)
        if not v: return ''
        if isinstance(v, list):
            return ''.join(render(inner, stack + [{'@i': n + 1, '@i0': n}, x]) for n, x in enumerate(v))
        return render(inner, stack + [v] if isinstance(v, dict) else stack)
    t = SEC.sub(sec, t)
    t = re.sub(r'\{\{\{\s*([\w.@-]+)\s*\}\}\}', lambda m: str(look(stack, m.group(1)) or ''), t)
    return re.sub(r'\{\{\s*([\w.@-]+)\s*\}\}', lambda m: html.escape(str('' if look(stack, m.group(1)) is None else look(stack, m.group(1))), quote=True), t)


def text(s): return re.sub(r'<[^>]+>', '', s or '').strip()


def sheet(b, d, page=1, total=None, org='포항테크노파크 · 자료 제목', lang=''):
    d = {**d}
    cls = ' '.join(x for x in ['sheet', d.get('lang', lang), b.get('frame', '')] if x)
    attrs = ' data-layout="%s"' % b['id'] + (' data-density="%s"' % d['density'] if d.get('density') else '')
    head = '<header><div class="section-lockup"><b class="section-number">%s</b><span class="section-name">%s</span></div>%s</header>' % (
        html.escape(str(d.get('section', ''))), html.escape(d.get('name', '')),
        '<span class="page-context">%s</span>' % html.escape(d['context']) if d.get('context') else '')
    notes = '<aside class="notes">%s</aside>' % html.escape(d['notes']) if d.get('notes') else ''
    foot = '<footer><span>%s</span><span>%02d / %s</span></footer>' % (html.escape(d.get('org', org)), page, '%02d' % total if total else 'NN')
    return ('<div class="sheet-wrap"><section class="%s" id="p%d"%s aria-label="%d쪽: %s">%s<h2>%s</h2>%s%s%s</section></div>'
            % (cls, page, attrs, page, html.escape(text(d.get('h2', ''))), head, d.get('h2', ''), render(b['body'], [d]), foot, notes))


# ---------- 명령 ----------
def fits(b, orient): return orient != 'portrait' or b.get('orient') == 'both'


def cmd_list(bank, a):
    st, ori = opt(a, '--struct'), opt(a, '--orient', 'landscape')
    for s in STRUCTS:
        rows = [b for b in bank if b['struct'] == s and (not st or st == s) and fits(b, ori)]
        if not rows: continue
        print('\n[%s] %d개' % (s, len(rows)))
        for b in rows:
            print('  %-13s %-22s 뼈대: %-12s 항목 %-4s %s%s' % (b['id'], b['name'], FRAMES.get(b['frame'], b['frame']), b['n'],
                  b['use'], '' if b['orient'] == 'both' else ' (가로만)'))


def cmd_show(bank, a):
    b = get(bank, a[0])
    print('# %s — %s (%s · 뼈대 %s · 항목 %s)\n# %s\n\n## 예시 값(JSON, 이 키로 채운다)\n%s\n\n## 틀(h2 다음)\n%s' % (
        b['id'], b['name'], b['struct'], FRAMES.get(b['frame'], b['frame']), b['n'], b['use'],
        json.dumps({'layout': b['id'], **b['sample']}, ensure_ascii=False, indent=1), b['body']))


def used(deck):
    if not pathlib.Path(deck).exists(): sys.exit('덱 파일이 없습니다: %s' % deck)
    h = pathlib.Path(deck).read_text(encoding='utf-8')
    out = []
    for m in re.finditer(r'<section class="sheet([^"]*)"([^>]*)>', h):
        d = re.search(r'data-layout="([^"]*)"', m.group(2)); out.append((m.group(1), d.group(1) if d else ''))
    return out


def cmd_pick(bank, a):
    st, n, ori = opt(a, '--struct'), opt(a, '--n'), opt(a, '--orient', 'landscape')
    k, seed, deck, page = int(opt(a, '-k', 3)), opt(a, '--seed'), opt(a, '--deck'), opt(a, '--page')
    cc = concept(opt(a, '--concept'))
    rnd = random.Random(seed)
    seen, prev = set(), None
    if deck:
        u = used(deck); seen = {x[1] for x in u if x[1]}
        if u:
            i = (int(page) - 2) if page else len(u) - 1
            if 0 <= i < len(u): prev = next((f for f in FRAMES if f and f in u[i][0].split()), '') if u[i][1] or 'ly-' in u[i][0] else ''
    if st and st not in STRUCTS: sys.exit('구조는 %s 중 하나입니다' % ' · '.join(STRUCTS))
    cand = []
    for b in bank:
        if st and b['struct'] != st or not fits(b, ori): continue
        s = rnd.random()
        if n: s += 2 if b['lo'] <= int(n) <= b['hi'] else -3
        if b['id'] in seen: s -= 2.5
        if cc: s += (1.5 if b['id'] in cc['layouts'] else 0) + (.8 if b['frame'].split(' ')[0] in cc['frames'] else -1)
        if prev is not None and b['frame'].split(' ')[0] == prev: s -= 1.5
        cand.append((s, b))
    cand.sort(key=lambda x: -x[0])
    if not cand: sys.exit('맞는 배치가 없습니다')
    print('후보 %d개%s%s' % (min(k, len(cand)), ' (덱에서 쓴 배치 %d개는 뒤로)' % len(seen) if seen else '', ' · 앞 쪽 뼈대: %s' % FRAMES.get(prev, prev) if prev is not None else ''))
    for s, b in cand[:k]:
        print('  %-13s %-22s 뼈대: %-12s 항목 %-4s %s%s' % (b['id'], b['name'], FRAMES.get(b['frame'], b['frame']), b['n'], b['use'],
              ' [이미 씀]' if b['id'] in seen else ''))
    print('채우기: deck_layout.py show <배치> 로 키를 보고, 쪽.json을 만들어 deck_layout.py fill 쪽.json')


def cmd_fill(bank, a):
    src = json.loads(pathlib.Path(a[0]).read_text(encoding='utf-8'))
    pages = src if isinstance(src, list) else [src]
    start, total, org = int(opt(a, '--start', 1)), opt(a, '--total'), opt(a, '--org')
    out = []
    for i, d in enumerate(pages):
        if 'layout' not in d: sys.exit('%d번째 쪽에 "layout"이 없습니다' % (i + 1))
        b = get(bank, d['layout'])
        out.append(sheet(b, d, start + i, int(total) if total else None, lang=opt(a, '--lang', ''), **({'org': org} if org else {})))
    h = '\n'.join(out)
    o = opt(a, '-o')
    if o: pathlib.Path(o).write_text(h + '\n', encoding='utf-8', newline='\n'); print('쪽 %d장 → %s' % (len(out), o))
    else: print(h)


CSS = '''.lb-grid{max-width:1500px;margin:0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.lb-grid.portrait{grid-template-columns:repeat(4,1fr)}
.lb-grid .variant{margin:0;padding:12px 12px 14px}.lb-grid .variant-head{margin-bottom:8px;gap:6px 10px}.lb-grid .variant-head b{font-size:13pt}.lb-grid .variant-head span{font-size:10.5pt}
.lb-grid .variant-sheets{grid-template-columns:1fr}
.lb-sec{max-width:1500px;margin:26px auto 10px;font-size:15pt}.lb-sec small{font-size:11pt;color:var(--muted);font-weight:400;margin-left:10px}
@media(max-width:1100px){.lb-grid,.lb-grid.portrait{grid-template-columns:1fr 1fr}}'''


def cmd_gallery(bank, a):
    ori = opt(a, '--orient', 'landscape'); sw, sh = SIZE[ori]
    style = '--sw:%s;--sh:%s;%s' % (sw, sh, (opt(a, '--style') or '').replace('"', "'"))
    dens = opt(a, '--density')
    pv = ' data-orient="portrait"' if ori == 'portrait' else ''
    cc = concept(opt(a, '--concept')); lang = opt(a, '--lang') or (next(iter(cc['langs'])) if cc else '')
    parts, n = [], 0
    for s in STRUCTS:
        rows = [b for b in bank if b['struct'] == s and fits(b, ori) and (not cc or b['id'] in cc['layouts'])]
        if not rows: continue
        parts.append('<h2 class="lb-sec">%s<small>%d개</small></h2><div class="lb-grid%s">' % (s, len(rows), ' portrait' if pv else ''))
        for b in rows:
            n += 1
            d = dict(b['sample']); d.setdefault('density', dens) if dens else None
            parts.append('<section class="variant"%s style="%s"><div class="variant-head"><b>%s</b><span>%s · 뼈대 %s · 항목 %s</span><span>%s</span></div><div class="variant-sheets">%s</div></section>'
                         % (pv, style, b['id'], b['name'], FRAMES.get(b['frame'], b['frame']), b['n'], b['use'], sheet(b, d, n, lang=lang)))
        parts.append('</div>')
    o = pathlib.Path(opt(a, '-o', 'layouts.html'))
    h = ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>레이아웃 자산뱅크</title>\n'
         '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">\n'
         '<style>/*DECK_CSS*/\n/*LANG_CSS*/\n/*CMP_CSS*/\n%s</style></head>\n<body class="compare">\n<header class="cmp-top"><h1>레이아웃 자산뱅크 — %d가지 배치%s</h1>'
         '<p>구조(하나·수치·나열·대조·과정·확장·설명)별 배치입니다. 카드 위 이름(예: vs)으로 고르고 deck_layout.py fill로 채웁니다. 쪽을 누르면 크게 보입니다(Esc로 닫기).</p></header>\n%s\n'
         '<script>/*CMP_JS*/</script></body></html>') % (CSS, n, ' (세로형)' if pv else '', '\n'.join(parts))
    o.write_text(h, encoding='utf-8', newline='\n')
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import deck_build
    deck_build.build(str(o))
    print('배치 %d가지 → %s' % (n, o))


def concept(c):
    if not c: return None
    for k, v in CONCEPTS.items():
        if c in (k, v['name']): return v
    sys.exit('컨셉은 %s 중 하나입니다' % ' · '.join('%s(%s)' % (k, v['name']) for k, v in CONCEPTS.items()))


def cmd_concepts(bank, a):
    """컨셉 미리보기: 컨셉마다(언어가 둘이면 둘 다) 대표 배치 세 장을 뼈대가 다르게 골라 나란히."""
    ori = opt(a, '--orient', 'landscape'); sw, sh = SIZE[ori]
    style = '--sw:%s;--sh:%s;%s' % (sw, sh, (opt(a, '--style') or '').replace('"', "'"))
    pv = ' data-orient="portrait"' if ori == 'portrait' else ''
    by = {b['id']: b for b in bank}
    rows, n = [], 0
    for key, c in CONCEPTS.items():
        for j, (lang, lname) in enumerate(c['langs'].items()):
            pick, frames = [], set()
            for strict in (True, False):  # 뼈대가 다르고, 되도록 구조도 다르게
                for i in c['layouts'][j * 3:] + c['layouts']:
                    b = by.get(i)
                    if len(pick) == 3 or not b or b in pick or not fits(b, ori) or b['frame'].split(' ')[0] in frames: continue
                    if strict and b['struct'] in {x['struct'] for x in pick}: continue
                    pick.append(b); frames.add(b['frame'].split(' ')[0])
            dens = c['density'][0]
            sheets = ''
            for b in pick:
                n += 1; d = dict(b['sample']); d['density'] = dens
                sheets += sheet(b, d, n, lang=lang)
            rows.append('<section class="variant"%s%s style="%s"><div class="variant-head"><b>%s · %s</b><span>%s · %s 바탕 · 밀도 %d · 뼈대 %s</span><span>%s</span></div><div class="variant-sheets">%s</div></section>'
                        % (pv, ' data-type="bold"' if c['type'] == 'bold' else '', style, c['name'], lname.split('(')[0], c['feel'], c['bg'], dens,
                           ' · '.join(FRAMES.get(x, x) for x in c['frames'][:4]), '어울리는 자료: ' + c['best'], sheets))
    o = pathlib.Path(opt(a, '-o', 'concepts.html'))
    h = ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>컨셉 4종 미리보기</title>\n'
         '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">\n'
         '<style>/*DECK_CSS*/\n/*LANG_CSS*/\n/*CMP_CSS*/</style></head>\n<body class="compare">\n<header class="cmp-top"><h1>컨셉 4종 — 보고형 · 잡지형 · 무대형 · 타일형</h1>'
         '<p>컨셉은 쪽 문법(디자인 언어)과 즐겨 쓰는 뼈대·배치의 묶음입니다. 색·글꼴·밀도는 시안마다 따로 고릅니다. 쪽을 누르면 크게 보입니다(Esc로 닫기).</p></header>\n%s\n'
         '<script>/*CMP_JS*/</script></body></html>') % '\n'.join(rows)
    o.write_text(h, encoding='utf-8', newline='\n')
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import deck_build
    deck_build.build(str(o))
    print('컨셉 %d줄 → %s' % (len(rows), o))


def cmd_doc(bank, a):
    p = SK / 'references' / 'layouts.md'
    t = p.read_text(encoding='utf-8')
    rows = ['| 구조 | 배치 | 이름 | 뼈대 | 항목 | 쓰는 때 |', '|---|---|---|---|---|---|']
    for s in STRUCTS:
        for b in bank:
            if b['struct'] == s:
                rows.append('| %s | `%s` | %s | %s | %s | %s%s |' % (s, b['id'], b['name'], FRAMES.get(b['frame'], b['frame']), b['n'], b['use'],
                                                                 '' if b['orient'] == 'both' else ' (가로만)'))
    a0, a1 = '<!-- 배치표 시작: deck_layout.py doc이 다시 쓴다 -->', '<!-- 배치표 끝 -->'
    t = t[:t.index(a0) + len(a0)] + '\n' + '\n'.join(rows) + '\n' + t[t.index(a1):]
    p.write_text(t, encoding='utf-8', newline='\n'); print('배치 %d가지 → %s' % (len(bank), p))


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    bank = load()
    f = {'list': cmd_list, 'show': cmd_show, 'pick': cmd_pick, 'fill': cmd_fill, 'gallery': cmd_gallery, 'concepts': cmd_concepts, 'doc': cmd_doc}.get(a[0])
    if not f: sys.exit('명령은 list · show · pick · fill · gallery · concepts · doc 중 하나입니다')
    f(bank, a[1:])


if __name__ == '__main__':
    main(sys.argv[1:])
