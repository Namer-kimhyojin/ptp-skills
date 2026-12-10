#!/usr/bin/env python3
"""ptp-deck 조립 도구 (표준 라이브러리만 사용, 인터넷 접속 없음)

발표 도구(엔진: deck.css·deck.js와 추가 도구)와 내용(쪽·스크립트·덱 전용 CSS)을 따로 두고,
조립할 때 엔진을 파일 안에 넣는다. 엔진에는 경계 표시가 붙어 나중에 엔진만 바꿀 수 있다.

  python deck_build.py build <덱.html> [-o 결과.html]
      자리표시(/*DECK_CSS*/·/*DECK_JS*/)에 엔진을 넣는다(-o가 없으면 그 파일을 고친다).
      쪽 내용을 보고 필요한 추가 도구를 붙인다: 디자인 언어 클래스 → languages.css,
      data-mo 등 → 모션 키트, data-loop → 배경 루프, sc- 클래스 → 장면 부품,
      aside.notes → 발표자 도구, ly- → 자산뱅크 배치, vs- → 비주얼 소재, class="qr" → QR 도구. 기획 점검(story-kit)은 늘 넣는다.
  python deck_build.py upgrade <덱.html> [-o 결과.html]
      이미 만든 덱의 엔진만 이 스킬 버전으로 바꾼다. 쪽 내용·덱 전용 CSS·스크립트는 그대로.
      -o가 없으면 원본은 두고 <이름>-v<버전>.html로 쓴다. 경계 표시가 없는 예전 덱은
      assets/engine-history.json의 지문으로 엔진 위치를 찾는다.
  python deck_build.py build <시안.html> [-o 결과.html]
      <body class="compare">인 디자인 시안 파일이면 시안 자리표시를 채운다(도구 막대·편집 기능은 넣지 않는다):
      /*DECK_CSS*/ /*LANG_CSS*/ /*MOTION_CSS*/ /*STYLE_CSS*/ /*CMP_CSS*/ /*CMP_JS*/ /*MOTION_JS*/
  python deck_build.py check <덱.html>
      엔진 버전, 들어 있는 도구, 내용에 비해 빠진 도구를 보여 준다.
"""
import json, pathlib, re, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
A = SKILL / 'assets'
LANG = r'\b(?:bn|cn|ds|ed|jr|lg|pl|sw)-[a-z]'
MOTION = ('attr', r'\sdata-(?:mo|focus|morph|regrid|bg)=')
LOOP = ('attr', r'\sdata-loop=')

# 종류별 (이름, 파일, 넣는 조건) — 넣는 순서대로. 조건 None은 늘 넣는다.
PARTS = {
    'css': [('deck', 'deck.css', None), ('languages', 'extras/languages.css', ('class', LANG)),
            ('motion-kit', 'extras/motion-kit.css', MOTION), ('bg-loop', 'extras/bg-loop.css', LOOP),
            ('scenes', 'extras/scenes.css', ('class', r'\bsc-[a-z]')), ('layouts', 'extras/layouts.css', ('class', r'\bly-[a-z]')),
            ('visuals', 'extras/visuals.css', ('class', r'\bvs-[a-z]'))],
    'js': [('deck', 'deck.js', None), ('motion-kit', 'extras/motion-kit.js', MOTION),
           ('bg-loop', 'extras/bg-loop.js', LOOP), ('story-kit', 'extras/story-kit.js', None),
           ('presenter', 'extras/presenter.js', ('attr', r'<aside class="notes"'))],
    'qr': [('qrcode', 'vendor/qrcode.js', ('class', r'(?:^|\s)qr(?:\s|$)'))],
}
FP = {'deck.css': ('deck', 'css'), 'languages.css': ('languages', 'css'), 'motion-kit.css': ('motion-kit', 'css'),
      'bg-loop.css': ('bg-loop', 'css'), 'scenes.css': ('scenes', 'css'), 'layouts.css': ('layouts', 'css'), 'visuals.css': ('visuals', 'css'), 'deck.js': ('deck', 'js'),
      'motion-kit.js': ('motion-kit', 'js'), 'bg-loop.js': ('bg-loop', 'js'), 'story-kit.js': ('story-kit', 'js'),
      'presenter.js': ('presenter', 'js'), 'qrcode.js': ('qrcode', 'qr')}
MARK = re.compile(r'/\*ptp-engine:(css|js|qr) (\S+) ([^*]*)\*/\n(.*?)\n/\*/ptp-engine\*/', re.S)


