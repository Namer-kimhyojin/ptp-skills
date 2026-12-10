#!/usr/bin/env python3
"""ptp-deck 시안 조합 뽑기 (표준 라이브러리만 사용, 인터넷 접속 없음)

시안 A·B·C(·D)의 컨셉(보고형·잡지형·무대형·타일형과 그 디자인 언어)·색(또는 getdesign 스타일)·타이포그래피·밀도·비율을
발표 유형·청중·자료 모양에 맞춰 점수를 매긴 뒤 **가중 무작위**로 뽑는다.
같은 자료라도 돌릴 때마다 다른 조합이 나오고, 최근에 낸 조합은 덜 나온다.
세 안은 컨셉·바탕·대표 기술·색 계열이 서로 다르게 뽑힌다. 안마다 그 컨셉이 즐겨 쓰는 뼈대·배치(레이아웃 자산뱅크)를 함께 알려 준다.

  python deck_pick.py --from 자료.md                      자료를 읽어 유형·주제·자료 모양을 추정
  python deck_pick.py --type event --audience public      직접 지정
  python deck_pick.py --from 자료.md --styles              색·서체 대신 getdesign 스타일 85종에서
  python deck_pick.py ... --fix ratio=a4 --fix type=bold   사용자가 정한 항목은 모든 안에 고정
  python deck_pick.py ... --n 4 --seed 7 --json            안 4개, 같은 결과 다시 보기, JSON 출력

  --type     policy(정책·예산·심사) report(성과·중간·정례) edu(교육·워크숍·안내)
             event(행사·홍보·모집) pitch(기획·제안·협력) visit(현장방문·점검) intro(사업 소개)
  --audience exec(임원·심사위원) public(일반·참여자) expert(기업·전문가) staff(내부) students(교육생)
  --fix      ratio=a4|16:9|4:3|a4p(A4 세로)|9:16  color=<색 이름>  type=calm|std|bold  density=1~4
             visual=flat|iso|type…(비주얼 소재, A안만)  concept=report|magazine|stage|tile(보고형 등, A안만)  lang=lg-edit 등(A안만, lg-journey도 가능)  style=<스타일 이름>(A안만)
  --photos     사용자가 사진을 주었다(비주얼 소재에 실사 사진을 앞에)
  --no-memory  최근 기록(~/.ptp-deck/recent.json)을 읽지도 쓰지도 않는다
"""
import json, math, pathlib, random, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
THEMES = ROOT / 'assets' / 'styles' / 'themes.json'
CONCEPTS = json.loads((ROOT / 'assets' / 'concepts.json').read_text(encoding='utf-8'))['concepts']
L2C = {l: k for k, c in CONCEPTS.items() for l in c['langs']}  # 언어 → 컨셉(여정형은 컨셉 밖)
VISUALS = json.loads((ROOT / 'assets' / 'visuals.json').read_text(encoding='utf-8'))['visuals']
LAND_ONLY = set(re.findall(r'<template data-id="([^"]+)"[^>]*data-orient="landscape"', (ROOT / 'assets' / 'layouts' / 'bank.html').read_text(encoding='utf-8')))  # 가로에서만 쓰는 배치
CURATION = ROOT / 'assets' / 'styles' / 'curation.tsv'
MEM = pathlib.Path.home() / '.ptp-deck' / 'recent.json'
TAIL = "'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif"
PRE = "'Pretendard Variable',Pretendard,"
PRE_LINK = '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">'
GL = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s&display=swap">'

TYPES = {'policy': '정책·의사결정·예산·심사', 'report': '성과·중간보고·정례회의', 'edu': '교육·워크숍·안내',
         'event': '행사 안내·홍보·모집', 'pitch': '기획·제안·협력', 'visit': '현장방문·점검', 'intro': '사업 소개·대외 설명'}
AUD = {'exec': '임원·심사위원', 'public': '일반·참여자', 'expert': '기업·전문가', 'staff': '내부 직원', 'students': '교육생'}

