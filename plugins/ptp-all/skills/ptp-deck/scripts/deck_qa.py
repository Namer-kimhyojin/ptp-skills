#!/usr/bin/env python3
"""ptp-deck 품질 검수 (브라우저 자동화 playwright 필요: pip install playwright && playwright install chromium)

  python deck_qa.py <덱.html> [--out 폴더] [--pdf] [--json]

쪽을 실제로 그려서 잰다. 결과는 두 단계로 나눈다.
  고칠 것  넘침·겹침, 제목의 한 글자 줄·세 줄 제목, 글자·바탕 대비 3:1 미만, 8.5pt 미만 글자, 화면보다 작은 그림
  볼 것    본문 채움(60~95%)·권장 분량, 본문의 한 글자 줄, 대비 4.5:1 미만, 1~4px 어긋난 정렬,
           인쇄용으로 작은 그림, 개조식·상투어·느낌표·이모지, 차트 색·범례, 주제어 제목, 기획 점검(?plan) 결과
또 쪽 제목만 이어 읽는 '스토리라인'과 쪽별 그림(check-NN.png), 전체를 한 장에 모은 그림(qa-sheet.png)을 만든다.
고칠 것이 있으면 끝 상태 1로 끝난다.
"""
import json, pathlib, sys

JS = r"""
() => {
const S=[...document.querySelectorAll('#deck .sheet,.variant .sheet')], R={must:[],look:[],story:[],cand:[]};
const add=(lv,p,kind,msg)=>R[lv].push({page:p,kind,msg});
const skip=s=>s.matches('.cover,.thanks,.divider,.agenda-page,.stage')||[...s.classList].some(c=>/^[a-z]{2}-(cover|div|divider|thanks)$/.test(c))||!!s.querySelector('.stage-num,.stage-word,.stage-pair');
const scaleOf=s=>s.getBoundingClientRect().width/s.offsetWidth||1;
const short=e=>((e.innerText||e.textContent||'').replace(/\s+/g,' ').trim()).slice(0,24);
const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
const rgba=t=>{const m=t.match(/[\d.]+/g);return m?[+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]]:[0,0,0,0]};
const blend=(f,b)=>[0,1,2].map(i=>f[i]*f[3]+b[i]*(1-f[3]));
function bgOf(el){let layers=[];for(let e=el;e&&e.nodeType===1;e=e.parentElement){const cs=getComputedStyle(e);if(cs.backgroundImage&&cs.backgroundImage!=='none')return null;const c=rgba(cs.backgroundColor);if(c[3]>0){layers.push(c);if(c[3]>=1)break}if(e.matches('.sheet'))break}
 let b=[255,255,255];for(let i=layers.length-1;i>=0;i--)b=blend(layers[i],b);return b}
const visible=e=>{for(let x=e;x&&x.nodeType===1;x=x.parentElement){const cs=getComputedStyle(x);if(cs.visibility==='hidden'||cs.display==='none'||+cs.opacity<.95)return false;if(x.matches('.sheet'))break}return true};
const ownText=e=>[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
const isBlockLeaf=e=>{const d=getComputedStyle(e).display;return /block|list-item|table-cell|flex|grid/.test(d)&&ownText(e)};
function lines(e){const tops=[],w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let n,rg=document.createRange();
 while(n=w.nextNode()){if(n.parentElement.closest('.notes,svg,.dens'))continue;const t=n.textContent;for(let i=0;i<t.length;i++){if(!t[i].trim())continue;rg.setStart(n,i);rg.setEnd(n,i+1);const r=rg.getBoundingClientRect();if(!r.height)continue;
  let L=tops.find(x=>{const o=Math.min(x.bottom,r.bottom)-Math.max(x.top,r.top);return o>Math.min(x.bottom-x.top,r.height)*.5});if(!L){L={top:r.top,bottom:r.bottom,n:0};tops.push(L)}else{L.top=Math.min(L.top,r.top);L.bottom=Math.max(L.bottom,r.bottom)}L.n++}}
 return tops.sort((a,b)=>a.top-b.top)}
const AI=['혁신적','획기적','극대화','시너지','패러다임','새로운 지평','한 단계 도약','게임 체인저','원활한','다각적','유기적','적극적인','효율적인','차별화된','고도화를 통한','을 통한','를 통한'];
const tally={};
S.forEach((s,i)=>{const p=i+1,k=scaleOf(s),m=s.querySelector('main'),h=s.querySelector('h1,h2');
 // 스토리라인
 const t=h?(h.innerText||'').replace(/\s+/g,' ').trim():(s.getAttribute('aria-label')||'');
 R.story.push({page:p,beat:s.dataset.beat||'',title:t});
 if(!skip(s)&&h&&h.tagName==='H2'&&t.replace(/\s/g,'').length<=6)add('look',p,'제목','주제어처럼 짧은 제목 "'+t+'" — 결론 한 문장으로');
 // 넘침·채움·분량·겹침 (기존 검수)
 if(s.scrollHeight>s.clientHeight+1||(m&&m.scrollHeight>m.clientHeight+1))add('must',p,'넘침','쪽 또는 본문이 넘칩니다 — 문장·항목·행을 줄이거나 쪽을 나눈다');
 if(m&&m.children.length&&!skip(s)&&!m.matches('.v-center,.v-spread')&&!m.querySelector('.statement')){const r=m.getBoundingClientRect(),cs=[...m.children].map(c=>c.getBoundingClientRect()).filter(c=>c.height>0);
  if(cs.length){const f=Math.round((Math.max(...cs.map(c=>c.bottom))-Math.min(...cs.map(c=>c.top)))/r.height*100);const ly=[...m.children].some(c=>/(^|\s)ly-/.test(c.className));if(f<60&&!s.matches('.ly-band,.ly-center')||f>95&&!ly)add('look',p,'채움','본문 채움 '+f+'% (60~95%가 알맞음)')}}
 if(m&&!skip(s)){const L={1:[100,2,0],2:[200,3,4],3:[350,4,7],4:[600,6,12]},lv=+s.closest('[data-density]')?.dataset.density||2,[c,bl,rw]=L[lv]||L[2],ch=m.innerText.replace(/\s+/g,'').length,b=m.children.length,r=m.querySelectorAll('tbody tr').length;
  if(ch>c||b>bl||r>rw)(R.dens=R.dens||[]).push(p+'쪽('+ch+'자)');R.lv=lv}
 if(m)m.querySelectorAll('*').forEach(par=>{const kids=[...par.children].filter(c=>{const cs=getComputedStyle(c);return cs.position!=='absolute'&&cs.position!=='fixed'&&cs.display!=='none'&&cs.display!=='inline'&&!c.closest('svg')&&c.getBoundingClientRect().width>0&&!c.matches('.notes')});
  for(let a=0;a<kids.length;a++)for(let b=a+1;b<kids.length;b++){const r=kids[a].getBoundingClientRect(),q=kids[b].getBoundingClientRect(),w=Math.min(r.right,q.right)-Math.max(r.left,q.left),hh=Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top);if(w>3&&hh>3)add('must',p,'겹침','"'+short(kids[a])+'"와 "'+short(kids[b])+'"가 겹칩니다')}
  // 정렬: 같은 부모의 나란한 개체가 1~4px 어긋남(글자 기준선 맞춤 줄은 일부러 다르므로 뺀다)
  if(kids.length>=2){const rs=kids.map(c=>c.getBoundingClientRect());const off=(a,b)=>Math.min(...a.map((x,j)=>Math.abs(x-b[j])))/k,near=d=>d>=1&&d<=4;
   for(let a=0;a<rs.length;a++)for(let b=a+1;b<rs.length;b++){const sameRow=Math.abs(rs[a].top-rs[b].top)/k<40&&rs[a].right<=rs[b].left+2,sameCol=Math.abs(rs[a].left-rs[b].left)/k<40&&rs[a].bottom<=rs[b].top+2;
    const v=r=>[r.top,(r.top+r.bottom)/2,r.bottom],h=r=>[r.left,(r.left+r.right)/2,r.right];
    if(sameRow&&!/baseline/.test(getComputedStyle(kids[a].parentElement).alignItems)){const d=off(v(rs[a]),v(rs[b]));if(near(d))add('look',p,'정렬','나란한 "'+short(kids[a])+'"·"'+short(kids[b])+'"의 위·가운데·아래 선이 모두 '+d.toFixed(1)+'px 이상 어긋남')}
    else if(sameCol){const d=off(h(rs[a]),h(rs[b]));if(near(d))add('look',p,'정렬','위아래 "'+short(kids[a])+'"·"'+short(kids[b])+'"의 왼·가운데·오른 선이 모두 '+d.toFixed(1)+'px 이상 어긋남')}}}});
 // 글자: 한 글자 줄·세 줄 제목·작은 글자·대비
 s.querySelectorAll('*').forEach(e=>{if(e.closest('.notes,svg,.dens,canvas,[aria-hidden=true]')||!isBlockLeaf(e)||!visible(e))return;
  const cs=getComputedStyle(e),fs=parseFloat(cs.fontSize),txt=(e.innerText||'').trim();if(!txt)return;
  const ln=lines(e),isTitle=e.matches('h1,h2');
  const rot=/^matrix\((?!1, 0, 0, 1,)/.test(cs.transform)||cs.writingMode.startsWith('vertical');  // 돌리거나 세로로 쓴 글은 줄 세기에서 뺀다
  if(!rot&&ln.length>=2&&ln[ln.length-1].n<=1&&/[가-힣]/.test(txt))add(isTitle?'must':'look',p,'줄바꿈','"'+short(e)+'…" 마지막 줄에 한 글자만 남음 — 문장을 줄이거나 줄을 나눈다');
  if(isTitle&&e.tagName==='H2'&&ln.length>2)add('must',p,'제목','제목이 '+ln.length+'줄 — 두 줄 안으로');
  if(fs<11.3)add('must',p,'글자 크기','"'+short(e)+'" '+(fs*.75).toFixed(1)+'pt — 8.5pt 이상');
  const fill=cs.webkitTextFillColor||cs.color;if(rgba(fill)[3]>0){const bg=bgOf(e),c=rgba(fill),big=fs>=24||(fs>=18.66&&+cs.fontWeight>=700);let ratio=99;
   if(bg){const fg=blend(c,bg),a=lum(fg),b=lum(bg);ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}
   if(ratio<4.5){const id='q'+(R.cand.length+1);e.setAttribute('data-qa',id);R.cand.push({id,page:p,color:c,big,txt:short(e)})}}
  // 문장
  if(/\p{Extended_Pictographic}/u.test(txt))add('look',p,'문장','이모지 "'+short(e)+'"');
  if(/!/.test(txt)&&!e.closest('pre,code,kbd'))add('look',p,'문장','느낌표 "'+short(e)+'"');
  if(e.matches('li,td,.card p,.item p')&&/[다요]\.$/.test(txt))add('look',p,'문장','개조식 끝맺음이 아님 "'+short(e)+'" — "~함·~계획"처럼 명사형, 마침표 없이');
  AI.forEach(w=>{if(txt.includes(w)){tally[w]=(tally[w]||[]);tally[w].push(p)}})});
 // 그림 해상도
 s.querySelectorAll('img').forEach(im=>{if(!im.naturalWidth||!visible(im))return;const w=im.getBoundingClientRect().width/k;if(w<40)return;const x=im.naturalWidth/w;
  if(x<1)add('must',p,'그림','그림 "'+(im.alt||im.src.slice(-30))+'"이 화면보다 작음('+im.naturalWidth+'px, 필요 '+Math.round(w)+'px 이상)');
  else if(x<1.5)add('look',p,'그림','그림 "'+(im.alt||im.src.slice(-30))+'" 인쇄에는 작음('+im.naturalWidth+'px, 권장 '+Math.round(w*1.5)+'px)')});
});
// 배치 다양성: 본문 쪽마다 main 바로 아래 덩어리의 첫 클래스로 배치 모양을 만들고, 같은 모양이 세 쪽 이어지거나 가짓수가 적으면 알린다
{const D=S.filter(s=>s.closest('#deck')&&!skip(s)&&s.querySelector('main'));const sig=s=>[...s.querySelector('main').children].filter(e=>!e.matches('.notes,script,style')).map(e=>e.classList[0]||e.tagName.toLowerCase()).join('+')||'빈 본문';
 const G=D.map(s=>({p:S.indexOf(s)+1,g:sig(s)}));for(let i=0;i+2<G.length;i++){if(G[i].g===G[i+1].g&&G[i].g===G[i+2].g&&(i===0||G[i-1].g!==G[i].g)){let j=i;while(j+1<G.length&&G[j+1].g===G[i].g)j++;add('look',G[i].p,'배치','같은 배치('+G[i].g+')가 '+(j-i+1)+'쪽 이어짐(쪽 '+G.slice(i,j+1).map(x=>x.p).join('·')+') — 내용에 맞는 다른 쪽 유형으로 바꾼다(SKILL.md "레이아웃 설계 6")')}}
 const n=new Set(G.map(x=>x.g)).size;if(G.length>=8&&n<5)add('look',null,'배치','본문 '+G.length+'쪽에 배치가 '+n+'가지뿐 — 5가지 이상으로(수치는 지표 카드·막대, 단계는 단계 쪽, 전후는 비교 쪽)')}
if(R.dens)add('look',null,'분량','밀도 '+R.lv+' 권장 분량(글자 '+({1:100,2:200,3:350,4:600}[R.lv])+'자)보다 많은 쪽 '+R.dens.length+'개: '+R.dens.join(', ')+' — 참고. 크게 보여야 하는 발표면 문장을 줄인다');delete R.dens;delete R.lv;
{const t=Object.entries(tally);if(t.length)add('look',null,'상투어',t.map(([w,ps])=>'"'+w+'" '+ps.length+'회(쪽 '+[...new Set(ps)].join('·')+')').join(', ')+' — 무엇이 얼마나 나아지는지 숫자·사실로 바꾼다')}
// 차트(Chart.js)
if(window.Chart&&Chart.instances)Object.values(Chart.instances).forEach(c=>{const s=c.canvas.closest('.sheet'),p=S.indexOf(s)+1,ds=c.data.datasets||[];
 if(ds.length===1&&c.options?.plugins?.legend?.display!==false&&!['pie','doughnut'].includes(c.config.type))add('look',p,'차트','계열이 하나인데 범례가 보임 — 범례 대신 제목·직접 표기');
 const P=c.options?.plugins?.ptp||{},n=(ds[0]?.data||[]).length;
 if(c.config.type==='bar'&&ds.length===1&&n>=4&&P.focus==null)add('look',p,'차트','막대 '+n+'개가 모두 같은 색 — 말하려는 값 하나를 "ptp":{"focus":번호}로 강조(나머지는 회색)');
 ds.forEach(d=>{const bc=Array.isArray(d.backgroundColor)?new Set(d.backgroundColor).size:1;if(bc>3&&!['pie','doughnut','polarArea'].includes(c.config.type))add('look',p,'차트','막대 색이 '+bc+'가지 — 강조할 값 하나만 주색, 나머지는 회색')})});
// 기획 점검(story-kit)
if(window.deckPlan)try{deckPlan(false).forEach(x=>add('look',x.page,'기획',x.msg))}catch(_){}
return R}
"""

