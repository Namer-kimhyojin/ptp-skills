document.documentElement.classList.add('js');const wraps=[...document.querySelectorAll('.sheet-wrap')],$=id=>document.getElementById(id);let current=0,presenting=false,editing=false,typing=null,sel=null,drag=null,box=null;const undoStack=[];let dirty=false;const markDirty=v=>{dirty=v;const s=document.getElementById('save');if(s){s.classList.toggle('dirty',v);s.title=v?'저장하지 않은 변경 있음 · 편집본 저장 (Ctrl+S)':'편집본 저장 (Ctrl+S)'}};undoStack.push=function(...a){markDirty(true);return Array.prototype.push.apply(this,a)};
/* 쪽 크기는 늘 화면에 그려지는 숨은 측정 상자(#szp, 크기 = --sw × --sh)로 잰다. 발표 중에는 지금 쪽 말고는 모두 숨겨져(display:none) 크기가 0으로 재지므로, 쪽을 직접 재면 배율이 깨진다 */
let pageW=0,pageH=0;function pageSize(){let p=document.getElementById('szp');if(!p){p=document.createElement('div');p.id='szp';p.setAttribute('aria-hidden','true');p.style.cssText='position:absolute;left:-10000px;top:0;width:var(--sw);height:var(--sh);visibility:hidden;pointer-events:none';document.body.appendChild(p)}const w=p.offsetWidth,h=p.offsetHeight;if(w>0&&h>0){pageW=w;pageH=h}return[pageW,pageH]}
function fit(){const [W,H]=pageSize();if(!W||!H)return;const tb=document.querySelector('.toolbar'),tbh=tb?tb.offsetHeight:0,vp=document.getElementById('vp'),VW=vp&&vp.clientWidth||innerWidth,VH=vp&&vp.clientHeight||innerHeight,sc=presenting?Math.min(VW/W,VH/H):Math.min(1,Math.max(300,innerWidth-32)/W,Math.max(240,innerHeight-tbh-30)/H);if(!isFinite(sc)||sc<=0)return;document.documentElement.style.setProperty('--tbh',tbh+'px');for(const w of wraps){w.style.width=(W*sc)+'px';w.style.height=(H*sc)+'px';w.firstElementChild.style.transform='scale('+sc+')'}$('count').textContent=(current+1)+' / '+wraps.length;{const q=document.getElementById('pbcount');if(q)q.textContent=(current+1)+' / '+wraps.length}placeBox();redraw()}
function show(i,raw){document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close());const dd=i-current;if(presenting&&!raw&&(dd===1||dd===-1)&&stepGo(dd))return;const prev=current;current=Math.max(0,Math.min(wraps.length-1,i));wraps.forEach((w,j)=>w.classList.toggle('active',j===current));if(presenting&&prev!==current){animIn(wraps[current],Math.abs(current-prev)>1?0:current-prev);stepEnter(current,dd===-1&&!raw)}if(!presenting){navLock=Date.now()+900;wraps[current].scrollIntoView({behavior:'smooth',block:'start'})}try{history.replaceState(null,'','#p'+(current+1))}catch(_){}typeof fxSync==='function'&&editing&&fxSync();fit()}
$('prev').onclick=()=>show(current-1);$('next').onclick=()=>show(current+1);
$('print').onclick=()=>window.print();addEventListener('resize',fit);addEventListener('beforeprint',()=>{endTyping();sel=null;placeBox()});
/* 보기 화면의 현재 쪽 = 툴바 바로 아래에 가장 가까운 쪽(여러 쪽이 한 화면에 보여도 맨 위 쪽) */
let navLock=0;function syncCur(){if(presenting||Date.now()<navLock)return;const tb=(document.querySelector('.toolbar')||{}).offsetHeight||0;let b=0,bd=1e9;wraps.forEach((w,i)=>{const d=Math.abs(w.getBoundingClientRect().top-tb);if(d<bd){bd=d;b=i}});current=b;$('count').textContent=(current+1)+' / '+wraps.length}
const obs=new IntersectionObserver(syncCur,{threshold:[0,.5,1]});wraps.forEach(w=>obs.observe(w));addEventListener('scroll',()=>{clearTimeout(obs._t);obs._t=setTimeout(syncCur,120)},{passive:true});
/* ===== 편집 모드: 글 수정 · 이동 · 크기(글자 비례) ===== */
const scaleOf=s=>s.getBoundingClientRect().width/s.offsetWidth||1;
const hasText=n=>[...n.childNodes].some(c=>c.nodeType===3&&c.textContent.trim());
function pick(t,sheet){let el=t.nodeType===1?t:t.parentElement;while(el&&el!==sheet){if(el.tagName==='IMG'||el.classList.contains('tbox')||el.matches('figure.cjs,figure.ec,figure.qr')||hasText(el)){while(el.parentElement&&el.parentElement!==sheet&&getComputedStyle(el).display==='inline')el=el.parentElement;return el}el=el.parentElement}return null}
function mkBox(){box=document.createElement('div');box.className='edit-box';for(const h of['nw','ne','sw','se','w','e']){const i=document.createElement('i');i.dataset.h=h;box.appendChild(i)}}
function placeBox(){if(!box)mkBox();if(!sel||!editing||!sel.isConnected){box.remove();return}const s=sel.closest('.sheet'),sr=s.getBoundingClientRect(),r=sel.getBoundingClientRect(),k=sr.width/s.offsetWidth;if(box.parentElement!==s)s.appendChild(box);box.style.left=((r.left-sr.left)/k-s.clientLeft)+'px';box.style.top=((r.top-sr.top)/k-s.clientTop)+'px';box.style.width=(r.width/k)+'px';box.style.height=(r.height/k)+'px'}
const setT=(el,x,y)=>{el.dataset.tx=x;el.dataset.ty=y;el.style.transform='translate('+x+'px,'+y+'px)'};
const snap=el=>({el,tx:el.dataset.tx,ty:el.dataset.ty,st:[el,...el.querySelectorAll('*')].map(n=>[n,n.getAttribute('style')])});
function doUndo(){const u=undoStack.pop();if(!u)return;if(u.fn){u.fn();sel=null;placeBox();return}for(const[n,s]of u.st)s===null?n.removeAttribute('style'):n.setAttribute('style',s);u.tx===undefined?delete u.el.dataset.tx:u.el.dataset.tx=u.tx;u.ty===undefined?delete u.el.dataset.ty:u.el.dataset.ty=u.ty;placeBox()}
function scaleFonts(el,f){undoStack.push(snap(el));for(const n of[el,...el.querySelectorAll('*')])n.style.fontSize=(parseFloat(getComputedStyle(n).fontSize)*f)+'px';placeBox()}
function select(el){sel=el;placeBox();typeof fxSync==='function'&&fxSync()}
function startTyping(el,e){if(el.tagName==='IMG')return;endTyping();typing=el;el.contentEditable='true';box&&box.classList.add('typing');el.focus();if(e&&document.caretRangeFromPoint){const r=document.caretRangeFromPoint(e.clientX,e.clientY);if(r){const s=getSelection();s.removeAllRanges();s.addRange(r)}}}
function endTyping(){if(!typing)return;const t=typing;typing=null;t.removeAttribute('contenteditable');t.normalize();box&&box.classList.remove('typing');if(!t.textContent.trim()&&t.classList.contains('tbox')){t.remove();sel=null}placeBox()}
function setEditing(on){if(on)setTool('none',true);if(on&&presenting)setPresent(false);editing=on;document.body.classList.toggle('editing',on);$('edit').querySelector('span').textContent=on?'편집 종료':'편집';$('edit').classList.toggle('edit-on',on);if(!on){endTyping();sel=null}else try{document.execCommand('defaultParagraphSeparator',false,'br')}catch(_){}placeBox();if(on)densUpdate()}
$('edit').onclick=()=>setEditing(!editing);
$('addtext').onclick=()=>{const s=wraps[current].firstElementChild,d=document.createElement('div');d.className='tbox';d.textContent='새 텍스트';s.appendChild(d);select(d);startTyping(d);getSelection().selectAllChildren(d)};
$('fdown').onclick=()=>sel&&scaleFonts(sel,.9);$('fup').onclick=()=>sel&&scaleFonts(sel,1.1);$('undo').onclick=doUndo;
function cleanHtml(){endTyping();sel=null;placeBox();countReset();const c=document.documentElement.cloneNode(true);c.removeAttribute('data-ui');c.querySelectorAll('.is-on,.timer.done,.fx-in,.a-run,.a-prev').forEach(n=>n.classList.remove('is-on','done','fx-in','a-run','a-prev'));c.querySelectorAll('[data-anim]').forEach(n=>{n.style.removeProperty('animation-delay');n.style.removeProperty('animation-duration');if(!n.getAttribute('style'))n.removeAttribute('style')});c.querySelectorAll('[style*="--fi"]').forEach(n=>{n.style.removeProperty('--fi');if(!n.getAttribute('style'))n.removeAttribute('style')});c.querySelectorAll('dialog[open]').forEach(n=>n.removeAttribute('open'));c.querySelectorAll('.edit-box,.dens,.ink,#trail,#laser,#penbar,#keys,#outline,#blank,#vp,#szp,#fsnote,.cjs-fb,.qr-fb,.ec-c,#prog,#crumb,#ckp,#pgn').forEach(n=>n.remove());c.querySelectorAll('.ck-bad').forEach(n=>n.classList.remove('ck-bad'));c.querySelector('body').className='';c.classList.remove('js');c.querySelectorAll('[contenteditable]').forEach(n=>n.removeAttribute('contenteditable'));c.querySelectorAll('.sheet').forEach(s=>s.style.removeProperty('transform'));c.querySelectorAll('.sheet-wrap').forEach(w=>{w.style.removeProperty('width');w.style.removeProperty('height');w.classList.remove('active')});return '<!doctype html>\n'+c.outerHTML}
function downloadHtml(name){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([cleanHtml()],{type:'text/html'}));a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
function saveHtml(){markDirty(false);downloadHtml((document.title||'deck')+'-편집본.html')}
$('save').onclick=saveHtml;
document.addEventListener('pointerdown',e=>{if(!editing)return;const h=e.target.closest&&e.target.closest('.edit-box i');if(h&&sel){e.preventDefault();const s=sel.closest('.sheet'),k=scaleOf(s),r=sel.getBoundingClientRect();if(getComputedStyle(sel.parentElement).display.includes('flex'))sel.style.flex='none';drag={t:'rs',h:h.dataset.h,x:e.clientX,y:e.clientY,k,w0:r.width/k,h0:r.height/k,tx:+sel.dataset.tx||0,ty:+sel.dataset.ty||0,fonts:[sel,...sel.querySelectorAll('*')].map(n=>[n,parseFloat(getComputedStyle(n).fontSize)]),sn:snap(sel)};return}
const sheet=e.target.closest&&e.target.closest('.sheet');if(!sheet){if(!e.target.closest('.toolbar,.edit-bar')){endTyping();sel=null;placeBox()}return}
if(typing&&typing.contains(e.target))return;endTyping();const el=pick(e.target,sheet);if(!el){sel=null;placeBox();return}e.preventDefault();select(el);drag={t:'mv',x:e.clientX,y:e.clientY,k:scaleOf(sheet),tx:+el.dataset.tx||0,ty:+el.dataset.ty||0,sn:snap(el)}},true);
document.addEventListener('pointermove',e=>{if(!drag||!sel)return;const dx=(e.clientX-drag.x)/drag.k,dy=(e.clientY-drag.y)/drag.k;if(!drag.pushed&&(Math.abs(dx)>1||Math.abs(dy)>1)){undoStack.push(drag.sn);drag.pushed=1}
if(drag.t==='mv')setT(sel,drag.tx+dx,drag.ty+dy);else{const L=drag.h.includes('w'),nw=Math.max(24,drag.w0+(L?-dx:dx));sel.style.width=nw+'px';if(L)setT(sel,drag.tx+(drag.w0-nw),drag.ty);if(sel.tagName==='IMG')sel.style.height=(drag.h0*nw/drag.w0)+'px';else if(drag.h.length===2){const f=nw/drag.w0;for(const[n,fs]of drag.fonts)n.style.fontSize=(fs*f)+'px'}}placeBox()});
document.addEventListener('pointerup',()=>{drag=null});
document.addEventListener('dblclick',e=>{if(!editing)return;const sheet=e.target.closest&&e.target.closest('.sheet');if(!sheet)return;const el=pick(e.target,sheet);if(el){select(el);startTyping(el,e)}});
document.addEventListener('focusout',e=>{if(typing&&e.target===typing)endTyping()});document.addEventListener('input',()=>placeBox());
addEventListener('keydown',e=>{if(!editing||/^(SELECT|OPTION)$/.test(e.target.tagName))return;const k=e.key,mod=e.ctrlKey||e.metaKey,stop=()=>{e.preventDefault();e.stopImmediatePropagation()};
if(mod&&k.toLowerCase()==='s'){stop();saveHtml();return}if(k==='Escape'){stop();if(typeof fxOpen==='function'&&fxOpen())fxPop(null);else if(typing)endTyping();else if(sel){sel=null;placeBox()}else setEditing(false);return}if(typing)return;
if(mod&&k.toLowerCase()==='z'){stop();doUndo();return}if(mod&&k.toLowerCase()==='v'&&clip){stop();pasteClip();return}if(!sel)return;if(mod&&k.toLowerCase()==='c'){stop();copySel();return}if(mod&&k.toLowerCase()==='d'){stop();dupSel();return}const st=e.shiftKey?10:1,M={ArrowLeft:[-st,0],ArrowRight:[st,0],ArrowUp:[0,-st],ArrowDown:[0,st]};
if(M[k]){stop();undoStack.push(snap(sel));setT(sel,(+sel.dataset.tx||0)+M[k][0],(+sel.dataset.ty||0)+M[k][1]);placeBox();return}
if(k==='Delete'||k==='Backspace'){stop();delSel();return}if(k==='Enter'){stop();startTyping(sel)}},true);
/* --- 기본 편집 · 개체 복사/삭제 --- */
let clip=null,clipSrc=null;
const cloneOf=el=>{const c=el.cloneNode(true);c.removeAttribute('contenteditable');c.querySelectorAll('[contenteditable]').forEach(n=>n.removeAttribute('contenteditable'));return c};
function delSel(){if(!sel||sel===typing)return;const el=sel,p=el.parentNode,nx=el.nextSibling;p.removeChild(el);undoStack.push({fn:()=>p.insertBefore(el,nx)});sel=null;placeBox()}
function copySel(){if(!sel)return;clip=cloneOf(sel);clipSrc=sel}
function dupSel(){if(!sel)return;const c=cloneOf(sel);setT(c,(+sel.dataset.tx||0)+16,(+sel.dataset.ty||0)+16);sel.after(c);undoStack.push({fn:()=>c.remove()});select(c)}
function pasteClip(){if(!clip)return;const s=wraps[current].firstElementChild,c=cloneOf(clip);setT(c,(+clip.dataset.tx||0)+16,(+clip.dataset.ty||0)+16);clip.dataset.tx=(+clip.dataset.tx||0)+16;clip.dataset.ty=(+clip.dataset.ty||0)+16;if(clipSrc&&clipSrc.isConnected&&s.contains(clipSrc))clipSrc.after(c);else(s.querySelector('main')||s).appendChild(c);undoStack.push({fn:()=>c.remove()});select(c)}
function upSel(){const p=sel&&sel.parentElement;if(p&&!p.classList.contains('sheet')&&p.tagName!=='MAIN')select(p)}
const range=()=>{const s=getSelection();return typing&&s.rangeCount&&!s.isCollapsed};
function styleAll(prop,val){if(!sel)return;undoStack.push(snap(sel));for(const n of[sel,...sel.querySelectorAll('*')])n.style[prop]=val;placeBox()}
function toggle(cmd,prop,on,off){if(range()){document.execCommand(cmd);return}if(!sel)return;styleAll(prop,(prop==='fontWeight'?parseInt(getComputedStyle(sel).fontWeight)>=700:prop==='fontStyle'?getComputedStyle(sel).fontStyle==='italic':getComputedStyle(sel).textDecorationLine.includes('underline'))?off:on)}
$('bold').onclick=()=>toggle('bold','fontWeight','800','400');$('ital').onclick=()=>toggle('italic','fontStyle','italic','normal');$('und').onclick=()=>toggle('underline','textDecoration','underline','none');
$('color').oninput=e=>styleAll('color',e.target.value);
$('aL').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='left');$('aC').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='center');$('aR').onclick=()=>sel&&(undoStack.push(snap(sel)),sel.style.textAlign='right');
$('up').onclick=upSel;$('dup').onclick=dupSel;$('del').onclick=delSel;
$('editbar').addEventListener('mousedown',e=>{if(!/^(INPUT|SELECT|OPTION)$/.test(e.target.tagName))e.preventDefault()});
$('help').onclick=()=>$('editbar').classList.toggle('help-on');
/* ===== 보기·발표 조작: 도구 · 쪽 넘김 · Esc를 한곳에서 관리 =====
 도구는 한 번에 하나: 없음 / 레이저 포인터(L, 보기·발표) / 펜(P, 보기·발표).
 쪽 넘김 — 키보드는 언제나 같다(← → PageUp/Down, 발표 중 Space·↑·↓, 숫자+Enter, Home/End, [ ], G 목차).
   마우스는 도구에 따라: 도구 없음 = 클릭(왼쪽 1/3 이전)·휠·드래그 / 포인터 = 더블클릭만(누른 채 움직이면 잔상 궤적) / 펜 = 필기 전용(펜 막대 ◀ ▶ 사용).
 Esc — 도움말·목차 닫기 → 도구 끄기 → 발표 종료, 한 번에 한 단계. 전체 화면에서는 Esc 키 잠금으로 브라우저가 먼저 가로채지 않게 한다. */