# 언어: 이름, 바탕 갈래, 배치 갈래(같으면 한 시안에 둘 두지 않음), 대표 기술, 유형별 맞음(0~3)
LANGS = {
 'lg-policy':  ('공공 정책형', 'light', 'band', '원 그림 튀어나오기 · 띠 닦아내기', dict(policy=3, report=2, edu=1, event=1, pitch=2, visit=3, intro=2)),
 'lg-edit':    ('에디토리얼', 'light', 'type', '글줄 가림막 상승 · SVG 윤곽 그리기', dict(policy=1.5, report=1, edu=3, event=2, pitch=3, visit=1, intro=2.5)),
 'lg-cine':    ('시네마틱 다크', 'dark', 'stage', 'CSS 3D 원근 무대 · 초점 맞추기', dict(policy=.5, report=.5, edu=1.5, event=3, pitch=2, visit=.3, intro=2)),
 'lg-bento':   ('벤토 카드', 'gray', 'tile', 'Grid 재배치(FLIP) · 컨테이너 쿼리', dict(policy=1, report=1.5, edu=3, event=2, pitch=1.5, visit=1.5, intro=2.5)),
 'lg-dash':    ('대시보드', 'gray', 'metric', '막대 차오르기 · 게이지 · 숫자 올라가기', dict(policy=2, report=3, edu=.8, event=.8, pitch=1.5, visit=2, intro=1)),
 'lg-swiss':   ('스위스 타이포', 'light', 'type', '선 그리기 · 극단적 크기 대비', dict(policy=2.5, report=2, edu=1, event=1.5, pitch=2, visit=1, intro=1.5)),
 'lg-journey': ('여정형', 'light', 'path', '쪽 사이 개체 이어 변하기 · 마디 키우기', dict(policy=1.5, report=1.5, edu=2.5, event=2, pitch=2, visit=1, intro=2)),
}
SHAPE_FIT = {'numbers': {'lg-dash': 1.5, 'lg-edit': .8, 'lg-swiss': .5, 'lg-cine': .3},
             'process': {'lg-journey': 2, 'lg-policy': .8, 'lg-bento': .3},
             'items':   {'lg-bento': 1.5, 'lg-policy': .5, 'lg-dash': .3},
             'story':   {'lg-cine': 1, 'lg-edit': 1, 'lg-swiss': .5}}
AUD_FIT = {'exec': {'lg-swiss': 1, 'lg-policy': .8, 'lg-dash': .8, 'lg-cine': -.3},
           'public': {'lg-cine': .8, 'lg-bento': .8, 'lg-journey': .6},
           'expert': {'lg-dash': .6, 'lg-edit': .6, 'lg-swiss': .4},
           'staff': {'lg-dash': .6, 'lg-policy': .6, 'lg-bento': .4},
           'students': {'lg-bento': 1, 'lg-journey': .8, 'lg-edit': .4}}

