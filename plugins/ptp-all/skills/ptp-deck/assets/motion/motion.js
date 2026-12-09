/* ===== ptp-deck 모션 엔진(선택) =====  assets/deck.js 뒤에 온다. 외부 도구 없이 브라우저 기능(View Transitions·Web Animations)만 쓴다.
 #deck data-motion="track|dolly|orbit|canvas"  덱 전체의 카메라 방식 하나(장면마다 바꾸지 않는다). data-motion-level="calm|standard|bold"
 section.sheet data-transition="track|dolly|orbit|canvas"  그 쪽만 다른 카메라(장면이 크게 바뀌는 쪽만)
 data-key="이름"   앞뒤 쪽에 같은 이름이 있으면 그 개체가 자리·크기를 바꾸며 이어진다. 섹션 번호·같은 숫자·이어지는 선은 자동
 data-zoom="1"     그 클릭 순서에 카메라가 그 개체로 다가간다(다음 클릭에 물러남). 발표 중 Ctrl+클릭으로도 아무 개체나 확대
 data-spot="1"     그 클릭에 그 개체만 밝히고 나머지를 흐린다(카메라는 그대로). 쪽의 data-cues="4"는 클릭 수(대본의 신호 수)
 data-portal       그 쪽의 이 개체가 커져 다음 쪽이 된다. 목차·간지 목록은 누르면 자동
 O 전체 지도 · J 모션 켜기/끄기(N은 발표자 도구). 움직임 줄이기 설정·지원하지 않는 브라우저에서는 기존 전환으로 동작한다. */