const BC=document.body.classList,inUI=t=>t.closest&&t.closest('.toolbar,#outline,#keys,#penbar,.edit-bar,#blank,.timer,.sim,dialog,.more');
let tool='none',toolOff=0,refs=false;
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.toolbar button');if(b)b.blur()});
const hint0=$('toast').innerHTML;let nb='',nt,ft;
function flash(m,ms){const k=$('toast');k.textContent=m;k.classList.add('on');clearTimeout(ft);ft=setTimeout(()=>{k.classList.remove('on');setTimeout(()=>k.innerHTML=hint0,350)},ms||1400)}
let barT;const bar=document.querySelector('.toolbar'),barShow=ms=>{bar.classList.add('show');clearTimeout(barT);barT=setTimeout(()=>bar.classList.remove('show'),ms)};
addEventListener('mousemove',e=>{if(!presenting)return;if(e.clientY<48)barShow(1500);else if(!bar.matches(':hover'))clearTimeout(barT),barT=setTimeout(()=>bar.classList.remove('show'),250)});
/* 발표 시작·종료 */
function lockEsc(){try{navigator.keyboard&&navigator.keyboard.lock&&navigator.keyboard.lock(['Escape']).catch(()=>{})}catch(_){}}
/* 전체 화면: 표준·webkit 모두 시도. 거부되거나 응답이 없으면(앱 미리보기 창·임베드·iPhone 등) 0.9초 뒤 안내를 띄운다 */
const fsEl=()=>document.fullscreenElement||document.webkitFullscreenElement;document.addEventListener('click',e=>{if(!e.target.closest)return;const b=e.target.closest('.toolbar button,#prev,#next');if(b)document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close())},true);let fsT=0,fsTry=0,autoP=false;
const fsn=document.createElement('div');fsn.id='fsnote';fsn.setAttribute('role','status');document.body.appendChild(fsn);
function inFrame(){try{return window.self!==window.top}catch(_){return true}}
function goFull(){const d=document.documentElement,f=d.requestFullscreen||d.webkitRequestFullscreen;let r;try{r=f&&f.call(d,{navigationUI:'hide'})}catch(_){}if(r&&r.then)r.then(lockEsc,()=>{});clearTimeout(fsT);fsT=setTimeout(()=>{if(presenting&&!fsEl())fsFail()},900)}
function fsFail(){fsTry++;const fr=inFrame();refs=!fr&&fsTry<2;if(autoP){autoP=false;if(!fr){flash('화면을 한 번 클릭하면 전체 화면으로 바뀝니다',4000);return}}
fsn.innerHTML=fr?'<span>이 창(미리보기·임베드)에서는 전체 화면이 막혀 있습니다</span><button type="button" data-a="new">새 창에서 열기</button><button type="button" class="x" data-a="x">닫기</button>':'<span>브라우저가 전체 화면을 막았습니다 · <b>F11</b>(맥 <b>Ctrl+Cmd+F</b>)로 켜 주세요</span><button type="button" class="x" data-a="x">닫기</button>';fsn.classList.add('on')}
fsn.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;fsn.classList.remove('on');if(b.dataset.a==='new')openNew()});
function openNew(){const h='#p'+(current+1)+'-present',url=/^(https?|file):/.test(location.href)?location.href.split('#')[0]+h:URL.createObjectURL(new Blob([cleanHtml()],{type:'text/html'}))+h;let w=null;try{w=window.open(url,'_blank')}catch(_){}if(!w){downloadHtml((document.title||'deck')+'.html');flash('새 창이 막혀 파일을 내려받았습니다 · 내려받은 파일을 브라우저로 열어 발표하세요',5000)}}
function setPresent(on){if(on&&editing)setEditing(false);if(on===presenting)return;presenting=on;BC.toggle('present',on);$('mode').querySelector('span').textContent=on?'발표 종료':'발표 시작';$('mode').title=on?'발표 종료 (Esc)':'발표 시작 (F)';bar.classList.remove('show');refs=false;
if(!on){setTool('none',true);toc(false);ky.classList.remove('open');try{navigator.keyboard&&navigator.keyboard.unlock()}catch(_){}clearTimeout(fsT);fsn.classList.remove('on');if(fsEl())try{(document.exitFullscreen||document.webkitExitFullscreen).call(document)}catch(_){}}else if(!fsEl())goFull();
{const k=$('toast');k.innerHTML=hint0;k.classList.toggle('on',on);clearTimeout(ft);if(on)ft=setTimeout(()=>k.classList.remove('on'),4000)}if(on)stepEnter(current,false);else countReset();show(current)}
$('mode').onclick=()=>setPresent(!presenting);
/* 화면 전환 효과(발표 중): #deck의 data-transition = fade(기본, 서서히 나타남) · slide(진행 방향으로 살짝 밀며 나타남) · none. 여러 쪽을 건너뛰면 fade. 움직임 줄이기 설정이면 즉시 전환 */
function animIn(w,d){const s=w.firstElementChild,dk=$('deck').dataset.transition,m=s.dataset.transition||(dk!=='none'&&(s.matches('.divider')||(wraps[current-(d||1)]&&wraps[current-(d||1)].firstElementChild.matches('.divider')))?'zoom':dk)||'fade';if(m==='none')return;const c=m==='slide'?(!d?'tp-fade':d>0?'tp-next':'tp-prev'):({zoom:'tp-zoom',up:'tp-up',wipe:'tp-wipe'})[m]||'tp-fade';w.classList.remove('tp-next','tp-prev','tp-fade','tp-zoom','tp-up','tp-wipe');void w.offsetWidth;w.classList.add(c);clearTimeout(w._at);w._at=setTimeout(()=>w.classList.remove(c),700)}
/* 화면 크기 추적: 창·전체 화면·앱 미리보기 창이 바뀌면 resize 이벤트가 오지 않아도 다시 맞춘다 */
{const v=document.createElement('div');v.id='vp';v.setAttribute('aria-hidden','true');v.style.cssText='position:fixed;inset:0;visibility:hidden;pointer-events:none;z-index:-1';document.body.appendChild(v);
let fr=0;const refit=()=>{cancelAnimationFrame(fr);fr=requestAnimationFrame(fit)};try{new ResizeObserver(refit).observe(v)}catch(_){}
document.addEventListener('fullscreenchange',refit);
/* 안전망: 크기 변경 신호(resize·관찰자)가 늦거나 오지 않는 환경(F11, 화면 연결·배율 변경, 미리보기 창)이 있어 0.4초마다 화면 크기를 직접 비교해 달라졌으면 다시 맞춘다 */
let fitVW=0,fitVH=0;setInterval(()=>{const a=v.clientWidth,b=v.clientHeight;if(a&&b&&(a!==fitVW||b!==fitVH)){fitVW=a;fitVH=b;fit()}},400);window.visualViewport&&visualViewport.addEventListener('resize',refit);
$('mode').addEventListener('click',()=>{[60,200,500,1000].forEach(ms=>setTimeout(fit,ms))})}
['fullscreenchange','webkitfullscreenchange'].forEach(t=>document.addEventListener(t,()=>{if(fsEl()){fsn.classList.remove('on');return}if(!presenting)return;
const busy=tool!=='none'||ol.classList.contains('open')||ky.classList.contains('open')||Date.now()-toolOff<600;
if(busy){setTool('none',true);toc(false);ky.classList.remove('open');refs=true;flash('도구를 껐습니다 · 화면을 한 번 클릭하면 전체 화면으로 돌아갑니다',3500)}else setPresent(false)}));
/* 도구 전환 */
function setTool(t,quiet){if(editing)t='none';if(t===tool)return;if(tool!=='none')toolOff=Date.now();tool=t;cs=null;BC.toggle('laser',t==='laser');BC.toggle('pen',t==='pen');$('lz').classList.toggle('on',t==='laser');$('pn').classList.toggle('on',t==='pen');updPen();if(t==='pen')pbShow(2500);
if(t==='pen'){clearTimeout(ft);$('toast').classList.remove('on')}else if(!quiet)flash(t==='laser'?'레이저 포인터 · 누른 채 움직이면 궤적'+(presenting?' · 더블클릭·← →로 쪽 이동':'')+' · Esc 해제':'일반 모드 · 클릭·휠·드래그로 쪽 이동',t==='none'?1200:2000)}
const toggleTool=t=>setTool(tool===t?'none':t);
$('lz').onclick=()=>toggleTool('laser');
/* 클릭으로 넘기기 켜기·끄기(K, 상단 ‘클릭 넘김’) — 이 브라우저에 기억 */
let clickNav=true;try{clickNav=localStorage.getItem('tpdeck-clicknav')!=='0'}catch(_){}$('ck').classList.toggle('on',clickNav);
function setClickNav(v,msg){clickNav=v;$('ck').classList.toggle('on',v);try{localStorage.setItem('tpdeck-clicknav',v?'1':'0')}catch(_){}if(msg)flash(v?'클릭으로 넘기기 켜짐':'클릭으로 넘기기 꺼짐 · 키보드·휠·드래그로 이동',1800)}
$('ck').onclick=()=>setClickNav(!clickNav,true);
/* 도구 화면 밝기(D, 상단 버튼) — 자동은 쪽 바탕의 밝기를 재서 정한다(어두운 쪽이 절반 넘으면 어둡게). 덱 작성자는 #deck[data-ui]로 기본값, 보는 사람은 버튼으로 바꾸고 이 파일에 기억 */
const UIK='tpdeck-ui:'+location.pathname,UIN={auto:'자동',dark:'어둡게',light:'밝게'};
const cols=t=>{const o=[];String(t).replace(/rgba?\(([^)]+)\)|color\(srgb ([^)]+)\)/g,(_,a,b)=>{const v=(a||b).split(/[\s,\/]+/).filter(Boolean).map(Number),k=a?255:1;if(v.length>=3&&!(v.length>3&&v[3]<.5))o.push(v.slice(0,3).map(x=>x/k));return _});return o};
const lum=([r,g,b])=>{const f=v=>v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4);return .2126*f(r)+.7152*f(g)+.0722*f(b)};
function sheetLum(s){const st=getComputedStyle(s),bc=cols(st.backgroundColor),gi=cols(st.backgroundImage),c=gi.length?gi:bc;if(!c.length)return null;return c.reduce((a,x)=>a+lum(x),0)/c.length}
function deckDark(){let d=0,n=0;document.querySelectorAll('#deck .sheet').forEach(s=>{const l=sheetLum(s);if(l==null)return;n++;if(l<.18)d++});return n>0&&d*2>n}
let uiPref='auto';try{uiPref=localStorage.getItem(UIK)||'auto'}catch(_){}
const uiDefault=()=>{const v=($('deck')||{}).dataset;return v&&/^(dark|light)$/.test(v.ui||'')?v.ui:'auto'};
let uiBtn=$('ui');if(!uiBtn){const kh=$('kh'),m=$('mode'),at=kh||m;if(at){uiBtn=document.createElement('button');uiBtn.id='ui';uiBtn.className='ic';uiBtn.type='button';uiBtn.innerHTML='<svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5a5.5 5.5 0 0 1 0 11z" fill="currentColor"/></svg>';at.parentNode.insertBefore(uiBtn,at)}}
function applyUi(){const p=uiPref==='auto'?uiDefault():uiPref,mode=p==='auto'?(deckDark()?'dark':'light'):p;document.documentElement.dataset.ui=mode;if(uiBtn){uiBtn.title='도구 화면 밝기: '+UIN[uiPref]+(uiPref==='auto'?'('+UIN[mode]+')':'')+' — 누를 때마다 자동·어둡게·밝게 (D)';uiBtn.setAttribute('aria-label',uiBtn.title)}return mode}
function cycleUi(){uiPref={auto:'dark',dark:'light',light:'auto'}[uiPref]||'auto';try{uiPref==='auto'?localStorage.removeItem(UIK):localStorage.setItem(UIK,uiPref)}catch(_){}const m=applyUi();flash('도구 화면: '+UIN[uiPref]+(uiPref==='auto'?' — 쪽 바탕에 맞춰 '+UIN[m]:''),1600)}
if(uiBtn)uiBtn.onclick=cycleUi;applyUi();addEventListener('load',applyUi);

