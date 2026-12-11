"""비주얼 소재 도구: 표지·간지·반쪽 그림·정점 쪽의 '주인공 그림'을 무엇으로 채울지 고르고, 만들고, 넣는다.

소재 10종은 assets/visuals.json(설명은 references/visuals.md). 코드 소재(타이포·도형·선·색면·데이터 그래픽)는
여기서 바로 그리고(인터넷·외부 도구 없음), 그림 소재(실사·평면·등각·무광 입체·캐릭터 2D/3D)는 프롬프트를 만들어
사용자 사진이나 Gemini 웹(ptp-image 스킬)으로 받은 뒤 embed로 넣는다.

  python deck_visual.py list                                                       소재 10종
  python deck_visual.py pick [--concept stage] [--type event] [--photos] [-k 3] [--seed 7]
                                                                                   자료·컨셉에 맞는 소재 후보(--photos: 사용자 사진이 있음)
  python deck_visual.py svg <type|geo|plane|data> [--place media|cover|hero|spot] [--seed 3]
                            [--value 43/50 | 21.4%] [--text 21.4%] [--cap "목표 40개사"] [-o 그림.html]
                                                                                   코드 소재 마크업(덱 색을 따라간다)
  python deck_visual.py prompt <photo|flat|iso|clay|char2d|char3d> --subject "주인공이 하는 일"
                            [--place cover|media|hero|spot] [--ratio 16:9] [--color "포항TP 파랑 #005BAC"] [--accent "주황 #F5821E"]
                                                                                   Gemini(ptp-image)에 보낼 프롬프트
  python deck_visual.py embed <그림 파일> [--place media|cover|hero|spot] [--ratio 16:9] [--cap "생성 이미지"] [-o 조각.html]
                                                                                   비율에 맞게 자르고 줄여 data URI 마크업으로(Pillow가 있으면)
  python deck_visual.py gallery [-o visuals.html] [--style "--blue:…"] [--lang lg-cine(반쪽 그림 쪽에만)]
                                                                                   소재 10종 미리보기(반쪽 그림 쪽 + 표지)

놓는 곳: 반쪽 그림은 deck_layout.py의 media-num·media-steps·media-text 배치 JSON에 "visual"(코드 소재 마크업) 또는 "img"(data URI).
표지·간지·정점 쪽은 코드 소재면 <div class="vs-art">…</div>를 section 첫 자식으로, 그림 소재면 has-art와 --art(embed가 만든다).
"""
import base64, html, io, json, pathlib, random, re, sys

sys.dont_write_bytecode = True
SK = pathlib.Path(__file__).resolve().parent.parent
V = json.loads((SK / 'assets' / 'visuals.json').read_text(encoding='utf-8'))
VIS, PLACES = V['visuals'], V['places']
SAMPLES = SK / 'assets' / 'visuals'
CODE = [k for k, v in VIS.items() if v['kind'] == 'code']
IMAGE = [k for k, v in VIS.items() if v['kind'] == 'image']
BOX = {'media': (300, 400), 'cover': (400, 300), 'hero': (400, 300), 'spot': (300, 300)}


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def get(k):
    if k in VIS: return k
    for i, v in VIS.items():
        if k == v['name']: return i
    sys.exit('소재는 %s 중 하나입니다' % ' · '.join('%s(%s)' % (i, v['name']) for i, v in VIS.items()))


# ---------- 코드 소재 ----------
def svg_wrap(w, h, body, fit='slice'):
    return '<svg viewBox="0 0 %d %d" preserveAspectRatio="xMidYMid %s" aria-hidden="true">%s</svg>' % (w, h, fit, body)