CMP = r"""
() => {if(document.querySelector('#deck .sheet')||!document.querySelector('.variant .sheet'))return;
 const st=document.createElement('style');st.textContent='.variant-sheets{display:block!important}.variant .sheet-wrap{width:var(--sw)!important;height:var(--sh)!important;margin:0 0 16px!important}.variant .sheet{transform:none!important}';document.head.appendChild(st)}
"""

SHEET = r"""
() => {const g=document.createElement('div');g.id='qa-grid';g.style.cssText='position:absolute;left:0;top:0;z-index:2147483647;width:1600px;background:#fff;display:grid;grid-template-columns:repeat(4,1fr);gap:14px;padding:14px;font:600 13px sans-serif';
 document.querySelectorAll('#deck .sheet,.variant .sheet').forEach((s,i)=>{const box=document.createElement('div'),v=s.closest('.variant');if(v)[...v.attributes].forEach(x=>{if(x.name!=='class')box.setAttribute(x.name,x.value)});box.style.cssText+=';position:relative;overflow:hidden;border:1px solid #ccd';g.appendChild(box);
  const c=s.cloneNode(true);c.removeAttribute('id');const dk=s.closest('#deck');if(dk&&dk.dataset.density&&!c.dataset.density&&!c.matches('.cover,.thanks,.divider,.agenda-page,.stage'))c.dataset.density=dk.dataset.density;c.querySelectorAll('[id]').forEach(n=>n.removeAttribute('id'));c.querySelectorAll('script,video,iframe,aside.notes,.dens').forEach(n=>n.remove());const oc=s.querySelectorAll('canvas');c.querySelectorAll('canvas').forEach((x,j)=>{const o=oc[j];if(!o)return;try{x.width=o.width;x.height=o.height;x.getContext('2d').drawImage(o,0,0)}catch(e){}});
  c.style.cssText+=';position:absolute;left:0;top:0;margin:0;transform-origin:0 0';box.appendChild(c);const n=document.createElement('b');n.textContent=i+1;n.style.cssText='position:absolute;left:6px;bottom:6px;padding:1px 7px;border-radius:5px;background:#111c;color:#fff';box.appendChild(n)});
 document.body.appendChild(g);g.querySelectorAll(':scope>div').forEach((b,i)=>{const s=document.querySelectorAll('#deck .sheet,.variant .sheet')[i],k=b.clientWidth/s.offsetWidth;b.firstChild.style.transform='scale('+k+')';b.style.height=s.offsetHeight*k+'px'});
 window.scrollTo(0,0);return g.getBoundingClientRect().height}
"""