# 색: 이름, 계열, 값(--blue --pale --sky --sky-soft --line-card --accent --accent-ink), 포인트 이름, 주제 낱말, 잘 맞는 언어
PALETTES = [
 ('포항TP 파랑', 'blue', ('#005BAC', '#edf4fb', '#eaf2fa', '#edf5fe', '#c9d9e9', '#F5821E', '#B85A06'), '주황', '', ('lg-policy', 'lg-dash')),
 ('CI 짙은 파랑', 'blue', ('#0D4D96', '#ecf2f9', '#e7eef7', '#eef3fa', '#c5d3e6', '#F5821E', '#B85A06'), '주황', '공식|선포|협약식|기념', ('lg-policy', 'lg-cine')),
 ('청록', 'green', ('#00737A', '#e8f4f4', '#e3f1f1', '#ebf6f6', '#bfdcdc', '#F5821E', '#B85A06'), '주황', '산업|에너지|해양|수소|제조|소재', ('lg-policy', 'lg-journey')),
 ('남색', 'blue', ('#243B6B', '#eceff6', '#e8ebf3', '#eef0f7', '#c7cee0', '#D4A017', '#8A6A00'), '골드', '정책|예산|심사|평가|결정', ('lg-cine', 'lg-swiss')),
 ('숲 초록', 'green', ('#2E7D4F', '#f0f6f3', '#edf4f0', '#f2f7f4', '#d5e5dc', '#E8A33D', '#94600A'), '앰버', '환경|농업|바이오|탄소|기후|친환경', ('lg-journey', 'lg-bento')),
 ('보라', 'purple', ('#5B3FA0', '#f4f2f8', '#f1eff7', '#f5f3f9', '#ded9ec', '#1FB5A2', '#0B7A6C'), '민트', '교육|문화|행사|창업|축제|청년', ('lg-edit', 'lg-bento')),
 ('차콜', 'neutral', ('#3B4452', '#f1f2f3', '#eeeff0', '#f3f4f5', '#d8dadc', '#3FA9F5', '#0B6FB8'), '하늘', '심사|격식|사진|보고', ('lg-cine', 'lg-bento', 'lg-swiss')),
]
VARS = ('blue', 'pale', 'sky', 'sky-soft', 'line-card', 'accent', 'accent-ink')

# 타이포그래피: 강도, 설명, 제목 글꼴, 본문 글꼴, 필요한 글꼴 링크, 어울리는 언어(없으면 모두)
TYPOS = [
 ('std', '표준 · 프리텐다드', PRE, PRE, [PRE_LINK], None),
 ('std', '표준 · 페이퍼로지 제목 + 프리텐다드', 'Paperlogy,', PRE, [PRE_LINK], None),
 ('std', '표준 · SUIT', "'SUIT Variable',", "'SUIT Variable',", [], ('lg-dash', 'lg-bento', 'lg-policy', 'lg-journey')),
 ('std', '표준 · IBM Plex', "'IBM Plex Sans KR',", "'IBM Plex Sans KR',", [GL % 'IBM+Plex+Sans+KR:wght@400;600;700'], ('lg-dash', 'lg-swiss', 'lg-bento')),
 ('bold', '적극 · G마켓 산스 제목 + 프리텐다드', 'GmarketSans,', PRE, [PRE_LINK], ('lg-cine', 'lg-bento', 'lg-journey', 'lg-edit', 'lg-policy')),
 ('bold', '적극 · 페이퍼로지 제목 + 프리텐다드', 'Paperlogy,', PRE, [PRE_LINK], None),
 ('calm', '절제 · 명조 제목 + 프리텐다드', "'Noto Serif KR','Batang','바탕',serif,", PRE, [PRE_LINK, GL % 'Noto+Serif+KR:wght@700;900'], ('lg-edit', 'lg-swiss', 'lg-policy')),
 ('calm', '절제 · 프리텐다드', PRE, PRE, [PRE_LINK], None),
]
TYPO_FIT = {'lg-cine': 'bold', 'lg-edit': 'bold', 'lg-swiss': 'bold', 'lg-policy': 'std', 'lg-dash': 'std', 'lg-bento': 'std', 'lg-journey': 'std'}
DENS = {1: '발표형', 2: '표준', 3: '상세', 4: '배포·보고서형'}
RATIO = {'a4': ('A4 가로', '297mm', '210mm'), '16:9': ('16:9', '338mm', '190mm'), '4:3': ('4:3', '280mm', '210mm'),
         'a4p': ('A4 세로', '210mm', '297mm'), '9:16': ('9:16 세로', '190mm', '338mm')}