def draw_geo(rng, w, h):
    cx, cy, r = w * rng.uniform(.52, .66), h * rng.uniform(.34, .46), min(w, h) * rng.uniform(.2, .26)
    b = ['<rect class="k3" width="%d" height="%d"/>' % (w, h)]
    b += ['<circle class="k4" cx="%.0f" cy="%.0f" r="2.4"/>' % (x, y) for x in range(18, w, 22) for y in range(int(h * .66), h - 10, 22)]
    b.append('<circle class="k1" cx="%.0f" cy="%.0f" r="%.0f"/>' % (cx, cy, r))
    for i, k in enumerate((1.55, 2.15, 2.8)):
        b.append('<circle class="s%d%s" cx="%.0f" cy="%.0f" r="%.0f"/>' % (1 if i < 2 else 3, ' dash' if i == 1 else '', cx, cy, r * k))
    b.append('<path class="s2 w3" d="M%.0f %.0f A%.0f %.0f 0 0 1 %.0f %.0f"/>' % (cx - r * 1.55, cy, r * 1.55, r * 1.55, cx, cy - r * 1.55))
    b.append('<circle class="k2" cx="%.0f" cy="%.0f" r="%.0f"/>' % (cx + r * 1.1, cy + r * 1.1, r * .22))
    b.append('<line class="s1" x1="0" y1="%.0f" x2="%d" y2="%.0f"/>' % (h * .82, w, h * rng.uniform(.5, .62)))
    return svg_wrap(w, h, ''.join(b))