def version():
    """스킬 버전: 저장소에서는 catalog.yaml, 배포본(플러그인·zip)에서는 지금 deck.js와 같은 지문의 버전."""
    c = SKILL / 'catalog.yaml'
    if c.exists():
        m = re.search(r'^version:\s*(\S+)', c.read_text(encoding='utf-8'), re.M)
        if m: return m.group(1)
    s = (A / 'deck.js').read_text(encoding='utf-8').replace('\r\n', '\n').rstrip()
    vs = [e['v'] for e in json.loads((A / 'engine-history.json').read_text(encoding='utf-8'))
          if e['f'] == 'deck.js' and e['n'] == len(s) and e['h'] == s[:80] and e['t'] == s[-80:]]
    return max(vs, key=vkey) if vs else '0'


def vkey(v):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r'[.+-]', v or '0'))


def rd(rel):
    return (A / rel).read_text(encoding='utf-8').replace('\r\n', '\n').rstrip('\n')


def load(p):
    return pathlib.Path(p).read_bytes().decode('utf-8').lstrip('﻿').replace('\r\n', '\n')


def save(p, h):
    pathlib.Path(p).write_bytes(h.encode('utf-8'))


def markup(h):
    """조건 검사용: 스타일·스크립트를 뺀 본문 마크업."""
    body = h[h.find('</head>'):] if '</head>' in h else h
    return re.sub(r'<(script|style)\b[^>]*>.*?</\1>', '', body, flags=re.S)


def wanted(cond, m):
    if cond is None: return True
    kind, pat = cond
    if kind == 'class':
        return any(re.search(pat, c) for c in re.findall(r'class="([^"]*)"', m))
    return re.search(pat, m) is not None


def block(kind, m, v, keep=()):
    """종류(css·js·qr)의 엔진 덩어리를 경계 표시와 함께 만든다."""
    names = [n for n, f, c in PARTS[kind] if wanted(c, m) or n in keep]
    body = '\n'.join(rd(f) for n, f, c in PARTS[kind] if n in names)
    return '/*ptp-engine:%s %s %s*/\n%s\n/*/ptp-engine*/' % (kind, v, ','.join(names), body), names


def add_qr(h, v):
    m = markup(h)
    if wanted(PARTS['qr'][0][2], m) and '/*ptp-engine:qr ' not in h:
        h = h.replace('</head>', '<script>' + block('qr', m, v)[0] + '</script>\n</head>', 1)
    return h


SHELL = {  # 엔진 화면 틀: 쪽 밖의 도구 막대·편집 막대·안내 (SKILL.md "파일 구성"의 html 블록과 같다)
    'nojs': r'<div class="nojs" id="nojs"[^>]*>.*?</div>',
    'toolbar': r'<nav class="toolbar"[^>]*>.*?</nav>',
    'editbar': r'<nav class="edit-bar"[^>]*>.*?</nav>',
    'toast': r'<div class="hint-toast" id="toast">.*?</div>',
}


def shell():
    md = (SKILL / 'SKILL.md').read_text(encoding='utf-8').replace('\r\n', '\n')
    i = md.index('```html\n<div class="nojs"'); b = md[i + 8:md.index('```', i + 8)]
    return {k: re.search(p, b, re.S).group(0) for k, p in SHELL.items()}


def put_shell(h):
    """도구 막대·편집 막대를 이 버전으로 바꾸고, 없으면 #deck 앞뒤에 넣는다."""
    sh = shell(); n = len(re.findall(r'class="sheet-wrap"', h)) or 'N'
    sh['toolbar'] = sh['toolbar'].replace('1 / N', '1 / %s' % n)
    i = h.find('</head>')
    head, body = h[:i], h[i:]
    for k in SHELL:
        body, c = re.subn(SHELL[k], lambda x, k=k: sh[k], body, count=1, flags=re.S)
        if c: continue
        if k in ('nojs', 'toolbar'):
            j = body.find('<div id="deck"')
            if j >= 0: body = body[:j] + sh[k] + '\n' + body[j:]
        else:
            j = body.rfind('<script>/*ptp-engine:js ')
            if j < 0: j = body.rfind('<script>/*DECK_JS*/')
            if j >= 0: body = body[:j] + sh[k] + '\n' + body[j:]
    if 'toolbar' in sh and sh['nojs'] in body and body.find(sh['nojs']) > body.find(sh['toolbar']):  # nojs는 맨 앞
        body = body.replace(sh['nojs'] + '\n', '', 1); j = body.find(sh['toolbar']); body = body[:j] + sh['nojs'] + '\n' + body[j:]
    return head + body