PORTRAIT = ('a4p', '9:16')
# getdesign 스타일 성격 ↔ 발표
MOOD_FIT = {'policy': {'격식': 1.5, '미니멀': 1, '편집': .5}, 'report': {'기술': 1, '미니멀': 1, '격식': .8},
            'edu': {'친근': 1.5, '편집': 1, '복고': .5}, 'event': {'강렬': 1.5, '친근': 1, '복고': .8},
            'pitch': {'편집': 1.2, '강렬': 1, '미니멀': 1, '기술': .6}, 'visit': {'격식': 1, '미니멀': .8, '기술': .6},
            'intro': {'친근': 1, '편집': 1, '기술': .8, '강렬': .6}}
MOOD_AUD = {'exec': {'격식': 1, '미니멀': .8, '강렬': -.5}, 'public': {'친근': 1, '강렬': .6}, 'expert': {'기술': 1, '편집': .4},
            'staff': {'미니멀': .5, '기술': .5}, 'students': {'친근': 1, '강렬': .5}}


def rgb(h):
    h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h[:6]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hue_bucket(h):
    r, g, b = [v / 255 for v in rgb(h)]; mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < .12: return 'neutral'
    d = mx - mn
    hh = ((g - b) / d) % 6 if mx == r else ((b - r) / d + 2 if mx == g else (r - g) / d + 4)
    return ('red', 'yellow', 'green', 'cyan', 'blue', 'purple')[int(hh) % 6]


# ---------- 자료 읽기 ----------
TYPE_WORDS = [('event', r'모집|공고|신청|설명회|행사|축제|발표회|홍보|박람회|참가'), ('report', r'성과|실적|중간\s?보고|결과\s?보고|달성|정례'),
              ('edu', r'교육|워크숍|강의|사용법|설치|안내서|매뉴얼|실습'), ('policy', r'정책|예산|의사\s?결정|심사|승인|개선안|대안'),
              ('pitch', r'제안|공모|기획|협력|투자|컨소시엄'), ('visit', r'현장\s?방문|점검|실사|방문'), ('intro', r'소개|개요|비전')]
AUD_WORDS = [('exec', r'심사위원|평가위원|임원|이사회|원장|의원'), ('students', r'교육생|학생|수강생|청년'),
             ('public', r'주민|시민|참여자|일반|참가자'), ('expert', r'기업|전문가|연구자|대표'), ('staff', r'직원|내부|부서|팀')]


def read_material(p):
    t = pathlib.Path(p).read_text(encoding='utf-8', errors='ignore')
    t = re.sub(r'<(script|style)\b.*?</\1>', ' ', t, flags=re.S); t = re.sub(r'<[^>]+>', ' ', t)
    n = max(len(t), 1)
    nums = len(re.findall(r'\d[\d,.]*\s?(?:%|억|만|천|원|명|개사|건|점|배|시간|회)', t))
    steps = len(re.findall(r'단계|절차|→|①|②|③|일정|로드맵|\d{1,2}\s?월\s?\d{0,2}', t))
    items = len(re.findall(r'^\s*(?:[-*•·]|\d+[.)])\s', t, re.M)) + len(re.findall(r'^\s*\|', t, re.M))
    per = lambda x: x * 1000 / n
    shape = {'numbers': per(nums) / 6, 'process': per(steps) / 5, 'items': per(items) / 8, 'story': .6}
    hits = lambda pats, txt: max(pats, key=lambda kv: len(re.findall(kv[1], txt)))
    ty = hits(TYPE_WORDS, t)
    # 청중은 '대상·청중·보고·발표'를 말하는 줄에서 먼저 찾는다(본문에 '기업'이 많다고 청중이 기업은 아니다)
    head = '\n'.join(l for l in t.splitlines() if re.search(r'대상|청중|보고\s*:|보고회|발표회|참석', l))
    au = hits(AUD_WORDS, head) if head and re.search('|'.join(p for _, p in AUD_WORDS), head) else hits(AUD_WORDS, t)
    return {'text': t, 'shape': {k: round(min(v, 2.0), 2) for k, v in shape.items()},
            'type': ty[0] if re.search(ty[1], t) else None, 'audience': au[0] if re.search(au[1], t) else None}


