#!/usr/bin/env python3
"""ptp-deck 연출 도구 — 발표 대본을 읽어 쪽과 개체에 카메라·등장·조명 효과를 자동으로 붙인다 (표준 라이브러리만, 인터넷 접속 없음)

  python deck_direct.py objects <덱.html>                대본에서 부를 수 있는 개체 목록(쪽별)
  python deck_direct.py plan  <덱.html> <대본.md>        연출 계획만 보기(덱은 바꾸지 않음)
  python deck_direct.py apply <덱.html> <대본.md> [--no-notes]   연출을 덱에 붙이고 연출표(.md)를 만든다. 다시 실행하면 새로 붙인다
      --no-notes   대본을 덱에 넣지 않는다(외부 공유본)
  python deck_direct.py clear <덱.html>                  이 도구가 붙인 연출과 대본만 걷어낸다

대본 형식
  # 제목
  분위기: 공식 보고      (공식 보고 · 심사 · 설명 · 교육 · 설득 · 제안 · 홍보 · 행사)
  시간: 10분
  카메라: track          (생략하면 track)
  ## 3쪽 핵심 요약
  결론부터 말씀드리겠습니다.                      ← 개체를 부르지 않으면 말만 한다
  맞춤 과정을 정규 과정으로 바꾸자는 것입니다. [결론 | 강조]   ← [개체 | 의도], 의도는 생략 가능
  첫째, 참여기업의 요구가 많았습니다. [수요 확인]
  정리하면 준비는 끝났습니다. [전체]
  쪽 카메라를 정하려면 쪽 안에 '연출: dolly' 한 줄
  의도: 차례 · 강조 · 숫자 · 비교 · 흐름 · 전체 · 전환 · 연결 · 들어가기 · 없음
"""
import html as H, importlib.util, json, pathlib, re, sys
from html.parser import HTMLParser

HERE = pathlib.Path(__file__).resolve().parent
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
INTENTS = ['차례', '강조', '숫자', '비교', '흐름', '전체', '전환', '연결', '들어가기', '없음']
CPM = 260  # 분당 글자 수(공백 제외)
# 분위기 → (세기, 쪽당 클릭, 쪽당 줌, 줌을 쓰는 쪽 비율, 다른 카메라 쪽 수)
MOOD = {'심사': ('calm', 4, 1, .25, 1), '공식 보고': ('standard', 4, 1, .3, 1), '보고': ('standard', 4, 1, .3, 1), '설명': ('standard', 5, 2, .4, 2), '교육': ('standard', 6, 3, .5, 2),
        '설득': ('standard', 5, 2, .45, 2), '제안': ('standard', 5, 2, .45, 2), '홍보': ('bold', 5, 3, .5, 2), '행사': ('bold', 5, 3, .5, 2)}
CARD = set('stage-num stage-word metric improve option outcome target year action plain fact clip summary-key curriculum-result side org-top org-base st before after'.split())
WIDE = set('trend colchart funnel band total-band target-band feedback ask note intro callout partners qr-panel list-box org ba learning next banner board statement cjs ec bottom-line'.split())
CHILD = {'summary-why': 'article', 'org-row': 'div', 'demand-inputs': 'article', 'timeline': 'article', 'tour-list': 'article', 'milestones': 'div', 'experiment-grid': 'div', 'day-flow': 'div', 'ba': 'div', 'trend-x': 'div', 'colchart': 'div', 'agenda': 'a', 'stage-pair': 'div', 'two-cols': None, 'three-cols': None}

# ---------- 덱 읽기(시작 태그 위치를 기억하는 작은 파서) ----------
class Node:
    def __init__(s, tag, attrs, start, end, parent):
        s.tag, s.a, s.start, s.end, s.parent, s.kids, s.txt = tag, dict(attrs), start, end, parent, [], []
        s.cls = set((s.a.get('class') or '').split())
    def text(s): return re.sub(r'\s+', ' ', ''.join(x if isinstance(x, str) else x.text() + ' ' for x in s.txt)).strip()
    def walk(s):
        for k in s.kids:
            yield k; yield from k.walk()
