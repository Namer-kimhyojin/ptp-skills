#!/usr/bin/env python3
"""ptp-deck 완성 HTML → 파워포인트(.pptx) 변환 (브라우저 자동화 playwright 필요: pip install playwright && playwright install chromium)

  python deck_pptx.py <덱.html> [-o 덱.pptx] [--scale 2] [--no-notes] [--json]

쪽을 실제로 그린 뒤 옮긴다. 화면과 같은 모습에, 글은 파워포인트에서 바로 고칠 수 있게 한다.
  글      쪽의 글 덩어리 하나 = 텍스트 상자 하나. 줄바꿈 자리·글꼴·크기·굵기·색을 화면 그대로(글자 단위로 잰다)
  그림    사진(img)·차트(canvas)·도식·코드 소재(svg)는 따로 옮길 수 있는 그림
  바탕    카드 면·선·띠·표 칸 같은 나머지는 쪽마다 한 장의 '슬라이드 배경' 그림(글자는 뺀 채로 찍는다)
  대본    쪽의 발표 스크립트(aside.notes) → 슬라이드 노트
  전환    data-transition(쪽 > 덱) → 파워포인트 전환(fade·push·zoom·wipe·circle, 나머지는 fade)
움직임(연출·배경 루프·카메라)은 옮기지 않는다. 바탕 그림 속 카드·선은 옮기거나 지울 수 없다(지우려면 배경 서식에서 바꾼다).
글꼴(프리텐다드 등)이 없는 컴퓨터에서는 파워포인트가 비슷한 글꼴로 바꿔 보여 준다 — 끝에 쓴 글꼴 목록을 알린다.
추가 설치 없이 표준 OOXML로 직접 쓴다(python-pptx 불필요).
"""
import json, pathlib, re, sys, zipfile
from xml.sax.saxutils import escape

EMU = 9525  # CSS px(96dpi) → EMU

PREP = r"""
() => {
 if(!document.getElementById('pptx-prep')){const st=document.createElement('style');st.id='pptx-prep';
  st.textContent='.sheet{transform:none!important;position:relative!important;left:auto!important;top:auto!important;margin:0!important}.sheet-wrap{overflow:visible!important;position:relative!important;margin:0 0 24px!important;padding:0!important}.variant-sheets{display:block!important}html,body{scroll-snap-type:none!important;scroll-behavior:auto!important}.sheet-wrap,.sheet{scroll-snap-align:none!important}.toolbar,.nojs{display:none!important}::highlight(pptx-hide){color:transparent;-webkit-text-fill-color:transparent;text-shadow:none;text-decoration-color:transparent}';
  document.head.appendChild(st)}
 document.querySelectorAll('body *').forEach(e=>{if(!e.closest('.sheet')&&getComputedStyle(e).position==='fixed')e.style.setProperty('display','none','important')});  // 진행 막대·도구 모음 등 고정 화면 요소는 빼고 찍는다
 document.querySelectorAll('[data-step]').forEach(e=>e.classList.add('is-on'));  // 클릭마다 등장하는 항목은 다 나온 모습으로
 const S=[...document.querySelectorAll('#deck .sheet,.variant .sheet')];
 S.forEach(s=>{const w=s.closest('.sheet-wrap');if(w){w.style.setProperty('width',s.offsetWidth+'px','important');w.style.setProperty('height',s.offsetHeight+'px','important')}});
 return S.length}
"""