MOCK = {'/*DECK_CSS*/': 'deck.css', '/*LANG_CSS*/': 'extras/languages.css', '/*MOTION_CSS*/': 'extras/motion-kit.css',
        '/*STYLE_CSS*/': 'styles/style-layer.css', '/*MOTION_JS*/': 'extras/motion-kit.js'}


def md_block(title, lang):
    """SKILL.md "디자인 시안"의 시안 CSS·시안 JS 코드 블록."""
    md = (SKILL / 'SKILL.md').read_text(encoding='utf-8').replace('\r\n', '\n')
    i = md.index('```' + lang + '\n', md.index(title)) + len(lang) + 4
    return md[i:md.index('```', i)].rstrip('\n')


def build_mockup(h, src, out):
    for k, f in MOCK.items(): h = h.replace(k, rd(f))
    h = h.replace('/*CMP_CSS*/', md_block('시안 CSS:', 'css')).replace('/*CMP_JS*/', md_block('시안 JS:', 'js'))
    m, head = markup(h), h.split('<body', 1)[0]
    if wanted(LOOP, m) and 'bg-loop' not in head:  # 배경 루프·장면 부품·레이아웃 자산을 쓴 시안: 자리표시 없이도 붙인다
        i = h.index('</style>'); h = h[:i] + '\n' + rd('extras/bg-loop.css') + h[i:]
        j = h.rindex('</script>'); h = h[:j] + '\n' + rd('extras/bg-loop.js') + h[j:]
    for name, f, cond in PARTS['css'][1:]:
        if name not in ('bg-loop', 'motion-kit') and wanted(cond, m) and rd(f)[:60] not in h:
            i = h.index('</style>'); h = h[:i] + '\n' + rd(f) + h[i:]
    left = sorted(set(re.findall(r'/\*[A-Z_]+\*/', h)))
    save(out or src, h)
    print('시안 조립 %s → %s%s' % (version(), out or src, '\n  남은 자리표시: ' + ' '.join(left) if left else ''))


def build(src, out=None):
    h = load(src); v = version()
    if re.search(r'<body[^>]*class="[^"]*\bcompare\b', h) and '/*DECK_JS*/' not in h:
        return build_mockup(h, src, out)
    if '/*DECK_CSS*/' not in h or '/*DECK_JS*/' not in h:
        sys.exit('자리표시(/*DECK_CSS*/·/*DECK_JS*/)가 없습니다. 이미 조립한 덱이면 upgrade를 쓰세요.')
    h = put_shell(h); m = markup(h)
    css, cn = block('css', m, v); js, jn = block('js', m, v)
    h = add_qr(h.replace('/*DECK_CSS*/', css, 1).replace('/*DECK_JS*/', js, 1), v)
    save(out or src, h)
    print('조립 %s → %s\n  CSS: %s\n  JS: %s' % (v, out or src, ', '.join(cn), ', '.join(jn)))


def locate(h):
    """경계 표시가 없는 예전 덱에서 엔진 조각 위치를 지문으로 찾는다: [(시작, 끝, 이름, 종류, 버전)]."""
    found, hist = [], json.loads((A / 'engine-history.json').read_text(encoding='utf-8'))
    for e in hist:
        name, kind = FP[e['f']]
        i = h.find(e['h'])
        while i >= 0:
            j = i + e['n']
            if h[j - len(e['t']):j] == e['t']:
                found.append((i, j, name, kind, e['v'])); break
            i = h.find(e['h'], i + 1)
    # 정확히 맞는 판이 없으면(엔진 일부를 고친 덱) 같은 태그 안에서 알려진 시작과 알려진 끝을 잇는다
    for f in {e['f'] for e in hist} - {k for k, (n, _) in FP.items() if any(s[2] == n and FP[k][1] == s[3] for s in found)}:
        es = [e for e in hist if e['f'] == f]; name, kind = FP[f]
        lo, hi = min(e['n'] for e in es) * 0.8, max(e['n'] for e in es) * 1.2
        best = None
        for hd in {e['h'] for e in es}:
            i = h.find(hd)
            while i >= 0 and best is None:
                close = min([x for x in (h.find('</style>', i), h.find('</script>', i)) if x >= 0] or [len(h)])
                for e in es:
                    k = h.rfind(e['t'], i, close)
                    if k >= 0 and lo <= k + len(e['t']) - i <= hi and (best is None or k + len(e['t']) > best[1]):
                        best = (i, k + len(e['t']), name, kind, e['v'] + '~')
                i = h.find(hd, i + 1)
            if best: break
        if best: found.append(best)
    found.sort()
    spans = []  # 겹치면 긴 쪽
    for s in found:
        if spans and s[0] < spans[-1][1]:
            if s[1] - s[0] > spans[-1][1] - spans[-1][0]: spans[-1] = s
            continue
        spans.append(s)
    return spans