class Parse(HTMLParser):
    def __init__(s, src, base):
        super().__init__(convert_charrefs=True); s.base = base; s.lines = [0]
        for m in re.finditer('\n', src): s.lines.append(m.end())
        s.root = Node('root', [], 0, 0, None); s.cur = s.root; s.feed(src); s.close()
    def off(s): l, c = s.getpos(); return s.base + s.lines[l - 1] + c
    def handle_starttag(s, tag, attrs):
        o = s.off(); n = Node(tag, attrs, o, o + len(s.get_starttag_text()), s.cur); s.cur.kids.append(n); s.cur.txt.append(n)
        if tag not in VOID: s.cur = n
    def handle_startendtag(s, tag, attrs):
        o = s.off(); n = Node(tag, attrs, o, o + len(s.get_starttag_text()), s.cur); s.cur.kids.append(n); s.cur.txt.append(n)
    def handle_endtag(s, tag):
        p = s.cur
        while p and p.tag != tag: p = p.parent
        if p and p.parent: s.cur = p.parent
    def handle_data(s, d):
        if s.cur.tag not in ('script', 'style'): s.cur.txt.append(d)
def load(path):
    h = pathlib.Path(path).read_bytes().decode('utf-8'); return h, sections(h)
def sections(h):
    m = re.compile(r'<div id="deck"[^>]*>').search(h, h.index('</head>'))
    if not m: sys.exit('ptp-deck 덱이 아닙니다')
    e = min([x for x in (h.find('<nav class="edit-bar"', m.end()), h.find('<script', h.rfind('</section>')), len(h)) if x > 0])
    return [n for n in Parse(h[m.start():e], m.start()).root.walk() if n.tag == 'section' and 'sheet' in n.cls]
def objects(sec):
    out = []
    for n in sec.walk():
        if n.tag in ('script', 'style', 'header', 'footer'): continue
        p = n.parent; up = n; skip = False
        while up is not sec:
            if up.tag in ('header', 'footer', 'dialog'): skip = True
            up = up.parent
        if skip: continue
        kind = 'card' if n.cls & CARD else 'wide' if n.cls & WIDE or n.tag in ('table', 'figure', 'blockquote') else None
        for c, t in CHILD.items():
            if c in p.cls and (t is None or n.tag == t) and n.tag not in ('i', 'b', 'svg'): kind = kind or 'card'
        if n.tag == 'tr' and p.tag == 'tbody': kind = 'row'
        if n.tag in ('h1', 'h2') and not n.cls: kind = 'title'
        if 'data-o' in n.a: kind = kind or 'card'
        if not kind: continue
        hd = next((k for k in n.walk() if k.tag == 'h3'), None) or next((k for k in n.walk() if k.tag in ('b', 'strong', 'span', 'th') and re.search('[가-힣A-Za-z]', k.text())), None)
        name = n.a.get('data-o') or (n.text()[:24] if kind in ('row', 'title') else (hd.text() if hd else n.text()))[:24]
        out.append(dict(n=n, kind=kind, name=name, text=n.text(), id=len(out)))
    return out

# ---------- 대본 읽기 ----------
def read_script(path):
    s = pathlib.Path(path).read_text(encoding='utf-8-sig'); meta, pages, cur = {}, {}, None
    for ln in s.splitlines():
        t = ln.strip()
        m = re.match(r'^##\s*(\d+)\s*쪽?\s*(.*)$', t)
        if m: cur = int(m.group(1)); pages[cur] = dict(title=m.group(2), lines=[], note=''); continue
        if t.startswith('#') or not t or t.startswith('<!--'): continue
        if cur is None:
            m = re.match(r'^[-*]?\s*(분위기|시간|카메라|세기|청중)\s*[:=]\s*(.+)$', t)
            if m: meta[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r'^[-*]?\s*(?:연출|쪽 ?전환)\s*[:=]\s*(.+)$', t)
        if m: pages[cur]['cam'] = m.group(1).strip(); continue
        t = re.sub(r'^[-*>]\s+', '', t)
        tgt, intent, m = None, None, re.search(r'\[([^\[\]]*)\]\s*$', t)
        if m:
            a = [x.strip() for x in m.group(1).split('|')]; t = t[:m.start()].strip()
            for x in a:
                if x in INTENTS or x == '-': intent = '없음' if x == '-' else x
                elif x: tgt = x
        pages[cur]['lines'].append(dict(say=t, target=tgt, intent=intent))
    return meta, pages