AVG = r"""
async (b64) => {const im=new Image();im.src='data:image/png;base64,'+b64;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;
 const x=c.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,c.width,c.height).data,px=[];for(let i=0;i<d.length;i+=16)px.push([d[i],d[i+1],d[i+2]]);
 px.sort((a,b)=>(a[0]*.3+a[1]*.59+a[2]*.11)-(b[0]*.3+b[1]*.59+b[2]*.11));return px[px.length>>1]||[255,255,255]}
"""


def _lum(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


def contrast(pg, res):
    """DOM만으로 4.5:1을 확인하지 못한 글자(그라데이션·그림 바탕 포함)는 글자를 숨기고 찍은 바탕 픽셀로 잰다."""
    import base64
    pg.add_style_tag(content='[data-qa-hide],[data-qa-hide] *{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important}')
    for c in res.pop('cand', [])[:400]:
        loc = pg.locator('[data-qa="%s"]' % c['id'])
        try:
            loc.evaluate("e=>e.setAttribute('data-qa-hide','')")
            png = loc.screenshot(animations='disabled', timeout=3000)
            loc.evaluate("e=>e.removeAttribute('data-qa-hide')")
        except Exception:
            continue
        bg = pg.evaluate(AVG, base64.b64encode(png).decode())
        col, al = c['color'][:3], c['color'][3]
        fg = [col[i] * al + bg[i] * (1 - al) for i in range(3)]
        a, b = _lum(fg), _lum(bg)
        r = (max(a, b) + .05) / (min(a, b) + .05)
        if r < 3:
            res['must'].append({'page': c['page'], 'kind': '대비', 'msg': '"%s" 글자·바탕 대비 %.1f:1 — 3:1 이상%s' % (c['txt'], r, '' if c['big'] else '(본문은 4.5:1)')})
        elif r < 4.5 and not c['big']:
            res['look'].append({'page': c['page'], 'kind': '대비', 'msg': '"%s" 대비 %.1f:1 — 본문 글자는 4.5:1 이상' % (c['txt'], r)})
    res['must'].sort(key=lambda x: x['page'] or 0); res['look'].sort(key=lambda x: x['page'] or 999)


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'):
        print(__doc__); return 2
    src = pathlib.Path(a[0]).resolve()
    out = pathlib.Path(a[a.index('--out') + 1]) if '--out' in a else src.parent / (src.stem + '-qa')
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = None
        for ch in (None, 'msedge', 'chrome'):  # 내장 chromium이 없으면 설치된 Edge·Chrome
            try: b = p.chromium.launch(channel=ch) if ch else p.chromium.launch(); break
            except Exception: continue
        if not b: sys.exit('브라우저를 열 수 없습니다: playwright install chromium')
        pg = b.new_page(viewport={'width': 1400, 'height': 900}, reduced_motion='reduce')  # 움직임은 끝난 모습으로 잰다
        pg.goto(src.as_uri(), wait_until='networkidle'); pg.wait_for_timeout(1500)
        pg.evaluate("document.fonts&&document.fonts.ready")
        pg.evaluate(CMP); pg.wait_for_timeout(300)
        res = pg.evaluate(JS)
        contrast(pg, res)
        for i, s in enumerate(pg.locator('#deck .sheet,.variant .sheet').all()):
            s.screenshot(path=str(out / f'check-{i + 1:02d}.png'))
        if '--pdf' in a:
            pg.emulate_media(media='print')
            w, h = pg.evaluate("(()=>{const s=document.querySelector('#deck .sheet,.variant .sheet');return [s.offsetWidth,s.offsetHeight]})()")
            pg.pdf(path=str(out / (src.stem + '.pdf')), width=f'{w}px', height=f'{h}px', print_background=True)
            pg.emulate_media(media='screen')
        hgt = pg.evaluate(SHEET)
        pg.set_viewport_size({'width': 1600, 'height': min(int(hgt) + 2, 16000)})
        pg.wait_for_timeout(300)
        pg.locator('#qa-grid').screenshot(path=str(out / 'qa-sheet.png'))
        b.close()
    if '--json' in a:
        print(json.dumps(res, ensure_ascii=False, indent=1)); return 1 if res['must'] else 0
    seen = set()

    def show(items):
        for x in items:
            key = (x['page'], x['kind'], x['msg'])
            if key in seen: continue
            seen.add(key)
            print('  - %s[%s] %s' % ('%d쪽 ' % x['page'] if x['page'] else '', x['kind'], x['msg']))

    print('## 스토리라인 (제목만 이어 읽기)')
    for x in res['story']:
        print('  %2d %-6s %s' % (x['page'], x['beat'], x['title']))
    print('\n## 고칠 것 (%d)' % len(res['must'])); show(res['must'])
    print('\n## 볼 것 (%d)' % len(res['look'])); show(res['look'])
    print('\n쪽별 그림: %s/check-NN.png · 전체 한 장: %s' % (out, out / 'qa-sheet.png'))
    return 1 if res['must'] else 0


if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    sys.exit(main())
