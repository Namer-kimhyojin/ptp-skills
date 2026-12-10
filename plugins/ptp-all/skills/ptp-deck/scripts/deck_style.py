#!/usr/bin/env python3
"""ptp-deck 스타일 도구 (표준 라이브러리만 사용, 인터넷 접속 없음)

  python deck_style.py list [검색어]             스타일 목록(이름·성격·설명 검색)
  python deck_style.py show <이름>               스타일 값 보기
  python deck_style.py apply <덱.html> <이름>    완성된 덱이나 만드는 중인 덱에 스타일 입히기(다시 실행하면 교체)
  python deck_style.py apply <덱.html> none      스타일 걷어내기(포항TP 기본으로)
  python deck_style.py variant <이름>            시안용 section.variant의 속성 문자열
  python deck_style.py css                       시안용 공통 CSS(스타일 층)
  python deck_style.py gallery <저장.html>       전체 스타일 갤러리 만들기
  python deck_style.py convert <DESIGN.md> [이름]  받은 DESIGN.md를 변환해 themes.json에 추가
  python deck_style.py rebuild <폴더>            (관리용) DESIGN.md 폴더에서 curation.tsv에 있는 것만 다시 변환
"""
import base64, colorsys, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ST = ROOT / 'assets' / 'styles'
THEMES = ST / 'themes.json'
TAIL = "'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif"
PRE_LINK = 'https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css'
G = 'https://fonts.googleapis.com/css2?family=%s&display=swap'
PRE = "'Pretendard Variable',Pretendard,"
# 키: (제목 글꼴, 본문 글꼴, Google 글꼴, 쓸 수 있는 제목 굵기)
FONTS = {
 'pre':   (PRE, PRE, None, [300, 400, 500, 600, 700, 800]),
 'suit':  ("'SUIT Variable',", "'SUIT Variable',", None, [300, 400, 500, 600, 700, 800]),
 'plex':  ("'IBM Plex Sans KR',", "'IBM Plex Sans KR',", 'IBM+Plex+Sans+KR:wght@300;400;600;700', [300, 400, 600, 700]),
 'noto':  ("'Noto Sans KR',", "'Noto Sans KR',", 'Noto+Sans+KR:wght@300;400;500;700;800', [300, 400, 500, 700, 800]),
 'gm':    ("GmarketSans,", PRE, None, [700]),
 'paper': ("Paperlogy,", PRE, None, [700, 800]),
 'serif': ("'Noto Serif KR','Batang','바탕',", PRE, 'Noto+Serif+KR:wght@400;600;700', [400, 600, 700]),
 'mono':  ("'Nanum Gothic Coding',", PRE, 'Nanum+Gothic+Coding:wght@400;700', [400, 700]),
 'black': ("'Black Han Sans',", PRE, 'Black+Han+Sans', [400]),
}
FONT_NAME = {'pre': '프리텐다드', 'suit': 'SUIT', 'plex': 'IBM Plex Sans KR', 'noto': '본고딕', 'gm': 'G마켓 산스 제목', 'paper': '페이퍼로지 제목',
             'serif': '명조 제목', 'mono': '나눔고딕코딩 제목', 'black': '검은고딕 제목'}

# 한글로 부르는 이름
KO = {p.split(' ', 1)[0]: p.split(' ', 1)[1] for p in '''airbnb 에어비앤비;airtable 에어테이블;aljazeera 알자지라;apple 애플;binance 바이낸스;bmw 비엠더블유;bmw-m 비엠더블유엠;bugatti 부가티;cal 칼 캘닷컴;claude 클로드;clay 클레이;clickhouse 클릭하우스;cohere 코히어;coinbase 코인베이스;composio 컴포지오;cursor 커서;dell-1996 델;discord 디스코드;dji 디제이아이;elevenlabs 일레븐랩스;expo 엑스포;ferrari 페라리;figma 피그마;framer 프레이머;hashicorp 하시코프;hp 에이치피 휴렛팩커드;ibm 아이비엠;intercom 인터콤;jobright 잡라이트;kraken 크라켄;lamborghini 람보르기니;linear.app 리니어;lovable 러버블;mastercard 마스터카드;mercury 머큐리;meta 메타;minimax 미니맥스;mintlify 민트리파이;miro 미로;mistral.ai 미스트랄;mobbin 모빈;mongodb 몽고디비;mydealz 마이딜즈;nerdwallet 너드월렛;nike 나이키;nintendo-2001 닌텐도;notion 노션;nvidia 엔비디아;ollama 올라마;opencode.ai 오픈코드;oracle 오라클;oura 오우라;pinterest 핀터레스트;playstation 플레이스테이션;posthog 포스트호그;raycast 레이캐스트;renault 르노;replicate 레플리케이트;resend 리센드;revolut 레볼루트;runwayml 런웨이;sanity 새니티;sap 에스에이피;sentry 센트리;shopify 쇼피파이;slack 슬랙;spacex 스페이스엑스;spotify 스포티파이;starbucks 스타벅스;stripe 스트라이프;supabase 수파베이스;superhuman 슈퍼휴먼;tesla 테슬라;theverge 더버지;together.ai 투게더;uber 우버;vercel 버셀;vodafone 보다폰;voltagent 볼트에이전트;warp 워프;webflow 웹플로우;wired 와이어드;wise 와이즈;x.ai 엑스에이아이;zapier 재피어'''.split(';')}