(()=>{const DK=$('deck'),H=document.documentElement,RM2=matchMedia('(prefers-reduced-motion: reduce)'),can=!!document.startViewTransition;
let on=true,vt=null,target=-1,gen=0,mapOn=false,zoomEl=null,portalEl=null,portalAt=0,slow=0;const cams=['track','dolly','orbit','canvas'];
const live=()=>on&&presenting&&!editing&&!RM2.matches&&!!DK.dataset.motion,level=()=>DK.dataset.motionLevel||'standard';
/* 스프링(튕김 없는 감속) 곡선 */
const spring=(()=>{const p=[];for(let i=0;i<=24;i++){const t=i/24,x=1-Math.exp(-7.2*t)*(1+7.2*t*.62);p.push(Math.min(1,x/ (1-Math.exp(-7.2)*(1+7.2*.62))).toFixed(4))}return 'linear('+p.join(',')+')'})();
let EZ='cubic-bezier(.16,1,.3,1)';try{document.createElement('i').animate([],{duration:1,easing:spring});EZ=spring}catch(_){}
/* ----- 쪽의 위치(섹션 = 행, 섹션 안 순서 = 열) ----- */
const pos=(()=>{let k=null,r=-1,c=0;return wraps.map((w,i)=>{const s=info[i].sec+'|'+info[i].name,key=w.firstElementChild.matches('.cover,.agenda-page')?'start':s;if(key!==k){k=key;r++;c=0}else c++;return{r,c}})})();
/* ----- 이어지는 선 ----- */
function thread(i){const s=wraps[i].firstElementChild;let t=s.querySelector(':scope>.mo-thread');if(s.matches('.timer-page,.has-art,.has-video,[data-scene]')){t&&t.remove();return null}if(!t){t=document.createElement('i');t.className='mo-thread';t.setAttribute('aria-hidden','true');s.appendChild(t)}
 const R=s.getBoundingClientRect(),k=R.width/s.offsetWidth||1,rel=e=>{const r=e.getBoundingClientRect();return{x:(r.left-R.left)/k-s.clientLeft,y:(r.top-R.top)/k-s.clientTop,w:r.width/k,h:r.height/k}},set=(x,y,w,h)=>{t.style.cssText='left:'+x+'px;top:'+y+'px;width:'+w+'px;height:'+h+'px'};
 let e;if((e=s.querySelector('.cover-label'))){const r=rel(e);set(r.x,r.y,Math.min(120,r.w),4)}
 else if((e=s.querySelector('.thanks-rule'))){const r=rel(e);set(r.x,r.y,r.w,r.h)}
 else if((e=s.querySelector('.divider h2,.div-body h2'))){const r=rel(e);set(r.x,r.y-14,Math.min(120,r.w),5)}
 else if((e=s.querySelector('.agenda-top'))){const r=rel(e);set(r.x,r.y+r.h-3,r.w,3)}
 else if((e=s.querySelector(':scope>header'))){const r=rel(e);set(r.x,r.y+r.h-3,Math.max(24,r.w*(i+1)/wraps.length),4)}
 else{t.remove();return null}return t}
/* ----- 앞뒤 쪽에서 이어질 개체 찾기 ----- */
const NUM='.stage-num,.stage-pair strong,.metric strong,.outcome-num strong,.year-count strong,.target h3 strong,.total-band>b,.funnel .st strong,.target-band>strong,.trend-x b,.colchart b';
const tx=e=>(e.textContent||'').replace(/\s+/g,' ').trim(),digits=e=>{const m=tx(e).match(/\d[\d,.]*/);return m?m[0]:''};
function uniq(root,sel,f){const m=new Map(),bad=new Set();root.querySelectorAll(sel).forEach(e=>{if(!e.offsetWidth||hidden(e))return;const k=f(e);if(!k)return;m.has(k)?bad.add(k):m.set(k,e)});bad.forEach(k=>m.delete(k));return m}
function keysOf(w,m){const s=w.firstElementChild,o=new Map(),add=(k,e,c)=>{if(e&&e.offsetWidth&&!o.has(k))o.set(k,[e,c])};
 const t=s.querySelector(':scope>.mo-thread');add('thread',t,'mo-k mo-box');
 uniq(s,'[data-key]',e=>e.dataset.key).forEach((e,k)=>add('k:'+k,e,e.matches('h1,h2,h3,strong,b,span,p,em')?'mo-k':'mo-k mo-box'));
 const dn=s.querySelector('.div-num');if(dn&&!dn.querySelector('.mo-num')){const q=document.createElement('span');q.className='mo-num';q.append(...dn.childNodes);dn.append(q)}const n=s.querySelector('header .section-number')||(dn&&dn.querySelector('.mo-num'));if(n)add('sec:'+tx(n),n,'mo-k');
 s.querySelectorAll('.agenda a>b').forEach(b=>add('sec:'+tx(b),b,'mo-k'));
 if(!m||m==='track'){const nm=s.querySelector('header .section-name')||s.querySelector('.divider h2');if(nm)add('name:'+tx(nm),nm,'mo-k');s.querySelectorAll('.agenda a strong').forEach(b=>add('name:'+tx(b),b,'mo-k'))}
 const lg=s.querySelector('img.logo');add('logo',lg,'mo-k');
 uniq(s,NUM,digits).forEach((e,k)=>{if(k.length>1)add('num:'+k,e,'mo-k')});return o}
const vname=k=>'mo-'+[...k].map(c=>c.codePointAt(0).toString(36)).join('-');
const mark=(e,k,c)=>{e.style.viewTransitionName=vname(k);e.style.viewTransitionClass=c;if(/^(H1|H2|H3)$/.test(e.tagName)||e.matches('.section-name,.metric strong,.year-count strong'))e.classList.add('mo-fit')},unmark=e=>{e.style.removeProperty('view-transition-name');e.style.removeProperty('view-transition-class');e.classList.remove('mo-fit');if(!e.getAttribute('style'))e.removeAttribute('style')};
/* ----- 쪽 안의 등장: 카메라가 움직인 방향에서, 가까운 것은 크게 먼 것은 작게(깊이) ----- */
let anims=[],splits=[];
function stopIn(){anims.forEach(a=>{try{a.cancel()}catch(_){}});anims=[];splits.forEach(([e,h])=>{if(e.querySelector('.mo-w'))e.innerHTML=h});splits=[]}
const tidy=()=>{document.querySelectorAll('.mo-thread').forEach(e=>e.remove());document.querySelectorAll('.mo-num').forEach(e=>e.replaceWith(...e.childNodes))};
const an=(e,kf,o)=>{const a=e.animate(kf,{duration:720,easing:EZ,fill:'backwards',...o});anims.push(a);return a};
function words(e,base){const h=e.innerHTML;splits.push([e,h]);let n=0;const walk=p=>[...p.childNodes].forEach(c=>{if(c.nodeType===3){const f=document.createDocumentFragment();c.textContent.split(/(\s+)/).forEach(t=>{if(!t)return;if(/^\s+$/.test(t)){f.append(t);return}const o=document.createElement('span');o.className='mo-w';const i=document.createElement('span');i.textContent=t;o.append(i);f.append(o);an(i,[{transform:'translateY(105%)'},{transform:'none'}],{delay:base+55*n++,duration:680})});c.replaceWith(f)}else if(c.nodeType===1&&c.tagName!=='BR')walk(c)});walk(e);
 const last=anims[anims.length-1];last&&last.finished.then(()=>{if(e.querySelector('.mo-w')){e.innerHTML=h;splits=splits.filter(x=>x[0]!==e)}}).catch(()=>{})}
function enter(w,skip,mx,my,base){const s=w.firstElementChild,lv=level(),amp=lv==='calm'?.5:lv==='bold'?1.35:1,used=new Set(skip),busy=e=>hidden(e)||e.closest('[data-anim],[data-step]:not(.is-on)')||[...used].some(u=>u===e||u.contains(e)),free=q=>[...s.querySelectorAll(q)].filter(e=>e.offsetWidth&&!busy(e));
 const pan=(d,sc)=>'translate('+(mx*d*amp).toFixed(1)+'px,'+(my*d*amp+(mx||my?0:d*amp)).toFixed(1)+'px) scale('+sc+')';
 free(':scope>h2,.cover h1,.statement blockquote,.stage-word,.thanks-main h2,.divider h2').forEach(e=>{if(e.closest('.cover')||lv!=='calm')words(e,base);else an(e,[{opacity:0,transform:pan(26,1)},{opacity:1,transform:'none'}],{delay:base})});
 free('.cover-label,.cover-sub,.cover-top>*,.cover-bottom>*,.thanks-main>p,.div-body>span,.stage-kicker,.stage-pair span,.stage-src').forEach((e,i)=>an(e,[{opacity:0,transform:pan(18,1)},{opacity:1,transform:'none'}],{delay:base+160+60*i}));
 /* 카드·줄: 차례로 */
 const groups=['.metrics>*','.improve-grid>*','.summary-key','.summary-why>*','.outcomes>*','.options>*','.years>*','.closing-grid>*','.three-cols>*','.two-cols>*','.facts>*','.target-grid>*','.demand-inputs>*','.curriculum-result','.ba>*','.press>*','.agenda>a','.div-list>li','.timeline>*','.org-top','.org-row>*','.org-base','.milestones>*','.day-flow>*','.funnel>*','.experiment-grid>*','.side','.intro','.banner','.partners','.callout','.tour>*','.trend-x>*','.col-x>*','.qr-panel'];
 let n=0;free(groups.join(',')).forEach(e=>{if(e.parentElement.closest&&groups.some(g=>{const p=e.parentElement.closest(g.replace(/>\*$/,''));return false}))return;an(e,[{opacity:0,transform:pan(54,.97)},{opacity:1,transform:'none'}],{delay:base+140+68*Math.min(n++,9)})});
 free('tbody tr').forEach((e,i)=>an(e,[{opacity:0,clipPath:'inset(0 100% 0 0)'},{opacity:1,clipPath:'inset(0 0 0 0)'}],{delay:base+260+60*i,duration:560}));
 free('thead tr').forEach(e=>an(e,[{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],{delay:base+200,duration:560}));
 free('.band,.total-band,.target-band,.feedback,.ask,.note,.next,.learning,.list-box,.bottom-line').forEach((e,i)=>an(e,[{opacity:0,clipPath:'inset(0 100% 0 0)'},{opacity:1,clipPath:'inset(0 0 0 0)'}],{delay:base+460+70*i,duration:620}));
 /* 도표: 막대는 자라고 선은 그려진다 */
 free('.bar span,.bar i').forEach((e,i)=>an(e,[{transform:'scaleX(0)',transformOrigin:'left'},{transform:'none',transformOrigin:'left'}],{delay:base+380+80*i,duration:900}));
 free('.colchart i,.funnel .bx i').forEach((e,i)=>an(e,[{transform:'scaleY(0)',transformOrigin:'bottom'},{transform:'none',transformOrigin:'bottom'}],{delay:base+260+90*i,duration:900}));
 s.querySelectorAll('.trend .ln').forEach((e,i)=>{if(busy(e))return;an(e,[{clipPath:'inset(-20px 100% -20px 0)'},{clipPath:'inset(-20px 0 -20px 0)'}],{delay:base+280+650*i,duration:800,easing:'cubic-bezier(.5,0,.2,1)'})});
 s.querySelectorAll('.trend .pt').forEach((e,i)=>an(e,[{transform:'scale(0)',transformBox:'fill-box',transformOrigin:'center'},{transform:'none',transformBox:'fill-box',transformOrigin:'center'}],{delay:base+320+190*i,duration:420}));
 free('.org-line').forEach(e=>an(e,[{transform:'scaleY(0)',transformOrigin:'top'},{transform:'none',transformOrigin:'top'}],{delay:base+200,duration:400}));
 free('.curriculum-simple .demand-arrow,.ba>b,.milestones i').forEach((e,i)=>an(e,[{opacity:0,transform:'translateX(-22px)'},{opacity:1,transform:'none'}],{delay:base+360+80*i}));
 free('figure img,.cjs,.ec').forEach(e=>an(e,[{clipPath:'inset(0 0 100% 0)'},{clipPath:'inset(0 0 0 0)'}],{delay:base+200,duration:820}));
 if(!s.querySelector('[data-count]'))free('.stage-num,.stage-pair strong,.metric strong,.outcome-num strong,.year-count strong').slice(0,3).forEach(e=>setTimeout(()=>presenting&&wraps[current]===w&&countUp(e),base+160));}
const resetNums=()=>document.querySelectorAll(NUM).forEach(e=>{if(e._fin===undefined)return;cancelAnimationFrame(e._raf);const t=[...e.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(t)t.textContent=e._fin});
/* ----- 장면 전환 ----- */
const _show=show,_animIn=animIn,_fxEnter=fxEnter,_stepGo=stepGo,_setPresent=setPresent,_fit=fit,_clean=cleanHtml;
animIn=(w,d)=>{if(live()&&can)return;_animIn(w,d)};fxEnter=w=>{if(live())return;_fxEnter(w)};
function cam(i,j){const s=wraps[j].firstElementChild.dataset.transition,b=wraps[i].firstElementChild.dataset.transition;const m=j>i?s:b;if(m==='none')return'none';if(cams.includes(m))return m;const base=DK.dataset.motion;if(base==='track'&&pos[i].r!==pos[j].r&&level()==='bold')return'canvas';return base}
addEventListener('keydown',e=>{if(e.key.toLowerCase()==='v'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!editing&&!(e.target.closest&&e.target.closest('input,textarea,select,[contenteditable=true]'))){e.preventDefault();openNotes()}});
function go(j,raw){if(vt&&target===j&&j!==current)return;const i=current,back=j<i,m=cam(i,j);if(m==='none'||!can)unzoom(true);if(vt)try{vt.skipTransition()}catch(_){}
 if(m==='none'||!can){stopIn();_show(j,true);if(back&&!raw)stepEnter(current,true);enter(wraps[current],[],0,0,0);return}
 target=j;const g=++gen,a=wraps[i],b=wraps[j];stopIn();resetNums();let mx=0,my=0;if(pos[i].r===pos[j].r)mx=back?-1:1;else my=back?-1:1;if(m==='orbit'){mx=back?-1:1;my=0}
 let p=null;if(!back&&portalEl&&Date.now()-portalAt<600&&a.contains(portalEl))p=portalEl;else if(!back&&j===i+1){const q=a.querySelector('[data-portal]');if(q&&q.offsetWidth&&!hidden(q))p=q}portalEl=null;
 H.style.setProperty('--mx',mx);H.style.setProperty('--my',my);H.dataset.moLevel=level();H.dataset.mo=p?'portal':m==='dolly'&&back?'dolly-back':m;H.classList.add('mo-run');H.classList.toggle('mo-portal',!!p);
 thread(i);const A=keysOf(a,m),done=[];
 /* 다음 쪽을 보이지 않게 잠깐 펼쳐 양쪽에 다 있는 개체만 잇는다(한쪽에만 있는 것은 장면과 함께 움직인다) */
 b.querySelectorAll('[data-step]').forEach(e=>e.classList.toggle('is-on',back));b.style.cssText+=';display:block!important;position:absolute;visibility:hidden';thread(j);const B=new Set(keysOf(b,m).keys());['display','position','visibility'].forEach(q=>b.style.removeProperty(q));[...A.keys()].forEach(k=>{if(!B.has(k))A.delete(k)});
 if(p){const R=a.getBoundingClientRect(),r=p.getBoundingClientRect();H.style.setProperty('--px',((r.left+r.width/2-R.left)/R.width*100)+'%');H.style.setProperty('--py',((r.top+r.height/2-R.top)/R.height*100)+'%');a.classList.add('mo-from');p.style.viewTransitionName='mo-sheet';done.push(p)}
 else A.forEach(([e,c],k)=>{mark(e,k,c);done.push(e)});
 let shared=[],f0=performance.now(),fr=0;
 vt=document.startViewTransition(()=>{if(g!==gen)return;unzoom(true);done.forEach(unmark);a.classList.remove('mo-from');_show(j,true);if(back&&!raw)stepEnter(current,true);thread(j);const N=p?new Map():keysOf(b,m);
  N.forEach(([e,c],k)=>{if(!A.has(k))return;const o=A.get(k);mark(e,k,o[1]!==c&&/mo-box/.test(o[1]+c)?'mo-k mo-box':c);shared.push(e)});
  if(g===gen)enter(b,shared,m==='dolly'||m==='canvas'||p?0:mx,m==='dolly'||m==='canvas'||p?0:my,p?200:m==='canvas'?300:m==='track'?40:120)});
 const v=vt;v.ready.then(()=>{const tick=()=>{if(vt!==v)return;fr++;requestAnimationFrame(tick)};requestAnimationFrame(tick);f0=performance.now()}).catch(()=>{});
 v.finished.catch(()=>{}).then(()=>{shared.forEach(unmark);done.forEach(unmark);if(g!==gen)return;const el=performance.now()-f0;if(el>400&&fr/el*1000<20&&document.hasFocus()){if(++slow>=3){on=false;BC.remove('mo');flash('이 PC에서 모션이 느려 기본 전환으로 바꿨습니다 · N으로 다시 켜기',3500)}}else slow=0;H.classList.remove('mo-run','mo-portal');delete H.dataset.mo;vt=null;target=-1})}
show=function(i,raw){const j=Math.max(0,Math.min(wraps.length-1,i));if(mapOn){mapOn=false;BC.remove('mo-map')}if(!live()||j===current){_show(i,raw);return}const d=i-current;document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close());if(!raw&&(d===1||d===-1)&&stepGo(d))return;go(j,raw)};
/* ----- 줌: 카메라가 개체로 다가감 ----- */
function zoomTo(el,spot){const w=wraps[current],s=w.firstElementChild;if(!w.contains(el))return;const t0=w.style.transform;w.classList.remove('mo-cam');w.style.transform='';const R=w.getBoundingClientRect(),r=el.getBoundingClientRect(),vw=innerWidth,vh=innerHeight,max=level()==='calm'?1.7:2.4,k=Math.max(1.12,Math.min(max,vw*.74/r.width,vh*.66/r.height)),cx=r.left+r.width/2-R.left,cy=r.top+r.height/2-R.top;
 let x=vw/2-R.left-cx*k,y=vh/2-R.top-cy*k;const minX=vw-R.left-R.width*k,minY=vh-R.top-R.height*k;if(R.width*k>vw)x=Math.min(-R.left,Math.max(minX,x));if(R.height*k>vh)y=Math.min(-R.top,Math.max(minY,y));
 w.style.transform=t0;void w.offsetWidth;w.classList.add('mo-cam','mo-zoomed');w.style.transform=spot?'':'translate('+x+'px,'+y+'px) scale('+k+')';s.querySelectorAll('.mo-dim').forEach(e=>e.classList.remove('mo-dim'));let p=el;while(p&&p!==s){[...p.parentElement.children].forEach(c=>{if(c!==p&&!c.matches('.scene-bg,.mo-thread,script'))c.classList.add('mo-dim')});p=p.parentElement;if(p&&p.matches('main'))break}zoomEl=el}
function unzoom(now){if(!zoomEl)return false;const w=zoomEl.closest('.sheet-wrap');zoomEl=null;if(now)w.classList.remove('mo-cam');w.style.transform='';w.classList.remove('mo-zoomed');w.querySelectorAll('.mo-dim').forEach(e=>e.classList.remove('mo-dim'));if(!now)setTimeout(()=>w.classList.remove('mo-cam'),1000);return true}
/* 클릭 순서: data-step(등장)과 data-zoom(줌)을 함께 센다 */
const zooms=w=>[...w.querySelectorAll('[data-zoom],[data-spot]')].map(e=>+(e.dataset.zoom||e.dataset.spot)||1),cuesOf=w=>+w.firstElementChild.dataset.cues||0,valsOf=w=>[...new Set([...stepVals(w),...zooms(w),...Array.from({length:cuesOf(w)},(_,i)=>i+1)])].sort((a,b)=>a-b);
stepGo=d=>{const w=wraps[current];if(!live()||!(zooms(w).length||cuesOf(w))){const r=_stepGo(d);notify();return r}const vals=valsOf(w);if(w._zi===undefined)w._zi=0;const zAt=v=>[...w.querySelectorAll('[data-zoom]')].find(e=>(+e.dataset.zoom||1)===v),sAt=v=>[...w.querySelectorAll('[data-spot]')].find(e=>(+e.dataset.spot||1)===v),has=v=>stepVals(w).includes(v),cam=()=>{const v=w._zi>0?vals[w._zi-1]:null,z=v!=null&&zAt(v),q=v!=null&&!z&&sAt(v);z?zoomTo(z):q?zoomTo(q,true):unzoom();notify()};
 if(d>0){if(w._zi>=vals.length){if(zoomEl&&!cuesOf(w)){unzoom();return true}return false}const v=vals[w._zi++];if(has(v))_stepGo(1);cam();return true}
 if(w._zi<=0)return false;const v=vals[--w._zi];if(has(v))_stepGo(-1);cam();return true};
const _stepEnter=stepEnter;stepEnter=(i,back)=>{const w=wraps[i];w._zi=back?valsOf(w).length:0;_stepEnter(i,back);notify()};
/* ----- 대본 창(V): 지금 할 말·다음 쪽·시간. 발표자만 보는 새 창 ----- */
let PV=null,t0=0;const SC=(()=>{try{return JSON.parse($('deck-script').textContent)}catch(_){return null}})();
const ms=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
function notify(){if(!PV||PV.closed||!SC)return;const d=PV.document,w=wraps[current],pg=SC.pages[current]||{l:[]},vals=valsOf(w),z=w._zi||0,k=live()&&cuesOf(w)?z:(z||[...w.querySelectorAll('[data-step].is-on')].reduce((m,e)=>Math.max(m,+e.dataset.step||0),0));
 d.getElementById('pg').textContent=(current+1)+' / '+wraps.length+' · '+(pg.t||'');const L=d.getElementById('ln');L.textContent='';pg.l.forEach(([c,t])=>{const p=d.createElement('p');p.textContent=t;p.className=c===k?'now':c<k?'past':c===k+1?'next':'';if(c>0){const b=d.createElement('b');b.textContent='클릭 '+c;p.prepend(b)}L.appendChild(p)});const n=L.querySelector('.now');n&&n.scrollIntoView({block:'center'});const nx=SC.pages[current+1];d.getElementById('nx').textContent=nx?'다음: '+nx.t:'마지막 쪽'}
function openNotes(){if(!SC){flash('이 덱에는 대본이 들어 있지 않습니다',1800);return}if(PV&&!PV.closed){PV.focus();return}PV=window.open('','ptpdeck-notes','width=720,height=620');if(!PV){flash('새 창이 막혀 대본 창을 열지 못했습니다',2500);return}const d=PV.document;d.open();d.write('<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>발표 대본</title><style>body{margin:0;background:#10151d;color:#e8edf4;font:19px/1.6 "Malgun Gothic","Apple SD Gothic Neo",sans-serif}header,footer{display:flex;justify-content:space-between;gap:16px;padding:12px 20px;background:#1a222e;font-size:16px}#ln{height:calc(100vh - 150px);overflow:auto;padding:14px 20px}p{margin:0 0 14px;color:#aeb9c7}p.past{color:#66717f}p.next{color:#d5e0ee}p.now{color:#fff;font-size:23px;font-weight:700}p b{margin-right:10px;padding:2px 8px;border-radius:6px;background:#2c3848;color:#cfe0f5;font-size:14px;font-weight:700}</style></head><body><header><span id="pg"></span><span id="tm"></span></header><div id="ln"></div><footer><span id="nx"></span><span>← → 넘기기</span></footer></body></html>');d.close();
 PV.addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(current+1)}else if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(current-1)}});notify()}