# ---------- 문장 → 의도, 개체 ----------
CUE = [('차례', r'^(?:첫째|둘째|셋째|넷째|먼저|우선|다음(?:은|으로)|이어서|마지막으로|끝으로)|첫 번째|두 번째|세 번째|네 번째'), ('전체', r'정리하면|종합하면|전체적으로|한눈에|요약하면|다시 전체'), ('연결', r'앞서|방금 (?:보신|말씀)|조금 전|기억하시'), ('비교', r'반면|비해|대비|달리|차이|보다 (?:높|낮|많|적|크|작)|현행|개선'),
       ('흐름', r'거쳐|이어져|이어진|이어집|단계|순서|흐름'),
       ('강조', r'특히|핵심|가장|주목|중요|반드시|결정적|무엇보다|바로 이|놓치')]
def guess(line, o):
    s = line['say']
    for k, r in CUE:
        if re.search(r, s): return k
    if o and o['kind'] == 'card' and nums(s) & nums(o['text']): return '숫자'
    return None
def nums(s): return {x.replace(',', '') for x in re.findall(r'\d[\d,]*(?:\.\d+)?', s) if len(x.replace(',', '')) > 1}
def grams(s): s = re.sub(r'[^가-힣A-Za-z0-9]', '', s); return {s[i:i + 2] for i in range(len(s) - 1)}
def norm(s): return re.sub(r'[\s·,.\-]', '', s).lower()
def match(line, objs):
    t = line['target']
    if t:
        if t in ('전체', '쪽', '화면'): return 'all'
        k = norm(t)
        for f in (lambda o: norm(o['n'].a.get('data-o', '')) == k, lambda o: norm(o['name']) == k, lambda o: k in norm(o['name']), lambda o: t.lstrip('.') in o['n'].cls, lambda o: k in norm(o['text'])):
            c = [o for o in objs if f(o)]
            if c: return min(c, key=lambda o: (o['kind'] == 'title', o['kind'] == 'row', len(o['text'])))
        return None
    g, ns, best = grams(line['say']), nums(line['say']), []
    for o in objs:
        if o['kind'] in ('title', 'row'): continue
        og = grams(o['name']); sc = len(g & og) / max(3, len(og)) * 2 + (1.6 if ns & nums(o['text']) and len(nums(o['text'])) <= 2 else 0) + len(g & grams(o['text'])) / max(8, len(grams(o['text'])))
        best.append((sc, o))
    best.sort(key=lambda x: -x[0])
    return best[0][1] if best and best[0][0] >= 1.35 and (len(best) < 2 or best[0][0] - best[1][0] > .2) else None
def sibs(o, objs): return [x for x in objs if x['n'].parent is o['n'].parent and x['kind'] == o['kind']]