# ---------- 색 계산 ----------
def rgb(h):
    h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) in (3, 4) else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def hx(t): return '#%02x%02x%02x' % tuple(max(0, min(255, round(v))) for v in t)
def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = [f(v / 255) for v in rgb(h)]; return .2126 * r + .7152 * g + .0722 * b
def cr(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)
def mix(a, b, t): return hx(tuple(x * (1 - t) + y * t for x, y in zip(rgb(a), rgb(b))))
def hls(h): return colorsys.rgb_to_hls(*[v / 255 for v in rgb(h)])
def hue(h): return hls(h)[0] * 360
def sat(h): mx, mn = max(rgb(h)), min(rgb(h)); return 0 if mx == 0 else (mx - mn) / mx
def chroma(h): return max(rgb(h)) - min(rgb(h))
def is_red(h): return chroma(h) > 70 and (hue(h) <= 15 or hue(h) >= 342)
def to_contrast(c, bg, need, dark=True):
    t = 0
    while cr(c, bg) < need and t < 60:
        c = mix(c, '#000000' if dark else '#ffffff', .05); t += 1
    return c
def on(bg, ink='#111111'): return '#ffffff' if cr('#ffffff', bg) >= 4.5 else (ink if cr(ink, bg) >= 4.5 else None)

# ---------- DESIGN.md 읽기 ----------
HEX = re.compile(r'#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
def block(fm, key):
    m = re.search(r'^%s:[ \t]*\n((?:[ \t]+.*(?:\n|$)|[ \t]*\n)+)' % key, fm, re.M); return m.group(1) if m else ''
def num(s, d=0.0):
    m = re.search(r'-?\d+(?:\.\d+)?', str(s)); return float(m.group()) if m else d
def parse(text):
    text = text.lstrip('﻿').replace('\r\n', '\n')
    m = re.match(r'^---\s*\n(.*?)\n---', text, re.S)
    col, typ, rad, desc = {}, {}, {}, ''
    if m:
        fm = m.group(1)
        d = re.search(r'^description:\s*(.*)$', fm, re.M); desc = d.group(1).strip().strip('"\'') if d else ''
        for k, v in re.findall(r'^\s+([\w-]+):\s*["\']?(#[0-9a-fA-F]{3,8})\b', block(fm, 'colors'), re.M): col[k] = '#' + v[1:7].lower() if len(v) > 4 else hx(rgb(v))
        cur = None
        for ln in block(fm, 'typography').split('\n'):
            a = re.match(r'^ {2}([\w-]+):\s*$', ln); b = re.match(r'^\s{4,}(\w+):\s*(.+)$', ln)
            if a: cur = typ.setdefault(a.group(1), {})
            elif b and cur is not None: cur[b.group(1)] = b.group(2).strip().strip('"\'')
        for k, v in re.findall(r'^\s+([\w-]+):\s*["\']?([\d.]+)(?:px)?', block(fm, 'rounded'), re.M): rad[k] = float(v)
    else:  # 머리말이 없는 옛 형식: "**이름** (`#색`)" 목록과 본문 값
        desc = re.sub(r'\s+', ' ', (re.search(r'^## 1\..*?\n+(.+)', text, re.M) or [0, ''])[1])[:300]
        for k, v in re.findall(r'\*\*([^*\n]{2,40})\*\*[^#\n]{0,12}(#[0-9a-fA-F]{6})\b', text):
            col.setdefault(re.sub(r'[^a-z0-9]+', '-', k.lower()).strip('-'), v.lower())
        w = re.search(r'\|\s*(?:Display|Hero)[^|]*\|[^|]*\|[^|]*\|\s*(\d{3})', text)
        if w: typ['display'] = {'fontSize': '60', 'fontWeight': w.group(1)}
        vs = [float(x) for x in re.findall(r'[Cc]ards?[^\n]{0,60}?(\d{1,2})px', text) if float(x) <= 40]
        if vs: rad['lg'] = sorted(vs)[len(vs) // 2]
    return dict(colors=col, type=typ, rounded=rad, desc=desc)

# ---------- 변환 ----------
def convert(text, slug, cur=None):
    p = parse(text); C = p['colors']; cur = cur or {}; ex = cur.get('ex', {})
    if not C: raise ValueError('색 값을 찾지 못했습니다')
    get = lambda *ks: next((C[k] for k in ks if k in C), None)
    semantic = re.compile('success|error|warning|danger|info|semantic|positive|negative|trading|visited|link|up$|down$')
    vals = list(dict.fromkeys(C.values())); deco = [v for k, v in C.items() if not semantic.search(k)]
    canvas = get('canvas', 'background', 'page-canvas') or '#ffffff'
    prim = get('primary', 'brand', 'accent') or next((v for v in vals if chroma(v) > 60), '#333333')
    dark_theme = lum(canvas) < .2
    darks = [v for v in vals if lum(v) < .05]
    ink = ex.get('ink') or (get('ink') if get('ink') and lum(get('ink')) < .05 else None) or (canvas if dark_theme else None) or (min(darks, key=lum) if darks else '#16181d')
    if chroma(ink) > 60 and lum(ink) > .02: ink = mix(ink, '#000000', .5)
    if lum(ink) > .03: ink = '#16181d'
    if lum(ink) < .002: ink = '#111111'
    # 데이터 색: 흰 바탕 4.5:1, 빨강은 상태 색과 헷갈리므로 먹색으로 대신한다
    b = ex.get('b')
    if not b:
        fam = [v for v in vals if chroma(v) > 50 and abs((hue(v) - hue(prim) + 180) % 360 - 180) < 18 and cr(v, '#ffffff') >= 4.5 and lum(v) > .02]
        if is_red(prim) or (chroma(prim) > 70 and 15 < hue(prim) < 75) or lum(prim) > .85: b = ink
        elif cr(prim, '#ffffff') >= 4.5: b = prim
        elif chroma(prim) < 40: b = ink
        else: b = max(fam, key=lum) if fam else to_contrast(prim, '#ffffff', 4.5)
    b = to_contrast(b, '#ffffff', 4.8)
    if lum(b) < .004: b = ink
    # 포인트 색
    a = ex.get('a')
    if not a:
        cand = [v for v in deco if chroma(v) > 80 and not is_red(v) and v != b and .05 < lum(v) < .9]
        a = prim if chroma(prim) > 60 and prim != b else (cand[0] if cand and chroma(b) < 60 else (next((v for v in cand if abs((hue(v) - hue(b) + 180) % 360 - 180) > 40), b)))
    aink = to_contrast(a, '#ffffff', 4.8) if not is_red(a) and not (chroma(a) > 70 and 45 < hue(a) < 75) else (b if not is_red(b) else ink)
    neutral = chroma(b) < 40
    base = mix(b, '#ffffff', .5) if neutral else b
    lights = [v for k, v in C.items() if .78 < lum(v) < .985 and chroma(v) < 34 and re.search('surface|soft|canvas|cream|stone|neutral|fog|cloud|gray|grey|tint|warm', k)]
    fill = lights[0] if lights else mix(base, '#ffffff', .93)
    if dark_theme and not lights: fill = mix(base, '#ffffff', .92)
    if lum(fill) > .97: fill = mix(fill, '#000000', .03)
    pale = fill if neutral else mix(b, '#ffffff', .93)
    hl = get('hairline', 'border', 'border-gray', 'hairline-soft'); line = hl if hl and .5 < lum(hl) < .93 else '#dfe1e5'
    linec = mix(b, '#ffffff', .76) if not neutral else (line if lum(line) < .85 else '#d5d7db')
    mu = get('muted', 'body', 'ink-muted', 'slate', 'text-muted', 'charcoal'); mu = mu if mu and lum(mu) < .4 else mix(ink, '#ffffff', .35)
    if lum(mu) < .035: mu = mix(ink, '#ffffff', .36)
    muted = to_contrast(to_contrast(mu, '#ffffff', 5.6), pale, 5.0); muted = to_contrast(muted, fill, 5.0)
    if chroma(muted) > 60: muted = mix(muted, '#3f444d', .6)
    for _bg in (pale, fill): aink = to_contrast(aink, _bg, 4.7)
    b2 = to_contrast(b, fill, 4.6) if lum(b) > .02 else b
    b = to_contrast(b2, pale, 4.6) if lum(b2) > .02 else b2
    # 표지
    kind = cur.get('cover') or ('dark' if dark_theme else 'paper'); cv = ex.get('c')
    if kind == 'dark':
        cv = cv or (canvas if dark_theme else (b if chroma(b) > 40 and lum(b) < .08 else (min(darks, key=lambda v: abs(lum(v) - .01)) if darks else ink)))
        if lum(cv) > .12: cv = to_contrast(cv, '#ffffff', 8)
        cink, csub, cline = '#ffffff', mix('#ffffff', cv, .22), mix(cv, '#ffffff', .28)
    elif kind == 'band':
        cv = cv or (prim if chroma(prim) > 40 else b); t = on(cv, ink) or None
        if t is None: cv = to_contrast(cv, '#ffffff', 4.6); t = '#ffffff'
        cink, csub, cline = t, (mix('#ffffff', cv, .08) if t == '#ffffff' else t), mix(cv, t, .35)
        csub = csub if cr(csub, cv) >= 4.5 else t
    elif kind == 'paper':
        cv = cv or (canvas if lum(canvas) > .7 and chroma(canvas) > 3 else fill); cink, csub, cline = ink, to_contrast(muted, cv, 4.8), mix(cv, '#000000', .16)
    else:
        cv = cv or (prim if chroma(prim) > 40 else b)
        if kind == 'split': cv = to_contrast(cv, '#ffffff', 4.6)
        cink, csub, cline = ink, muted, line
    cbg = cv if kind in ('dark', 'band', 'paper') else '#ffffff'
    em = ex.get('e') or (a if cr(a, cbg) >= 4 and chroma(a) > 40 else (b if cr(b, cbg) >= 4.5 and not neutral else None))
    if em is None and kind == 'dark': em = to_contrast(a if chroma(a) > 40 else '#9aa0aa', cbg, 5, dark=False)
    if em is None and chroma(a) > 60 and kind in ('paper', 'edge', 'split'): em = to_contrast(a, cbg, 4.5)
    if em is None or cr(em, cbg) < 3.2: em = cink
    bar = a if cr(a, cbg) >= 1.6 and chroma(a) > 40 else cink
    side = cv if kind in ('dark', 'band') and cr('#ffffff', cv) >= 7 else (b if cr('#ffffff', b) >= 4.5 else ink)
    sidei = ink if lum(ink) < .03 else '#16181d'
    # 강조 블록
    key = cur.get('key') or 'solid'
    if key == 'tint': kb = mix(b, '#ffffff', .87) if not neutral else mix(a, '#ffffff', .8); ki = ink; kn = b if cr(b, kb) >= 4.5 else ink
    elif key == 'dark': kb = cv if kind == 'dark' and cr('#ffffff', cv) > 9 else (ink if neutral or is_red(b) else (b if cr('#ffffff', b) >= 7 else ink)); ki = '#ffffff'; kn = '#ffffff'
    elif key == 'bright':
        kb = a if chroma(a) > 60 else b; ki = on(kb, ink) or ink; kn = ki
        if cr(ki, kb) < 4.5: kb = to_contrast(kb, '#ffffff', 4.6); ki = kn = '#ffffff'
    else: kb, ki, kn = b, '#ffffff', '#ffffff'
    tints = ex.get('t', '').split(',') if ex.get('t') else []
    tints = [x if lum(x) > .55 else mix(x, '#ffffff', .45) for x in tints]
    tints = [x if cr(ink, x) >= 7 else mix(x, '#ffffff', .4) for x in tints]
    # 글꼴·굵기·모서리
    T = [v for v in p['type'].values() if num(v.get('fontSize', 0)) > 0]; big = max(T, key=lambda v: num(v['fontSize'])) if T else {}
    fam = ' '.join(str(v.get('fontFamily', '')) for v in T).lower()
    fk = cur.get('font') or ('mono' if 'mono' in str(big.get('fontFamily', '')).lower() else 'serif' if re.search(r'serif|georgia|times|editorial|tiempos|domaine', str(big.get('fontFamily', '')).lower()) and 'sans-serif' not in str(big.get('fontFamily', '')).lower() else 'plex' if 'plex' in fam else 'pre')
    want = num(big.get('fontWeight', 600), 600); hw = min(FONTS[fk][3], key=lambda w: abs(w - want))
    if fk in ('pre', 'suit', 'noto') and want >= 600: hw = max(hw, 700)
    if fk in ('pre', 'suit') and 400 <= want < 600: hw = 600 if want >= 480 else 500
    fs = num(big.get('fontSize', 60), 60) or 60; ls = num(big.get('letterSpacing', 0)); hl_em = max(-.035, min(.03, ls / fs if abs(ls) < 20 and 'em' not in str(big.get('letterSpacing', '')) else 0))
    R = p['rounded']; card = R.get('lg', R.get('md', R.get('sm', 0 if R else 8))); ctl = R.get('md', R.get('sm', min(card, 8))); chip = R.get('sm', R.get('xs', min(card, 6)))
    card, ctl, chip = min(card, 20), min(ctl, 14), min(chip, 8)
    v = {'blue': b, 'pale': pale, 'sky': mix(pale, b, .04), 'sky-soft': mix(pale, '#ffffff', .4), 'line-card': linec, 'line': line, 'ink': ink, 'muted': muted, 'slate': to_contrast(mix(muted, ink, .15), '#ffffff', 5),
         'accent': a, 'accent-ink': aink, 'font': FONTS[fk][1] + TAIL, 'font-head': FONTS[fk][0] + TAIL,
         'g-hw': str(hw), 'g-hls': '%.3fem' % hl_em, 'g-nw': str(hw if fk not in ('serif',) else 600), 'g-card': '%gpx' % card, 'g-ctl': '%gpx' % ctl, 'g-chip': '%gpx' % chip,
         'g-top': b if is_red(cv) else cv if kind in ('band', 'edge', 'split') and cr(cv, '#ffffff') > 1.25 else b, 'g-rule': ink if cur.get('table') == 'rule' or neutral else b, 'g-num-bg': b, 'g-num-ink': '#ffffff', 'g-note': to_contrast('#3f444d', pale, 5), 'g-fill': fill,
         'g-key-bg': kb, 'g-key-ink': ki, 'g-key-num': kn, 'g-band-bg': b, 'g-band-ink': '#ffffff', 'g-side': side, 'g-side-ink': sidei,
         'g-cv-bg': cbg, 'g-cv-c': cv, 'g-cv-ink': cink, 'g-cv-sub': csub, 'g-cv-em': em, 'g-cv-bar': bar, 'g-cv-line': cline}
    for i, x in enumerate(tints): v['g-t%d' % (i + 1)] = x
    attrs = {'data-gd': slug, 'data-cover': kind, 'data-card': cur.get('card') or 'line', 'data-table': cur.get('table') or 'rule'}
    if len(tints) == 3: attrs['data-tint'] = '1'
    logo = {'cover': 'white' if kind in ('dark', 'split') else 'color', 'stripe': 'white', 'thanks': 'color'}
    return {'slug': slug, 'ko': cur.get('ko') or p['desc'][:80], 'mood': cur.get('mood') or '기타', 'font': fk, 'attrs': attrs, 'vars': v, 'logo': logo}

# ---------- 쓰기 ----------
def load(): return json.loads(THEMES.read_text(encoding='utf-8'))
def save(d): THEMES.write_text(json.dumps(d, ensure_ascii=False, indent=0, separators=(',', ':')) + '\n', encoding='utf-8')
def find(name):
    T = load()['themes']; n = name.strip().lower()
    alias = lambda s: s.lower().replace('.app', '').replace('.ai', '').replace('-', '').replace('.', '').replace(' ', '')
    hit = [t for t in T if t['slug'].lower() == n] or [t for t in T if alias(t['slug']) == alias(n) or alias(n) in KO.get(t['slug'], '').split()]
    if not hit: sys.exit('없는 스타일입니다: %s\n비슷한 이름: %s' % (name, ', '.join(t['slug'] for t in T if alias(n) and alias(n)[:3] in alias(t['slug']))))
    return hit[0]
def links(t):
    f, out = t['font'], []
    if PRE in (FONTS[f][0], FONTS[f][1]): out.append('<link data-gd-font rel="stylesheet" href="%s">' % PRE_LINK)
    if FONTS[f][2]: out += ['<link data-gd-font rel="preconnect" href="https://fonts.googleapis.com">', '<link data-gd-font rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', '<link data-gd-font rel="stylesheet" href="%s">' % (G % FONTS[f][2])]
    return '\n'.join(out)
def accent_on(v):
    """주색 면(어두운 타일·시네마 배경·띠) 위 강조 글자색. 강조색이 주색과 3:1이 안 되면 밝기만 바꿔 4.5:1(작은 글자 기준)로 맞춘다."""
    a, b = v.get('accent'), v.get('blue')
    if not (a and b and a.startswith('#') and b.startswith('#')) or cr(a, b) >= 3: return None
    c, to = a, '#ffffff' if lum(b) < .2 else '#000000'
    if chroma(a) < 30: return on(b) or to  # 무채색 강조는 흰·검정으로
    for _ in range(20):
        if cr(c, b) >= 4.5: return c
        c = mix(c, to, .1)
    return on(b) or to
def decl(t):
    v = dict(t['vars']); ao = accent_on(v)
    if ao and 'accent-on' not in v: v['accent-on'] = ao
    return ';'.join('--%s:%s' % kv for kv in v.items())
def attr(t): return ' '.join('%s="%s"' % kv for kv in t['attrs'].items())
LOGOS = ['logo-ko-h', 'logo-koen-h', 'logo-en-h', 'logo-koen-v', 'logo-symbol']
def set_logo(html, cls, mode):
    """표지(cls가 cover)·감사 쪽 안의 재단 로고를 원색·흰색판으로 바꾼다."""
    b64 = lambda n: base64.b64encode((ROOT / 'assets' / (n + '.png')).read_bytes()).decode()
    def sec(m):
        s, tag = m.group(0), m.group(1)
        md = mode if not re.search(r'\bstripe\b', tag) else 'white'
        if re.search(r'has-art|has-video|data-scene', tag) and cls == 'cover': return s
        for n in LOGOS:
            c, w = b64(n), b64(n + '-white'); s = s.replace(c, w) if md == 'white' else s.replace(w, c)
        return s
    return re.sub(r'<section\b([^>]*\bclass="sheet %s\b[^>]*)>.*?</section>' % cls, sec, html, flags=re.S)
def body_attr(h, add):
    """진짜 <body>(</head> 뒤)의 스타일 속성을 바꾼다. CSS 주석에도 '<body' 글자가 있어 앞에서부터 찾으면 안 된다."""
    i = h.index('</head>')
    return h[:i] + re.sub(r'<body([^>]*)>', lambda m: '<body' + re.sub(r' data-(?:gd|cover|card|table|tint)="[^"]*"', '', m.group(1)) + add + '>', h[i:], count=1)
def apply(path, name):
    f = pathlib.Path(path); h = f.read_text(encoding='utf-8')
    h = re.sub(r'\n?<!--gd-->.*?<!--/gd-->\n?', '', h, flags=re.S)
    h = body_attr(h, '')
    if name != 'none':
        t = find(name)
        blk = '\n<!--gd-->%s<style id="deck-style">:root{%s}\n%s</style><!--/gd-->' % ('\n' + links(t) + '\n' if links(t) else '', decl(t), (ST / 'style-layer.css').read_text(encoding='utf-8'))
        i = h.index('</head>'); h = h[:i] + blk + '\n' + h[i:]
        h = body_attr(h, ' ' + attr(t))
        h = set_logo(h, 'cover', t['logo']['cover']); h = set_logo(h, 'thanks', t['logo']['thanks'])
    else: h = set_logo(h, 'cover', 'color')
    f.write_text(h, encoding='utf-8'); print('적용:', name, '→', f)
def curation():
    out = {}
    for ln in (ST / 'curation.tsv').read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'): continue
        c = (ln.split('\t') + [''] * 9)[:9]
        if c[3] not in FONTS or c[4] not in ('dark','band','paper','split','edge') or c[5] not in ('line','fill') or c[6] not in ('solid','tint','dark','bright') or c[7] not in ('solid','gray','rule'): sys.exit('curation.tsv 값 오류: ' + ln)
        out[c[0]] = dict(ko=c[1], mood=c[2], font=c[3], cover=c[4], card=c[5], key=c[6], table=c[7], ex=dict(x.split('=', 1) for x in c[8].split() if '=' in x))
    return out

GAL_PAGES = """<div class="sheet-wrap"><section class="sheet cover simple"><div class="cover-top"><span>성과보고</span><span>예시 자료</span></div><div class="cover-label">지역산업 인력양성<span class="cover-tag">내부 검토</span></div><h1>기업 맞춤 교육과정<br><em>운영 성과와 내년 계획</em></h1><div class="cover-sub">수치는 모두 가상의 예시</div><div class="cover-bottom"><span class="who"><b>발표자 성명 직위</b>소속 부서</span><img class="logo" alt="(재)포항테크노파크"></div></section></div>
<div class="sheet-wrap"><section class="sheet"><header><div class="section-lockup"><b class="section-number">01</b><span class="section-name">요약·결정</span></div><span class="page-context">핵심 요약</span></header><h2>맞춤 과정을 내년 <em>정규 과정</em>으로 전환</h2><main style="display:flex;flex-direction:column"><div class="summary" style="flex:1"><div class="summary-key"><span>결론</span><strong>교육 운영 방식<br>개편안 승인 요청</strong></div><div class="summary-why"><article style="align-items:center"><b>1</b><div><h3>수요 확인</h3><p>참여기업의 맞춤 과정 요구 다수</p></div></article><article style="align-items:center"><b>2</b><div><h3>시범 결과</h3><p>수료율이 일반 과정보다 높음</p></div></article><article style="align-items:center"><b>3</b><div><h3>비용 최소</h3><p>기존 강사와 장비 활용</p></div></article></div></div><div class="ask"><b>요청 사항</b><span>내년 정규 과정 편성과 운영 예산 승인</span></div></main><footer><span>포항테크노파크 · 기업 맞춤 교육과정 운영 성과 (수치는 가상)</span><span>03 / 10</span></footer></section></div>
<div class="sheet-wrap"><section class="sheet"><header><div class="section-lockup"><b class="section-number">02</b><span class="section-name">운영 실적</span></div><span class="page-context">수료 인원</span></header><h2>완료 수료 <em>261명</em>으로 연간 목표 달성</h2><main><div class="metrics"><article class="metric"><span>목표</span><strong>240<small>명</small></strong></article><article class="metric primary"><span>완료 · 집계</span><strong>261<small>명</small></strong></article><article class="metric forecast"><span>진행중 · 예상</span><strong>60<small>명</small></strong></article></div><table><thead><tr><th>구분</th><th>대상</th><th>과정</th><th>수료 집계</th><th>수료 예상</th></tr></thead><tbody><tr><td><span class="state complete">완료</span></td><td>재직자</td><td>8개</td><td><b>161명</b></td><td>—</td></tr><tr><td><span class="state complete">완료</span></td><td>구직자</td><td>5개</td><td><b>100명</b></td><td>—</td></tr><tr class="tint"><td><span class="state live">진행중</span></td><td>재직자 심화</td><td>4개</td><td>—</td><td><b>60명</b></td></tr><tr class="total"><td>합계</td><td></td><td>17개</td><td>261명</td><td>60명</td></tr></tbody></table><div class="note">예상은 현재 수강 인원 기준, 최종 수치는 종료 후 확정</div></main><footer><span>포항테크노파크 · 기업 맞춤 교육과정 운영 성과 (수치는 가상)</span><span>06 / 10</span></footer></section></div>"""
GAL_CSS = """html:has(body.gal){scroll-snap-type:none}body.gal{padding:0 24px 60px;background:#eef1f5;font-family:'Pretendard Variable',Pretendard,'Malgun Gothic',sans-serif;font-size:15px}
.g-top{position:sticky;top:0;z-index:20;margin:0 -24px 18px;padding:14px 24px;background:#fff;border-bottom:1px solid #d9dee6}.g-top h1{margin:0 0 8px;font:700 22px/1.3 'Pretendard Variable',Pretendard,'Malgun Gothic',sans-serif;color:#111}.g-top p{margin:0 0 10px;color:#48566a}.g-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.g-bar input{height:36px;width:230px;padding:0 12px;border:1px solid #c4ccd8;border-radius:8px;font:inherit}.g-bar button{height:36px;padding:0 13px;border:1px solid #c4ccd8;border-radius:8px;background:#fff;font:inherit;color:#243041}.g-bar button[aria-pressed=true]{background:#1f2a3a;border-color:#1f2a3a;color:#fff}
#list{display:grid;grid-template-columns:repeat(auto-fill,minmax(560px,1fr));gap:18px}.g-item{padding:14px;background:#fff;border:1px solid #d9dee6;border-radius:12px;min-height:200px}.g-item[hidden]{display:none}.g-cap{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;margin-bottom:10px;font-family:'Pretendard Variable',Pretendard,'Malgun Gothic',sans-serif;color:#111}.g-cap b{font-size:18px}.g-cap span{color:#48566a}.g-cap em{font-style:normal;padding:1px 8px;border-radius:6px;background:#eef1f5;color:#243041;font-size:13px}
.g-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.g-row .sheet-wrap{width:100%;height:auto;aspect-ratio:297/210;margin:0;cursor:zoom-in;scroll-snap-align:none;overflow:hidden}.g-row .sheet{box-shadow:none;outline:1px solid #e1e5eb}.g-row .sheet-wrap.big{position:fixed;inset:0;z-index:50;aspect-ratio:auto;background:rgba(15,23,42,.86);cursor:zoom-out;overflow:visible}"""
GAL_JS = """const L=document.getElementById('list'),tp=document.getElementById('pg'),logos=LOGOS;
function fit(w){const s=w.firstElementChild,W=s.offsetWidth,H=s.offsetHeight;if(!W)return;if(w.classList.contains('big')){const k=Math.min((innerWidth-60)/W,(innerHeight-60)/H);s.style.transform='translate('+(innerWidth-W*k)/2+'px,'+(innerHeight-H*k)/2+'px) scale('+k+')'}else s.style.transform='scale('+w.clientWidth/W+')'}
const loaded=new Set();function fonts(u){u.forEach(h=>{if(loaded.has(h))return;loaded.add(h);const l=document.createElement('link');l.rel='stylesheet';l.href=h;document.head.appendChild(l)})}
const io=new IntersectionObserver(es=>es.forEach(e=>{if(!e.isIntersecting)return;io.unobserve(e.target);const t=e.target._t,r=e.target.querySelector('.g-row');fonts(t.fonts);for(const k in t.attrs)r.setAttribute(k,t.attrs[k]);r.style.setProperty('--sw','297mm');r.style.setProperty('--sh','210mm');for(const k in t.vars)r.style.setProperty('--'+k,t.vars[k]);r.appendChild(tp.content.cloneNode(true));r.querySelector('.logo').src=logos[t.logo.cover];r.querySelectorAll('.sheet-wrap').forEach(fit)}),{rootMargin:'900px'});
T.forEach(t=>{const d=document.createElement('section');d.className='g-item';d._t=t;d.dataset.s=(t.slug+' '+t.name2+' '+t.mood+' '+t.ko+' '+t.fontName).toLowerCase();d.dataset.m=t.mood;d.innerHTML='<div class="g-cap"><b></b><em></em><span></span></div><div class="g-row"></div>';const[b,m,s]=d.querySelector('.g-cap').children;b.textContent=t.slug;m.textContent=t.mood;s.textContent=t.ko+' · '+t.fontName;L.appendChild(d);io.observe(d)});
let mood='';const q=document.getElementById('q'),bar=document.getElementById('moods'),n=document.getElementById('n');['',...new Set(T.map(t=>t.mood))].forEach(m=>{const b=document.createElement('button');b.type='button';b.textContent=m||'전체';b.setAttribute('aria-pressed',m==='');b.onclick=()=>{mood=m;bar.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));run()};bar.appendChild(b)});
function run(){let c=0;const v=q.value.trim().toLowerCase();document.querySelectorAll('.g-item').forEach(d=>{const ok=(!mood||d.dataset.m===mood)&&(!v||d.dataset.s.includes(v));d.hidden=!ok;c+=ok});n.textContent=c+'종'}q.oninput=run;run();
function closeBig(){const o=document.querySelector('.big');if(!o)return false;o.classList.remove('big');fit(o);return true}
document.addEventListener('click',e=>{if(closeBig())return;const w=e.target.closest('.g-row .sheet-wrap');if(w){w.classList.add('big');fit(w)}});addEventListener('keydown',e=>{if(e.key==='Escape')closeBig()});addEventListener('resize',()=>document.querySelectorAll('.g-row .sheet-wrap').forEach(fit));"""
def gallery(out):
    d = load(); ts = [dict(t, name2=KO.get(t['slug'], ''), fontName=FONT_NAME[t['font']], fonts=re.findall(r'rel="stylesheet" href="([^"]+)"', links(t))) for t in d['themes']]
    logos = {k: 'data:image/png;base64,' + base64.b64encode((ROOT / 'assets' / (n + '.png')).read_bytes()).decode() for k, n in (('color', 'logo-ko-h'), ('white', 'logo-ko-h-white'))}
    js = GAL_JS.replace('LOGOS', json.dumps(logos))
    h = ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ptp-deck 스타일 갤러리</title><link rel="stylesheet" href="%s"><style>%s\n%s\n%s</style></head><body class="gal"><div class="g-top"><h1>발표자료 스타일 갤러리 · %d종</h1><p>공개 DESIGN.md(getdesign, MIT)를 참고해 발표자료용으로 바꾼 것으로 해당 기업과 관계없습니다. 수치는 가상입니다. 쪽을 누르면 크게 보입니다(Esc로 닫기).</p><div class="g-bar"><input id="q" type="search" placeholder="이름·느낌·글꼴 검색" aria-label="스타일 검색"><span id="moods" class="g-bar"></span><b id="n"></b></div></div><div id="list"></div><template id="pg">%s</template><script>const T=%s;%s</script></body></html>'
         % (PRE_LINK, (ROOT / 'assets' / 'deck.css').read_text(encoding='utf-8'), (ST / 'style-layer.css').read_text(encoding='utf-8'), GAL_CSS, len(ts), GAL_PAGES, json.dumps(ts, ensure_ascii=False, separators=(',', ':')), js))
    pathlib.Path(out).write_text(h, encoding='utf-8'); print('갤러리:', out, len(h))

def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    c = a[0]
    if c == 'list':
        q = ' '.join(a[1:]).lower()
        for t in load()['themes']:
            row = '%-14s %-4s %s · %s' % (t['slug'], t['mood'], t['ko'], FONT_NAME[t['font']])
            if q in (row + ' ' + KO.get(t['slug'], '')).lower(): print(row)
    elif c == 'show': print(json.dumps(find(a[1]), ensure_ascii=False, indent=1))
    elif c == 'apply': apply(a[1], a[2])
    elif c == 'variant': t = find(a[1]); print('%s style="--sw:297mm;--sh:210mm;%s"' % (attr(t), decl(t))); print(links(t)); print('표지 로고:', t['logo']['cover'])
    elif c == 'css': print((ST / 'style-layer.css').read_text(encoding='utf-8'))
    elif c == 'gallery': gallery(a[1])
    elif c == 'convert':
        f = pathlib.Path(a[1]); slug = re.sub(r'[^a-z0-9가-힣.-]+', '-', (a[2] if len(a) > 2 else (f.stem if f.stem.lower() != 'design' else f.parent.name)).lower()).strip('-')
        t = convert(f.read_text(encoding='utf-8'), slug, curation().get(slug)); d = load()
        d['themes'] = sorted([x for x in d['themes'] if x['slug'] != slug] + [t], key=lambda x: x['slug']); save(d); print('추가:', slug)
    elif c == 'rebuild':
        cu = curation(); fs = sorted(pathlib.Path(a[1]).glob('*.md')); ts = [convert(p.read_text(encoding='utf-8'), p.stem, cu[p.stem]) for p in fs if p.stem in cu]
        save({'source': a[2] if len(a) > 2 else '', 'themes': sorted(ts, key=lambda x: x['slug'])}); print(len(ts), '종 변환 · curation.tsv에 없어 넣지 않음:', [p.stem for p in fs if p.stem not in cu])
    else: print(__doc__)
if __name__ == '__main__': main(sys.argv[1:])