setInterval(()=>{if(PV&&!PV.closed&&SC){const e=PV.document.getElementById('tm');if(e)e.textContent=(t0?ms((Date.now()-t0)/1000):'0:00')+' / 예상 '+ms(SC.sec)}},500);
/* ----- 발표 시작·종료 ----- */
setPresent=function(v){if(!v&&presenting&&window.event&&window.event.type==='keydown'){if(mapOn){map(false);return}if(zoomEl){unzoom();return}}
 if(!v){if(vt)try{vt.skipTransition()}catch(_){}stopIn();unzoom(true);resetNums();if(mapOn){mapOn=false;BC.remove('mo-map')}BC.remove('mo');tidy()}
 const was=presenting;if(v&&!was)t0=Date.now();_setPresent(v);if(v&&presenting&&!was&&live()){BC.add('mo');requestAnimationFrame(()=>{fit();thread(current);stopIn();enter(wraps[current],[],0,0,120)})}};
$('mode').onclick=()=>setPresent(!presenting);
cleanHtml=function(){stopIn();unzoom(true);resetNums();tidy();H.classList.remove('mo-run','mo-portal');delete H.dataset.mo;delete H.dataset.moLevel;['--mx','--my','--px','--py'].forEach(p=>H.style.removeProperty(p));if(!H.getAttribute('style'))H.removeAttribute('style');return _clean()};
addEventListener('resize',()=>{if(mapOn)fit();else if(zoomEl)unzoom(true)});
addEventListener('beforeprint',()=>{stopIn();unzoom(true);resetNums()});
/* ----- 전체 지도(O) ----- */
fit=function(){if(!mapOn){_fit();if(presenting&&BC.contains('mo')&&!vt)thread(current);return}const[W,Hh]=pageSize(),n=wraps.length;let best=0,bc=1;for(let c=1;c<=n;c++){const r=Math.ceil(n/c),k=Math.min((innerWidth-60-18*(c-1))/(W*c),(innerHeight-60-18*(r-1))/(Hh*r));if(k>best){best=k;bc=c}}best=Math.max(best,.12);DK.style.setProperty('--mc',bc);wraps.forEach(w=>{w.style.width=W*best+'px';w.style.height=Hh*best+'px';w.firstElementChild.style.transform='scale('+best+')'})};
function map(v){if(v===mapOn||!presenting)return;unzoom(true);stopIn();const f=()=>{mapOn=v;BC.toggle('mo-map',v);if(!v)DK.style.removeProperty('--mc');fit()};if(!can||RM2.matches){f();return}H.dataset.mo='map';H.classList.add('mo-run');const t=document.startViewTransition(f);t.finished.catch(()=>{}).then(()=>{H.classList.remove('mo-run');delete H.dataset.mo})}
addEventListener('pointerdown',e=>{const a=e.target.closest&&e.target.closest('.agenda a,.div-list a,[data-portal]');if(a&&presenting){portalEl=a;portalAt=Date.now()}if(mapOn&&e.target.closest&&e.target.closest('#deck'))e.stopPropagation()},true);
addEventListener('click',e=>{if(!presenting||editing||!live())return;const a=e.target.closest&&e.target.closest('.agenda a,.div-list a');if(a){portalEl=a;portalAt=Date.now()}
 if(mapOn){const w=e.target.closest&&e.target.closest('.sheet-wrap');if(w){e.preventDefault();e.stopPropagation();const i=wraps.indexOf(w);if(i===current)map(false);else{H.dataset.mo='map';H.classList.add('mo-run');const t=can?document.startViewTransition(()=>{mapOn=false;BC.remove('mo-map');_show(i,true);thread(i)}):null;if(t)t.finished.catch(()=>{}).then(()=>{H.classList.remove('mo-run');delete H.dataset.mo});else{map(false);_show(i,true)}}}return}
 if((e.ctrlKey||e.metaKey)&&tool==='none'){const s=e.target.closest&&e.target.closest('.sheet');if(!s)return;e.preventDefault();e.stopPropagation();if(zoomEl){unzoom();return}const c=e.target.closest('article,figure,table,.metric,.option,.summary-key,.side,.trend,.colchart,.funnel,.org,.band,main>*')||e.target;zoomTo(c)}},true);
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||!presenting||editing||(e.target.closest&&e.target.closest('input')))return;const c=e.key.toLowerCase();if(c==='o'){e.preventDefault();map(!mapOn)}else if(c==='j'&&DK.dataset.motion){on=!on;slow=0;if(!on){unzoom(true);stopIn();tidy()}BC.toggle('mo',on);if(on)thread(current);flash(on?'모션 켜짐':'모션 꺼짐 · 기본 전환',1400)}});
/* ----- 편집 막대: 카메라·줌·이어짐 ----- */
{const t=$('trans');if(t){[['track','카메라: 이동'],['dolly','카메라: 다가감'],['orbit','카메라: 회전'],['canvas','카메라: 지도 이동']].forEach(([v,n])=>{if(![...t.options].some(o=>o.value===v))t.add(new Option(n,v))});
 const g=document.createElement('div');g.className='grp mo-ed';g.innerHTML='<select id="mozoom" title="이 개체로 카메라가 다가가는 클릭 순서" aria-label="카메라 줌 순서"><option value="">줌 없음</option><option value="1">줌: 클릭 1</option><option value="2">줌: 클릭 2</option><option value="3">줌: 클릭 3</option><option value="4">줌: 클릭 4</option></select><input id="mokey" placeholder="이어짐 이름" title="앞뒤 쪽 개체에 같은 이름을 주면 이어져 움직입니다" aria-label="이어짐 이름" style="width:104px;height:34px;padding:0 8px;border:1px solid #e3e9f0;border-radius:9px;font:inherit;font-size:15px">';
 document.querySelectorAll('.mo-ed').forEach(x=>x.remove());t.parentElement.after(g);const z=$('mozoom'),k=$('mokey'),_sync=fxSync;fxSync=function(){_sync();z.disabled=k.disabled=!sel;z.value=sel&&sel.dataset.zoom||'';if(document.activeElement!==k)k.value=sel&&sel.dataset.key||''};/* 사람이 편집 막대에서 고친 효과는 연출 도구가 다시 붙일 때 덮어쓰지 않게 표시를 뗀다 */const _set=fxSet;fxSet=function(el,k,v){_set(el,k,v);const d=(el.dataset.dir||'').split(' ').filter(x=>x&&x!==k);if(el.dataset.dir!==undefined){if(d.length)el.dataset.dir=d.join(' ');else delete el.dataset.dir}};z.onchange=()=>sel&&fxSet(sel,'data-zoom',z.value);k.onchange=()=>sel&&fxSet(sel,'data-key',k.value.trim());k.addEventListener('keydown',e=>{e.stopPropagation();if(e.key==='Enter'){k.onchange();k.blur()}});fxSync()}}
{const ks=$('keys');if(ks){const c=ks.querySelector('.cols');if(c&&!c.querySelector('.mo-keys'))c.insertAdjacentHTML('beforeend','<section class="mo-keys"><div class="sub">모션</div><dl><dt><kbd>O</kbd></dt><dd>전체 지도</dd><dt><kbd>Ctrl</kbd> 클릭</dt><dd>그 개체로 줌 · 다시 누르면 복귀</dd><dt><kbd>V</kbd></dt><dd>발표 대본 창</dd><dt><kbd>J</kbd></dt><dd>모션 켜기 · 끄기</dd></dl></section>')}}
if(presenting&&live()){BC.add('mo');thread(current)}
window.deckMotion={state:()=>({on,can,mapOn,zoom:!!zoomEl,running:!!vt,current,motion:DK.dataset.motion}),keys:i=>[...keysOf(wraps[i]).keys()],cue:()=>({page:current+1,at:wraps[current]._zi||0,of:valsOf(wraps[current]).length,lit:zoomEl?(zoomEl.textContent||'').trim().slice(0,12):''})};
})();