/* 검은·흰 화면(B · . / W · ,) — 발표용 리모컨의 화면 끄기 버튼 대응. 아무 키나 클릭으로 복귀 */
const bk=document.createElement('div');bk.id='blank';document.body.appendChild(bk);let blankOn=false;
function blank(c){blankOn=!!c;bk.style.background=c||'';bk.classList.toggle('on',blankOn);if(blankOn){bar.classList.remove('show');pb.classList.add('hide')}}
bk.addEventListener('click',()=>blank(false));
/* 저장하지 않은 편집이 있으면 창을 닫거나 새로고침할 때 경고 */
document.addEventListener('input',()=>{if(editing){markDirty(true);densUpdate()}});
/* 콘텐츠 밀도 배지(편집 모드): 쪽별 단계·글자 수, 기준 초과 시 빨강, 클릭하면 단계 변경 */
const DENS={1:['여유',100,2,0,115],2:['표준',200,3,4,100],3:['상세',350,4,7,88],4:['밀집',600,6,12,78]};
function densUpdate(){if(!editing)return;wraps.forEach(w=>{const s=w.firstElementChild,m=s.querySelector('main');let g=w.querySelector(':scope>.dens');if(!m||s.matches('.cover,.thanks,.divider,.agenda-page')){g&&g.remove();return}
const dk=$('deck').dataset.density,lv=+(s.dataset.density||dk)||2,[nm,c,bl,rw,pc]=DENS[lv]||DENS[2],ch=m.innerText.replace(/\s+/g,'').length,b=m.children.length,r=m.querySelectorAll('tbody tr').length,over=m.scrollHeight>m.clientHeight+1||s.scrollHeight>s.clientHeight+1,much=ch>c||b>bl||r>rw;
if(!g){g=document.createElement('span');g.className='dens';g.setAttribute('role','note');w.appendChild(g)}
g.textContent='밀도 '+lv+' '+nm+' · 글자 '+pc+'% · '+ch+'자'+(over?' · 쪽을 넘침':'');g.classList.toggle('warn',over);g.title=(over?'내용이 쪽을 넘칩니다(밀도를 올리거나 쪽을 나누세요) · ':'')+(much?'권장 분량보다 많음 · ':'')+'글자 '+ch+'(권장 '+c+') · 블록 '+b+'(권장 '+bl+') · 표 행 '+r+'(권장 '+rw+')'})}
document.addEventListener('pointerup',()=>{if(editing)setTimeout(densUpdate,0)});document.addEventListener('keyup',()=>{if(editing)densUpdate()});
/* 목차 쪽 항목: 누르면 그 쪽으로 */
$('deck').addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('.agenda a,.div-list a');if(!a||editing)return;e.preventDefault();e.stopPropagation();const m=/#p(\d+)/.exec(a.getAttribute('href')||'');if(m)show(+m[1]-1,true)},true);addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});$('pn').onclick=()=>toggleTool('pen');
const lz=document.createElement('div');lz.id='laser';document.body.appendChild(lz);/* 마우스·터치·펜을 모두 따라간다. 로고·링크를 누른 채 끌어도 브라우저의 끌어 놓기가 포인터를 멈추지 않게 막는다 */['pointermove','pointerdown','mousemove'].forEach(t=>addEventListener(t,e=>{lz.style.left=e.clientX+'px';lz.style.top=e.clientY+'px'},{capture:true,passive:true}));addEventListener('dragstart',e=>{if(presenting)e.preventDefault()},true);
/* 레이저 잔상: 포인터 모드(보기·발표)에서 누른 채 움직이면 붉은 궤적이 부드러운 곡선으로 따라오다 꼬리부터 가늘어지며 사라진다(쪽은 넘어가지 않음). 발표 중 포인터 모드의 쪽 넘김은 더블클릭(왼쪽 1/3 이전)과 키보드 */
const tr=document.createElement('canvas');tr.id='trail';document.body.appendChild(tr);const tx=tr.getContext('2d'),to=document.createElement('canvas'),ox=to.getContext('2d');let trail=[],trOn=false,trRaf=0,trS=0;
function trDraw(){const d=devicePixelRatio||1,cw=Math.round(innerWidth*d),ch=Math.round(innerHeight*d),L=650;if(tr.width!==cw||tr.height!==ch){tr.width=to.width=cw;tr.height=to.height=ch}tx.setTransform(1,0,0,1,0,0);tx.clearRect(0,0,cw,ch);const now=performance.now();trail=trail.filter(p=>now-p.t<L);for(let i=0;i<trail.length;){let j=i;while(j<trail.length&&trail[j].s===trail[i].s)j++;const g=trail.slice(i,j);i=j;if(g.length<2)continue;ox.setTransform(1,0,0,1,0,0);ox.clearRect(0,0,cw,ch);ox.setTransform(d,0,0,d,0,0);ox.lineCap=ox.lineJoin='round';ox.strokeStyle='#ff2a1f';let s=g[0];for(let k=1;k<g.length;k++){const c=g[k],e=k<g.length-1?{x:(c.x+g[k+1].x)/2,y:(c.y+g[k+1].y)/2}:c;ox.lineWidth=.6+6*Math.max(0,1-(now-c.t)/L);ox.beginPath();ox.moveTo(s.x,s.y);ox.quadraticCurveTo(c.x,c.y,e.x,e.y);ox.stroke();s=e}const h=g[g.length-1],life=Math.max(0,1-Math.max(0,now-h.t-120)/(L-120));tx.globalAlpha=.85*life;tx.shadowColor='rgba(255,42,31,.55)';tx.shadowBlur=10*d;tx.drawImage(to,0,0);tx.globalAlpha=1;tx.shadowBlur=0}trRaf=trail.length?requestAnimationFrame(trDraw):0}
document.addEventListener('pointerdown',e=>{if(tool!=='laser'||e.button!==0||inUI(e.target))return;trOn=true;trS++;trail.push({x:e.clientX,y:e.clientY,t:performance.now(),s:trS})},true);
addEventListener('pointermove',e=>{if(!trOn)return;const l=trail[trail.length-1];let x=e.clientX,y=e.clientY;if(l&&l.s===trS){x=l.x+(x-l.x)*.55;y=l.y+(y-l.y)*.55;if(Math.hypot(x-l.x,y-l.y)<1.5)return}trail.push({x,y,t:performance.now(),s:trS});if(!trRaf)trRaf=requestAnimationFrame(trDraw)});['pointerup','pointercancel'].forEach(t=>addEventListener(t,()=>{trOn=false}));
$('deck').addEventListener('dblclick',e=>{if(!presenting||editing||tool!=='laser')return;show(current+(e.clientX<innerWidth/3?-1:1))});
/* 펜: 쪽별 캔버스에 쪽 좌표 비율로 저장(창 크기가 바뀌어도 위치 유지, 인쇄 제외) */
const strokes={},PEN={r:['#e11d1d',.0042],u:['#1a56db',.0042],y:['rgba(255,214,0,.42)',.022]};let pc='r',cs=null,csI=0;
const nrm=(e,c)=>{const r=c.getBoundingClientRect();return[(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height]};
const inks=wraps.map((w,i)=>{const c=document.createElement('canvas');c.className='ink';w.appendChild(c);
c.addEventListener('pointerdown',e=>{if(tool!=='pen'||e.button!==0)return;e.preventDefault();e.stopPropagation();c.setPointerCapture(e.pointerId);csI=i;pb.classList.add('hide');cs={c:PEN[pc][0],w:PEN[pc][1],p:[nrm(e,c)]};(strokes[i]=strokes[i]||[]).push(cs);redraw(i)});
c.addEventListener('pointermove',e=>{if(cs&&csI===i){cs.p.push(nrm(e,c));redraw(i)}});const end=()=>{cs=null};c.addEventListener('pointerup',end);c.addEventListener('pointercancel',end);return c});
function redraw(only){const d=window.devicePixelRatio||1;inks.forEach((c,i)=>{if(only!==undefined&&only!==i)return;const w=parseFloat(wraps[i].style.width)||0,h=parseFloat(wraps[i].style.height)||0;if(!w)return;const W=Math.round(w*d),H=Math.round(h*d);if(c.width!==W||c.height!==H){c.width=W;c.height=H}const x=c.getContext('2d');x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);x.lineCap=x.lineJoin='round';for(const s of strokes[i]||[]){x.strokeStyle=s.c;x.lineWidth=s.w*w;x.beginPath();s.p.forEach((q,j)=>{j?x.lineTo(q[0]*w,q[1]*h):x.moveTo(q[0]*w,q[1]*h)});if(s.p.length===1)x.lineTo(s.p[0][0]*w+.1,s.p[0][1]*h);x.stroke()}})}
const penUndo=()=>{(strokes[current]||[]).pop();redraw(current)},penClear=all=>{if(all)for(const q in strokes)delete strokes[q];else delete strokes[current];redraw()};
const pb=document.createElement('div');pb.id='penbar';pb.setAttribute('role','toolbar');pb.setAttribute('aria-label','펜 도구');
pb.innerHTML='<button data-c="r" title="빨간 펜 (R)"><i style="background:#e11d1d"></i></button><button data-c="u" title="파란 펜 (U)"><i style="background:#1a56db"></i></button><button data-c="y" title="형광펜 (Y)"><i class="hl"></i></button><span class="sep"></span><button data-a="undo" title="마지막 획 취소 (Z · 우클릭)"><svg viewBox="0 0 16 16"><path d="M3.5 6.5h6a3.5 3.5 0 0 1 0 7H6M3.5 6.5L6 4M3.5 6.5L6 9"/></svg></button><button data-a="clear" title="이 쪽 필기 지움 (X)"><svg viewBox="0 0 16 16"><path d="M9.5 3.5l3 3-6 6H3.5v-3zM7 13h6"/></svg></button><button data-a="all" title="모든 쪽 필기 지움 (Shift+X)"><svg viewBox="0 0 16 16"><path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5"/></svg></button><span class="sep"></span><button data-a="prev" title="이전 쪽 (←)"><svg viewBox="0 0 16 16"><path d="M10 3.5L5.5 8l4.5 4.5"/></svg></button><b id="pbcount"></b><button data-a="next" title="다음 쪽 (→)"><svg viewBox="0 0 16 16"><path d="M6 3.5L10.5 8 6 12.5"/></svg></button><span class="sep"></span><button data-a="off" class="off" title="펜 끄기 · 필기 유지 (Esc · P)"><svg viewBox="0 0 16 16"><path d="M4 4l8 8M12 4l-8 8"/></svg></button><button data-a="wipe" class="wipe" title="모든 쪽 필기를 지우고 펜 끄기 (Shift+P)">지우고 끄기</button>';
document.body.appendChild(pb);
pb.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;b.blur();if(b.dataset.c){pc=b.dataset.c;updPen();return}({undo:penUndo,clear:()=>penClear(false),all:()=>penClear(true),prev:()=>show(current-1),next:()=>show(current+1),off:()=>setTool('none'),wipe:()=>{penClear(true);setTool('none');flash('필기를 지우고 펜을 껐습니다',1400)}})[b.dataset.a]()});
/* 펜 막대 자동 숨김: 켤 때·단축키 사용 시·마우스가 화면 아래쪽에 오면 보이고, 그리는 동안·2초 뒤 숨김 */
let pbT;function pbShow(ms){pb.classList.remove('hide');clearTimeout(pbT);pbT=setTimeout(()=>{if(!pb.matches(':hover'))pb.classList.add('hide')},ms||2000)}
addEventListener('mousemove',e=>{if(tool==='pen'&&!cs&&e.clientY>innerHeight-80)pbShow(1500)});
/* 발표 중 쪽 번호: 마우스를 움직이면 오른쪽 아래에 잠깐 보였다가 사라진다 */
const pgn=document.createElement('div');pgn.id='pgn';pgn.setAttribute('aria-hidden','true');document.body.appendChild(pgn);let pgT;
addEventListener('mousemove',()=>{if(!presenting)return;pgn.textContent=(current+1)+' / '+wraps.length;pgn.classList.add('on');clearTimeout(pgT);pgT=setTimeout(()=>pgn.classList.remove('on'),1600)},{passive:true});
function updPen(){pb.querySelectorAll('[data-c]').forEach(b=>b.classList.toggle('on',b.dataset.c===pc));$('pbcount').textContent=(current+1)+' / '+wraps.length}
/* 목차 · 섹션 */
/* 쪽의 섹션: 기본 틀(머리글 section-number·간지 divider)과 디자인 언어의 표지·간지·섹션 표시(cn-sec 등)를 함께 읽는다.
   표시가 없는 쪽은 앞뒤가 같은 섹션이면 그 섹션, 첫 섹션 앞이면 '도입', 마지막 섹션 뒤면 '마무리' */
const SEC_COVER='.cover,.bn-cover,.cn-cover,.ed-cover,.jr-cover,.pl-cover,.sw-cover';
function sheetSec(s){const tx=e=>e?e.textContent.replace(/\s+/g,' ').trim():'';if(s.matches(SEC_COVER))return{sec:'표지',name:''};if(s.matches('.agenda-page'))return{sec:'목차',name:''};if(s.matches('.thanks')||s.querySelector('.cn-end'))return{sec:'마무리',name:''};
 if(s.matches('.divider,.cn-div'))return{sec:tx(s.querySelector('.div-num,.num')),name:tx(s.querySelector('.div-body h2')||s.querySelector('h2'))};
 const n=s.querySelector('.section-number'),m=s.querySelector('.section-name');if(n||m)return{sec:tx(n),name:tx(m)};
 const c=s.querySelector('.cn-sec');if(c){const b=tx(c.querySelector('b'));return{sec:b,name:tx(c).replace(b,'').trim()}}return null}
