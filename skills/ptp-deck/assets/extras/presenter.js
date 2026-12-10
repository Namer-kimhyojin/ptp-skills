/* ptp-deck 선택: 발표 스크립트 · 발표자 도구 (references/presenter.md)
   쓰는 법: 이 파일을 DECK_JS 자리표시 뒤에(모션 키트·스토리 키트를 쓰면 그 뒤에) 덧붙인다. 쪽마다 section.sheet 안 맨 끝에
   <aside class="notes"><p>말할 내용</p></aside>를 넣는다. 노트는 쪽 화면·인쇄·PDF에 나오지 않는다.
   - 발표자 도구(N · 툴바 '발표자 도구'): 보조 모니터가 연결되어 있을 때만. 별도 창에 지금 쪽 · 다음 쪽 · 스크립트(숨 단위 줄바꿈) ·
     경과 시간 · 진행 속도. 창 안에서 쪽 넘기기, 발표 시작·종료(F), 스크립트 고치기(E)와 저장, 글자 크기, 시간 처음부터.
     여러 화면이면 발표 시작 때 자동으로 열리고 덱 창이 아닌 화면에 놓인다. 화면이 하나면 발표자 도구는 나오지 않는다.
   예상 시간은 공백을 뺀 글자 수 ÷ 분당 280자(--ptp-rate로 바꿀 수 있음)로 계산한다. */