EXTRACT = r"""
(idx) => {
 const S=[...document.querySelectorAll('#deck .sheet,.variant .sheet')], s=S[idx], R=s.getBoundingClientRect();
 const deck=s.closest('#deck');
 const vis=e=>{for(let x=e;x&&x.nodeType===1;x=x.parentElement){const cs=getComputedStyle(x);if(cs.display==='none'||cs.visibility==='hidden'||+cs.opacity<.05)return false;if(x===s)break}return true};
 const SKIP='svg,script,style,noscript,.notes,aside.notes,.dens,textarea,select,input,button,canvas';
 // 그림
 const paints=e=>{const cs=getComputedStyle(e);if(cs.visibility==='hidden'||cs.display==='none')return false;const a=c=>{const m=(c||'').match(/[\d.]+/g);return m&&(m.length<4||+m[3]>0)};
  if(cs.backgroundImage!=='none'||a(cs.backgroundColor))return true;return ['Top','Right','Bottom','Left'].some(k=>parseFloat(cs['border'+k+'Width'])>0&&cs['border'+k+'Style']!=='none'&&a(cs['border'+k+'Color']))};
 const coveredAbove=(e,r)=>[...s.querySelectorAll('*')].some(o=>{if(o===e||e.contains(o)||o.contains(e)||o.closest('svg'))return false;if(!(e.compareDocumentPosition(o)&Node.DOCUMENT_POSITION_FOLLOWING))return false;
  const q=o.getBoundingClientRect();if(q.width<1||q.height<1)return false;const ox=Math.min(q.right,r.right)-Math.max(q.left,r.left),oy=Math.min(q.bottom,r.bottom)-Math.max(q.top,r.top);return ox>2&&oy>1&&paints(o)});
 const pics=[];let n=0;
 s.querySelectorAll('img,svg,canvas').forEach(e=>{
  if(e.closest('[data-pptx-pic]'))return; if(e.tagName.toLowerCase()==='svg'&&e.parentElement&&e.parentElement.closest('svg'))return; if(!vis(e))return;
  const r=e.getBoundingClientRect();const iw=Math.min(r.right,R.right)-Math.max(r.left,R.left),ih=Math.min(r.bottom,R.bottom)-Math.max(r.top,R.top);
  if(iw<24||ih<24)return; if(coveredAbove(e,r))return;  // 위에 선·면이 얹힌 그림은 바탕에 남긴다(따로 빼면 그 선을 가린다)
  e.dataset.pptxPic=++n;
  pics.push({n,x:r.left-R.left,y:r.top-R.top,w:r.width,h:r.height,alt:(e.getAttribute('alt')||e.getAttribute('aria-label')||'').slice(0,200)})});
 // 글
 const blockOf=t=>{for(let e=t.parentElement;e;e=e.parentElement){if(e===s)return s;const d=getComputedStyle(e).display;if(!/^inline/.test(d)||d==='inline-block'||d==='inline-flex'||d==='inline-grid')return e}return s};
 const stCache=new Map(),styles=[],stIdx=new Map();
 const cv=document.createElement('canvas');cv.width=cv.height=1;const cx=cv.getContext('2d',{willReadFrequently:true});
 const rgb=c=>{if(/^rgba?\(/.test(c||''))return c;cx.clearRect(0,0,1,1);cx.fillStyle='#000';cx.fillStyle=c;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;return 'rgba('+d[0]+', '+d[1]+', '+d[2]+', '+(d[3]/255).toFixed(3)+')'};  // color(srgb …)·oklch 등도 0–255로
 const odd=new Map();const turned=el=>{if(odd.has(el))return odd.get(el);let v=false;for(let x=el;x&&x.nodeType===1;x=x.parentElement){const cs=getComputedStyle(x);const m=cs.transform.match(/^matrix(3d)?\(([^)]+)\)/),k=m&&m[2].split(',').map(Number);if((k&&(Math.abs(k[1])>.02||Math.abs(k[m[1]?4:2])>.02))||(cs.rotate&&cs.rotate!=='none')||/^vertical|^sideways/.test(cs.writingMode)){v=true;break}if(x===s)break}odd.set(el,v);return v};  // 평면에서 돌린·세로 글은 바탕에 남긴다(앞뒤로 기울인 3D는 글줄이 그대로 가로라 옮긴다)
 const clips=new Map();const clipOf=el=>{if(clips.has(el))return clips.get(el);let c=null;for(let x=el;x&&x.nodeType===1;x=x.parentElement){const cs=getComputedStyle(x);if(cs.overflowX!=='visible'||cs.overflowY!=='visible'){const q=x.getBoundingClientRect();c=c?{l:Math.max(c.l,q.left),t:Math.max(c.t,q.top),r:Math.min(c.r,q.right),b:Math.min(c.b,q.bottom)}:{l:q.left,t:q.top,r:q.right,b:q.bottom}}if(x===s)break}clips.set(el,c);return c};
 const opOf=el=>{let o=1;for(let x=el;x&&x.nodeType===1;x=x.parentElement){o*=+getComputedStyle(x).opacity;if(x===s)break}return Math.round(o*100)/100};  // 조상까지 곱한 투명도(글자색에 들어가지 않는다)
 const styleOf=el=>{if(stCache.has(el))return stCache.get(el);const cs=getComputedStyle(el);const op=opOf(el);
  const k=[op,cs.color,cs.webkitTextFillColor,cs.fontWeight,cs.fontSize,cs.fontStyle,cs.fontFamily,cs.letterSpacing,cs.textDecorationLine].join('|');
  if(!stIdx.has(k)){stIdx.set(k,styles.length);styles.push({color:rgb(cs.webkitTextFillColor&&!/rgba\(0, 0, 0, 0\)/.test(cs.webkitTextFillColor)&&cs.webkitTextFillColor!==cs.color?cs.webkitTextFillColor:cs.color),weight:+cs.fontWeight||400,size:parseFloat(cs.fontSize),italic:cs.fontStyle!=='normal',family:cs.fontFamily,ls:parseFloat(cs.letterSpacing)||0,u:/underline/.test(cs.textDecorationLine),strike:/line-through/.test(cs.textDecorationLine),op})}
  const v=stIdx.get(k);stCache.set(el,v);return v};
 const painters=[...s.querySelectorAll('*')].filter(o=>!o.closest('svg')||o.tagName.toLowerCase()==='svg').filter(o=>{const cs=getComputedStyle(o);if(parseInt(cs.zIndex)<0||!vis(o))return false;return /^(img|svg|canvas|video)$/i.test(o.tagName)||paints(o)}).map(o=>({e:o,r:o.getBoundingClientRect()})).filter(o=>o.r.width>=1&&o.r.height>=1);
 const blocks=new Map(),order=[],hide=[];const rg=document.createRange();
 const w=document.createTreeWalker(s,NodeFilter.SHOW_TEXT,{acceptNode:t=>{const p=t.parentElement;return !p||p.closest(SKIP)||!vis(p)||turned(p)?2:1}});
 let t;
 while(t=w.nextNode()){
  const txt=t.textContent;if(!txt)continue;
  {rg.selectNodeContents(t);const q=rg.getBoundingClientRect();if(q.width&&painters.some(o=>(t.compareDocumentPosition(o.e)&Node.DOCUMENT_POSITION_FOLLOWING)&&Math.min(q.right,o.r.right)-Math.max(q.left,o.r.left)>2&&Math.min(q.bottom,o.r.bottom)-Math.max(q.top,o.r.top)>2))continue}  // 뒤에 오는 면·그림에 가린 글은 바탕에 남긴다(앞으로 꺼내면 가린 것 위에 뜬다)
  {const c=clipOf(t.parentElement);if(c){let cut=false;for(let i=0;i<txt.length&&!cut;i++){if(/\s/.test(txt[i]))continue;rg.setStart(t,i);rg.setEnd(t,i+1);const q=rg.getBoundingClientRect();if(q.width||q.height)cut=q.left<c.l-1||q.right>c.r+1||q.top<c.t-1||q.bottom>c.b+1}if(cut)continue}}  // 잘려 보이는 글(말줄임·넘침 감춤)은 바탕에 남긴다
const b=blockOf(t);let B=blocks.get(b);
  if(!B){const cs=getComputedStyle(b);B={el:b,align:cs.textAlign,lh:cs.lineHeight,lines:[],space:false};blocks.set(b,B);order.push(B)}
  const st=styleOf(t.parentElement);let any=false;const pre=/^(pre|pre-wrap|break-spaces)$/.test(getComputedStyle(t.parentElement).whiteSpace);  // 코드처럼 빈칸을 그대로 두는 글
  for(let i=0,n=1;i<txt.length;i+=n){
   n=txt.codePointAt(i)>0xffff?2:1;const ch=txt.slice(i,i+n);  // 이모지·확장 한자는 두 칸(서로게이트 쌍)을 한 글자로
   if(/\s/.test(ch)){if(B.lines.length){if(B.space===false)B.n=0;B.space=st;B.n+=ch==='\t'?4:/[\n\r]/.test(ch)?0:1}continue}
   rg.setStart(t,i);rg.setEnd(t,i+n);const rs=rg.getClientRects();if(!rs.length)continue;const r=rs[0];if(r.width===0&&r.height===0)continue;
   any=true;let L=B.lines[B.lines.length-1];
   const same=L&&(Math.min(L.bottom,r.bottom)-Math.max(L.top,r.top))>Math.min(L.bottom-L.top,r.height)*.5&&r.left>=L.right-r.width*.6;
   if(!same){L={top:r.top,bottom:r.bottom,left:r.left,right:r.right,runs:[]};B.lines.push(L);B.space=false}
   else{const gap=r.left-L.right,em=r.height*.8;let k=B.space!==false?1:0;
    if(pre&&k)k=Math.max(1,B.n);  // 코드 글은 실제 빈칸 수 그대로
    else if(gap>em*(k?.9:.22))k=Math.max(k,Math.min(8,Math.round(gap/(em*.28))));  // 실제 빈칸 뒤면 고정폭 글꼴의 넓은 빈칸은 하나로  // 여백(margin·gap)으로 띄운 자리는 빈칸으로
    if(k){const sp=B.space!==false?B.space:L.runs[L.runs.length-1].s;const last=L.runs[L.runs.length-1];const sps=' '.repeat(k);if(last&&last.s===sp)last.t+=sps;else L.runs.push({t:sps,s:sp})}
    B.space=false}
   L.top=Math.min(L.top,r.top);L.bottom=Math.max(L.bottom,r.bottom);L.left=Math.min(L.left,r.left);L.right=Math.max(L.right,r.right);
   const last=L.runs[L.runs.length-1];if(last&&last.s===st)last.t+=ch;else L.runs.push({t:ch,s:st});
  }
  if(any)hide.push(t);
 }
 const texts=order.filter(B=>B.lines.length).map(B=>{
  const ls=B.lines;const x0=Math.min(...ls.map(l=>l.left)),x1=Math.max(...ls.map(l=>l.right)),y0=ls[0].top,y1=ls[ls.length-1].bottom;
  const dd=ls.slice(1).map((l,i)=>l.top-ls[i].top).filter(d=>d>1);const lh=parseFloat(B.lh)||0,pm=Math.min(...dd,lh>0?lh:Infinity),pitch=isFinite(pm)?pm:0;  // 가장 좁은 줄 간격(빈 줄 자리는 문단 앞 간격으로 따로)
  const a=/center/.test(B.align)?'ctr':/right|end/.test(B.align)?'r':'l';
  return {x:x0-R.left,y:y0-R.top,w:x1-x0,h:y1-y0,align:a,pitch,lines:ls.map(l=>({top:l.top-R.top,h:l.bottom-l.top,left:l.left-R.left,right:l.right-R.left,runs:l.runs}))}});
 // 글자 감추기(찍을 때) — 레이아웃은 그대로, ::before/::after 장식은 남는다
 const hl=CSS.highlights.get('pptx-hide')||new Highlight();hide.forEach(x=>{const r=new Range();r.selectNodeContents(x);hl.add(r)});CSS.highlights.set('pptx-hide',hl);
 const wrap=s.closest('.sheet-wrap')||s.parentElement;const nt=s.querySelector('aside.notes,.notes')||(wrap&&wrap.querySelector(':scope>aside.notes,:scope>.notes'));
 const notes=nt?(nt.innerText||nt.textContent||'').replace(/[ \t]+/g,' ').replace(/\n\s*\n+/g,'\n').trim():'';
 const tr=s.dataset.transition||(deck&&deck.dataset.transition)||'';
 return {w:s.offsetWidth,h:s.offsetHeight,texts,styles,pics,notes,tr,label:s.getAttribute('aria-label')||''}}
"""