const isSecNo=v=>/^\d+$|^부록$/.test(v);
const info=(()=>{const raw=wraps.map(w=>sheetSec(w.firstElementChild));return wraps.map((w,i)=>{const s=w.firstElementChild,h=s.querySelector('h2')||s.querySelector('h1');let r=raw[i];
 if(!r){let p=i-1,q=i+1;while(p>=0&&!raw[p])p--;while(q<raw.length&&!raw[q])q++;const P=raw[p],Q=raw[q],seen=raw.slice(0,i).some(x=>x&&isSecNo(x.sec));
  r=P&&Q&&isSecNo(P.sec)&&P.sec===Q.sec&&P.name===Q.name?P:seen?{sec:'마무리',name:''}:{sec:'도입',name:''}}
 return{i,sec:r.sec,name:r.name,t:(h?h.innerText:s.getAttribute('aria-label')||'').replace(/\s+/g,' ').trim()}})})();
const ol=document.createElement('aside');ol.id='outline';ol.setAttribute('aria-label','목차');
/* 목차 패널: 섹션(번호·이름·쪽 범위) 아래에 쪽을 들여 쓰고, 표지·목차·마무리는 따로 한 줄. 긴 제목은 한 줄로 줄이고(…) 마우스를 올리면 전체 제목 */
{const el=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e},clean=t=>t.replace(/^\d+쪽:\s*/,''),
 head=el('div','ol-head'),hb=el('b','','목차'),pos=el('span','ol-pos'),x=el('button','ol-x','닫기'),v=el('button','ol-v','그림으로');x.type='button';x.setAttribute('aria-label','목차 닫기');v.type='button';v.title='쪽 그림으로 보기';head.append(hb,pos,v,x);ol.appendChild(head);
 const list=el('nav','ol-list');list.setAttribute('aria-label','쪽 목록');ol.appendChild(list);
 const row=(f,cls)=>{const b=el('button','ol-item '+cls);b.type='button';b.dataset.i=f.i;const t=clean(f.t)||'(제목 없음)';b.title=(f.i+1)+'쪽 · '+t;b.append(el('b','ol-no',String(f.i+1)),el('span','ol-t',t));return b};
 let sec=null,key=null;
 for(const f of info){const isSec=/^\d+$|^부록$/.test(f.sec);
  if(!isSec){sec=null;key=null;const r=row(f,'ol-solo');r.insertBefore(el('i','ol-tag',f.sec),r.lastChild);list.appendChild(r);continue}
  const k=f.sec+'|'+f.name;if(k!==key){key=k;sec=el('section','ol-sec');sec.dataset.key=k;const h=el('button','ol-sh');h.type='button';h.dataset.i=f.i;h.title=f.sec+' '+f.name+' 첫 쪽으로';h.append(el('b','ol-badge',f.sec),el('strong','ol-name',f.name||'섹션'),el('em','ol-range'));sec.appendChild(h);list.appendChild(sec)}
  sec.appendChild(row(f,'ol-page'))}
 list.querySelectorAll('.ol-sec').forEach(s=>{const n=[...s.querySelectorAll('.ol-page')].map(b=>+b.dataset.i+1),r=s.querySelector('.ol-range');r.textContent=n.length>1?n[0]+'–'+n[n.length-1]+'쪽':n[0]+'쪽'});
 x.onclick=e=>{e.stopPropagation();toc(false)};v.onclick=e=>{e.stopPropagation();olGrid(!ol.classList.contains('grid'))};
 const grid=el('div','ol-grid');grid.setAttribute('aria-label','쪽 그림');ol.appendChild(grid)}
/* 목차 그림 보기: 쪽을 복제해 축소한 격자. 열 때마다 새로 그려 편집한 내용도 반영한다 */
function olGrid(on){ol.classList.toggle('grid',on);const v=ol.querySelector('.ol-v');v.textContent=on?'목록으로':'그림으로';v.title=on?'제목 목록으로 보기':'쪽 그림으로 보기';if(on)olThumbs();else{ol.querySelector('.ol-grid').textContent='';const c=ol.querySelector('.ol-item.cur');if(c)c.scrollIntoView({block:'center'})}}
function olThumbs(){const g=ol.querySelector('.ol-grid');g.textContent='';
 wraps.forEach((w,i)=>{const s=w.firstElementChild,b=document.createElement('button'),box=document.createElement('span'),n=document.createElement('b'),c=s.cloneNode(true);b.type='button';b.className='ol-th'+(i===current?' cur':'');b.dataset.i=i;b.title=(i+1)+'쪽 · '+((info[i]&&info[i].t)||'').replace(/^\d+쪽:\s*/,'');if(i===current)b.setAttribute('aria-current','page');box.className='ol-tb';
  c.removeAttribute('id');c.querySelectorAll('[id]').forEach(e=>e.removeAttribute('id'));c.querySelectorAll('script,video,audio,iframe,aside.notes,.dens,.ink').forEach(e=>e.remove());c.inert=true;c.setAttribute('aria-hidden','true');c.style.transform='';box.appendChild(c);n.textContent=i+1;b.append(box,n);g.appendChild(b)});
 g.querySelectorAll('.ol-th').forEach(b=>{const box=b.firstChild,s=wraps[+b.dataset.i].firstElementChild,k=box.clientWidth/s.offsetWidth;box.firstChild.style.transform='scale('+k+')';box.style.height=s.offsetHeight*k+'px'});
 const c=g.querySelector('.cur');if(c){c.scrollIntoView({block:'center'});try{c.focus({preventScroll:true})}catch(_){}}}
/* 목차가 열려 있을 때 ↑↓ 항목 이동 · Home/End · Enter 이동 */
function olKey(e){const k=e.key;if(!['ArrowDown','ArrowUp','Home','End','Enter'].includes(k))return false;const it=[...ol.querySelectorAll(ol.classList.contains('grid')?'.ol-th':'.ol-item,.ol-sh')];if(!it.length)return false;let i=it.indexOf(document.activeElement);e.preventDefault();e.stopImmediatePropagation();
 if(k==='Enter'){(it[i]||it[0]).click();return true}i=k==='Home'?0:k==='End'?it.length-1:Math.max(0,Math.min(it.length-1,(i<0?it.findIndex(b=>b.classList.contains('cur')):i)+(k==='ArrowDown'?1:-1)));it[i].focus();return true}
document.body.appendChild(ol);
function toc(on){if(on===undefined)on=!ol.classList.contains('open');ol.classList.toggle('open',on);if(on){const tb=document.querySelector('.toolbar'),tr=tb&&!presenting?tb.getBoundingClientRect():null;ol.style.top=tr&&tr.bottom>0?Math.round(tr.bottom)+'px':'';if(ol.classList.contains('grid'))olThumbs();else ol.querySelector('.ol-grid').textContent='';ol.querySelectorAll('.ol-item').forEach(a=>{const c=+a.dataset.i===current;a.classList.toggle('cur',c);if(c)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});ol.querySelectorAll('.ol-sec').forEach(s=>s.classList.toggle('cur-sec',!!s.querySelector('.ol-item.cur')));const p=ol.querySelector('.ol-pos');if(p)p.textContent=(current+1)+' / '+wraps.length+'쪽';const c=ol.querySelector('.ol-item.cur');if(c&&!ol.classList.contains('grid')){c.scrollIntoView({block:'center'});try{c.focus({preventScroll:true})}catch(_){}}}else{ol.querySelector('.ol-grid').textContent='';if(ol.contains(document.activeElement))document.activeElement.blur()}}
$('toc').onclick=()=>toc();$('count').onclick=()=>toc();
ol.addEventListener('click',e=>{const t=e.target.closest('[data-i]');if(t){show(+t.dataset.i,true);toc(false)}});
document.addEventListener('pointerdown',e=>{if(ol.classList.contains('open')&&!e.target.closest('#outline,#toc,#count'))toc(false)},true);
const secKey=i=>info[i].sec+'|'+info[i].name,secStart=i=>{while(i>0&&secKey(i-1)===secKey(i))i--;return i};
function secMove(d){let s=secStart(current);if(d<0){show(current>s?s:(s>0?secStart(s-1):0));return}let j=current;while(j<wraps.length-1&&secKey(j+1)===secKey(current))j++;show(Math.min(j+1,wraps.length-1))}
/* 마우스로 쪽 넘기기 (도구에 따라) */
let sw=null,swDone=0;
document.addEventListener('pointerdown',e=>{if(!presenting||editing||e.button!==0||inUI(e.target))return;if(refs){refs=false;goFull();swDone=Date.now();return}if(tool!=='none')return;sw={x:e.clientX,y:e.clientY}},true);
document.addEventListener('pointerup',e=>{if(!sw)return;const dx=e.clientX-sw.x,dy=e.clientY-sw.y,ax=Math.abs(dx),ay=Math.abs(dy);sw=null;if(Math.max(ax,ay)<60)return;swDone=Date.now();const d=(ax>=ay?dx:dy)<0?1:-1,before=current;show(current+d);if(current!==before)flash((d>0?'다음 ':'이전 ')+(current+1)+' / '+wraps.length)},true);
$('deck').addEventListener('click',e=>{if(!presenting||editing||tool!=='none'||Date.now()-swDone<400||inUI(e.target))return;if(e.clientY<48){barShow(3000);return}if(!clickNav)return;show(current+(e.clientX<innerWidth/3?-1:1))});
/* 휠(보기·발표 공통): 마우스 휠은 한 칸에 한 쪽, 터치패드는 한 번 쓸기(관성 포함)에 한 쪽. 터치패드는 0.25초 멈춘 뒤에야 다음 쓸기를 받는다 */
let wLock=false,wEnd,wPrev=0,wNav=0;function wheelNav(e){const now=Date.now(),gap=now-wPrev,dy=e.deltaMode?e.deltaY*40:e.deltaY;wPrev=now;if(Math.abs(dy)<4)return;const d=dy>0?1:-1;
if(Math.abs(dy)>=50&&gap>=60&&!wLock){if(now-wNav<150)return;wNav=now;show(current+d);return}clearTimeout(wEnd);wEnd=setTimeout(()=>wLock=false,250);if(wLock)return;wLock=true;wNav=now;show(current+d)}
addEventListener('wheel',e=>{if(!presenting||editing||e.ctrlKey||tool!=='none'||inUI(e.target))return;wheelNav(e)},{passive:true});
document.addEventListener('wheel',e=>{if(presenting||editing||e.ctrlKey||inUI(e.target))return;e.preventDefault();wheelNav(e)},{passive:false});
addEventListener('contextmenu',e=>{if(tool!=='pen'||inUI(e.target))return;e.preventDefault();penUndo()});
/* 키보드 (한 곳) */
addEventListener('keydown',e=>{const k=e.key,c=k.toLowerCase(),stop=()=>{e.preventDefault();e.stopImmediatePropagation()};
if(blankOn){if(!e.ctrlKey&&!e.metaKey&&!e.altKey){stop();blank(false)}return}
if(e.target.closest&&e.target.closest('.timer-in,.sim input'))return;if(presenting&&!editing&&timerKey(e,stop))return;
if(k==='F5'&&!e.ctrlKey){stop();if(!presenting)setPresent(true);return}
{const dl=document.querySelector('dialog[open]');if(dl){if(k==='Escape'){stop();dl.close()}return}}
if(ol.classList.contains('open')&&olKey(e))return;
if(k==='Escape'){if(editing)return;stop();if(ky.classList.contains('open')){ky.classList.remove('open');return}if(ol.classList.contains('open')){toc(false);return}if(nb){nb='';flash('쪽 번호 입력 취소',900);return}if(tool!=='none'){setTool('none');return}if(presenting)setPresent(false);return}
if(e.ctrlKey||e.metaKey||e.altKey||(editing&&(typing||sel)))return;
const nx=k==='ArrowRight'||k==='PageDown'||(presenting&&(k==='ArrowDown'||(k===' '&&!e.shiftKey))),pv=k==='ArrowLeft'||k==='PageUp'||(presenting&&(k==='ArrowUp'||(k===' '&&e.shiftKey)));
if(nx||pv){stop();show(current+(nx?1:-1));return}if(editing)return;
if(k==='Home'||k==='End'){stop();show(k==='Home'?0:wraps.length-1);return}
if(k==='?'||c==='h'){ky.classList.toggle('open');return}if(c==='d'){cycleUi();return}if(c==='g'){toc();return}if(k==='['||k===']'){secMove(k===']'?1:-1);return}
if(c==='f'){if(presenting&&refs){refs=false;goFull()}else setPresent(!presenting);return}if(c==='e'){if(!presenting)setEditing(true);return}
if(c==='l'){toggleTool('laser');return}
if(c==='p'){if(e.shiftKey&&tool==='pen'){penClear(true);setTool('none');flash('필기를 지우고 펜을 껐습니다',1400);return}toggleTool('pen');return}
if(tool==='pen'&&'ruyzx'.includes(c))pbShow(1500);if(tool==='pen'){if(PEN[c]){pc=c;updPen();flash({r:'빨간 펜',u:'파란 펜',y:'형광펜'}[c],1000);return}if(c==='z'){penUndo();return}if(c==='x'){penClear(e.shiftKey);return}}
if(!presenting)return;if(c==='b'||k==='.'){blank('#000');return}if(c==='w'||k===','){blank('#fff');return}if(c==='k'){setClickNav(!clickNav,true);return}if(c==='m'){barShow(3000);return}
if(/^\d$/.test(k)){nb=(nb.length>=3?'':nb)+k;flash('→ '+nb+'쪽  (Enter 이동 · Esc 취소)',2500);clearTimeout(nt);nt=setTimeout(()=>nb='',2500);return}
if(k==='Enter'&&nb){stop();const n=Math.max(1,Math.min(wraps.length,+nb));nb='';show(n-1,true);flash(n+' / '+wraps.length+'쪽')}},true);
/* 단축키 도움말(?) */
const ky=document.createElement('div');ky.id='keys';ky.setAttribute('role','dialog');ky.setAttribute('aria-label','단축키');
{const R=[['쪽 이동 · 키보드',[['← →','이전 · 다음'],['PgUp PgDn','이전 · 다음'],['Space ↓ ↑','발표 중 다음 · 이전'],['숫자 Enter','쪽 번호로'],['Home End','처음 · 끝'],['[ ]','이전 · 다음 섹션'],['G','목차']]],
['쪽 이동 · 마우스(발표)',[['클릭','다음 (왼쪽 1/3 이전)'],['K','클릭 넘김 켜기 · 끄기'],['휠 · 드래그','다음 · 이전'],['포인터 중','더블클릭으로만 (누른 채 그리면 궤적)'],['펜 중','넘기지 않음']]],
['모드 · 도구',[['F · F5','발표 시작 · 종료'],['B · .','검은 화면 (아무 키로 복귀)'],['W · ,','흰 화면'],['E','편집 모드'],['L','레이저 포인터'],['P','펜 켜기 · 끄기'],['M','상단 메뉴'],['D','도구 화면 밝기 (자동 · 어둡게 · 밝게)'],['Esc','한 단계씩 해제'],['?','도움말']]],
['발표 효과',[['→ Space','다음 등장 단계 (끝나면 다음 쪽)'],['←','이전 단계'],['타이머 쪽 Space','시작 · 멈춤'],['타이머 쪽 ↑ ↓','1분 늘리기 · 줄이기']]],
['펜',[['R U Y','빨강 · 파랑 · 형광'],['Z','획 취소 (우클릭)'],['X','이 쪽 지움'],['Shift X','모든 쪽 지움'],['Shift P','지우고 끄기']]],
['편집 모드',[['클릭 · 드래그','선택 · 이동'],['더블클릭 Enter','글 수정'],['Ctrl C · V','복사 · 붙여넣기'],['Ctrl D','복제'],['Delete','삭제'],['Ctrl Z','되돌리기'],['Ctrl S','편집본 저장']]]];
const key=a=>a.split(' · ').map(g=>g.split(' ').map(x=>/^[가-힣]/.test(x)?x:'<kbd>'+x+'</kbd>').join(' ')).join(' · ');
let html='<div class="kh-top"><h4>단축키</h4><span>Esc 또는 바깥 클릭으로 닫기</span></div><div class="cols">';for(const[s,rows]of R){html+='<section><div class="sub">'+s+'</div><dl>'+rows.map(([a,b])=>'<dt>'+key(a)+'</dt><dd>'+b+'</dd>').join('')+'</dl></section>'}ky.innerHTML=html+'</div>';document.body.appendChild(ky)}
$('kh').onclick=()=>ky.classList.toggle('open');
document.addEventListener('pointerdown',e=>{if(ky.classList.contains('open')&&!e.target.closest('#keys,#kh'))ky.classList.remove('open')},true);
/* ===== 발표 효과(선택) =====
 순차 등장: data-step="1"·"2"… 붙인 요소가 발표 중 → · Space · 클릭마다 번호 순으로 나타난다(같은 번호는 함께). 다 나오면 다음 쪽, ←는 한 단계씩 되돌림. 보기·편집·인쇄에서는 모두 보인다.
 숫자 올라가기: data-count 붙인 요소의 첫 숫자가 그 쪽(또는 그 단계)이 나타날 때 0부터 올라간다. 끝나면 원래 글자 그대로.
 타이머 쪽: .timer(data-min=분). 버튼·입력칸, 발표 중 Space 시작·멈춤, ↑↓ 1분. 참여형 계산기: .sim(data-formula에 v를 쓴 산식, data-cells 격자 칸 수). */