def draw_plane(rng, w, h):
    t = rng.uniform(-14, -8)
    b = ['<rect class="k3" width="%d" height="%d"/>' % (w, h),
         '<rect class="k1" x="%.0f" y="%.0f" width="%.0f" height="%.0f"/>' % (w * .34, -h * .1, w * .8, h * .7),
         '<g transform="rotate(%.1f %d %d)"><rect class="k2" x="%.0f" y="%.0f" width="%.0f" height="%.0f"/></g>' % (t, w // 2, h // 2, -w * .2, h * .62, w * 1.4, h * .07),
         '<rect class="k5" x="%.0f" y="%.0f" width="%.0f" height="%.0f"/>' % (w * .12, h * .44, w * .3, w * .3),
         '<circle class="k0" cx="%.0f" cy="%.0f" r="%.0f"/>' % (w * .62, h * .3, min(w, h) * .13),
         '<rect class="k4" x="%.0f" y="%.0f" width="%.0f" height="%.0f"/>' % (w * .56, h * .78, w * .32, h * .05)]
    return svg_wrap(w, h, ''.join(b))


def parse_value(v):
    """'43/50' → (43, 50), '21.4%' → (21, 100), '0.8' → (80, 100)."""
    v = (v or '').replace(',', '').strip()
    m = re.match(r'^([\d.]+)\s*/\s*([\d.]+)$', v)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if b > 100: a, b = a * 100 / b, 100
        return round(a), round(b)
    m = re.match(r'^([\d.]+)\s*%$', v)
    if m: return round(float(m.group(1))), 100
    try:
        f = float(v); return (round(f * 100), 100) if f <= 1 else (round(min(f, 100)), 100)
    except ValueError:
        sys.exit('데이터 그래픽은 --value 43/50 또는 21.4% 처럼 값이 필요합니다(자료의 실제 값만)')


def draw_data(value, w, h):
    a, n = parse_value(value)
    a = max(0, min(a, n))
    cols = 10 if n > 30 else 5 if n > 12 else n
    rows = -(-n // cols)
    gap = min((w * .76) / cols, (h * .6) / rows)
    x0, y0, r = (w - gap * (cols - 1)) / 2, h * .16, gap * .36
    b = ['<rect class="k3" width="%d" height="%d"/>' % (w, h)]
    for i in range(n):
        x, y = x0 + (i % cols) * gap, y0 + (i // cols) * gap
        cls = 'k1' if i < a else 's3 w2'
        if i == a - 1: cls = 'k2'
        b.append('<circle class="%s" cx="%.1f" cy="%.1f" r="%.1f"/>' % (cls, x, y, r))
    return svg_wrap(w, h, ''.join(b), 'meet')  # 점 개수가 곧 값이라 잘리지 않게


def code_markup(kind, place='media', seed=None, value=None, text=None, cap=None):
    w, h = BOX[place]
    rng = random.Random(seed)
    capm = '<span>%s</span>' % html.escape(cap) if cap else ''
    if kind == 'type':
        t = (text or value or '').strip()
        if not t: sys.exit('타이포 소재는 --text(자료의 숫자나 낱말 하나)가 필요합니다')
        m = re.match(r'^([\d.,]+)\s*(.*)$', t)
        num, unit = (m.group(1), m.group(2)) if m else (t, '')
        return '<div class="vs vs-type"><b data-t="%s">%s%s</b>%s</div>' % (html.escape(num), html.escape(num), '<small>%s</small>' % html.escape(unit) if unit else '', capm)
    body = {'geo': lambda: draw_geo(rng, w, h), 'plane': lambda: draw_plane(rng, w, h), 'data': lambda: draw_data(value, w, h)}[kind]()
    return '<div class="vs vs-%s">%s%s</div>' % (kind, body, capm)


# ---------- 그림 소재 ----------
def prompt(kind, subject, place='media', ratio=None, color='포항TP 파랑 #005BAC', accent='주황 #F5821E'):
    v, p = VIS[kind], PLACES[place]
    ratio = ratio or (p['ratio'] if p['ratio'] != 'deck' else '16:9')
    use = {'cover': '공공기관 발표자료 표지 배경 그림', 'media': '발표자료 한 쪽의 반을 채우는 세로 그림', 'hero': '발표자료 핵심 쪽의 큰 그림', 'spot': '발표자료 카드 속 작은 삽화'}[place]
    bits = [
        '%s.' % use,
        '장면의 주인공: %s. 보조 요소는 두 개 이하다.' % subject.rstrip('.'),
        p['space'] + '.',
        v['style'] + '.',
        '색은 %s 70%%, 흰색과 아주 연한 같은 계열 20%%, %s는 시선이 가야 할 한 곳에만 10%%. 배경은 흰색에 가까운 밝은 단색.' % (color, accent),
        '비율 %s.' % ratio,
        '글자와 숫자 없이.',
        '로고, 워터마크, 상표, 실존 인물과 기관 상징은 넣지 않는다.',
    ]
    if kind == 'photo': bits.insert(-1, '사람이 나오면 얼굴이 알아보이지 않게 뒷모습이나 손만, 간판·기관명·차량 번호는 보이지 않게.')
    if v.get('series'): bits.append('(여러 장이면: ' + v['series'] + ')')
    return ' '.join(bits), ratio


def embed(src, place='media', ratio=None, cap=None):
    p = PLACES[place]; ratio = ratio or (p['ratio'] if p['ratio'] != 'deck' else '16:9')
    raw, mime = pathlib.Path(src).read_bytes(), 'image/png' if str(src).lower().endswith('.png') else 'image/jpeg'
    try:
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(raw)); im.load()
        im = ImageOps.exif_transpose(im)  # 휴대폰 사진의 회전 정보를 먼저 반영
        rw, rh = (float(x) for x in ratio.split(':')); tw = rw / rh
        W, H = im.size
        if abs(W / H - tw) > .01:  # 가운데를 남기고 자른다
            if W / H > tw: nw = round(H * tw); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
            else: nh = round(W / tw); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
        im.thumbnail((1600, 1600))
        buf = io.BytesIO()
        if im.mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info:  # 투명이 있으면 PNG로
            im.save(buf, 'PNG', optimize=True); mime = 'image/png'
        else:
            im.convert('RGB').save(buf, 'JPEG', quality=85, optimize=True); mime = 'image/jpeg'
        raw = buf.getvalue()
    except ImportError:
        print('(Pillow가 없어 자르지 않고 그대로 넣습니다. 비율이 다르면 가운데 기준으로 잘려 보입니다)', file=sys.stderr)
    except OSError as e:
        sys.exit('그림 파일을 읽을 수 없습니다: %s (%s)' % (src, e))
    uri = 'data:%s;base64,%s' % (mime, base64.b64encode(raw).decode())
    capm = '<span class="vs-cap">%s</span>' % html.escape(cap) if cap else ''
    if place in ('cover', 'hero'):
        return uri, ('<!-- section에 class="has-art"와 style="--art:url(…)"를 붙인다%s -->\nhas-art style="--art:url(%s)"%s'
                     % (', 표시는 section 안 첫 자식으로' if cap else '', uri, '\n' + capm if cap else ''))
    return uri, '<img src="%s" alt="">%s' % (uri, capm)


# ---------- 명령 ----------
def cmd_list(a):
    for k, v in VIS.items():
        print('%-7s %-8s %-4s %s — %s' % (k, v['name'], '코드' if v['kind'] == 'code' else '그림', v['how'], v['best']))


def score(k, concept, ty, photos):
    v = VIS[k]
    s = v['fit'].get(concept, 1.5) if concept else 1.5
    s += .8 * v.get('types', {}).get(ty, 0)
    if k == 'photo' and not photos: s -= 2  # 사진이 없으면 생성 분위기 사진은 뒤로
    if k == 'data' and ty not in ('report', 'policy', 'visit', None): s -= .5
    return s


def cmd_pick(a):
    concept, ty, photos = opt(a, '--concept'), opt(a, '--type'), '--photos' in a
    if concept:
        cs = json.loads((SK / 'assets' / 'concepts.json').read_text(encoding='utf-8'))['concepts']
        concept = next((k for k, c in cs.items() if concept in (k, c['name'])), None) or sys.exit('컨셉은 report·magazine·stage·tile')
    rng = random.Random(opt(a, '--seed'))
    rows = sorted(VIS, key=lambda k: -(score(k, concept, ty, photos) + rng.uniform(0, .9)))[:int(opt(a, '-k', 3))]
    for k in rows:
        v = VIS[k]
        print('%-7s %s(%s) — %s. 어울림: %s' % (k, v['name'], '코드로 그림' if v['kind'] == 'code' else ('사용자 사진' if v.get('source') == 'user' else 'Gemini 생성'), v['how'], v['best']))


def cmd_svg(a):
    if not a or a[0].startswith('-'): sys.exit('svg <type|geo|plane|data>')
    k = get(a[0])
    if k not in CODE: sys.exit('%s는 그림 소재입니다. prompt로 프롬프트를 만드세요.' % k)
    m = code_markup(k, opt(a, '--place', 'media'), opt(a, '--seed'), opt(a, '--value'), opt(a, '--text'), opt(a, '--cap'))
    o = opt(a, '-o')
    if o: pathlib.Path(o).write_text(m, encoding='utf-8', newline='\n'); print('→', o)
    else: print(m)


def cmd_prompt(a):
    if not a or a[0].startswith('-'): sys.exit('prompt <소재> --subject "…"')
    k = get(a[0])
    if k in CODE: sys.exit('%s는 코드 소재입니다. svg로 바로 그립니다.' % k)
    subj = opt(a, '--subject') or sys.exit('--subject "주인공이 무엇을 하는지"가 필요합니다(예: "프레스 금형 위로 데이터 선이 이어지는 장면")')
    place = opt(a, '--place', 'media')
    t, ratio = prompt(k, subj, place, opt(a, '--ratio'), opt(a, '--color', '포항TP 파랑 #005BAC'), opt(a, '--accent', '주황 #F5821E'))
    print(t)
    print('\n# 보낼 곳: ptp-image 스킬(Gemini 웹, 로그인은 사용자) — 프롬프트를 바꾸지 말고 그대로. 파일 이름 예: vs-%s-%s.png' % (k, place))
    print('# 받은 뒤: python deck_visual.py embed vs-%s-%s.png --place %s --ratio %s%s' % (k, place, place, ratio, ' --cap "생성 이미지"' if k == 'photo' else ''))


def cmd_embed(a):
    if not a or a[0].startswith('-'): sys.exit('embed <그림 파일>')
    uri, m = embed(a[0], opt(a, '--place', 'media'), opt(a, '--ratio'), opt(a, '--cap'))
    o = pathlib.Path(opt(a, '-o', pathlib.Path(a[0]).stem + '.snippet.html'))
    o.write_text(m, encoding='utf-8', newline='\n')
    print('%s → %s (%d KB)' % (a[0], o, len(uri) // 1024))


SUBJECT = {'photo': '공장 바닥에서 태블릿을 들고 설비 화면을 확인하는 작업자의 손', 'flat': '설비 화면과 연결된 작은 공장 건물과 그 위로 오르는 막대그래프',
           'iso': '데이터 선으로 이어진 프레스 설비 세 대와 작은 관제 화면', 'clay': '톱니 대신 둥근 블록이 맞물린 작은 공장 모형과 위로 솟은 화살표',
           'char2d': '안전모를 쓴 작업자 캐릭터가 태블릿을 보며 엄지를 드는 모습', 'char3d': '안전모를 쓴 작업자 캐릭터가 설비 화면 앞에서 손을 흔드는 모습'}


def cmd_gallery(a):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import deck_layout, deck_build
    bank = deck_layout.load(); b = deck_layout.get(bank, 'media-text')
    style = (opt(a, '--style') or '').replace('"', "'"); lang = opt(a, '--lang', '')
    rows, n = [], 0
    for k, v in VIS.items():
        d = dict(b['sample']); d.pop('pattern', None); d.pop('cap', None)
        art, cov_cls, cov_style, note = '', 'sheet cover simple', '', ''
        if v['kind'] == 'code':
            kw = dict(seed=3, value='43/50', text='43개사', cap='목표 40개사 · 107.5%')
            d['visual'] = code_markup(k, 'media', **kw)
            art = '<div class="vs-art">%s</div>' % code_markup(k, 'cover', **{**kw, 'cap': None})
        else:
            f = next((p for p in (SAMPLES / ('%s.jpg' % k), SAMPLES / ('%s.png' % k)) if p.exists()), None)
            if f:
                d['img'], _ = embed(f, 'media')
                if k == 'photo': d['cap'] = '생성 이미지(예시)'
                fc = next((p for p in (SAMPLES / ('%s-cover.jpg' % k), SAMPLES / ('%s-cover.png' % k)) if p.exists()), None)
                if fc:  # 표지는 오른쪽에 모은 표지용 그림(prompt --place cover)이 따로 있을 때만. 반쪽용 세로 그림을 잘라 깔면 제목 뒤가 산만하다
                    cov_cls += ' has-art'; cov_style = ' style="--art:url(%s)"' % embed(fc, 'cover')[0]
            else:
                d['pattern'] = 'pattern'; d['cap'] = '예시 그림 없음 — prompt로 만들어 embed'
                note = '예시 그림이 아직 없습니다(assets/visuals/%s.jpg).' % k
        n += 1; media = deck_layout.sheet(b, d, n, lang=lang)
        n += 1
        cover = ('<div class="sheet-wrap"><section class="%s%s" id="p%d"%s aria-label="%d쪽: 표지 예시">%s<div class="cover-top"><span>성과보고</span><span>2026. 12. 10.</span></div>'
                 '<div class="cover-label">스마트공장 고도화 지원사업</div><h1>데이터로 일하는<br><em>공장 43곳</em></h1><div class="cover-sub">2026 성과와 2027 계획</div>'
                 '<div class="cover-bottom"><span class="who"><b>발표자</b>담당 부서</span></div></section></div>') % (cov_cls, '', n, cov_style, n, art)  # 표지는 기본 표지 틀(언어별 표지는 languages.css의 cn-·ed- 표지)
        src = '코드로 그림(파일 안에 들어감)' if v['kind'] == 'code' else ('사용자 사진 · 분위기 사진은 Gemini' if v.get('source') == 'user' else 'Gemini(ptp-image)로 생성')
        rows.append('<section class="variant" style="--sw:297mm;--sh:210mm;%s"><div class="variant-head"><b>%s · %s</b><span>%s · %s</span><span>어울리는 자료: %s %s</span></div>'
                    '<div class="variant-sheets vs-two">%s%s</div></section>' % (style, k, v['name'], src, v['how'], v['best'], note, cover, media))
    o = pathlib.Path(opt(a, '-o', 'visuals.html'))
    h = ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>비주얼 소재 10종</title>\n'
         '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">\n'
         '<style>/*DECK_CSS*/\n/*LANG_CSS*/\n/*CMP_CSS*/\n.variant-sheets.vs-two{grid-template-columns:repeat(2,1fr)}</style></head>\n<body class="compare">\n'
         '<header class="cmp-top"><h1>비주얼 소재 10종 — 표지와 반쪽 그림</h1><p>코드 소재 4종은 덱 색을 따라 바로 그려지고, 그림 소재 6종은 사용자 사진이나 Gemini로 만든 그림을 넣습니다. 쪽을 누르면 크게 보입니다(Esc로 닫기).</p></header>\n%s\n'
         '<script>/*CMP_JS*/</script></body></html>') % '\n'.join(rows)
    o.write_text(h, encoding='utf-8', newline='\n')
    deck_build.build(str(o))
    print('소재 %d종 → %s' % (len(rows), o))


def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    f = {'list': cmd_list, 'pick': cmd_pick, 'svg': cmd_svg, 'prompt': cmd_prompt, 'embed': cmd_embed, 'gallery': cmd_gallery}.get(a[0])
    if not f: sys.exit('명령은 list · pick · svg · prompt · embed · gallery 중 하나입니다')
    f(a[1:])


if __name__ == '__main__':
    main(sys.argv[1:])