# ---------- 기억 ----------
def recent(use):
    if not use: return []
    try: return json.loads(MEM.read_text(encoding='utf-8'))[-6:]
    except Exception: return []


def remember(use, picks):
    if not use: return
    try:
        MEM.parent.mkdir(parents=True, exist_ok=True)
        old = recent(True); old.append({'t': int(time.time()), 'picks': picks})
        MEM.write_text(json.dumps(old[-6:], ensure_ascii=False), encoding='utf-8')
    except Exception: pass


def penalty(key, hist):
    """최근 기록에 있을수록 덜 뽑는다(바로 전 0.35배, 그 전 0.6배 …)."""
    f = 1.0
    for i, run in enumerate(reversed(hist)):
        if key in run.get('picks', []): f *= (.35 if i == 0 else .6 if i < 3 else .85)
    return f


def draw(rng, cands, weight, k=1):
    """가중 무작위로 k개(겹치지 않게)."""
    out, pool = [], list(cands)
    for _ in range(min(k, len(pool))):
        ws = [max(weight(c), 1e-6) for c in pool]
        x = rng.random() * sum(ws)
        for c, w in zip(pool, ws):
            x -= w
            if x <= 0: break
        out.append(c); pool.remove(c)
    return out


# ---------- 뽑기 ----------
def lang_score(code, ty, au, shape):
    s = LANGS[code][4].get(ty, 1.5)
    for k, v in shape.items(): s += SHAPE_FIT.get(k, {}).get(code, 0) * v
    s += AUD_FIT.get(au, {}).get(code, 0)
    return s


def pick_langs(rng, n, ty, au, shape, hist, fixed, fixed_concept=None):
    """컨셉을 서로 다르게 n개 고르고, 컨셉마다 그 안의 언어 하나를 고른다(A안은 고정값을 따른다)."""
    sc = lambda c: math.exp(lang_score(c, ty, au, shape) / .9) * penalty(c, hist)
    cw = lambda k: max(sc(l) for l in CONCEPTS[k]['langs']) * penalty(k, hist)
    if fixed_concept:
        fc = next((k for k, c in CONCEPTS.items() if fixed_concept in (k, c['name'])), None)
        if not fc: sys.exit('없는 컨셉: %s (%s)' % (fixed_concept, ', '.join('%s=%s' % (k, c['name']) for k, c in CONCEPTS.items())))
    for _ in range(400):
        if fixed: first = [fixed]
        elif fixed_concept: first = draw(rng, list(CONCEPTS[fc]['langs']), sc)
        else: first = draw(rng, list(CONCEPTS[draw(rng, list(CONCEPTS), cw)[0]]['langs']), sc)
        used = {L2C.get(first[0], first[0])}
        ks = draw(rng, [k for k in CONCEPTS if k not in used], cw, n - 1)
        L = first + [draw(rng, list(CONCEPTS[k]['langs']), sc)[0] for k in ks]
        if len({LANGS[c][1] for c in L}) >= 2: return L
    return L


def pick_palettes(rng, langs, text, hist, fixed):
    if fixed:
        p = next((x for x in PALETTES if x[0].replace(' ', '') == fixed.replace(' ', '')), None)
        if not p: sys.exit('없는 색 이름입니다: %s (%s)' % (fixed, ', '.join(x[0] for x in PALETTES)))
        return [p] * len(langs)
    official = re.search(r'공식|선포|협약식|기념식', text or '')
    for _ in range(400):
        out = []
        for L in langs:
            def w(p):
                s = 1.0
                if p[4] and re.search(p[4], text or ''): s += 1.5
                if L in p[5]: s += 1.0
                if p[0] == 'CI 짙은 파랑' and not official: s *= .4
                if p[0] == '포항TP 파랑' and official: s *= .4
                return s * penalty(p[0], hist)
            out += draw(rng, [p for p in PALETTES if p not in out], w)
        if len({p[1] for p in out}) == len(out) and len({p[3] for p in out}) == len(out): return out
    return out