const RM=matchMedia('(prefers-reduced-motion: reduce)');
function countUp(el){const tn=[...el.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(!tn)return;if(el._fin===undefined)el._fin=tn.textContent;const fin=el._fin,m=fin.match(/\d[\d,]*(\.\d+)?/);if(!m||RM.matches){tn.textContent=fin;return}
const num=parseFloat(m[0].replace(/,/g,'')),dec=(m[1]||'').length?m[1].length-1:0,comma=m[0].includes(','),t0=performance.now();cancelAnimationFrame(el._raf);
const tick=t=>{const p=Math.min(1,(t-t0)/900),v=num*(1-Math.pow(1-p,3));let s=v.toFixed(dec);if(comma)s=Number(s).toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec});tn.textContent=p<1?fin.replace(m[0],s):fin;if(p<1)el._raf=requestAnimationFrame(tick)};el._raf=requestAnimationFrame(tick)}
function countReset(){document.querySelectorAll('[data-count]').forEach(el=>{cancelAnimationFrame(el._raf);if(el._fin!==undefined){const tn=[...el.childNodes].find(n=>n.nodeType===3&&/\d/.test(n.textContent));if(tn)tn.textContent=el._fin}})}
const hidden=el=>{const s=el.closest('[data-step]');return s&&!s.classList.contains('is-on')};
function stepVals(w){return[...new Set([...w.querySelectorAll('[data-step]')].map(e=>+e.dataset.step||0))].sort((a,b)=>a-b)}
function stepEnter(i,back){const w=wraps[i];typeof cjsReplay==='function'&&cjsReplay(w);typeof ecReplay==='function'&&ecReplay(w);fxEnter(w);animPage(w,back);w.querySelectorAll('[data-step]').forEach(e=>e.classList.toggle('is-on',!!back));w.querySelectorAll('[data-count]').forEach(e=>{if(!hidden(e))countUp(e)})}
function stepGo(d){const w=wraps[current],vals=stepVals(w);if(!vals.length)return false;const of=v=>[...w.querySelectorAll('[data-step]')].filter(e=>(+e.dataset.step||0)===v);
if(d>0){const v=vals.find(v=>of(v).some(e=>!e.classList.contains('is-on')));if(v===undefined)return false;of(v).forEach(e=>{e.classList.add('is-on');typeof cjsReplay==='function'&&cjsReplay(e);typeof ecReplay==='function'&&ecReplay(e);animRun(e);[e,...e.querySelectorAll('[data-count]')].forEach(c=>c.matches('[data-count]')&&countUp(c))});return true}
const v=[...vals].reverse().find(v=>of(v).some(e=>e.classList.contains('is-on')));if(v===undefined)return false;of(v).forEach(e=>e.classList.remove('is-on'));return true}
/* 타이머 쪽 */
function beep(){try{const a=new(window.AudioContext||window.webkitAudioContext)();[0,.35,.7].forEach(t=>{const o=a.createOscillator(),g=a.createGain();o.frequency.value=880;g.gain.setValueAtTime(.25,a.currentTime+t);g.gain.exponentialRampToValueAtTime(.001,a.currentTime+t+.25);o.connect(g);g.connect(a.destination);o.start(a.currentTime+t);o.stop(a.currentTime+t+.26)})}catch(_){}}
try{document.querySelectorAll('.timer').forEach(tm=>{const dg=tm.querySelector('.timer-digits'),go=tm.querySelector('[data-t=go]'),inp=tm.querySelector('.timer-in');let base=(+tm.dataset.min||10)*60000,left=base,end=0,run=false,to=0;
const fmt=ms=>{const s=Math.max(0,Math.ceil(ms/1000)),h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60,p=n=>String(n).padStart(2,'0');return(h?h+':'+p(m):p(m))+':'+p(x)};
const paint=ms=>{const t=fmt(ms),old=dg.dataset.t||'';if(old===t)return;dg.dataset.t=t;dg.textContent='';[...t].forEach((c,i)=>{const s=document.createElement('span');s.textContent=c;if(old&&c!==old[i])s.className='tk';dg.appendChild(s)})};
const tick=()=>{left=end-Date.now();paint(left);if(left<=0){run=false;left=0;tm.classList.add('done');go&&(go.textContent='시작');if(tm.dataset.sound!=='off')beep();return}to=setTimeout(tick,200)};
const start=()=>{if(left<=0)left=base;tm.classList.remove('done');end=Date.now()+left;run=true;go&&(go.textContent='멈춤');tick()};
const stop=()=>{clearTimeout(to);if(run)left=end-Date.now();run=false;go&&(go.textContent='시작')};
const set=ms=>{stop();base=left=Math.max(0,ms);tm.classList.remove('done');dg.dataset.t='';paint(left)};
const add=ms=>{if(run){end=Math.max(Date.now(),end+ms);left=end-Date.now()}else left=Math.max(0,left+ms);paint(left)};
tm._api={toggle:()=>run?stop():start(),add};
tm.addEventListener('click',e=>{const b=e.target.closest('[data-t]');if(!b)return;e.stopPropagation();({go:tm._api.toggle,minus:()=>add(-60000),plus:()=>add(60000),reset:()=>set(base)})[b.dataset.t]()});
inp&&inp.addEventListener('keydown',e=>{if(e.key!=='Enter')return;e.preventDefault();const v=inp.value.trim().replace(/\s+/g,'');let m;
if((m=/^(\d{1,2})(?::|시)(\d{1,2})?분?$/.exec(v))){const d=new Date(),h=+m[1];d.setHours(h,+(m[2]||0),0,0);if(d<Date.now()&&h<12)d.setHours(h+12);if(d<Date.now())d.setDate(d.getDate()+1);set(d-Date.now());start()}
else if((m=/^(?:(\d+)분)?(?:(\d+)초)?$/.exec(v))&&(m[1]||m[2])){set(((+m[1]||0)*60+(+m[2]||0))*1000)}else if(/^\d+(\.\d+)?$/.test(v))set(parseFloat(v)*60000);inp.blur()});
paint(left)})}catch(err){console.warn('타이머 쪽을 준비하지 못했습니다',err)}
function timerKey(e,stop){const tm=wraps[current].querySelector('.timer');if(!tm||!tm._api)return false;if(e.key===' '){stop();tm._api.toggle();return true}if(e.key==='ArrowUp'||e.key==='ArrowDown'){stop();tm._api.add(e.key==='ArrowUp'?60000:-60000);return true}return false}
/* 참여형 계산기 */
try{document.querySelectorAll('.sim').forEach(sm=>{const inp=sm.querySelector('input[type=range]');if(!inp)return;const out=sm.querySelector('[data-v]'),res=sm.querySelector('[data-r]'),grid=sm.querySelector('.sim-grid'),f=sm.dataset.formula||'v',fn=/^[\d\sv+\-*/().]+$/.test(f)?new Function('v','return ('+f+')'):v=>v,n=Math.min(+sm.dataset.cells||0,400),dec=+sm.dataset.round||0;
if(grid){grid.textContent='';for(let i=0;i<n;i++)grid.appendChild(document.createElement('i'))}
const upd=()=>{const v=+inp.value,x=fn(v);if(out)out.textContent=v;if(res)res.textContent=(+x.toFixed(dec)).toLocaleString('en-US');if(grid){const k=Math.round(x);[...grid.children].forEach((c,i)=>c.classList.toggle('on',i<k))}};inp.addEventListener('input',upd);upd()})}catch(err){console.warn('계산기를 준비하지 못했습니다',err)}
/* ===== 연출 효과(선택): 쪽 진입 연출(data-fx) · 배경 영상 · 상세 보기(쪽 안) ===== */
function fxEnter(w){const d=$('deck').dataset.fx||'';if(!d||!presenting)return;let n=0;w.querySelectorAll('h2,main>*,.cover h1,.cover-label,.cover-sub,.thanks-main>*,.div-body>*').forEach(e=>e.style.setProperty('--fi',n++));w.classList.remove('fx-in');void w.offsetWidth;w.classList.add('fx-in')}
try{const vids=[...document.querySelectorAll('video.bg-video')],RMv=matchMedia('(prefers-reduced-motion: reduce)'),vis=v=>{const r=v.getBoundingClientRect();return r.width>0&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth},sync=()=>vids.forEach(v=>{if(!document.hidden&&!RMv.matches&&vis(v))v.play().catch(()=>{});else v.pause()});
vids.forEach(v=>{v.muted=true;v.defaultMuted=true;v.loop=true;v.playsInline=true;v.setAttribute('muted','');try{new IntersectionObserver(sync,{threshold:[0,.25]}).observe(v)}catch(_){}});if(vids.length){document.addEventListener('visibilitychange',sync);addEventListener('resize',sync);setInterval(sync,1500);sync()}}catch(err){console.warn('배경 영상을 준비하지 못했습니다',err)}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-drawer]');if(b&&!editing){const d=document.getElementById(b.dataset.drawer);if(d&&d.show){e.preventDefault();e.stopPropagation();document.querySelectorAll('dialog.drawer[open]').forEach(o=>o.close());d.show();const x=d.querySelector('.drawer-x');x&&x.focus({preventScroll:true})}return}const x=e.target.closest&&e.target.closest('.drawer-x');if(x){x.closest('dialog').close();return}if(e.target.matches&&e.target.matches('dialog.drawer[open]'))e.target.close()},true);
/* ===== 개체 효과·쪽 전환(사용자 지정) =====
 개체: data-anim="fade|up|left|right|zoom|blur|wipe|pulse" (+ data-delay·data-dur, 밀리초). data-step이 있으면 그 클릭 순서에, 없으면 쪽이 나타날 때 실행한다.
 쪽: section.sheet의 data-transition="none|fade|slide|zoom|up|wipe"가 덱 기본(#deck의 data-transition)보다 우선한다.
 편집 모드 아래 막대의 '개체 효과'(효과·나타나는 때) 창과 '쪽 전환' 창에서 따로 고른다. 고르면 바로 미리 보여 주고, 되돌리기·저장에 남는다. */