ISOLATE = r"""
(n) => {let st=document.getElementById('pptx-iso');if(!st){st=document.createElement('style');st.id='pptx-iso';document.head.appendChild(st)}
 st.textContent=n===null?'':n===0?'[data-pptx-pic]{visibility:hidden!important}':
  'html,body{background:transparent!important}body *{visibility:hidden!important}[data-pptx-pic="'+n+'"],[data-pptx-pic="'+n+'"] *{visibility:visible!important}'}
"""


def hexa(c):
    m = re.findall(r'[\d.]+', c or '')
    if len(m) < 3: return '1F2937', 1.0
    r, g, b = (int(float(v)) for v in m[:3]); a = float(m[3]) if len(m) > 3 else 1.0
    return '%02X%02X%02X' % (r, g, b), a


def family(f):
    mono = 'monospace' in (f or '').lower()
    for x in (f or '').split(','):
        x = x.strip().strip('"\'')
        if not x or x.lower() in ('sans-serif', 'serif', 'monospace', 'system-ui', '-apple-system', 'inherit'): continue
        return re.sub(r'\s+Variable$', '', x)
    return 'Consolas' if mono else 'Malgun Gothic'


TRANS = {'none': '', 'fade': '<p:fade/>', 'flood': '<p:fade thruBlk="1"/>', 'slide': '<p:push dir="l"/>', 'up': '<p:push dir="u"/>',
         'zoom': '<p:zoom/>', 'wipe': '<p:wipe dir="l"/>', 'iris': '<p:circle/>'}

NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
RT = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'


def e(v): return int(round(v * EMU))


def run_xml(t, st, fonts):
    col, a = hexa(st['color'])
    if a < .05: col, a = '1F2937', 1.0  # 그라데이션 글자 등 — 읽히는 색으로
    a *= st.get('op', 1)  # 흐리게 한 글(조상 opacity 포함)
    fam = family(st['family']); fonts.add(fam)
    attrs = 'lang="ko-KR" altLang="en-US" sz="%d"' % max(100, round(st['size'] * 75))
    if st['weight'] >= 600: attrs += ' b="1"'
    if st['italic']: attrs += ' i="1"'
    if st['u']: attrs += ' u="sng"'
    if st['strike']: attrs += ' strike="sngStrike"'
    if abs(st['ls']) > .05: attrs += ' spc="%d"' % round(st['ls'] * 75)
    alpha = '<a:alpha val="%d"/>' % round(a * 100000) if a < .995 else ''
    return ('<a:r><a:rPr %s dirty="0"><a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill><a:latin typeface="%s"/><a:ea typeface="%s"/><a:cs typeface="%s"/></a:rPr><a:t>%s</a:t></a:r>'
            % (attrs, col, alpha, escape(fam, {'"': '&quot;'}), escape(fam, {'"': '&quot;'}), escape(fam, {'"': '&quot;'}), escape(t)))