# ---------- 연출 계획 ----------
def plan(secs, meta, pages):
    mood = meta.get('분위기', '공식 보고'); mk = next((k for k in MOOD if k == mood), None) or next((k for k in MOOD if k in mood), '공식 보고')
    level, mc, mz, zr, mt = MOOD[mk]; level = meta.get('세기', level); cam = meta.get('카메라', 'track')
    content = [i for i, s in enumerate(secs) if not s.cls & {'cover', 'thanks', 'divider', 'agenda-page', 'timer-page'}]
    zlimit = max(1, round(len(content) * zr)); zpages = 0; turns = 0; portals = 0; log, P, names = [], [], {}
    for i, s in enumerate(secs, 1):
        pg = pages.get(i); R = dict(page=i, cues=[], trans=None, skip=None, title=re.sub(r'^\d+쪽:\s*', '', s.a.get('aria-label', '')), chars=0); P.append(R)
        if not pg: log.append('%d쪽: 대본 없음 — 연출을 붙이지 않음' % i); continue
        R['chars'] = sum(len(re.sub(r'\s', '', l['say'])) for l in pg['lines'])
        objs = objects(s); own = lambda n: set((n.a.get('data-dir') or '').split())
        hand = [n for n in [s] + list(s.walk()) for k in ('data-step', 'data-zoom', 'data-spot', 'data-portal') if k in n.a and k not in own(n)]
        if hand: R['skip'] = '직접 지정한 효과가 있어 그대로 둠'; R['cues'] = [dict(click=0, say=l['say'], o=None, intent=None, fx=[], why='') for l in pg['lines']]; log.append('%d쪽: %s' % (i, R['skip'])); continue
        seen, click, z, lines = set(), 0, 0, []
        for l in pg['lines']:
            o = None if l['intent'] == '없음' else match(l, objs)
            if l['target'] and o is None and l['intent'] != '없음': log.append('%d쪽: "%s" 개체를 찾지 못해 말만 남김 — objects로 이름을 확인' % (i, l['target']))
            if o == 'all': lines.append((l, None, '전체')); continue
            it = l['intent'] or guess(l, o)
            lines.append((l, o, it))
        order = [x[1]['id'] for x in lines if x[1]]
        if pg.get('cam') in ('track', 'dolly', 'orbit', 'canvas', 'none'):
            R['trans'] = pg['cam']; c0 = dict(click=0, say='(쪽 카메라 지정)', o=None, intent='전환', fx=[('쪽', 'data-transition', pg['cam'])], why='대본에서 직접 지정'); R['cues'].append(c0)
        for l, o, it in lines:
            c = dict(click=click, say=l['say'], o=o, intent=it, fx=[], why=''); R['cues'].append(c)
            if it == '전환' or (it == '들어가기' and not o):
                if R['trans']: pass
                elif turns < mt: R['trans'] = 'canvas' if 'divider' in s.cls else ('dolly' if cam != 'dolly' else 'orbit'); turns += 1; c['fx'].append(('쪽', 'data-transition', R['trans'])); c['why'] = '장면이 바뀌는 말'
                else: c['why'] = '다른 카메라는 덱에 %d쪽까지라 기본 카메라' % mt
                if not o: continue
            if it == '전체':
                if any(q['fx'] and any(f[1] in ('data-zoom', 'data-spot') for f in q['fx']) for q in R['cues'][:-1]) and click < mc + 1: click += 1; c['click'] = click; c['fx'].append(('쪽', '전체', '')); c['why'] = '물러나 전체를 봄'
                continue
            if not o or it in ('없음',): continue
            if s.cls & {'cover', 'thanks', 'divider', 'agenda-page'}: c['why'] = '표지·목차·간지·마무리는 자동 등장만'; continue
            if it is None:
                group = {x['id'] for x in sibs(o, objs)}; hits = [q for q in order if q in group]
                it = c['intent'] = '차례' if len(set(hits)) >= 2 else None
                if it is None: c['why'] = '설명하는 말이라 효과 없음'; continue
            if it == '들어가기':
                if portals < 2: portals += 1; c['fx'].append(('개체', 'data-portal', '1')); c['why'] = '이 개체가 커져 다음 쪽이 됨'
                continue
            if it == '연결':
                key = norm(o['name'])[:12] or 'k'; names.setdefault(key, []).append((i, o)); c['fx'].append(('개체', 'data-key', key)); c['why'] = '앞뒤 쪽의 같은 개체와 이어짐'; continue
            if o['kind'] == 'title': c['why'] = '제목은 자동으로 낱말씩 등장'; continue
            first = o['id'] not in seen; seen.add(o['id'])
            if click >= mc: c['click'] = click; c['why'] = '쪽당 클릭 %d번을 넘어 앞 클릭과 함께' % mc;
            else: click += 1; c['click'] = click
            over = click >= mc and bool(c['why'])
            step = first and not linked(o['n']) and it in ('차례', '숫자', '비교', '흐름') and o['kind'] in ('card', 'wide') and not any(sub(o['n'], x['n']) or sub(x['n'], o['n']) for x in objs if x['id'] in seen and x['id'] != o['id'])
            if step: c['fx'].append(('개체', 'data-step', str(click)))
            if it == '숫자':
                st = next((k for k in [o['n'], *o['n'].walk()] if k.tag == 'strong' and nums(k.text())), None)
                if st is not None: c['fx'].append(('숫자', 'data-count', '', st))
            want = it == '강조'
            if over and it != '강조': want = False
            if want and 'stage' in s.cls: want = False; c['why'] = c['why'] or '무대 쪽은 이미 크게 보여 줌 대신 조명'
            if want and o['kind'] in ('card', 'row') and z < mz and (z > 0 or zpages < zlimit):
                if z == 0: zpages += 1
                z += 1; c['fx'].append(('개체', 'data-zoom', str(click))); c['why'] = c['why'] or '핵심을 말할 때 카메라가 다가감'
            elif it in ('강조', '비교', '흐름') or (not first):
                c['fx'].append(('개체', 'data-spot', str(click))); c['why'] = c['why'] or ('줌 한도(쪽당 %d, 덱 %d쪽)라 조명으로' % (mz, zlimit) if want else '말하는 것만 밝힘')
            elif not step: c['fx'].append(('개체', 'data-spot', str(click))); c['why'] = c['why'] or '이미 보이는 개체라 조명'
            c['why'] = c['why'] or {'차례': '말하는 순서대로 등장', '숫자': '숫자를 말할 때 등장하며 올라감'}.get(it, '')
        R['clicks'] = click
    for k, v in names.items():
        pn = sorted({a for a, _ in v})
        if len(pn) < 2: log.append('%d쪽: "%s" 이어짐은 짝이 되는 쪽이 없어 움직이지 않음(이어질 쪽의 대본에도 [개체 | 연결])' % (pn[0], k))
    tt = sum(p['chars'] for p in P) / CPM; pm = re.match(r'(\d+(?:\.\d+)?)\s*분', meta.get('시간', ''))
    if pm and tt and abs(tt - float(pm.group(1))) > float(pm.group(1)) * .25: log.append('대본 예상 %s가 계획 %s와 25%% 넘게 다름 — 대본을 %s' % (mmss(round(tt * 60)), meta['시간'], '늘리거나 시간을 줄임' if tt < float(pm.group(1)) else '줄이거나 시간을 늘림'))
    for k in sorted(set(pages) - set(range(1, len(secs) + 1))): log.append('대본 %d쪽에 해당하는 쪽이 덱에 없음' % k)
    return dict(mood=mk, level=level, cam=cam, pages=P, log=log, limits=(mc, mz, zlimit, mt))