const RMa=matchMedia('(prefers-reduced-motion: reduce)');
function animTime(e){e.style.animationDelay=(+e.dataset.delay||0)+'ms';e.style.animationDuration=(+e.dataset.dur||(e.dataset.anim==='pulse'?700:650))+'ms'}
function animRun(root){if(RMa.matches||!root)return;const els=root.matches&&root.matches('[data-anim]')?[root,...root.querySelectorAll('[data-anim]')]:[...root.querySelectorAll('[data-anim]')];els.forEach(e=>{if(e!==root&&hidden(e))return;e.classList.remove('a-run');animTime(e);void e.offsetWidth;e.classList.add('a-run')})}
function animPage(w,back){w.querySelectorAll('.a-run').forEach(e=>e.classList.remove('a-run'));if(!back)animRun(w)}
function animPreview(e){if(RMa.matches)return;e.classList.remove('a-prev');animTime(e);e.style.animationDelay='0ms';void e.offsetWidth;e.classList.add('a-prev');clearTimeout(e._ap);e._ap=setTimeout(()=>{e.classList.remove('a-prev');e.style.removeProperty('animation-delay');e.style.removeProperty('animation-duration')},1700)}
const fxPage=()=>(sel&&sel.closest('.sheet'))||wraps[current].firstElementChild;
const FXN={anim:{'':'없음',fade:'나타나기',up:'올라오기',left:'왼쪽에서',right:'오른쪽에서',zoom:'확대',blur:'흐림→선명',wipe:'닦아내기',pulse:'강조: 두근'},trans:{'':'덱 기본',none:'전환 없음',fade:'서서히',slide:'밀기',zoom:'확대',up:'위로',wipe:'닦아내기'}};
const chipOn=(box,v)=>box&&box.querySelectorAll('button').forEach(b=>{b.classList.toggle('on',b.dataset.v===(v||''));b.setAttribute('aria-pressed',b.dataset.v===(v||''))});
function fxSync(){const a=$('anim'),o=$('order'),t=$('trans');if(!a||!o||!t)return;const pg=fxPage(),dt=$('deck').dataset.transition||'fade';
 chipOn(a,sel&&sel.dataset.anim);chipOn(o,sel&&sel.dataset.step);[a,o].forEach(x=>x.querySelectorAll('button').forEach(b=>b.disabled=!sel));chipOn(t,pg.dataset.transition);
 const dflt=t.querySelector('[data-v=""]');if(dflt)dflt.textContent='덱 기본 ('+(FXN.trans[dt]||dt)+')';
 $('fxwho').textContent=sel?'고른 개체 · '+((sel.innerText||sel.textContent||'').replace(/\s+/g,' ').trim().slice(0,16)||sel.tagName.toLowerCase()):'쪽에서 개체를 먼저 클릭해 고르세요';
 $('trwho').textContent=(wraps.findIndex(w=>w.firstElementChild===pg)+1)+'쪽';
 $('fxbtn').classList.toggle('has',!!(sel&&(sel.dataset.anim||sel.dataset.step)));$('trbtn').classList.toggle('has',!!pg.dataset.transition)}
function fxSet(el,k,v){const old=el.getAttribute(k);if(v)el.setAttribute(k,v);else el.removeAttribute(k);undoStack.push({fn:()=>{if(old===null)el.removeAttribute(k);else el.setAttribute(k,old);fxSync()}});fxSync()}
/* 개체 효과 창과 쪽 전환 창은 따로 연다(한 번에 하나). Esc로 닫는다 */
const fxOpen=()=>!!document.querySelector('.fx-pop:not([hidden])');
function fxPop(id){['fxpop','trpop'].forEach(p=>{const el=$(p);if(!el)return;const on=p===id&&el.hidden;el.hidden=!on;$(p==='fxpop'?'fxbtn':'trbtn').setAttribute('aria-expanded',on)});$('editbar').classList.remove('help-on');fxSync()}
if($('anim')){$('fxbtn').onclick=()=>fxPop('fxpop');$('trbtn').onclick=()=>fxPop('trpop');document.querySelectorAll('.fx-x').forEach(b=>b.onclick=()=>fxPop(null));
$('anim').onclick=e=>{const b=e.target.closest('button');if(!b||!sel)return;fxSet(sel,'data-anim',b.dataset.v);if(b.dataset.v)animPreview(sel)};
$('order').onclick=e=>{const b=e.target.closest('button');if(!b||!sel)return;const v=b.dataset.v;fxSet(sel,'data-step',v);flash(v?'발표 중 이 쪽에서 '+v+'번째로 넘길 때(→·Space·클릭) 나타납니다':'쪽이 열릴 때 함께 나타납니다',2200)};
$('trans').onclick=e=>{const b=e.target.closest('button');if(!b)return;fxSet(fxPage(),'data-transition',b.dataset.v);flash('이 쪽 전환: '+(b.dataset.v?FXN.trans[b.dataset.v]:'덱 기본'),1200)};
$('transall').onclick=()=>{const d=$('deck'),v=fxPage().dataset.transition||d.dataset.transition||'fade',old=d.dataset.transition,prev=[...document.querySelectorAll('.sheet[data-transition]')].map(s=>[s,s.dataset.transition]);d.dataset.transition=v;prev.forEach(([s])=>s.removeAttribute('data-transition'));undoStack.push({fn:()=>{old===undefined?delete d.dataset.transition:d.dataset.transition=old;prev.forEach(([s,t])=>s.dataset.transition=t);fxSync()}});fxSync();flash('모든 쪽 전환: '+(FXN.trans[v]||v),1400)}}
/* ===== 차트(Chart.js, 선택) =====
 figure.cjs 안의 <script type="application/json">에 Chart.js 설정({type,data,options,ptp})을 쓴다. 색·글꼴은 그 쪽의 CSS 변수(--blue·--slate·--red·--font)에서 가져온다.
 ptp: unit(단위) · labels(값 표시) · target({value,label} 목표선) · horizontal(가로 막대) · focus(강조할 항목 번호). 데이터셋 ptp:"forecast"는 빨강 점선(예상).
 Chart.js를 불러오지 못하면(인터넷 없음) 같은 데이터를 표로 보여 준다. 발표 중 그 쪽(또는 그 단계)이 나타날 때 차트 애니메이션을 다시 재생한다. */
const RMc=matchMedia('(prefers-reduced-motion: reduce)'),cjsEsc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
function cjsA(c,a){c=String(c).trim();if(c[0]!=='#')return c;if(c.length===4)c='#'+[...c.slice(1)].map(x=>x+x).join('');const n=parseInt(c.slice(1,7),16);return'rgba('+(n>>16&255)+','+(n>>8&255)+','+(n&255)+','+a+')'}
function cjsDark(c){c=String(c||'').trim();let r,g,b,a=1;if(c[0]==='#'){if(c.length===4)c='#'+[...c.slice(1)].map(x=>x+x).join('');const n=parseInt(c.slice(1,7),16);r=n>>16&255;g=n>>8&255;b=n&255}else{const m=c.match(/[\d.]+/g);if(!m||m.length<3)return true;[r,g,b]=m.map(Number);if(m[3]!=null)a=+m[3]}r=r*a+255*(1-a);g=g*a+255*(1-a);b=b*a+255*(1-a);return .299*r+.587*g+.114*b<150}
function cjsFmt(v,u){if(Array.isArray(v))return v.map(x=>cjsFmt(x,'')).join('–')+(u||'');if(v&&typeof v==='object')return'('+[v.x,v.y,v.r].filter(x=>x!=null).join(', ')+')';return(typeof v==='number'?v.toLocaleString('ko-KR'):(v==null?'':v))+(v==null?'':(u||''))}
function cjsFallback(f,cfg,why){if(f.querySelector('.cjs-fb'))return;const d=cfg.data||{},L=d.labels||[],D=d.datasets||[],u=(cfg.ptp||{}).unit||'',n=Math.max(L.length,...D.map(s=>(s.data||[]).length));let h='<table class="cjs-fb"><thead><tr><th>구분</th>'+D.map(s=>'<th>'+cjsEsc(s.label)+'</th>').join('')+'</tr></thead><tbody>';
for(let i=0;i<n;i++)h+='<tr><td>'+cjsEsc(L[i]!=null?L[i]:i+1)+'</td>'+D.map(s=>'<td>'+cjsEsc(cjsFmt((s.data||[])[i],u))+'</td>').join('')+'</tr>';f.insertAdjacentHTML('beforeend',h+'</tbody></table><p class="cjs-fb note">'+cjsEsc(why)+'</p>');const c=f.querySelector('canvas');if(c)c.style.display='none'}
const cjsPlugin={id:'ptp',afterDatasetsDraw(ch){const o=ch.options.plugins.ptp||{},C=o.colors||{},x=ch.ctx,u=o.unit||'',ff=o.font||'sans-serif',a=ch.chartArea,hz=ch.options.indexAxis==='y',sc=ch.options.scales||{},stk=!!(sc.x||{}).stacked||!!(sc.y||{}).stacked,H=Math.round(17*(o.k||1));
 /* 값 글자 자리 고르기: 후보 자리를 차례로 보며 다른 글자·막대·선의 점과 겹치지 않는 첫 자리에 그린다. 모두 막히면 첫 자리에 흰 테두리를 둘러 그린다 */
 const bars=[],pts=[],placed=[],seen=new Set(),ov=(r,q)=>r.x<q.x+q.w&&r.x+r.w>q.x&&r.y<q.y+q.h&&r.y+r.h>q.y,out=r=>r.x<a.left-4||r.x+r.w>a.right+4||r.y<a.top-24||r.y+r.h>a.bottom+2,
  box=(c,w)=>({x:c.al==='left'?c.x:c.al==='right'?c.x-w:c.x-w/2,y:c.y-H,w,h:H+2}),
  put=(s,cands,col,obs)=>{const w=x.measureText(s).width+6;let c=cands.find(k=>{const r=box(k,w);return!out(r)&&!placed.some(q=>ov(r,q))&&!obs.some(q=>ov(r,q))});const free=!!c;c=c||cands[0];placed.push(box(c,w));x.textAlign=c.al||'center';x.textBaseline='bottom';const fc=c.col||col;if(fc!=='#fff'){x.lineJoin='round';x.lineWidth=free?3:5;x.strokeStyle='rgba(255,255,255,.95)';x.strokeText(s,c.x,c.y)}x.fillStyle=fc;x.fillText(s,c.x,c.y)};
 ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;m.data.forEach(el=>{const p=el.getProps(['x','y','base','width','height'],true);if(p.x==null||p.y==null||isNaN(p.x)||isNaN(p.y))return;
  if(t==='bar'){if(hz){bars.push({x:Math.min(p.x,p.base),y:p.y-p.height/2,w:Math.abs(p.x-p.base),h:p.height})}else bars.push({x:p.x-p.width/2,y:Math.min(p.y,p.base),w:p.width,h:Math.abs(p.base-p.y)})}else if(t==='line')pts.push({x:p.x-7,y:p.y-7,w:14,h:14})})});
 x.save();x.font='700 '+Math.round(15*(o.k||1))+'px '+ff;let tg=null;
 if(o.target&&o.target.value!=null){const s2=hz?ch.scales.x:ch.scales.y;if(s2){tg=s2.getPixelForValue(o.target.value);x.save();x.setLineDash([8,6]);x.lineWidth=2;x.strokeStyle=C.red;x.beginPath();hz?(x.moveTo(tg,a.top),x.lineTo(tg,a.bottom)):(x.moveTo(a.left,tg),x.lineTo(a.right,tg));x.stroke();x.restore()}}
 if(o.labels){
  ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;if(!/^(bar|doughnut|pie)$/.test(t)||o.labels==='line')return;m.data.forEach((el,i)=>{const v=ds.data[i];if(v==null||typeof v==='object')return;
   if(t!=='bar'){const tot=ds.data.reduce((s,n)=>s+(+n||0),0),pc=tot?Math.round(v/tot*100):0;if(pc<5)return;const q=el.tooltipPosition();x.textAlign='center';x.textBaseline='middle';x.fillStyle=cjsDark(el.options&&el.options.backgroundColor)?'#fff':C.ink;x.fillText(pc+'%',q.x,q.y);return}
   const ic=cjsDark(el.options&&el.options.backgroundColor)?'#fff':C.ink;if(stk){const q=el.getCenterPoint();x.textAlign='center';x.textBaseline='middle';x.fillStyle=ic;x.fillText(cjsFmt(v,''),q.x,q.y);return}
   const p=el.getProps(['x','y','base','width','height'],true),s=cjsFmt(v,u),tw=x.measureText(s).width,tall=hz?Math.abs(p.x-p.base)>tw+18:Math.abs(p.base-p.y)>H+14;
   put(s,hz?[{x:p.x+6,y:p.y+H/2,al:'left'},...(tall?[{x:p.x-6,y:p.y+H/2,al:'right',col:ic}]:[]),{x:p.x+tw+20,y:p.y+H/2,al:'left'}]:[{x:p.x,y:p.y-5},...(tall?[{x:p.x,y:p.y+H+6,col:ic}]:[]),{x:p.x,y:p.y-H-11}],C.ink,pts)})});
  ch.data.datasets.forEach((ds,di)=>{if(!ch.isDatasetVisible(di))return;const m=ch.getDatasetMeta(di),t=m.type||ch.config.type;if(t!=='line'||o.labels==='bar')return;const col=typeof ds.borderColor==='string'?ds.borderColor:C.ink;m.data.forEach((el,i)=>{const v=ds.data[i];if(v==null||typeof v==='object'||el.skip||isNaN(el.y))return;const own=q=>Math.abs(q.x+7-el.x)<1&&Math.abs(q.y+7-el.y)<1,lb=cjsFmt(v,u),key=Math.round(el.x)+','+Math.round(el.y)+','+lb;if(seen.has(key))return;seen.add(key);
   put(lb,[{x:el.x,y:el.y-10},{x:el.x,y:el.y+H+10},{x:el.x+11,y:el.y+H/2,al:'left'},{x:el.x-11,y:el.y+H/2,al:'right'},{x:el.x,y:el.y-H-14}],col,bars.concat(pts.filter(q=>!own(q))))})});
 }
 if(tg!=null&&o.target.label){const s=o.target.label;put(s,hz?[{x:tg+6,y:a.top+H+2,al:'left'},{x:tg-6,y:a.top+H+2,al:'right'},{x:tg+6,y:a.bottom-4,al:'left'},{x:tg-6,y:a.bottom-4,al:'right'}]:[{x:a.right-4,y:tg-5,al:'right'},{x:a.left+6,y:tg-5,al:'left'},{x:a.right-4,y:tg+H+5,al:'right'},{x:a.left+6,y:tg+H+5,al:'left'},{x:(a.left+a.right)/2,y:tg-5}],C.redInk,bars.concat(pts))}
 x.restore()}};