def text_xml(sid, tb, styles, fonts):
    lines = tb['lines']
    big = max((styles[r['s']]['size'] for l in lines for r in l['runs']), default=16)
    pitch = tb['pitch'] if tb['pitch'] and tb['pitch'] > 0 else big * 1.3
    pitch = max(pitch, big * 1.02)
    ch = max(l['h'] for l in lines)
    top = tb['y'] - max(0, (pitch - ch) / 2)  # 줄 상자 위(반쪽 행간만큼 위)
    slack = max(4, tb['w'] * .04)  # 파워포인트 글자 폭이 조금 넓어도 줄이 바뀌지 않게(줄바꿈은 아래에서 직접)
    x, w = tb['x'], tb['w'] + slack
    if tb['align'] == 'ctr': x -= slack / 2
    elif tb['align'] == 'r': x -= slack
    h = pitch * len(lines)
    paras = []
    prev = None
    for l in lines:
        bef = (l['top'] - prev['top']) - pitch if prev else 0  # 빈 줄(연속 <br>·pre 빈 줄)로 벌어진 자리는 문단 앞 간격으로
        bef = bef if bef > pitch * .25 else 0
        h += bef; prev = l
        runs = l['runs']
        if runs and runs[-1]['t'].endswith(' '): runs[-1] = dict(runs[-1], t=runs[-1]['t'].rstrip())
        ind = e(l['left'] - tb['x']) if tb['align'] == 'l' and l['left'] - tb['x'] > 1 else 0  # 들여 쓴 줄(코드 등)은 제자리에
        paras.append('<a:p><a:pPr algn="%s"%s><a:lnSpc><a:spcPts val="%d"/></a:lnSpc><a:spcBef><a:spcPts val="%d"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft><a:buNone/></a:pPr>%s</a:p>'
                     % (tb['align'], ' marL="%d" indent="0"' % ind if ind else '', round(pitch * 75), round(bef * 75), ''.join(run_xml(r['t'], styles[r['s']], fonts) for r in runs if r['t'])))
    name = ''.join(r['t'] for r in lines[0]['runs'])[:30]
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" rtlCol="0"><a:noAutofit/></a:bodyPr><a:lstStyle/>%s</p:txBody></p:sp>'
            % (sid, escape('글 ' + name, {'"': '&quot;'}), e(x), e(top), e(w), e(h), ''.join(paras)))