def refresh_motion(h):
    """deck_motion.py가 붙인 카메라 모션도 이 버전으로 바꾼다."""
    if '<!--mo-->' not in h or not (A / 'motion' / 'motion.css').exists(): return h
    css = (A / 'motion' / 'motion.css').read_text(encoding='utf-8'); js = (A / 'motion' / 'motion.js').read_text(encoding='utf-8')
    h = re.sub(r'(<!--mo--><style id="deck-motion">).*?(</style><!--/mo-->)', lambda x: x.group(1) + css + x.group(2), h, flags=re.S)
    return re.sub(r'(<!--mo--><script>).*?(</script><!--/mo-->)', lambda x: x.group(1) + js + x.group(2), h, flags=re.S)


def upgrade(src, out=None):
    h = load(src); v = version()
    h = re.sub(r'\n?<!--pv-->.*?<!--/pv-->\n?', '\n', h, flags=re.S)  # 따로 붙인 발표자 도구는 엔진에 들어간다
    m = markup(h)
    marks = list(MARK.finditer(h))
    if marks:
        old = max((x.group(2) for x in marks), key=vkey)
        h = MARK.sub(lambda x: block(x.group(1), m, v, keep=x.group(3).split(','))[0], h)
    else:
        spans = locate(h)
        have = {(s[2], s[3]) for s in spans}
        if ('deck', 'css') not in have or ('deck', 'js') not in have:
            sys.exit('엔진(deck.css·deck.js)을 찾지 못했습니다. 엔진을 직접 고친 덱이거나 이 도구가 모르는 버전입니다.')
        vs = [s[4] for s in spans if s[2] == 'deck']
        old = max([x for x in vs if not x.endswith('~')] or vs, key=vkey)
        first = {}
        for s in spans: first.setdefault(s[3], s)
        for s in reversed(spans):  # 뒤에서부터 바꿔야 앞의 위치가 그대로다
            a, b = s[0], s[1]
            if s is first[s[3]]:
                new = block(s[3], m, v, keep=[x[2] for x in spans if x[3] == s[3]])[0]
            else:
                new = ''
                if h[b:b + 1] == '\n': b += 1
            h = h[:a] + new + h[b:]
        h = re.sub(r'<script>\s*</script>\n?', '', h); h = re.sub(r'<style>\s*</style>\n?', '', h)
    h = refresh_motion(add_qr(put_shell(h), v))
    dst = out or str(pathlib.Path(src).with_name(pathlib.Path(src).stem + '-v' + v + '.html'))
    save(dst, h)
    print('엔진 %s → %s : %s' % (old, v, dst))
    report(h)


def parts_of(h):
    got = {}
    for x in MARK.finditer(h):
        for n in x.group(3).split(','): got[n] = x.group(2)
    if not got:
        for s in locate(h): got.setdefault(s[2], s[4])
    return got


def report(h):
    m = markup(h); got = parts_of(h)
    need = [n for k in PARTS for n, f, c in PARTS[k] if wanted(c, m)]
    miss = [n for n in dict.fromkeys(need) if n not in got]
    print('  엔진 버전: %s (스킬 %s)' % (max(got.values(), key=vkey) if got else '?', version()))
    print('  들어 있는 도구: %s' % (', '.join(sorted(got)) or '없음'))
    print('  빠진 도구: %s' % (', '.join(miss) if miss else '없음'))
    return miss


def check(src):
    h = load(src)
    if '/*DECK_CSS*/' in h:
        print('  아직 조립 전입니다(build를 쓰세요).'); return
    print(src)
    miss = report(h)
    if miss or not MARK.search(h):
        print('  → python deck_build.py upgrade "%s" 로 엔진을 최신으로 바꿀 수 있습니다.' % src)


if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    a = sys.argv[1:]; out = None
    if '-o' in a:
        k = a.index('-o'); out = a[k + 1]; del a[k:k + 2]
    cmd = {'build': lambda p: build(p, out), 'upgrade': lambda p: upgrade(p, out), 'check': check}
    if len(a) == 2 and a[0] in cmd and a[1] not in ('-h', '--help'):
        if not pathlib.Path(a[1]).is_file(): sys.exit('파일이 없습니다: %s' % a[1])
        cmd[a[0]](a[1])
    else: print(__doc__)