def linked(n):
    """화살표·축으로 이어진 개체(퍼널·단계·막대·전후)는 하나만 감추면 그림이 깨지므로 등장 대신 조명을 쓴다"""
    p = n.parent
    return bool(p.cls & {'funnel', 'milestones', 'trend-x', 'colchart', 'ba', 'day-flow'}) or bool(n.cls & {'org', 'funnel', 'colchart', 'trend', 'ba'})
def sub(a, b):
    p = b
    while p:
        if p is a: return True
        p = p.parent
    return False

# ---------- 덱에 쓰기 ----------
def set_attrs(h, node, add, drop=()):
    raw = h[node.start:node.end]
    for k in drop: raw = re.sub(r'\s%s(?:="[^"]*")?(?=[\s/>])' % re.escape(k), '', raw)
    ins = ''.join(' %s="%s"' % (k, H.escape(v, quote=True)) if v != '' else ' ' + k for k, v in add)
    return raw[:-1].rstrip('/').rstrip() + ins + ('/>' if raw.endswith('/>') else '>')
def clear(h, secs):
    ed = []
    for s in secs:
        for n in [s] + list(s.walk()):
            if 'data-dir' in n.a: ed.append((n.start, n.end, set_attrs(h, n, [], n.a['data-dir'].split() + ['data-dir'])))
    for a, b, r in sorted(ed, reverse=True): h = h[:a] + r + h[b:]
    h = re.sub(r'<aside class="notes" data-by="deck_direct">.*?</aside>', '', h, flags=re.S)
    h = re.sub(r'\n?<!--pv-->.*?<!--/pv-->\n?', '', h, flags=re.S)
    return re.sub(r'\n?<!--dir-->.*?<!--/dir-->\n?', '', h, flags=re.S)