def pick_styles(rng, langs, ty, au, hist, fixed):
    T = {t['slug']: t for t in json.loads(THEMES.read_text(encoding='utf-8'))['themes']}
    mood = {}
    for line in CURATION.read_text(encoding='utf-8').splitlines()[1:]:
        c = line.split('\t')
        if len(c) > 2 and c[0] in T: mood[c[0]] = c[2]
    def w(slug, L):
        t = T[slug]; m = mood.get(slug, '')
        s = 1 + MOOD_FIT.get(ty, {}).get(m, 0) + MOOD_AUD.get(au, {}).get(m, 0)
        dark = t['attrs'].get('data-cover') == 'dark'
        if L == 'lg-cine' and dark: s += 1
        if L in ('lg-edit', 'lg-swiss') and m in ('편집', '미니멀', '격식'): s += .8
        if L in ('lg-bento', 'lg-journey') and m in ('친근', '기술'): s += .6
        if L == 'lg-dash' and m in ('기술', '미니멀'): s += .8
        return max(s, .1) * penalty(slug, hist)
    for _ in range(400):
        out = [fixed] if fixed else []
        for L in langs[len(out):]:
            out += draw(rng, [s for s in T if s not in out], lambda s: w(s, L))
        hues = [hue_bucket(T[s]['vars']['blue']) for s in out]; moods = [mood.get(s) for s in out]
        if len(set(hues)) == len(out) and len(set(moods)) == len(out): break
    return [(s, mood.get(s, ''), T[s]) for s in out]


def pick_typos(rng, langs, hist, fixed):
    for _ in range(400):
        out = []
        for L in langs:
            want = fixed or TYPO_FIT[L]
            def w(t):
                if t in out or (t[5] and L not in t[5]): return 0
                s = 3 if t[0] == want else (0 if fixed else .7)
                return s * penalty(t[1], hist)
            c = [t for t in TYPOS if w(t) > 0]
            out += draw(rng, c, w) if c else [TYPOS[0]]
        if fixed or len({t[0] for t in out}) >= min(2, len(out)): return out
    return out


def pick_visuals(rng, langs, ty, hist, fixed, photos):
    """안마다 비주얼 소재(표지·반쪽 그림의 주인공 그림)를 서로 다르게 고른다. 코드 소재와 그림 소재가 섞이게."""
    out = []
    for k, L in enumerate(langs):
        if k == 0 and fixed:
            fv = next((i for i, v in VISUALS.items() if fixed in (i, v['name'])), None) or sys.exit('없는 비주얼 소재: %s (%s)' % (fixed, ', '.join(VISUALS)))
            out.append(fv); continue
        c = L2C.get(L)
        def w(i):
            v = VISUALS[i]
            s = v['fit'].get(c, 1.5) + .8 * v.get('types', {}).get(ty, 0) - (2 if i == 'photo' and not photos else 0)
            return math.exp(s / 1.1) * penalty(i, hist)
        img = sum(VISUALS[o]['kind'] == 'image' for o in out)
        cands = [i for i in VISUALS if i not in out and not (img >= len(langs) - 1 and VISUALS[i]['kind'] == 'image')
                 and not ({i} | set(out)) >= {'char2d', 'char3d'}]  # 적어도 한 안은 코드 소재(바로 그려 보임), 캐릭터 2D·3D는 함께 두지 않음
        out.append(draw(rng, cands, w)[0])
    return out


def pick_dens(rng, langs, ty, au, fixed):
    if fixed: return [int(fixed)] * len(langs)
    base = {'event': 1, 'pitch': 1, 'report': 2, 'policy': 2, 'visit': 2, 'edu': 2, 'intro': 2}.get(ty, 2)
    if au in ('staff', 'exec') and ty in ('report', 'policy'): base = 3
    lean = {'lg-cine': 1, 'lg-swiss': 1, 'lg-dash': 3, 'lg-policy': 3}
    out = [base]
    for L in langs[1:]:
        c = [d for d in (1, 2, 3, 4) if d not in out] or [1, 2, 3, 4]
        out += draw(rng, c, lambda d: 2 if d == lean.get(L) else 1)
    return out


