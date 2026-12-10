"""효과 미리보기: 고른 시안(또는 덱)의 실제 쪽으로 쪽 전환·등장 연출·배경 효과를 나란히 움직여 보여 준다.

  python deck_effects.py <시안.html> --pick A [-o 효과.html]   시안 파일이면 고른 안(A~D)의 쪽을 쓴다
  python deck_effects.py <덱.html> [-o 효과.html]               덱이면 첫 표지와 내용 쪽 두 장을 쓴다

카드마다 번호(T1~T6 쪽 전환, E1~E4 등장 연출, B0~B11 배경 효과)가 붙는다. 사용자는 번호로 고르고,
고른 값은 SKILL.md "발표 효과"의 "효과 미리보기 번호 → 덱 속성" 표대로 덱에 넣는다.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / 'assets'
sys.dont_write_bytecode = True  # 스킬 폴더에 __pycache__를 남기지 않는다(배포 점검)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import deck_build  # noqa: E402

TRANS = [('T1', 'none', '바로 바뀜', '전환 없음. 표·수치가 많은 보고'), ('T2', 'fade', '서서히 나타남', '덱 기본값. 어디에나 무난'),
         ('T3', 'slide', '옆으로 밀며 나타남', '진행 방향이 보이는 이야기형'), ('T4', 'zoom', '살짝 다가옴', '정점·핵심 메시지 쪽'),
         ('T5', 'up', '아래에서 올라옴', '단계·순서가 있는 흐름'), ('T6', 'wipe', '닦아내듯 바뀜', '섹션이 바뀌는 간지')]
ANIM = {'none': '', 'fade': 'tpFade .3s ease-out both', 'slide': 'tpNext .34s cubic-bezier(.2,.7,.2,1) both',
        'zoom': 'tpZoom .45s cubic-bezier(.16,1,.3,1) both', 'up': 'tpUp .45s cubic-bezier(.16,1,.3,1) both',
        'wipe': 'tpWipe .55s cubic-bezier(.65,0,.35,1) both'}
ENTER = [('E1', 'none', '등장 연출 없음', '쪽이 통째로 나타남. 인쇄 배포용'),
         ('E2', 'enter', '자동 연출', '제목과 덩어리가 차례로 미끄러져 나옴(data-fx="enter bars")'),
         ('E3', 'step', '클릭마다 순차 등장 + 숫자 올라가기', '발표자가 누를 때마다 하나씩(data-step·data-count)'),
         ('E4', 'mo', '디자인 언어 연출', '언어의 대표 기술(글줄 가림막·선 그리기·튀어나오기 등, data-mo)')]
LOOPS = [('B1', 'constellation', '연결망'), ('B2', 'starfield', '별 비행'), ('B3', 'waves', '물결선'), ('B4', 'orbits', '궤도'),
         ('B5', 'dust', '빛 먼지'), ('B6', 'grid', '원근 격자'), ('B7', 'flow', '데이터 흐름'), ('B8', 'ripple', '파문'),
         ('B9', 'aurora', '오로라'), ('B10', 'rain', '코드 비'), ('B11', 'bokeh', '빛망울')]

CSS = r'''
.fx-sec{max-width:1500px;margin:26px auto 10px;font-size:15pt;font-family:inherit}.fx-sec small{font-size:11pt;color:var(--muted);font-weight:400;margin-left:10px}
.fx-grid{max-width:1500px;margin:0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.fx-grid.portrait{grid-template-columns:repeat(4,1fr)}
.fx-grid .variant{margin:0;padding:12px 12px 14px}.fx-grid .variant-head{margin-bottom:8px;gap:8px}.fx-grid .variant-head b{font-size:13pt}.fx-grid .variant-head span{font-size:10.5pt}
.fx-grid .variant-sheets{grid-template-columns:1fr}
.fx-stage{position:relative}.fx-stage>.sheet-wrap+.sheet-wrap{position:absolute;left:0;top:0}.fx-stage>.sheet-wrap{z-index:1}.fx-stage>.sheet-wrap.top{z-index:2}
@media(max-width:1100px){.fx-grid,.fx-grid.portrait{grid-template-columns:1fr 1fr}}
'''
JS = r'''
(()=>{const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.fx-stage').forEach(st=>{const w=[...st.children],an=st.dataset.anim;let i=0;
 const swap=()=>{const nx=w[(i+1)%w.length];w.forEach(x=>x.classList.remove('top'));nx.classList.add('top');nx.style.animation='none';void nx.offsetWidth;nx.style.animation=RM?'':an;i=(i+1)%w.length};
 w[0].classList.add('top');if(!RM)setInterval(swap,2600)});
function enter(v){const s=v.querySelector('.sheet');if(!s)return;const k=v.dataset.enter;
 const blocks=[s.querySelector('h1,h2'),...(s.querySelector('main')?.children||[])].filter(Boolean);
 blocks.forEach(b=>{b.style.animation='none';b.style.opacity=''});void s.offsetWidth;if(RM)return;
 if(k==='enter')blocks.forEach((b,j)=>{b.style.animation='slideIn .65s cubic-bezier(.16,1,.3,1) both';b.style.animationDelay=(j*90)+'ms'});
 if(k==='step'){blocks.slice(1).forEach((b,j)=>{b.style.opacity='0';setTimeout(()=>{b.style.opacity='';b.style.animation='aUp .5s cubic-bezier(.16,1,.3,1) both'},500+j*700)});
  s.querySelectorAll('main strong,main b').forEach(e=>{const t=[...e.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(!t)return;const m=t.textContent.match(/^(\s*)([\d,]+(?:\.\d+)?)(.*)$/s);if(!m)return;
   const end=parseFloat(m[2].replace(/,/g,'')),dec=(m[2].split('.')[1]||'').length,t0=performance.now()+300;const f=now=>{const p=Math.min(1,Math.max(0,(now-t0)/900)),x=end*(1-Math.pow(1-p,3));t.textContent=m[1]+x.toFixed(dec).replace(/\B(?=(\d{3})+(?!\d))/g,m[2].includes(',')?',':'')+m[3];if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)})}}
document.querySelectorAll('.variant[data-enter]').forEach(v=>{if(v.dataset.enter!=='mo'&&v.dataset.enter!=='none'){const h=v.querySelector('.variant-head'),btn=document.createElement('button');btn.type='button';btn.className='play';btn.textContent='▶ 다시 보기';h.appendChild(btn)}setTimeout(()=>enter(v),400)});
document.addEventListener('click',e=>{const b=e.target.closest('.variant .play');if(b){const v=b.closest('.variant[data-enter]');if(v&&v.dataset.enter!=='mo')enter(v)}},true);
})();
'''


def wraps(h):
    """sheet-wrap 블록들을 문서 순서대로 잘라 낸다(안쪽 div 짝 맞추기)."""
    out, i = [], 0
    while True:
        i = h.find('<div class="sheet-wrap', i)
        if i < 0: return out
        d, j = 0, i
        for m in re.finditer(r'<div\b|</div>', h[i:]):
            d += 1 if m.group() != '</div>' else -1
            if d == 0: j = i + m.end(); break
        out.append(h[i:j]); i = j


def source(h, pick):
    """(안 속성 문자열, 표지, 내용 쪽 둘)."""
    if re.search(r'<body[^>]*class="[^"]*\bcompare\b', h):
        secs = list(re.finditer(r'<section class="variant"([^>]*)>', h))
        if not secs: sys.exit('시안 파일에 section.variant가 없습니다')
        k = 'ABCD'.index(pick.upper()) if pick else 0
        if k >= len(secs): sys.exit('%s안이 없습니다(안 %d개)' % (pick, len(secs)))
        end = secs[k + 1].start() if k + 1 < len(secs) else len(h)
        attrs, ws = secs[k].group(1), wraps(h[secs[k].end():end])
    else:
        dk = re.search(r'<div id="deck"([^>]*)>', h); body = re.search(r'<body([^>]*)>', h)
        keep = ' '.join(re.findall(r'\bdata-(?:type|gd|cover|card|table)="[^"]*"', body.group(1) if body else ''))
        attrs = (dk.group(1) if dk else '') + ' ' + keep
        ws = wraps(h)
    if len(ws) < 2: sys.exit('쪽이 두 장 이상 필요합니다')
    cov = next((w for w in ws if re.search(r'class="sheet[^"]*\b(cover|[a-z]{2}-cover)\b', w)), ws[0])
    body = [w for w in ws if w is not cov and not re.search(r'class="sheet[^"]*\b(thanks|divider|agenda-page)\b', w)][:2] or [ws[1]]
    return attrs, cov, body


def strip_mo(w): return re.sub(r'\sdata-mo="[^"]*"', '', w)
def ids(w, tag): return re.sub(r'\sid="([^"]+)"', lambda m: ' id="%s-%s"' % (m.group(1), tag), w)
def with_attr(w, attr): return re.sub(r'(<section class="sheet[^"]*")', r'\1 ' + attr, w, count=1)


def card(attrs, code, name, desc, inner, extra=''):
    return ('<section class="variant"%s%s><div class="variant-head"><b>%s · %s</b><span>%s</span></div>'
            '<div class="variant-sheets">%s</div></section>' % (attrs, extra, code, name, desc, inner))


def build(src, pick=None, out=None):
    h = pathlib.Path(src).read_text(encoding='utf-8')
    attrs, cov, body = source(h, pick)
    attrs = re.sub(r'\sclass="[^"]*"', '', attrs)
    portrait = 'data-orient="portrait"' in attrs
    title = re.search(r'<title>([^<]*)', h); title = (title.group(1) if title else '자료').split(' — ')[0]
    head = h[:h.index('</head>')]
    head = re.sub(r'<title>[^<]*</title>', '<title>%s — 효과 고르기</title>' % title, head)
    add = ''
    if 'body.compare' not in head: add += deck_build.md_block('시안 CSS:', 'css')
    if 'bg-loop' not in head: add += deck_build.rd('extras/bg-loop.css')
    if 'moRise' not in head: add += deck_build.rd('extras/motion-kit.css')
    head += '<style>%s\n%s</style>\n' % (add, CSS)
    g = ' portrait' if portrait else ''
    page = body[0]; nxt = body[1] if len(body) > 1 else cov
    has_mo = 'data-mo=' in page
    parts = ['<header class="cmp-top"><h1>%s — 효과 고르기</h1><p>고른 시안의 실제 쪽으로 움직임을 보여 줍니다. 카드의 번호(T·E·B)로 골라 주세요. 쪽을 누르면 크게 보입니다(Esc로 닫기). 인쇄·PDF에는 움직임이 없고 마지막 모습만 남습니다.</p></header>' % title]
    parts.append('<h2 class="fx-sec">1. 쪽 전환<small>발표 중 쪽이 바뀔 때(2.6초마다 되풀이)</small></h2><div class="fx-grid%s">' % g)
    for code, k, name, desc in TRANS:
        st = '<div class="fx-stage" data-anim="%s">%s%s</div>' % (ANIM[k], ids(strip_mo(cov), code + 'a'), ids(strip_mo(nxt), code + 'b'))
        parts.append(card(attrs, code, name, '%s · %s' % (k, desc), st))
    parts.append('</div><h2 class="fx-sec">2. 등장 연출<small>쪽이 나타날 때 내용이 나오는 방식(‘연출 미리보기’로 다시 보기)</small></h2><div class="fx-grid%s">' % g)
    for code, k, name, desc in ENTER:
        if k == 'mo' and not has_mo: continue
        w = page if k == 'mo' else strip_mo(page)
        parts.append(card(attrs, code, name, desc, ids(w, code), ' data-enter="%s"' % k))
    parts.append('</div><h2 class="fx-sec">3. 배경 효과<small>표지·간지·마무리 쪽 배경이 계속 돎(내용 쪽에는 쓰지 않음)</small></h2><div class="fx-grid%s">' % g)
    parts.append(card(attrs, 'B0', '배경 효과 없음', '정지한 배경', ids(strip_mo(cov), 'B0')))
    for code, k, name in LOOPS:
        parts.append(card(attrs, code, name, 'data-loop="%s"' % k, ids(with_attr(strip_mo(cov), 'data-loop="%s"' % k), code)))
    parts.append('</div>')
    js = deck_build.md_block('시안 JS:', 'js') + '\n' + deck_build.rd('extras/motion-kit.js') + '\n' + deck_build.rd('extras/bg-loop.js') + '\n' + JS
    html = head + '</head>\n<body class="compare fx-pick">\n' + '\n'.join(parts) + '\n<script>' + js + '</script></body></html>'
    o = pathlib.Path(out) if out else pathlib.Path(src).with_name(pathlib.Path(src).stem.replace('-시안', '') + '-효과.html')
    o.write_text(html, encoding='utf-8', newline='\n')
    print('효과 미리보기 → %s\n  쪽 전환 T1~T6 · 등장 연출 E1~E%d · 배경 효과 B0~B11' % (o, 4 if has_mo else 3))
    return o


def main(a):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if not a or '-h' in a or '--help' in a: print(__doc__); return
    pick = a[a.index('--pick') + 1] if '--pick' in a else None
    out = a[a.index('-o') + 1] if '-o' in a else None
    build(a[0], pick, out)


if __name__ == '__main__':
    main(sys.argv[1:])