def mod(name):
    sp = importlib.util.spec_from_file_location(name, HERE / (name + '.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def mmss(sec): return '%d:%02d' % (sec // 60, sec % 60)
def sheet_md(pl, meta, deck):
    T = sum(p['chars'] for p in pl['pages']); sec = round(T / CPM * 60); o = ['# 연출표', '', '- 덱: %s' % pathlib.Path(deck).name, '- 분위기: %s · 카메라: %s · 세기: %s' % (pl['mood'], pl['cam'], pl['level']),
       '- 대본 %d자 · 예상 %s%s (분당 %d자)' % (T, mmss(sec), ' / 계획 ' + meta['시간'] if '시간' in meta else '', CPM), '- 한도: 쪽당 클릭 %d · 쪽당 줌 %d · 줌 쓰는 쪽 %d · 다른 카메라 %d쪽' % pl['limits'], '']
    label = {'data-step': '등장', 'data-zoom': '카메라 줌', 'data-spot': '조명', 'data-count': '숫자 올라감', 'data-key': '이어짐', 'data-portal': '커져서 다음 쪽', 'data-transition': '쪽 카메라', '전체': '전체 보기'}
    for p in pl['pages']:
        o += ['## %d쪽 %s%s' % (p['page'], p['title'], ' · 예상 %s' % mmss(round(p['chars'] / CPM * 60)) if p['chars'] else ''), '']
        if p['skip']: o += ['> ' + p['skip'], '']
        if not p['cues']: o += ['대본 없음', '']; continue
        o += ['| 클릭 | 대본 | 개체 | 의도 | 연출 | 이유 |', '|---|---|---|---|---|---|']
        for c in p['cues']:
            fx = ' + '.join(label.get(f[1], f[1]) + ('(%s)' % f[2] if f[1] == 'data-transition' else '') for f in c['fx']) or '—'
            o.append('| %s | %s | %s | %s | %s | %s |' % (c['click'] or '시작', c['say'].replace('|', '/'), (c['o']['name'] if c['o'] else '—').replace('|', '/'), c['intent'] or '—', fx, c['why'] or '—'))
        o.append('')
    if pl['log']: o += ['## 확인할 것', ''] + ['- ' + x for x in pl['log']] + ['']
    return '\n'.join(o), sec
def apply(deck, script, notes=True, dry=False):
    meta, pages = read_script(script)
    if not pages: sys.exit('대본에서 "## 쪽번호" 제목을 찾지 못했습니다')
    f = pathlib.Path(deck); h, secs = load(deck); h2 = clear(h, secs); secs = sections(h2)  # 걷어낸 상태에서 다시 읽어 계획한다
    pl = plan(secs, meta, pages); md, sec = sheet_md(pl, meta, deck)
    if dry: print(md); return
    add = {}
    for s, p in zip(secs, pl['pages']):
        if p['skip'] or not p['cues']: continue
        for c in p['cues']:
            for fx in c['fx']:
                if fx[1] == 'data-transition': add.setdefault(s.start, (s, {}))[1]['data-transition'] = fx[2]
                elif fx[0] == '개체': add.setdefault(c['o']['n'].start, (c['o']['n'], {}))[1].setdefault(fx[1], fx[2])
                elif fx[0] == '숫자': add.setdefault(fx[3].start, (fx[3], {}))[1].setdefault('data-count', '')
        if p.get('clicks'): add.setdefault(s.start, (s, {}))[1]['data-cues'] = str(p['clicks'])
    for k in sorted(add, reverse=True):
        n, d = add[k]; h2 = h2[:n.start] + set_attrs(h2, n, list(d.items()) + [('data-dir', ' '.join(d))], [x for x in d if x in n.a]) + h2[n.end:]
    if notes:
        # 발표자 도구(N, 듀얼 모니터)용 쪽별 스크립트: 사람이 쓴 aside.notes가 있는 쪽은 그대로 둔다
        for sx, p in sorted(zip(sections(h2), pl['pages']), key=lambda t: -t[0].start):  # 속성을 붙인 뒤 위치를 다시 읽는다
            lines = [c['say'] for c in p['cues'] if c['say'] and not c['say'].startswith('(')]
            if not lines: continue
            e = h2.find('</section>', sx.end)
            if e < 0 or '<aside class="notes"' in h2[sx.end:e]: continue
            h2 = h2[:e] + '<aside class="notes" data-by="deck_direct">' + ''.join('<p>%s</p>' % H.escape(t, quote=False) for t in lines) + '</aside>' + h2[e:]
        if 'ptp-deck 선택: 발표 스크립트 · 발표자 도구' not in h2:
            pv = (HERE.parent / 'assets' / 'extras' / 'presenter.js').read_text(encoding='utf-8')
            j = h2.rindex('</body>'); h2 = h2[:j] + '\n<!--pv--><script>' + pv + '</script><!--/pv-->\n' + h2[j:]
        J = {'mood': pl['mood'], 'sec': sec, 'pages': [{'t': p['title'], 's': round(p['chars'] / CPM * 60), 'l': [[c['click'], c['say']] for c in p['cues']]} for p in pl['pages']]}
        j = h2.rindex('</body>'); h2 = h2[:j] + '\n<!--dir--><script type="application/json" id="deck-script">' + json.dumps(J, ensure_ascii=False).replace('<', '\\u003c') + '</script><!--/dir-->\n' + h2[j:]
    f.write_bytes(h2.encode('utf-8'))
    mod('deck_motion').apply(str(f), pl['cam'], pl['level'])
    out = f.with_name(f.stem + '-연출표.md'); out.write_text(md, encoding='utf-8')
    n = sum(len(c['fx']) for p in pl['pages'] for c in p['cues']); print('연출 %d개 · 예상 %s · 연출표: %s' % (n, mmss(sec), out))
    for x in pl['log']: print(' -', x)

def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if len(a) >= 2 and a[0] == 'objects':
        for i, s in enumerate(load(a[1])[1], 1):
            print('%d쪽 %s' % (i, re.sub(r'^\d+쪽:\s*', '', s.a.get('aria-label', ''))))
            for o in objects(s): print('   [%s] %s — %s' % (o['name'], {'card': '카드', 'wide': '블록', 'row': '표 줄', 'title': '제목'}[o['kind']], o['text'][:46]))
    elif len(a) >= 3 and a[0] in ('plan', 'apply'): apply(a[1], a[2], '--no-notes' not in a, a[0] == 'plan')
    elif len(a) >= 2 and a[0] == 'clear':
        f = pathlib.Path(a[1]); h, secs = load(a[1]); f.write_bytes(clear(h, secs).encode('utf-8')); print('연출을 걷어냈습니다(모션은 deck_motion.py apply <덱> none)')
    else: print(__doc__)
if __name__ == '__main__': main(sys.argv[1:])