function cjsBuild(f){if(f._ch||f.querySelector('.cjs-fb'))return;const sc=f.querySelector('script[type="application/json"]'),cv=f.querySelector('canvas');if(!sc||!cv)return;let cfg;try{cfg=JSON.parse(sc.textContent)}catch(e){f.insertAdjacentHTML('beforeend','<p class="cjs-fb note">차트 설정(JSON)에 오류가 있습니다</p>');return}
 if(!window.Chart){cjsFallback(f,cfg,'차트 도구를 불러오지 못해(인터넷 연결 없음) 표로 표시합니다');return}
 const cs=getComputedStyle(f),g=n=>cs.getPropertyValue(n).trim(),C={blue:g('--blue'),slate:g('--slate'),red:g('--red'),redInk:g('--red-ink'),ink:g('--ink'),muted:g('--muted'),line:g('--line'),card:g('--line-card')},FF=cs.fontFamily,K=parseFloat(g('--k'))||1,F={family:FF,size:Math.round(15*K)};
 const P=cfg.ptp||{},type=cfg.type||'bar',round=/^(doughnut|pie|polarArea)$/.test(type),pal=[C.blue,C.slate,cjsA(C.blue,.55),cjsA(C.slate,.5),cjsA(C.blue,.3),cjsA(C.slate,.28)];cfg.data=cfg.data||{};
 (cfg.data.datasets||[]).forEach((ds,i)=>{const t=ds.type||type,fc=ds.ptp==='forecast',c=fc?C.red:pal[i%pal.length];
  if(round){ds.backgroundColor??=(ds.data||[]).map((_,k)=>pal[k%pal.length]);ds.borderColor??='#fff';ds.borderWidth??=2;return}
  if(/^(line|radar|scatter|bubble)$/.test(t)){ds.borderColor??=c;ds.backgroundColor??=cjsA(c,t==='bubble'?.4:(ds.fill?.16:1));ds.pointBackgroundColor??=t==='line'||t==='radar'?'#fff':c;ds.pointBorderColor??=c;ds.borderWidth??=t==='line'?3.5:2;if(t==='line'){ds.pointRadius??=5;ds.tension??=0}if(fc)ds.borderDash??=[10,7];return}
  ds.backgroundColor??=fc?cjsA(C.red,.12):(P.focus!=null?(ds.data||[]).map((_,k)=>k===P.focus?c:C.card):c);if(fc){ds.borderColor??=C.red;ds.borderWidth??=2;ds.borderDash??=[6,4]}ds.borderRadius??=4;ds.maxBarThickness??=72});
 const o=cfg.options=cfg.options||{},pl=o.plugins=o.plugins||{};o.responsive=true;o.maintainAspectRatio=false;o.devicePixelRatio=Math.max(2,window.devicePixelRatio||1);if(RMc.matches)o.animation=false;if(P.horizontal)o.indexAxis='y';
 pl.ptp={...P,colors:C,font:FF,k:K};const lg=pl.legend=pl.legend||{};lg.position??='bottom';lg.display??=((cfg.data.datasets||[]).length>1||round);lg.labels={boxWidth:14,boxHeight:14,padding:16,color:C.ink,font:F,...(lg.labels||{})};
 const tt=pl.tooltip=pl.tooltip||{};tt.titleFont??=F;tt.bodyFont??=F;tt.callbacks=tt.callbacks||{};if(P.unit&&!tt.callbacks.label)tt.callbacks.label=c=>(c.dataset.label?c.dataset.label+': ':'')+cjsFmt(c.raw,P.unit);
 if(pl.title&&pl.title.display)pl.title.font??={family:FF,size:Math.round(17*K),weight:'700'};
 if(type==='radar'){const s=(o.scales=o.scales||{}).r=(o.scales||{}).r||{};s.grid??={color:C.line};s.angleLines??={color:C.line};s.pointLabels??={color:C.ink,font:F};s.ticks??={color:C.muted,backdropColor:'transparent',font:{family:FF,size:Math.round(12*K)}};s.beginAtZero??=true}
 else if(!round){o.scales=o.scales||{};for(const k of Object.keys(o.scales).concat(['x','y']).filter((v,i,a)=>a.indexOf(v)===i)){const s=o.scales[k]=o.scales[k]||{};s.grid=s.grid||{};s.grid.color??=C.line;s.border=s.border||{};s.border.color??=C.muted;s.ticks=s.ticks||{};s.ticks.color??=C.muted;s.ticks.font??=F;if(s.title&&s.title.display){s.title.color??=C.muted;s.title.font??=F}}}
 try{const ch=f._ch=new Chart(cv,{type,data:cfg.data,options:o,plugins:[cjsPlugin]}),rz=ch.resize.bind(ch);ch.resize=(w,h)=>rz(w===undefined&&f.clientWidth?f.clientWidth:w,h===undefined&&f.clientHeight?f.clientHeight:h);if(f.clientWidth&&f.clientHeight)ch.resize()}catch(e){cjsFallback(f,cfg,'차트 설정을 그리지 못해 표로 표시합니다')}}
function cjsInit(){document.querySelectorAll('figure.cjs').forEach(f=>{try{cjsBuild(f)}catch(err){console.warn('차트를 그리지 못했습니다',err)}})}
function cjsReplay(root){if(!root)return;[root,...root.querySelectorAll('figure.cjs')].filter(f=>f.matches&&f.matches('figure.cjs')).forEach(f=>{if(!f._ch)return;if(f.clientWidth&&f.clientHeight)f._ch.resize();if(!RMc.matches){f._ch.reset();f._ch.update()}})}
if(document.readyState==='complete')cjsInit();else addEventListener('load',cjsInit);

/* ===== 표지 장면(선택) =====
 .cover(또는 .thanks)의 data-scene 값으로 배경 그림을 넣는다. 색은 그 쪽의 CSS 변수를 따른다.
 sea: 하늘·수평선·떠오르는 해·물결(해안 도시·지역 소개·관광) · rise: 위로 오르는 곡선 하나(성과·성장) · geo: 큰 원과 천천히 도는 호 하나(기술·연구).
 움직이는 요소는 장면마다 하나뿐이고 느리다. 감사 쪽·편집 중·인쇄·움직임 줄이기 설정에서는 멈춘다. */
function sceneSVG(t){const W=(y,a,c)=>{let d='M0 '+y;for(let x=0;x<=2000;x+=100)d+=' Q'+(x+50)+' '+(y+(x/100%2?a:-a))+' '+(x+100)+' '+y;return '<path class="'+c+'" d="'+d+'" fill="none"/>'};
 const head='<svg class="scene-bg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="scSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:#fff"/><stop offset="1" style="stop-color:var(--sky)"/></linearGradient><linearGradient id="scSea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--blue)"/><stop offset="1" style="stop-color:color-mix(in srgb,var(--blue),#000 38%)"/></linearGradient><linearGradient id="scFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--blue);stop-opacity:.16"/><stop offset="1" style="stop-color:var(--blue);stop-opacity:0"/></linearGradient></defs>';
 if(t==='sea')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><circle cx="1240" cy="630" r="250" style="fill:var(--accent)" opacity=".16"/><circle cx="1240" cy="630" r="150" style="fill:var(--accent)"/><rect y="630" width="1600" height="270" fill="url(#scSea)"/><g stroke="#fff" stroke-linecap="round" opacity=".5"><path d="M1150 665h180M1180 695h120M1205 725h70" stroke-width="4"/></g><g stroke="#fff" stroke-width="2" opacity=".28">'+W(760,9,'sc-wave')+W(830,7,'sc-wave2')+'</g></svg>';
 if(t==='rise')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><g stroke="var(--line-card)" stroke-width="1">'+[300,450,600,750].map(y=>'<path d="M760 '+y+'H1600"/>').join('')+'</g><path d="M760 820 C1000 800 1150 640 1300 470 S1500 220 1600 170 V900 H760Z" fill="url(#scFill)"/><path d="M760 820 C1000 800 1150 640 1300 470 S1500 220 1600 170" fill="none" stroke="var(--blue)" stroke-width="5" stroke-linecap="round"/><circle class="sc-pulse" cx="1520" cy="205" r="34" fill="var(--blue)" style="opacity:.2"/><circle cx="1520" cy="205" r="13" fill="var(--blue)"/></svg>';
 if(t==='geo')return head+'<rect width="1600" height="900" fill="url(#scSky)"/><g fill="none" stroke="var(--blue)"><circle cx="1240" cy="450" r="330" stroke-opacity=".12" stroke-width="2"/><circle cx="1240" cy="450" r="230" stroke-opacity=".2" stroke-width="2"/><circle cx="1240" cy="450" r="130" stroke-opacity=".3" stroke-width="2"/><g class="sc-spin"><path d="M1240 120 A330 330 0 0 1 1570 450" stroke-width="6" stroke-linecap="round"/><circle cx="1570" cy="450" r="12" fill="var(--blue)" stroke="none"/></g></g><circle cx="1240" cy="450" r="16" style="fill:var(--accent)"/></svg>';
 if(t==='lines'){let p='';const N=34;for(let k=0;k<N;k++){const f=k/(N-1),y0=680+f*120,a1=48+28*Math.sin(k*.4),a2=18*Math.cos(k*.3);let d='';for(let x=0;x<=3200;x+=40){const y=y0+a1*Math.sin(x/1600*Math.PI*2+f*2.2)+a2*Math.sin(x/800*Math.PI*2+f*4);d+=(x?'L':'M')+x+' '+y.toFixed(1)}p+='<path d="'+d+'" stroke-opacity="'+(.18+.5*Math.sin(f*Math.PI)).toFixed(2)+'"/>'}
  return head.replace('</defs>','<linearGradient id="scLine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" style="stop-color:var(--blue)"/><stop offset=".5" style="stop-color:var(--accent)"/><stop offset="1" style="stop-color:var(--blue)"/></linearGradient></defs>')+'<rect width="1600" height="900" fill="url(#scSky)"/><g class="sc-drift" fill="none" stroke="url(#scLine)" stroke-width="1.6">'+p+'</g></svg>'}
 return ''}
let sceneN=0;function sceneInit(){document.querySelectorAll('.cover[data-scene],.thanks[data-scene],.divider[data-scene]').forEach(s=>{if(s.querySelector(':scope>.scene-bg'))return;const h=sceneSVG(s.dataset.scene).replace(/sc(Sky|Sea|Fill|Line)/g,'$&'+(++sceneN));if(h)s.insertAdjacentHTML('afterbegin',h)})}
sceneInit();

/* ===== 간지 쪽 목록: .divider 안의 빈 <ol class="div-list"></ol>을 그 섹션 쪽들의 번호·제목으로 채운다(누르면 그 쪽으로) ===== */
function divLists(){wraps.forEach((w,i)=>{const s=w.firstElementChild,ol=s.matches('.divider')&&s.querySelector('ol.div-list');if(!ol||ol.children.length)return;let h='';for(let j=i+1;j<wraps.length;j++){const t=wraps[j].firstElementChild;if(t.matches('.divider,.thanks'))break;const h2=t.querySelector('h2');if(!h2)continue;h+='<li><a href="#p'+(j+1)+'"><b>'+String(j+1).padStart(2,'0')+'</b><span>'+cjsEsc(h2.textContent.trim())+'</span></a></li>'}ol.innerHTML=h})}
divLists();

/* ===== 진행 막대(섹션별 칸)와 현재 위치 =====
 화면 아래 얇은 막대가 섹션마다 칸으로 나뉘어 지금 어느 섹션의 몇 번째인지 보여 준다. 칸을 누르면 그 섹션 첫 쪽으로. 툴바 왼쪽에는 "자료 제목 › 섹션 › 쪽 제목". */
function progKey(s){const f=sheetSec(s)||info[wraps.findIndex(w=>w.firstElementChild===s)]||{sec:'',name:''};if(f.sec==='표지'||f.sec==='목차')return['시작','표지·목차'];if(f.sec==='마무리')return['끝','마무리'];if(f.sec==='도입')return['도입','도입'];return[f.sec||f.name||'·',(f.sec+' '+f.name).trim()]}
const progSegs=[];(()=>{let last=null;wraps.forEach((w,i)=>{const [k,name]=progKey(w.firstElementChild);if(!last||last.k!==k){last={k,name,start:i,n:0};progSegs.push(last)}last.n++})})();
const prog=document.createElement('div');prog.id='prog';prog.setAttribute('aria-hidden','true');prog.innerHTML=progSegs.map((g,i)=>'<a data-g="'+i+'" title="'+cjsEsc(g.name)+' ('+(g.start+1)+'–'+(g.start+g.n)+'쪽)" style="flex:'+g.n+'"><i></i></a>').join('');document.body.appendChild(prog);
prog.addEventListener('click',e=>{const a=e.target.closest('a[data-g]');if(a)show(progSegs[+a.dataset.g].start,true)});
const crumb=document.createElement('span');crumb.id='crumb';{const tb=document.querySelector('.toolbar');tb&&tb.prepend(crumb)}
function chrome(){progSegs.forEach((g,i)=>{const a=prog.children[i],f=Math.max(0,Math.min(1,(current-g.start+1)/g.n));a.firstChild.style.width=(f*100)+'%';a.classList.toggle('cur',current>=g.start&&current<g.start+g.n)});
 const s=wraps[current]&&wraps[current].firstElementChild;if(!s)return;const [,sec]=progKey(s),h=s.querySelector('h2,h1');crumb.innerHTML='<b>'+cjsEsc((document.title||'').split(/ — | · /)[0])+'</b>'+(sec?' › '+cjsEsc(sec):'')+(h&&!s.matches(SEC_COVER)?' › '+cjsEsc(h.textContent.trim()):'');fitCrumb()}
function fitCrumb(){const pv=document.getElementById('prev');if(!pv)return;const x=pv.getBoundingClientRect().left-32;crumb.style.maxWidth=Math.max(0,x)+'px';crumb.style.visibility=x<160?'hidden':''}addEventListener('resize',fitCrumb);
new MutationObserver(chrome).observe($('count'),{childList:true,characterData:true,subtree:true});chrome();
$('count').title='목차 열기 (G) · 숫자를 치고 Enter로 그 쪽으로 이동';

/* ===== 자체 검수: 주소 끝에 ?check를 붙여 열거나, 콘솔에서 deckCheck()
 쪽·본문의 세로·가로 넘침과 쪽 밖·본문 밖으로 나간 개체를 찾아 오른쪽 위에 목록으로 보여 준다(문제 쪽은 빨간 테두리). 보기 화면(발표 전)에서 잰다. */