(()=>{
if(!document.getElementById('ptp-notes-css'))document.head.insertAdjacentHTML('beforeend','<style id="ptp-notes-css">.sheet .notes{display:none!important}#notesBtn[hidden]{display:none!important}@media print{#notesBtn{display:none!important}}</style>');
if(typeof show!=='function'||typeof wraps==='undefined')return;
const RATE=()=>+getComputedStyle(document.documentElement).getPropertyValue('--ptp-rate')||280;
const sheetOf=i=>wraps[i]&&wraps[i].querySelector('.sheet');
const titleOf=i=>{const s=sheetOf(i);if(!s)return '';const h=s.querySelector('h2,h1,blockquote');return (h?(c=>{c.querySelectorAll('br').forEach(b=>b.replaceWith(' '));return c.textContent})(h.cloneNode(true)):(s.getAttribute('aria-label')||'')).replace(/\s+/g,' ').trim()};
const noteEl=i=>{const s=sheetOf(i);return s&&s.querySelector('.notes')};
const notesOf=i=>{const n=noteEl(i);return n?n.innerHTML.trim():''};
/* 숨 단위 줄바꿈: 문장마다 줄을 바꾸고, 한 줄(--ptp-breath, 기본 28자)보다 긴 문장만 쉼표 → 연결 어미 → 조사 뒤 띄어쓰기 순으로 나눈다. 따옴표 안은 끊지 않는다. 노트에 <br>을 직접 쓴 문단은 그대로 둔다 */
const BR_MAX=()=>+(getComputedStyle(document.documentElement).getPropertyValue('--ptp-breath')||28)||28;
const BR_A=/(면서|지만|는데|은데|니까|도록|려고|어서|아서|해서|하고|되고|있고|없고|않고|이고|하며|으며|하면|으면|시면|라면|다면|이면|되면|보면|주면|기에|므로|듯이|다가|는데도)$/,BR_B=/(은|는|을|를|이|가|에|에서|으로|로|와|과|도|께|에게|까지|부터|처럼|보다|이나|마다)$/,
 BR_NO=/^(때|것|수|데|뿐|줄|적|중)(?![가-힣]{3})|^(아니|아닌|않|못|됩니다|합니다|입니다|있습니다|없습니다)/,BR_AUX=/^(보|주|드리|두|놓|달|내|가|오|있|계|버리|싶)/;
function breathe(html){const M=BR_MAX(),box=document.createElement('div');box.innerHTML=html;
 box.querySelectorAll('p').forEach(p=>{if(p.querySelector('br'))return;const tags=[];let s=p.innerHTML.replace(/<[^>]+>/g,t=>'\u0001'+(tags.push(t)-1)+'\u0002');
  const raw=x=>x.replace(/\u0001\d+\u0002/g,''),vis=x=>raw(x).length,cut=[];let q=0;
  for(let k=0;k<s.length;k++){const c=s[k];if(c==='‘'||c==='“')q++;else if((c==='’'||c==='”')&&q)q--;else if(c===' '&&!q&&/[.?!]$/.test(raw(s.slice(0,k))))cut.push(k)}
  let lines=[],a=0;cut.forEach(k=>{lines.push(s.slice(a,k));a=k+1});lines.push(s.slice(a));
  const rank=(l,k)=>{const L=raw(l.slice(0,k)),R=raw(l.slice(k+1)),pw=L.split(' ').pop(),nw=R.split(' ')[0];
   if(BR_NO.test(nw)||(/[어아해여워와줘봐러]$/.test(pw)&&BR_AUX.test(nw)))return 9;if(/[A-Za-z]$/.test(pw)&&/^[A-Za-z]/.test(nw))return 9;return /,$/.test(pw)?0:BR_A.test(pw)?1:BR_B.test(pw)?2:3};
  const split=l=>{if(vis(l)<=M)return[l];const sp=[];let d=0;for(let k=0;k<l.length-1;k++){const c=l[k];if(c==='‘'||c==='“')d++;else if((c==='’'||c==='”')&&d)d--;else if(c===' '&&!d&&k>0)sp.push({k,r:rank(l,k),m:Math.abs(vis(l.slice(0,k))-vis(l)/2)})}
   const ok=sp.filter(x=>vis(l.slice(0,x.k))>=5&&vis(l.slice(x.k+1))>=8&&x.r<9);if(!ok.length)return[l];ok.sort((x,y)=>x.r-y.r||x.m-y.m);const b=ok[0].k;return[...split(l.slice(0,b)),...split(l.slice(b+1))]};
  lines=lines.flatMap(split);const out=[];lines.forEach(l=>{const t=out[out.length-1];if(t!==undefined&&!/[.?!]$/.test(raw(t))&&vis(t)<10&&vis(t)+vis(l)+1<=M)out[out.length-1]=t+' '+l;else out.push(l)});
  p.innerHTML=out.join('<br>').replace(/\u0001(\d+)\u0002/g,(m,i)=>tags[+i])});
 return box.innerHTML}
const notesView=i=>breathe(notesOf(i));window.ptpBreathe=breathe;

const secOf=i=>{const n=noteEl(i);return n?Math.round(n.textContent.replace(/\s+/g,'').length/RATE()*60):0};
const dur=s=>s<60?s+'초':Math.floor(s/60)+'분'+(s%60?' '+(s%60)+'초':'');
const two=n=>String(n).padStart(2,'0');
function total(){let s=0;for(let i=0;i<wraps.length;i++)s+=secOf(i);return s}
const isOn=()=>typeof presenting!=='undefined'&&presenting;
const say=(t,ms)=>typeof flash==='function'&&flash(t,ms||1800);
/* ----- 발표자 도구 (듀얼 모니터) ----- */
let win=null,t0=0,tick=0,paused=0,editOn=false,fs=+(localStorage.getItem('ptp-pv-fs2')||34);
const WCSS='html,body.pv{height:100%}body.pv{margin:0!important;padding:0!important;background:#0d1219!important;color:#e9ecf4;font-family:"Pretendard Variable",Pretendard,"Malgun Gothic",sans-serif;font-size:16px;line-height:1.5;display:grid!important;grid-template-rows:auto 1fr auto;height:100vh;overflow:hidden;word-break:keep-all;letter-spacing:0}'
+'.pv-top{display:flex;align-items:center;gap:18px;padding:10px 18px;background:#070a10;border-bottom:1px solid #ffffff1a}.pv-top b{font:800 18px Consolas,"Noto Sans KR","Malgun Gothic",monospace;color:#ffd166}.pv-top .ttl{flex:1;font-size:15px;color:#c9cfdf;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}'
+'.pv-top .cc{max-width:34%;font-size:13px;color:#8a96ad;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.pv-top .clk{font:600 15px Consolas,"Noto Sans KR","Malgun Gothic",monospace;color:#aab3c5}.pv-top time{font:800 30px Consolas,"Noto Sans KR","Malgun Gothic",monospace;letter-spacing:1px;color:#fff;cursor:pointer}.pv-top time.paused{color:#8a96ad}.pv-top .pace{min-width:120px;text-align:right;font-size:13.5px;color:#aab3c5}.pv-top .pace.late{color:#ff9e7a}.pv-top .pace.early{color:#8fd6a8}'
+'.pv-top .live{padding:3px 10px;border-radius:999px;font-size:12.5px;font-weight:800;background:#ffffff14;color:#8a96ad}.pv-top .live.on{background:#e5484d;color:#fff}'
+'.pv-main{display:grid;grid-template-columns:1fr 1.35fr;gap:16px;padding:16px 18px;min-height:0}.pv-left,.pv-right{display:flex;flex-direction:column;gap:10px;min-height:0}'
+'.pv-lab{font-size:12.5px;font-weight:700;color:#8a96ad;letter-spacing:.3px}.pv-slot{position:relative;width:100%;overflow:hidden;border-radius:8px;background:#000;box-shadow:0 0 0 1px #ffffff1f}.pv-slot.cur{box-shadow:0 0 0 2px #ffd166}.pv-slot>.sheet{position:absolute!important;left:0;top:0;margin:0!important;transform-origin:0 0}.pv-slot .end{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#8a96ad;font-size:15px}'
+'.pv-row{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}.pv-row>div{display:flex;flex-direction:column;gap:8px;min-width:0}.pv-meta{padding-top:24px;font-size:14px;line-height:1.7;color:#aab3c5}.pv-meta b{display:block;font-size:22px;font-weight:800;color:#fff}'
+'.pv-sh{display:flex;align-items:center;gap:6px}.pv-sh .pv-lab{flex:1}.pv-sh button{font:inherit;font-size:13px;padding:5px 11px;border-radius:7px;border:1px solid #ffffff2e;background:#ffffff10;color:#dfe5f0;cursor:pointer}.pv-sh button:hover{background:#ffffff22}.pv-sh button[aria-pressed=true]{background:#ffd166;border-color:#ffd166;color:#111}.pv-sh button.dirty::after{content:"";display:inline-block;width:7px;height:7px;margin-left:6px;border-radius:50%;background:#ff9e7a;vertical-align:middle}.pv-sh i{width:1px;height:18px;margin:0 4px;background:#ffffff26}'
+'.pv-script{flex:1;min-height:0;overflow:auto;padding:14px 18px;border-radius:8px;background:#141b26;box-shadow:inset 0 0 0 1px #ffffff14;line-height:1.55;font-weight:500;letter-spacing:-.2px}.pv-script p{margin:0 0 .9em}.pv-script b{color:#ffd166;font-weight:700}.pv-script:empty::before{content:"이 쪽에는 스크립트가 없습니다";color:#8a96ad}'
+'.pv-script[contenteditable=true]{background:#1b2433;box-shadow:inset 0 0 0 2px #ffd166;outline:none;caret-color:#ffd166}.pv-script[contenteditable=true]:empty::before{content:"여기에 말할 내용을 쓰세요"}'
+'.pv-bot{display:flex;align-items:center;gap:10px;padding:10px 18px;background:#070a10;border-top:1px solid #ffffff1a;font-size:13.5px;color:#aab3c5}.pv-bot button{font:inherit;font-size:14px;padding:8px 14px;border-radius:8px;border:1px solid #ffffff33;background:#ffffff12;color:#fff;cursor:pointer;white-space:nowrap}.pv-bot button:hover{background:#ffffff26}.pv-bot button.big{padding:8px 22px;font-weight:800}'

+'.pv-keys{flex:1;display:flex;flex-wrap:wrap;justify-content:center;gap:6px 8px}.pv-keys span{flex:none!important;display:inline-flex;align-items:center;gap:4px;padding:3px 9px 3px 4px;border-radius:7px;background:#ffffff0d;box-shadow:inset 0 0 0 1px #ffffff17;color:#aab3c5;font-size:12.5px;white-space:nowrap}'
+'.pv-keys kbd{min-width:22px;padding:1px 6px;border-radius:5px;border:1px solid #ffffff40;border-bottom-width:2px;background:#ffffff14;color:#fff;font:700 12px Consolas,"Noto Sans KR","Malgun Gothic",monospace;text-align:center}.pv-keys em{font-style:normal;margin-left:3px}'
+'body.pv.lt{background:#eceef1!important;color:#1f2328}.lt .pv-top,.lt .pv-bot{background:#fff;border-color:#00000014}.lt .pv-top b{color:#8a5a00}.lt .pv-top .ttl{color:#3b4048}.lt .pv-top .cc,.lt .pv-lab,.lt .pv-top time.paused,.lt .pv-slot .end,.lt .pv-script:empty::before{color:#6a6f76}.lt .pv-top .clk,.lt .pv-top .pace,.lt .pv-meta,.lt .pv-bot,.lt .pv-keys span{color:#4f545b}.lt .pv-top time,.lt .pv-meta b{color:#111}.lt .pv-top .pace.late{color:#c2410c}.lt .pv-top .pace.early{color:#15803d}.lt .pv-top .live{background:#0000000d;color:#6a6f76}.lt .pv-slot{box-shadow:0 0 0 1px #0000001f}.lt .pv-slot.cur{box-shadow:0 0 0 2px #d99a00}.lt .pv-sh button,.lt .pv-bot button{border-color:#00000024;background:#fff;color:#1f2328}.lt .pv-sh button:hover,.lt .pv-bot button:hover{background:#f1f2f4}.lt .pv-sh button[aria-pressed=true]{background:#ffd166;border-color:#e0b040;color:#111}.lt .pv-sh i{background:#0000001f}.lt .pv-script{background:#fff;box-shadow:inset 0 0 0 1px #00000014;color:#1f2328}.lt .pv-script b{color:#8a5a00}.lt .pv-script[contenteditable=true]{background:#fffdf3;box-shadow:inset 0 0 0 2px #d99a00;caret-color:#8a5a00}.lt .pv-keys span{background:#fff;box-shadow:inset 0 0 0 1px #00000014}.lt .pv-keys kbd{border-color:#00000033;background:#f6f7f8;color:#1f2328}';
const KEYS=[[['←','→','Space'],'넘기기'],[['Home','End'],'처음·끝'],[['B'],'검은 화면'],[['E'],'스크립트 고치기'],[['+','−'],'글자 크기'],[['R'],'시간 처음부터']];
const fmt=ms=>{const s=Math.max(0,Math.floor(ms/1000));return two(Math.floor(s/60))+':'+two(s%60)};
const el=()=>Date.now()-t0-(paused?Date.now()-paused:0);
function clone(i,slot){slot.innerHTML='';const s=sheetOf(i);if(!s){slot.innerHTML='<div class="end">마지막 쪽입니다</div>';return}
 const c=s.cloneNode(true);c.querySelectorAll('.notes,canvas.bg-loop').forEach(n=>n.remove());c.classList.remove('mo-run');c.removeAttribute('id');c.style.transform='';c.style.setProperty('--k',getComputedStyle(s).getPropertyValue('--k'));slot.appendChild(c);
 const fit=()=>{const k=slot.clientWidth/c.offsetWidth;c.style.transform='scale('+k+')';slot.style.height=c.offsetHeight*k+'px'};fit();slot._fit=fit}
function remain(i){let s=0;for(let j=i;j<wraps.length;j++)s+=secOf(j);return s}
function meta(d,i){d.getElementById('es').innerHTML=secOf(i)?'이 쪽 말하는 시간<b>'+dur(secOf(i))+'</b>남은 스크립트<b>'+dur(remain(i))+'</b>':''}
function syncWin(){if(!win||win.closed)return;const d=win.document,on=isOn(),l=d.getElementById('live');d.body.classList.toggle('lt',document.documentElement.dataset.ui==='light');l.classList.toggle('on',on);l.textContent=on?'발표 중':'준비';
 const sv=d.getElementById('sv');sv.classList.toggle('dirty',typeof dirty!=='undefined'&&!!dirty)}
function paintWin(){if(!win||win.closed)return;const d=win.document,i=current,n=wraps.length;
 d.getElementById('pg').textContent=two(i+1)+' / '+two(n);d.getElementById('ttl').textContent=titleOf(i);d.title='발표자 도구 · '+(i+1)+' / '+n;
 clone(i,d.getElementById('cur'));clone(i+1,d.getElementById('nxt'));d.getElementById('nl').textContent=i+1<n?'다음 쪽 · '+two(i+2)+' '+titleOf(i+1):'다음 쪽 없음';
 const sc=d.getElementById('sc');sc.dataset.i=i;sc.contentEditable=editOn?'true':'false';sc.innerHTML=editOn?notesOf(i):notesView(i);sc.scrollTop=0;meta(d,i);pace();syncWin()}
function pace(){if(!win||win.closed)return;const d=win.document,p=d.getElementById('pace'),tot=total();if(!tot){p.textContent='';return}
 const plan=(tot-remain(current))*1000,diff=Math.round((el()-plan)/1000);p.className='pace'+(diff>30?' late':diff<-30?' early':'');p.textContent=Math.abs(diff)<=30?'계획대로':(diff>0?fmt(diff*1000)+' 늦음':fmt(-diff*1000)+' 빠름')}
function size(d){d.querySelectorAll('.pv-slot').forEach(s=>s._fit&&s._fit());d.getElementById('sc').style.fontSize=fs+'px'}
/* 발표 시작·종료: 발표자 도구 창에서 누르면 덱 창이 발표 보기로 바뀐다. 전체 화면은 브라우저가 덱 창에서 한 번 클릭해야 허용하므로, 안내 후 덱 화면을 한 번 클릭하면 전체 화면이 된다 */

function setEdit(v){editOn=v;if(!win||win.closed)return;const d=win.document,b=d.getElementById('ed');b.setAttribute('aria-pressed',v);b.textContent=v?'고치기 끝':'스크립트 고치기';paintWin();if(v){const sc=d.getElementById('sc');sc.focus();const r=d.createRange();r.selectNodeContents(sc);r.collapse(false);const s=win.getSelection();s.removeAllRanges();s.addRange(r)}}
function saveNow(){if(typeof saveHtml==='function'){saveHtml();setTimeout(syncWin,60)}}
/* ----- 화면 배치: 여러 화면이면 발표자 도구를 덱 창이 없는 화면에 놓고, 화면이 하나면 발표자 도구를 감춘다 ----- */
const MULTI=()=>screen.isExtended===true,SINGLE=()=>screen.isExtended===false;
let sd=null;
async function details(ask){if(sd)return sd;if(!window.getScreenDetails)return null;
 if(!ask){try{const p=await navigator.permissions.query({name:'window-management'});if(p.state!=='granted')return null}catch(_){return null}}
 try{sd=await window.getScreenDetails();sd.addEventListener('screenschange',ui)}catch(_){sd=null}ui();return sd}
function other(){if(!sd)return null;return sd.screens.find(s=>s!==sd.currentScreen)||null}
function placeWin(){if(!win||win.closed||!sd)return;const o=other();if(!o)return;try{win.moveTo(o.availLeft,o.availTop);win.resizeTo(o.availWidth,o.availHeight)}catch(_){}}
function ui(){const nb=document.getElementById('notesBtn');if(nb)nb.hidden=SINGLE();if(SINGLE()&&win&&!win.closed)win.close()}
screen.addEventListener&&screen.addEventListener('change',()=>{if(MULTI())details(false);ui()});
function openWin(auto){if(SINGLE()){say('발표자 도구는 보조 모니터를 연결했을 때 쓸 수 있습니다',2200);return}if(win&&!win.closed){win.focus();return}
 if(!auto&&MULTI()&&!sd)details(true).then(placeWin);
 const o=sd&&other(),ft=o?'left='+o.availLeft+',top='+o.availTop+',width='+o.availWidth+',height='+o.availHeight:'width=1280,height=760';
 win=window.open('','ptp-presenter',ft);if(!win){say(auto?'N을 누르면 발표자 도구가 열립니다':'팝업이 막혀 발표자 도구를 열지 못했습니다',1800);return}
 const css=[...document.querySelectorAll('style,link[rel=stylesheet]')].map(n=>n.outerHTML).join('');const bt=document.body.getAttribute('data-type');
 const keys=KEYS.map(([k,t])=>'<span>'+k.map(x=>'<kbd>'+x+'</kbd>').join('')+'<em>'+t+'</em></span>').join('');
 const d=win.document;d.open();d.write('<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>발표자 도구</title>'+css+'<style>'+WCSS+'</style></head><body class="pv"'+(bt?' data-type="'+bt+'"':'')+'><header class="pv-top"><b id="pg"></b><span class="live" id="live"></span><span class="ttl" id="ttl"></span><span class="cc" id="cc"></span><span class="pace" id="pace"></span><span class="clk" id="clk"></span><time id="tm" title="경과 시간 · 누르면 멈춤/계속">00:00</time></header><main class="pv-main"><div class="pv-left"><span class="pv-lab">지금 화면</span><div class="pv-slot cur" id="cur"></div><div class="pv-row"><div><span class="pv-lab" id="nl"></span><div class="pv-slot" id="nxt"></div></div><div class="pv-meta" id="es"></div></div></div><div class="pv-right"><div class="pv-sh"><span class="pv-lab">발표 스크립트</span><button id="ed" aria-pressed="false" title="이 쪽 스크립트를 바로 고치기 (E · 끝내기 Esc)">스크립트 고치기</button><button id="sv" title="고친 내용을 덱 파일로 저장 (Ctrl+S)">저장</button><i></i><button id="fm" title="글자 작게 (−)">가−</button><button id="fp" title="글자 크게 (+)">가+</button><button id="pr" title="전체 스크립트를 A4로 인쇄">인쇄</button></div><div class="pv-script" id="sc"></div></div></main><footer class="pv-bot"><button class="big" id="pv">← 이전</button><button class="big" id="nt">다음 →</button><div class="pv-keys">'+keys+'</div><button id="rs" title="경과 시간을 0으로 (R)">시간 처음부터</button></footer></body></html>');d.close();
 try{d.execCommand('defaultParagraphSeparator',false,'p')}catch(_){}
 t0=Date.now();paused=0;clearInterval(tick);tick=setInterval(()=>{if(!win||win.closed){clearInterval(tick);return}const t=win.document.getElementById('tm');t.textContent=fmt(el());t.classList.toggle('paused',!!paused);win.document.getElementById('clk').textContent=new Date().toLocaleTimeString('ko-KR',{hour:'2-digit',minute:'2-digit'});pace();syncWin()},500);
 const go=v=>show(current+v),bk=()=>{if(typeof blank==='function'&&isOn()){typeof blankOn!=='undefined'&&blankOn?blank(false):blank('#000')}},fz=v=>{fs=Math.max(20,Math.min(60,fs+v));localStorage.setItem('ptp-pv-fs2',fs);size(d)},rs=()=>{t0=Date.now();paused=0},tp=()=>{if(paused){t0+=Date.now()-paused;paused=0}else paused=Date.now()};
 d.getElementById('pv').onclick=()=>go(-1);d.getElementById('nt').onclick=()=>go(1);d.getElementById('rs').onclick=rs;d.getElementById('fm').onclick=()=>fz(-2);d.getElementById('fp').onclick=()=>fz(2);d.getElementById('tm').onclick=tp;
 d.getElementById('ed').onclick=()=>setEdit(!editOn);d.getElementById('sv').onclick=saveNow;d.getElementById('pr').onclick=()=>printScript(win);
 {const C=window.ptpConcept;if(C&&C.concept)d.getElementById('cc').textContent='컨셉 · '+C.concept}
 const sc=d.getElementById('sc');sc.addEventListener('input',()=>{const i=+sc.dataset.i,s=sheetOf(i);if(!s)return;let n=noteEl(i);if(!n){n=document.createElement('aside');n.className='notes';s.appendChild(n)}n.innerHTML=sc.innerHTML;typeof markDirty==='function'&&markDirty(true);meta(d,i);syncWin()});
 ui();placeWin();
 d.addEventListener('keydown',e=>{const k=e.key,c=k.toLowerCase();
  if((e.ctrlKey||e.metaKey)&&c==='s'){e.preventDefault();saveNow();return}if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(editOn&&e.target===sc){if(k==='Escape'){e.preventDefault();setEdit(false)}return}
  if(k==='ArrowRight'||k==='PageDown'||k===' '||k==='ArrowDown'){e.preventDefault();go(1)}else if(k==='ArrowLeft'||k==='PageUp'||k==='ArrowUp'){e.preventDefault();go(-1)}
  else if(c==='b'||k==='.'){e.preventDefault();bk()}else if(c==='e'){e.preventDefault();setEdit(!editOn)}else if(k==='+'||k==='='){fz(2)}else if(k==='-'){fz(-2)}else if(c==='r'){rs()}else if(k==='Home'){show(0)}else if(k==='End'){show(wraps.length-1)}});
 win.addEventListener('resize',()=>size(d));paintWin();size(d);d.fonts&&d.fonts.ready.then(()=>size(d))}
function printScript(from){const w=(from&&!from.closed?from:window).open('','ptp-script-print');if(!w){typeof flash==='function'&&flash('팝업이 막혀 인쇄 창을 열지 못했습니다',1800);return}
 let h='';wraps.forEach((x,i)=>{h+='<section><h2><b>'+two(i+1)+'</b> '+titleOf(i).replace(/</g,'&lt;')+(secOf(i)?'<span>약 '+dur(secOf(i))+'</span>':'')+'</h2><div>'+(notesView(i)||'<p class="none">노트 없음</p>')+'</div></section>'});
 w.document.open();w.document.write('<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>'+(document.title||'발표')+' — 발표 스크립트</title><style>@page{size:A4;margin:16mm 18mm}body{font-family:"Pretendard Variable",Pretendard,"Malgun Gothic",sans-serif;color:#1b2433;font-size:11.5pt;line-height:1.75}h1{font-size:17pt;margin:0 0 2mm}.sum{color:#5b6577;margin:0 0 8mm}section{break-inside:avoid;padding:4mm 0 3mm;border-top:1px solid #d5dbe5}h2{display:flex;gap:3mm;align-items:baseline;margin:0 0 2mm;font-size:12.5pt}h2 b{font-family:Consolas,"Noto Sans KR","Malgun Gothic",monospace;color:#5b6577}h2 span{margin-left:auto;font-size:9.5pt;font-weight:500;color:#5b6577}p{margin:0 0 2mm}.none{color:#9aa3b3}</style></head><body><h1>'+(document.title||'발표')+' — 발표 스크립트</h1><p class="sum">'+wraps.length+'쪽 · 말하는 시간 약 '+dur(total())+'</p>'+h+'</body></html>');w.document.close();w.focus();setTimeout(()=>w.print(),300)}
/* ----- 연결 ----- */
const base=show;window.show=show=function(i,raw){const r=base.apply(this,arguments);paintWin();return r};
if(typeof setPresent==='function'){const bp=setPresent;window.setPresent=setPresent=function(on){const was=isOn(),r=bp.apply(this,arguments);if(on&&!was&&MULTI()&&sd&&(!win||win.closed))openWin(true);if(win&&!win.closed)setTimeout(()=>{paintWin();syncWin()},50);return r}}
if(typeof cleanHtml==='function'){const bc=cleanHtml;window.cleanHtml=cleanHtml=function(){const out=[...document.querySelectorAll('#notesBtn')].map(n=>[n,n.parentNode,n.nextSibling]);out.forEach(([n])=>n.remove());try{return bc.apply(this,arguments)}finally{out.reverse().forEach(([n,p,s])=>p&&p.insertBefore(n,s&&s.parentNode===p?s:null))}}}
addEventListener('keydown',e=>{if(e.key.toLowerCase()!=='n'||e.ctrlKey||e.metaKey||e.altKey)return;if(typeof editing!=='undefined'&&editing)return;if(e.target.closest&&e.target.closest('input,textarea,[contenteditable="true"]'))return;e.preventDefault();openWin()},true);
if(document.querySelector('.sheet .notes')){const m=document.getElementById('mode');if(m&&m.parentNode){const b=document.createElement('button');b.id='notesBtn';b.type='button';b.textContent='발표자 도구';b.title='발표자 도구 — 듀얼 모니터의 노트북 화면용 (N)';b.addEventListener('click',()=>openWin());m.parentNode.insertBefore(b,m)}}
ui();if(MULTI())details(false);
addEventListener('beforeunload',()=>{if(win&&!win.closed)win.close()});
window.ptpNotes=openWin;window.ptpScriptPrint=printScript;
})();