def pic_xml(sid, rid, p):
    return ('<p:pic><p:nvPicPr><p:cNvPr id="%d" name="그림 %d" descr="%s"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            % (sid, p['n'], escape(p['alt'], {'"': '&quot;'}), rid, e(p['x']), e(p['y']), e(p['w']), e(p['h'])))


THEME = ('<a:theme %s name="ptp-deck"><a:themeElements><a:clrScheme name="ptp"><a:dk1><a:srgbClr val="1F2937"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="0D4D96"/></a:dk2><a:lt2><a:srgbClr val="EDF4FB"/></a:lt2>'
         '<a:accent1><a:srgbClr val="005BAC"/></a:accent1><a:accent2><a:srgbClr val="F5821E"/></a:accent2><a:accent3><a:srgbClr val="00737A"/></a:accent3><a:accent4><a:srgbClr val="2E7D4F"/></a:accent4><a:accent5><a:srgbClr val="5B3FA0"/></a:accent5><a:accent6><a:srgbClr val="3B4452"/></a:accent6>'
         '<a:hlink><a:srgbClr val="005BAC"/></a:hlink><a:folHlink><a:srgbClr val="5B3FA0"/></a:folHlink></a:clrScheme>'
         '<a:fontScheme name="ptp"><a:majorFont><a:latin typeface="Pretendard"/><a:ea typeface="Pretendard"/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Pretendard"/><a:ea typeface="Pretendard"/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
         '<a:fmtScheme name="ptp"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
         '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
         '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
         '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>'
         '</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>') % NS
CLRMAP = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
LVL = '<a:lvl1pPr><a:defRPr sz="1800"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/><a:cs typeface="+mn-cs"/></a:defRPr></a:lvl1pPr>'


def rels(items):
    return XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % ''.join(
        '<Relationship Id="%s" Type="%s%s" Target="%s"/>' % (i, RT, t, g) for i, t, g in items)


def write_pptx(out, slides, title):
    W, H = slides[0]['w'], slides[0]['h']
    z = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    n = len(slides); fonts = set()
    ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/>',
          '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
          '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
          '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
          '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>',
          '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
          '<Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
          '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>',
          '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>',
          '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>',
          '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
          '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>']
    for i in range(1, n + 1):
        ct.append('<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' % i)
        if slides[i - 1]['notes']:
            ct.append('<Override PartName="/ppt/notesSlides/notesSlide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>' % i)
    z.writestr('[Content_Types].xml', XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">%s</Types>' % ''.join(ct))
    z.writestr('_rels/.rels', XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%sofficeDocument" Target="ppt/presentation.xml"/>'
               '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="%sextended-properties" Target="docProps/app.xml"/></Relationships>' % (RT, RT))
    z.writestr('docProps/core.xml', XML + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>%s</dc:title><dc:creator>ptp-deck</dc:creator></cp:coreProperties>' % escape(title))
    z.writestr('docProps/app.xml', XML + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>ptp-deck</Application><Slides>%d</Slides></Properties>' % n)
    pr = [('rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'), ('rId2', 'notesMaster', 'notesMasters/notesMaster1.xml'), ('rId3', 'theme', 'theme/theme1.xml'),
          ('rId4', 'presProps', 'presProps.xml'), ('rId5', 'viewProps', 'viewProps.xml'), ('rId6', 'tableStyles', 'tableStyles.xml')]
    pr += [('rId%d' % (10 + i), 'slide', 'slides/slide%d.xml' % (i + 1)) for i in range(n)]
    z.writestr('ppt/_rels/presentation.xml.rels', rels(pr))
    z.writestr('ppt/presentation.xml', XML + ('<p:presentation %s saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst>'
                                             '<p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="%d" cy="%d"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle>%s</p:defaultTextStyle></p:presentation>')
               % (NS, ''.join('<p:sldId id="%d" r:id="rId%d"/>' % (256 + i, 10 + i) for i in range(n)), e(W), e(H), LVL))
    z.writestr('ppt/presProps.xml', XML + '<p:presentationPr %s/>' % NS)
    z.writestr('ppt/viewProps.xml', XML + '<p:viewPr %s><p:normalViewPr><p:restoredLeft sz="15620"/><p:restoredTop sz="80000"/></p:normalViewPr><p:gridSpacing cx="72008" cy="72008"/></p:viewPr>' % NS)
    z.writestr('ppt/tableStyles.xml', XML + '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>')
    z.writestr('ppt/theme/theme1.xml', XML + THEME); z.writestr('ppt/theme/theme2.xml', XML + THEME)
    z.writestr('ppt/slideMasters/slideMaster1.xml', XML + ('<p:sldMaster %s><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>%s</p:spTree></p:cSld>%s'
                                                         '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle>%s</p:titleStyle><p:bodyStyle>%s</p:bodyStyle><p:otherStyle>%s</p:otherStyle></p:txStyles></p:sldMaster>')
               % (NS, GRP, CLRMAP, LVL, LVL, LVL))
    z.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels', rels([('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'theme', '../theme/theme1.xml')]))
    z.writestr('ppt/slideLayouts/slideLayout1.xml', XML + '<p:sldLayout %s type="blank" preserve="1"><p:cSld name="빈 화면"><p:spTree>%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>' % (NS, GRP))
    z.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels', rels([('rId1', 'slideMaster', '../slideMasters/slideMaster1.xml')]))
    ph = ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="슬라이드 이미지"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg" idx="2"/></p:nvPr></p:nvSpPr>'
          '<p:spPr><a:xfrm><a:off x="381000" y="685800"/><a:ext cx="6096000" cy="3429000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:sp>'
          '<p:sp><p:nvSpPr><p:cNvPr id="3" name="노트"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" sz="quarter" idx="3"/></p:nvPr></p:nvSpPr>'
          '<p:spPr><a:xfrm><a:off x="685800" y="4343400"/><a:ext cx="5486400" cy="4114800"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>%s</p:sp>')
    z.writestr('ppt/notesMasters/notesMaster1.xml', XML + '<p:notesMaster %s><p:cSld><p:spTree>%s%s</p:spTree></p:cSld>%s<p:notesStyle>%s</p:notesStyle></p:notesMaster>'
               % (NS, GRP, ph % '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody>', CLRMAP, LVL.replace('sz="1800"', 'sz="1200"')))
    z.writestr('ppt/notesMasters/_rels/notesMaster1.xml.rels', rels([('rId1', 'theme', '../theme/theme2.xml')]))
    for i, s in enumerate(slides, 1):
        rl = [('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'image', '../media/s%d-bg.jpg' % i)]
        z.writestr('ppt/media/s%d-bg.jpg' % i, s['bg'])
        body, sid = [], 2
        for p in s['pics']:
            rid = 'rId%d' % (len(rl) + 1); rl.append((rid, 'image', '../media/s%d-p%d.png' % (i, p['n'])))
            z.writestr('ppt/media/s%d-p%d.png' % (i, p['n']), p['png'])
            body.append(pic_xml(sid, rid, p)); sid += 1
        for tb in s['texts']:
            body.append(text_xml(sid, tb, s['styles'], fonts)); sid += 1
        if s['notes']:
            rl.append(('rId%d' % (len(rl) + 1), 'notesSlide', '../notesSlides/notesSlide%d.xml' % i))
            paras = ''.join('<a:p><a:r><a:rPr lang="ko-KR" altLang="en-US" dirty="0"/><a:t>%s</a:t></a:r></a:p>' % escape(l) for l in s['notes'].split('\n') if l.strip())
            z.writestr('ppt/notesSlides/notesSlide%d.xml' % i, XML + '<p:notes %s><p:cSld><p:spTree>%s%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'
                       % (NS, GRP, (ph % ('<p:txBody><a:bodyPr/><a:lstStyle/>%s</p:txBody>' % paras)).replace('<a:xfrm><a:off x="381000" y="685800"/><a:ext cx="6096000" cy="3429000"/></a:xfrm>', '').replace('<a:xfrm><a:off x="685800" y="4343400"/><a:ext cx="5486400" cy="4114800"/></a:xfrm>', '').replace('<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', '')))
            z.writestr('ppt/notesSlides/_rels/notesSlide%d.xml.rels' % i, rels([('rId1', 'notesMaster', '../notesMasters/notesMaster1.xml'), ('rId2', 'slide', '../slides/slide%d.xml' % i)]))
        tr = TRANS.get(s['tr'], '<p:fade/>' if s['tr'] else '')
        z.writestr('ppt/slides/slide%d.xml' % i, XML + ('<p:sld %s><p:cSld><p:bg><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="rId2"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'
                                                       '<p:spTree>%s%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>%s</p:sld>')
                   % (NS, GRP, ''.join(body), '<p:transition spd="med">%s</p:transition>' % tr if tr else ''))
        z.writestr('ppt/slides/_rels/slide%d.xml.rels' % i, rels(rl))
    z.close()
    return fonts


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'):
        print(__doc__); return 2
    src = pathlib.Path(a[0]).resolve()
    out = pathlib.Path(a[a.index('-o') + 1]) if '-o' in a else src.with_suffix('.pptx')
    scale = float(a[a.index('--scale') + 1]) if '--scale' in a else 2.0
    from playwright.sync_api import sync_playwright
    slides = []
    with sync_playwright() as p:
        b = None
        for ch in (None, 'msedge', 'chrome'):  # 내장 chromium이 없으면 설치된 Edge·Chrome
            try: b = p.chromium.launch(channel=ch) if ch else p.chromium.launch(); break
            except Exception: continue
        if not b: sys.exit('브라우저를 열 수 없습니다: playwright install chromium')
        pg = b.new_page(viewport={'width': 1600, 'height': 1200}, device_scale_factor=scale, reduced_motion='reduce')  # 움직임은 끝난 모습으로
        pg.goto(src.as_uri(), wait_until='networkidle'); pg.wait_for_timeout(1500)
        pg.evaluate("document.fonts&&document.fonts.ready")
        n = pg.evaluate(PREP); pg.wait_for_timeout(300)
        mh = pg.evaluate("Math.max(...[...document.querySelectorAll('#deck .sheet,.variant .sheet')].map(s=>s.offsetHeight),0)")
        pg.set_viewport_size({'width': 1600, 'height': max(900, int(mh) + 80)})  # 한 쪽이 화면 안에 다 들어오게
        if not n: sys.exit('쪽(section.sheet)이 없습니다')
        sheets = pg.locator('#deck .sheet,.variant .sheet')
        for i in range(n):
            d = pg.evaluate(EXTRACT, i)
            sh = sheets.nth(i); sh.scroll_into_view_if_needed()
            for q in d['pics']:
                pg.evaluate(ISOLATE, q['n'])
                q['png'] = pg.locator('[data-pptx-pic="%d"]' % q['n']).first.screenshot(omit_background=True, animations='disabled')
            pg.evaluate(ISOLATE, 0)
            d['bg'] = sh.screenshot(animations='disabled', type='jpeg', quality=90)  # 바탕은 JPG(그라데이션·사진이 많아 PNG보다 훨씬 작다)
            pg.evaluate(ISOLATE, None)
            pg.evaluate("()=>{document.querySelectorAll('[data-pptx-pic]').forEach(e=>e.removeAttribute('data-pptx-pic'));CSS.highlights.delete('pptx-hide')}")
            if '--no-notes' in a: d['notes'] = ''
            slides.append(d)
        title = pg.title()
        b.close()
    sizes = {(s['w'], s['h']) for s in slides}
    fonts = write_pptx(out, slides, title)
    info = {'out': str(out), 'slides': len(slides), 'texts': sum(len(s['texts']) for s in slides), 'pics': sum(len(s['pics']) for s in slides),
            'notes': sum(1 for s in slides if s['notes']), 'fonts': sorted(fonts), 'kb': out.stat().st_size // 1024}
    if '--json' in a:
        print(json.dumps(info, ensure_ascii=False)); return 0
    print('%s → %s (%d쪽, 텍스트 상자 %d · 그림 %d · 노트 %d쪽, %d KB)' % (src.name, out, info['slides'], info['texts'], info['pics'], info['notes'], info['kb']))
    print('쓴 글꼴: %s — 받는 컴퓨터에 없으면 파워포인트가 비슷한 글꼴로 바꿔 보여 줍니다(줄 길이가 조금 달라질 수 있음).' % ', '.join(info['fonts']))
    if len(sizes) > 1: print('주의: 쪽 크기가 섞여 있습니다 %s — 첫 쪽 크기로 슬라이드를 만들었습니다.' % sorted(sizes))
    return 0


if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    sys.exit(main())