function deckCheck(panel){if(presenting)setPresent(false);const out=[],desc=e=>(e.tagName.toLowerCase()+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\s+/)[0]:'')+' "'+(e.textContent||'').trim().slice(0,18)+'"');
 wraps.forEach((w,i)=>{const s=w.firstElementChild,R=s.getBoundingClientRect(),k=R.width/(s.offsetWidth||1),tol=2*k,iss=[],m=s.querySelector(':scope>main'),bad=new Set();
  if(s.scrollHeight>s.clientHeight+1)iss.push('쪽 세로 넘침 '+(s.scrollHeight-s.clientHeight)+'px');if(s.scrollWidth>s.clientWidth+1)iss.push('쪽 가로 넘침 '+(s.scrollWidth-s.clientWidth)+'px');
  if(m&&m.scrollHeight>m.clientHeight+1)iss.push('본문 세로 넘침 '+(m.scrollHeight-m.clientHeight)+'px');
  const M=m&&m.getBoundingClientRect();s.querySelectorAll('*').forEach(e=>{if(e.closest('.scene-bg,dialog:not([open]),.dens,.edit-box,svg *,canvas')||[...bad].some(b=>b.contains(e)))return;const r=e.getBoundingClientRect();if(r.width<1||r.height<1)return;
   if(r.right>R.right+tol||r.left<R.left-tol||r.bottom>R.bottom+tol||r.top<R.top-tol){bad.add(e);iss.push('쪽 밖: '+desc(e))}else if(M&&m.contains(e)&&(r.right>M.right+tol||r.left<M.left-tol)){bad.add(e);iss.push('본문 영역 밖: '+desc(e))}});
  s.classList.toggle('ck-bad',iss.length>0);if(iss.length)out.push({page:i+1,issues:[...new Set(iss)].slice(0,6)})});
 if(panel){let p=$('ckp');if(!p){p=document.createElement('div');p.id='ckp';document.body.appendChild(p);p.addEventListener('click',e=>{const a=e.target.closest('[data-p]');if(a)show(+a.dataset.p-1,true);if(e.target.closest('.ckx'))p.remove()})}
  p.innerHTML='<b>검수 결과 · '+(out.length?'문제 '+out.length+'쪽':'문제 없음')+'</b><button class="ckx" type="button" aria-label="닫기">✕</button>'+out.map(o=>'<a data-p="'+o.page+'"><em>'+o.page+'쪽</em>'+o.issues.map(cjsEsc).join('<br>')+'</a>').join('')}
 console.table&&console.table(out.map(o=>({쪽:o.page,문제:o.issues.join(' / ')})));return out}
window.deckCheck=deckCheck;
if(/[?&]check\b/.test(location.search))addEventListener('load',()=>setTimeout(()=>deckCheck(true),1200));
/* ===== QR 코드(선택) =====
 figure.qr의 data-qr(주소·글)을 QR 코드(SVG)로 그린다. 도구는 qrcode-generator(MIT, assets/vendor/qrcode.js)로, 덱에 넣거나 CDN으로 불러온다.
 도구가 없으면 이미 그려 둔 그림(저장본)을 그대로 두고, 그것도 없으면 주소를 글자로 보여 준다. 인쇄에도 선명하다. */
function qrDraw(f){const t=(f.dataset.qr||'').trim();if(!t)return;const old=f.querySelector('svg.qr-svg'),fb=()=>{if(!old&&!f.querySelector('.qr-fb'))f.insertAdjacentHTML('afterbegin','<p class="qr-fb">'+cjsEsc(t)+'</p>')};if(typeof qrcode!=='function'){fb();return}
 try{qrcode.stringToBytes=s=>Array.from(new TextEncoder().encode(s));const q=qrcode(0,f.dataset.qrLevel||'M');q.addData(t);q.make();const n=q.getModuleCount(),m=2,N=n+m*2;let d='';for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(q.isDark(r,c))d+='M'+(c+m)+' '+(r+m)+'h1v1h-1z';
  f.querySelectorAll('svg.qr-svg,.qr-fb').forEach(e=>e.remove());f.insertAdjacentHTML('afterbegin','<svg class="qr-svg" viewBox="0 0 '+N+' '+N+'" role="img" aria-label="'+cjsEsc('QR 코드: '+t)+'" shape-rendering="crispEdges"><rect width="'+N+'" height="'+N+'" fill="#fff"/><path d="'+d+'" fill="#111"/></svg>')}catch(e){console.warn('QR 코드를 만들지 못했습니다',e);fb()}}
function qrInit(){document.querySelectorAll('figure.qr').forEach(f=>{try{qrDraw(f)}catch(e){console.warn(e)}})}

/* ===== 차트(ECharts, 선택) =====
 figure.ec 안의 <script type="application/json">에 ECharts 설정(option)과 ptp 칸({unit,labels})을 쓴다. 생키·트리맵·게이지·선버스트·히트맵·관계도처럼 Chart.js에 없는 형태에 쓴다.
 색·글꼴은 그 쪽의 CSS 변수에서 가져오고, 인쇄가 선명하도록 SVG로 그린다. 숨은 쪽은 화면에 나타날 때(크기가 생길 때) 그리고, 발표 중 그 쪽(또는 그 단계)이 나타나면 다시 재생한다.
 ECharts를 불러오지 못하면(인터넷 없음) 같은 데이터를 표로 보여 준다. */
function ecCfg(f){const sc=f.querySelector('script[type="application/json"]');if(!sc)return null;try{return JSON.parse(sc.textContent)}catch(e){return{_err:1}}}
const ecVal=v=>v&&typeof v==='object'&&!Array.isArray(v)?v.value:v;
function ecFallback(f,o,why){if(f.querySelector('.cjs-fb'))return;o=o||{};const u=(o.ptp||{}).unit||'',S=[].concat(o.series||[]),ax=[].concat(o.xAxis||[],o.yAxis||[]).find(a=>a&&Array.isArray(a.data)),row=c=>'<tr>'+c.map(x=>'<td>'+cjsEsc(x)+'</td>').join('')+'</tr>',hd=c=>'<thead><tr>'+c.map(x=>'<th>'+cjsEsc(x)+'</th>').join('')+'</tr></thead>';let h='';
 const xa=[].concat(o.xAxis||[])[0],ya=[].concat(o.yAxis||[])[0],ix=(A,v)=>typeof v==='number'?v:A.map(ecVal).indexOf(v);
 if(S[0]&&S[0].type==='heatmap'&&xa&&ya&&Array.isArray(xa.data)&&Array.isArray(ya.data)){const M=ya.data.map(()=>xa.data.map(()=>''));(S[0].data||[]).forEach(d=>{const a=Array.isArray(d)?d:(d&&d.value)||[],r=M[ix(ya.data,a[1])];if(r)r[ix(xa.data,a[0])]=cjsFmt(a[2],u)});h=hd(['구분',...xa.data.map(ecVal)])+'<tbody>'+ya.data.map((l,i)=>row([ecVal(l),...M[i]])).join('')+'</tbody>'}
 else if(ax&&S.length)h=hd(['구분',...S.map((s,i)=>s.name||'값'+(i+1))])+'<tbody>'+ax.data.map((l,i)=>row([ecVal(l),...S.map(s=>cjsFmt(ecVal((s.data||[])[i]),u))])).join('')+'</tbody>';
 else if(S[0]&&Array.isArray(S[0].links))h=hd(['출발','도착','값'])+'<tbody>'+S[0].links.map(l=>row([l.source,l.target,cjsFmt(l.value,u)])).join('')+'</tbody>';
 else if(S.some(s=>Array.isArray(s.data)&&s.data.some(d=>d&&d.name!=null)))h=hd(['구분','값'])+'<tbody>'+S.flatMap(s=>(s.data||[]).filter(d=>d&&d.name!=null).map(d=>row([d.name,cjsFmt(ecVal(d),u)]))).join('')+'</tbody>';
 f.insertAdjacentHTML('beforeend',(h?'<table class="cjs-fb">'+h+'</table>':'')+'<p class="cjs-fb note">'+cjsEsc(why)+'</p>')}
function ecTheme(f){const cs=getComputedStyle(f),g=n=>cs.getPropertyValue(n).trim(),C={blue:g('--blue'),slate:g('--slate'),ink:g('--ink'),muted:g('--muted'),line:g('--line'),card:g('--line-card')},FF=cs.fontFamily,K=parseFloat(g('--k'))||1,T={color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)},ax={axisLine:{lineStyle:{color:C.muted}},axisTick:{lineStyle:{color:C.muted}},axisLabel:{color:C.muted,fontFamily:FF,fontSize:Math.round(15*K)},splitLine:{lineStyle:{color:C.line}},nameTextStyle:{color:C.muted,fontFamily:FF,fontSize:Math.round(14*K)}};
 return{color:[C.blue,C.slate,cjsA(C.blue,.55),cjsA(C.slate,.5),cjsA(C.blue,.3),cjsA(C.slate,.28)],backgroundColor:'transparent',textStyle:T,title:{textStyle:{...T,fontSize:Math.round(17*K),fontWeight:700}},legend:{bottom:0,itemWidth:14,itemHeight:14,itemGap:16,textStyle:T},tooltip:{textStyle:{fontFamily:FF,fontSize:Math.round(14*K)}},
  categoryAxis:ax,valueAxis:ax,timeAxis:ax,logAxis:ax,line:{symbolSize:9,lineStyle:{width:3.5}},bar:{itemStyle:{borderRadius:[4,4,0,0]}},pie:{itemStyle:{borderColor:'#fff',borderWidth:2}},sankey:{lineStyle:{color:'source',opacity:.28},itemStyle:{borderWidth:0},label:{color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)}},
  treemap:{breadcrumb:{show:false},roam:false,nodeClick:false,itemStyle:{borderColor:'#fff',borderWidth:2,gapWidth:2},label:{fontFamily:FF,fontSize:Math.round(17*K)}},sunburst:{itemStyle:{borderColor:'#fff',borderWidth:2},label:{fontFamily:FF,fontSize:Math.round(14*K)}},graph:{symbolSize:44,label:{show:true,position:'bottom',distance:8,color:C.ink,fontFamily:FF,fontSize:Math.round(15*K)},lineStyle:{color:C.muted,width:2,opacity:.7},emphasis:{focus:'adjacency'}},
  gauge:{startAngle:210,endAngle:-30,progress:{show:true,width:22,itemStyle:{color:C.blue}},axisLine:{lineStyle:{width:22,color:[[1,C.card]]}},axisTick:{show:false},splitLine:{show:false},axisLabel:{show:false},pointer:{show:false},anchor:{show:false},title:{color:C.muted,fontFamily:FF,fontSize:Math.round(16*K),offsetCenter:[0,'32%']},detail:{color:C.ink,fontFamily:FF,fontSize:Math.round(44*K),fontWeight:700,offsetCenter:[0,'-4%'],valueAnimation:true}}}}
function ecOpt(o,f){o=JSON.parse(JSON.stringify(o));const P=o.ptp||{},u=P.unit||'',S=[].concat(o.series||[]),cs=getComputedStyle(f),B=cs.getPropertyValue('--blue').trim(),SL=cs.getPropertyValue('--slate').trim(),INK=cs.getPropertyValue('--ink').trim(),pal=[B,SL,cjsA(B,.55),cjsA(SL,.5),cjsA(B,.3),cjsA(SL,.28)];delete o.ptp;if(RMc.matches)o.animation=false;
 S.forEach(s=>{const d=Array.isArray(s.data)?s.data:null;if(!d)return;if(s.type==='sankey'){const tg=new Set((s.links||[]).map(l=>l.target));d.forEach(n=>{if(n&&typeof n==='object'){n.itemStyle=n.itemStyle||{};n.itemStyle.color??=(tg.has(n.name)?SL:B)}})}
  if(/^(treemap|funnel|sunburst)$/.test(s.type))d.forEach((n,k)=>{if(n&&typeof n==='object'){const i=k%pal.length;n.itemStyle=n.itemStyle||{};n.itemStyle.color??=pal[i];n.label=n.label||{};n.label.color??=(i<3?'#fff':INK)}})});
 if(u){o.tooltip=o.tooltip||{};o.tooltip.valueFormatter??=(v=>cjsFmt(v,u));S.forEach(s=>{if(s.type==='gauge'){s.detail=s.detail||{};s.detail.formatter??=(v=>cjsFmt(v,u))}})}
 if(P.labels)S.forEach(s=>{if(s.type==='gauge')return;s.label={show:true,...(s.label||{})};s.label.formatter??=(p=>{const v=cjsFmt(Array.isArray(p.value)?p.value[p.value.length-1]:p.value,u);return s.type==='pie'?p.name+'\n'+(p.percent!=null?p.percent+'%':v):/^(sankey|treemap|sunburst|funnel|graph)$/.test(s.type)?p.name+'\n'+v:v})});
 return o}
function ecBuild(f){if(f._ec||f.querySelector('.cjs-fb'))return;const o=ecCfg(f);if(!o)return;if(o._err){f.insertAdjacentHTML('beforeend','<p class="cjs-fb note">차트 설정(JSON)에 오류가 있습니다</p>');return}
 if(!window.echarts){if(document.readyState==='complete')ecFallback(f,o,'차트 도구를 불러오지 못해(인터넷 연결 없음) 표로 표시합니다');return}
 if(!f.clientWidth||!f.clientHeight)return;
 let c=f.querySelector('.ec-c');if(!c){c=document.createElement('div');c.className='ec-c';c.setAttribute('role','img');c.setAttribute('aria-label',f.dataset.label||'차트');f.prepend(c)}
 try{f._ec=echarts.init(c,ecTheme(f),{renderer:'svg'});f._ec.setOption(ecOpt(o,f),true)}catch(e){console.warn('차트를 그리지 못했습니다',e);if(f._ec){f._ec.dispose();f._ec=null}c.remove();ecFallback(f,o,'차트 설정을 그리지 못해 표로 표시합니다')}}
const ecRO=window.ResizeObserver?new ResizeObserver(es=>es.forEach(e=>{const f=e.target;if(!f.clientWidth||!f.clientHeight)return;if(f._ec)f._ec.resize();else ecBuild(f)})):null;
function ecInit(){document.querySelectorAll('figure.ec').forEach(f=>{try{ecBuild(f)}catch(err){console.warn('차트를 그리지 못했습니다',err)}ecRO&&ecRO.observe(f)})}
function ecReplay(root){if(RMc.matches||!root)return;[root,...root.querySelectorAll('figure.ec')].filter(f=>f.matches&&f.matches('figure.ec')).forEach(f=>{if(!f._ec){ecBuild(f);return}const o=ecCfg(f);if(o&&!o._err){f._ec.clear();f._ec.setOption(ecOpt(o,f),true)}})}
if(document.readyState==='complete'){qrInit();ecInit()}else addEventListener('load',()=>{qrInit();ecInit()});
{const m=/^#p(\d+)(-present)?$/.exec(location.hash);show(m?+m[1]-1:0);if(m&&m[2]){autoP=true;setPresent(true)}}