def pick_ratio(rng, n, fixed):
    if fixed: return [fixed] * n
    r = ['a4'] + draw(rng, ['16:9', 'a4', '4:3'], lambda x: {'16:9': 2, 'a4': 1.2, '4:3': .4}[x], n - 1)
    if '16:9' not in r and n > 1: r[1] = '16:9'
    return r


def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if '-h' in a or '--help' in a: print(__doc__); return
    opt, fix = {}, {}
    i = 0
    while i < len(a):
        k = a[i]
        if k in ('--styles', '--json', '--no-memory', '--photos'): opt[k] = True; i += 1; continue
        if k == '--fix': kk, _, vv = a[i + 1].partition('='); fix[kk.strip()] = vv.strip(); i += 2; continue
        opt[k] = a[i + 1] if i + 1 < len(a) else ''; i += 2
    mat = read_material(opt['--from']) if opt.get('--from') else {'text': '', 'shape': {}, 'type': None, 'audience': None}
    ty = opt.get('--type') or mat['type'] or 'intro'; au = opt.get('--audience') or mat['audience'] or 'public'
    if ty not in TYPES: sys.exit('--type은 %s 가운데 하나' % ', '.join(TYPES))
    if au not in AUD: sys.exit('--audience는 %s 가운데 하나' % ', '.join(AUD))
    n = max(2, min(4, int(opt.get('--n', 3))))
    seed = int(opt['--seed']) if opt.get('--seed') else random.SystemRandom().randrange(10 ** 6)
    rng = random.Random(seed); use_mem = '--no-memory' not in opt; hist = recent(use_mem)
    if fix.get('lang') and fix['lang'] not in LANGS: sys.exit('없는 언어: %s (%s)' % (fix['lang'], ', '.join(LANGS)))
    ratio_fix = {'a4': 'a4', 'A4': 'a4', '16:9': '16:9', '4:3': '4:3', 'a4p': 'a4p', 'A4p': 'a4p', 'a4-portrait': 'a4p', '9:16': '9:16'}.get(fix.get('ratio', ''), None)
    langs = pick_langs(rng, n, ty, au, mat['shape'], hist, fix.get('lang'), fix.get('concept'))
    styles = pick_styles(rng, langs, ty, au, hist, fix.get('style')) if '--styles' in opt or fix.get('style') else None
    pals = None if styles else pick_palettes(rng, langs, mat['text'], hist, fix.get('color'))
    typos = None if styles else pick_typos(rng, langs, hist, {'calm': 'calm', 'std': 'std', 'bold': 'bold'}.get(fix.get('type', '')))
    dens = pick_dens(rng, langs, ty, au, fix.get('density')); ratios = pick_ratio(rng, n, ratio_fix)
    vis = pick_visuals(rng, langs, ty, hist, fix.get('visual'), '--photos' in opt)
    out, used = [], []
    for k in range(n):
        L = langs[k]; nm, bg, _, tech, _ = LANGS[L]; rn, sw, sh = RATIO[ratios[k]]
        ck = L2C.get(L); c = CONCEPTS.get(ck, {'name': '여정형(예전 언어)', 'frames': ['', 'ly-cap', 'ly-side'], 'layouts': ['journey-route', 'chevron', 'side-steps', 'cap-timeline']})
        port = ratios[k] in PORTRAIT
        v = {'안': 'ABCD'[k], 'concept': ck or 'journey', 'concept_ko': c['name'], 'frames': c['frames'][:4], 'layouts': [x for x in c['layouts'] if not (port and x in LAND_ONLY)][:6], 'visual': vis[k], 'visual_ko': VISUALS[vis[k]]['name'], 'visual_kind': VISUALS[vis[k]]['kind'], 'lang': L, 'lang_ko': nm, 'bg': {'light': '밝음', 'dark': '어두움', 'gray': '회색 판'}[bg], 'tech': tech,
             'ratio': rn, 'density': dens[k], 'density_ko': DENS[dens[k]], 'orient': 'portrait' if ratios[k] in PORTRAIT else 'landscape'}
        ori = 'data-orient="portrait" ' if ratios[k] in PORTRAIT else ''
        used += [L, ck or 'journey', vis[k]]
        if styles:
            slug, mood, t = styles[k]
            tf = {'calm': 'calm', 'bold': 'bold'}.get(fix.get('type', ''))
            v.update(style=slug, mood=mood, color='%s 스타일 참고(%s)' % (slug, mood), typo='스타일 글꼴' + (' · data-type="%s"' % tf if tf else ''),
                     data_type=tf,
                     cmd='python scripts/deck_style.py variant %s' % slug, size='--sw:%s;--sh:%s' % (sw, sh))
            used += [slug]
        else:
            p, ty_ = pals[k], typos[k]
            css = ';'.join('--%s:%s' % (n_, c) for n_, c in zip(VARS, p[2]))
            fonts = "--font:%s%s;--font-head:%s%s" % (ty_[3], TAIL, ty_[2], TAIL)
            attr = ori + ('data-type="%s" ' % ty_[0] if ty_[0] != 'std' else '') + 'data-density="%d" ' % dens[k] + 'style="--sw:%s;--sh:%s;%s;%s"' % (sw, sh, css, fonts.replace('"', "'"))
            v.update(color='%s + %s' % (p[0], p[3]), typo=ty_[1], attrs=attr, links=sorted(set(ty_[4])))
            used += [p[0], ty_[1]]
        out.append(v)
    remember(use_mem, used)
    res = {'seed': seed, 'type': ty, 'type_ko': TYPES[ty], 'audience': au, 'audience_ko': AUD[au], 'shape': mat['shape'], 'variants': out}
    if '--json' in opt: print(json.dumps(res, ensure_ascii=False, indent=1)); return
    print('발표 유형: %s · 청중: %s%s · 뽑기 번호 %d (같은 결과는 --seed %d)' % (TYPES[ty], AUD[au],
          (' · 자료 모양 ' + ', '.join('%s %.1f' % kv for kv in mat['shape'].items())) if mat['shape'] else '', seed, seed))
    for v in out:
        print('\n%s안 · %s — %s(%s) · %s 바탕 · %s' % (v['안'], v['concept_ko'], v['lang_ko'], v['lang'], v['bg'], v['tech']))
        print('  뼈대: %s · 배치 추천: %s' % (' · '.join(f or '제목 위' for f in v['frames']), ' · '.join(v['layouts'])))
        print('  비주얼 소재: %s(%s) — %s' % (v['visual_ko'], v['visual'], '코드로 그림: deck_visual.py svg ' + v['visual'] if v['visual_kind'] == 'code' else ('사용자 사진(없으면 Gemini 분위기 사진)' if v['visual'] == 'photo' else 'Gemini(ptp-image)') + ': deck_visual.py prompt ' + v['visual']))
        print('  색: %s · 타이포: %s · 밀도 %d(%s) · %s' % (v['color'], v['typo'], v['density'], v['density_ko'], v['ratio']))
        if 'attrs' in v: print('  section.variant: %s' % v['attrs'])
        if v.get('links'): print('  글꼴 링크: %s' % ' '.join(v['links']))
        if 'cmd' in v: print('  속성: %s (크기는 %s로 바꾼다%s) · data-density="%d"%s' % (v['cmd'], v['size'], ', data-orient="portrait"를 더한다' if v['orient'] == 'portrait' else '', v['density'], ' · data-type="%s"' % v['data_type'] if v.get('data_type') else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
