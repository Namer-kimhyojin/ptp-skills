/* ptp-deck 선택: 스토리 키트 (references/planning.md)
   쓰는 법: DECK_JS 자리표시 뒤(motion-kit.js 다음)에 덧붙인다.
   - <script type="application/json" id="deck-concept"> 안에 {"concept":"…","promise":"…","motif":"…","palette":"…","motion":"…","voice":"…"} (head에 둔다)
     덱 하나의 컨셉 카드. 발표자 도구 머리글과 ?plan 화면에 보인다.
   - section.sheet의 data-beat="open|frame|turn|build|peak|proof|act|close": 쪽의 이야기 역할. 역할마다 모션 빠르기(--mo-tempo)가 정해진다.
   - [data-motif]: 컨셉의 상징(모티프)을 담은 개체. ?plan이 어느 쪽에 모티프가 있는지 센다.
   - 주소 끝 ?plan 또는 deckPlan(true): 컨셉 카드·이야기 곡선·쪽별 구성표·점검 결과를 한 화면에. deckPlan()은 점검 결과 배열만 돌려준다. */
(()=>{
const BEAT={open:{n:'열기',e:3,t:1.25},frame:{n:'틀',e:2,t:1},turn:{n:'전환',e:4,t:.9},build:{n:'쌓기',e:3,t:1},peak:{n:'정점',e:5,t:1.35},proof:{n:'근거',e:3,t:.85},act:{n:'행동',e:4,t:.9},close:{n:'닫기',e:3,t:1.3}};
const sheets=()=>[...document.querySelectorAll('.sheet')];
function concept(){const n=document.getElementById('deck-concept');if(!n)return null;try{return JSON.parse(n.textContent)}catch(_){return null}}
sheets().forEach(s=>{const b=BEAT[s.dataset.beat];if(b&&!s.style.getPropertyValue('--mo-tempo'))s.style.setProperty('--mo-tempo',b.t)});
window.ptpConcept=concept();
const title=s=>{const h=s.querySelector('h2,h1,blockquote');return h?(h.innerText||h.textContent).replace(/\s+/g,' ').trim():(s.getAttribute('aria-label')||'')};
const sig=s=>{const m=s.querySelector('main');const own=[...s.classList].filter(c=>!/^(sheet|lg-|mo-run|active)/.test(c)).sort().join('.');
 return own+'|'+(m?[...m.children].filter(c=>c.tagName!=='ASIDE').map(c=>(c.className&&typeof c.className==='string'?c.className.trim().split(/\s+/)[0]:c.tagName.toLowerCase())).join('+'):'')};
const chars=s=>{const n=s.querySelector('.notes');return n?n.textContent.replace(/\s/g,'').length:0};
function deckPlan(open){const S=sheets(),C=concept(),out=[],add=(i,m)=>out.push({page:i<0?null:i+1,msg:m});
 if(!C||!C.concept)add(-1,'컨셉 카드(#deck-concept)가 없습니다 — 컨셉 한 줄·모티프·색·움직임·말투를 먼저 정한다');
 else['promise','motif','palette','motion','voice'].forEach(k=>{if(!C[k])add(-1,'컨셉 카드에 '+k+' 항목이 없습니다')});
 const beats=S.map(s=>s.dataset.beat||'');const miss=beats.map((b,i)=>BEAT[b]?null:i+1).filter(Boolean);
 if(miss.length)add(-1,'data-beat가 없는 쪽: '+miss.join(', '));
 if(beats[0]&&beats[0]!=='open')add(0,'첫 쪽은 open(열기)이 자연스럽습니다');
 if(beats.length&&beats[beats.length-1]&&beats[beats.length-1]!=='close')add(S.length-1,'마지막 쪽은 close(닫기)가 자연스럽습니다');
 const pk=beats.filter(b=>b==='peak').length;if(beats.some(Boolean)&&(pk<1||pk>2))add(-1,'정점(peak) 쪽은 1~2개가 알맞습니다(지금 '+pk+'개)');
 let run=1;S.forEach((s,i)=>{if(i&&sig(s)===sig(S[i-1])){run++;if(run===3)add(i,'같은 구성이 세 쪽 이어집니다 — 구성을 바꾸거나 쪽을 합친다')}else run=1});
 const st=S.map(s=>s.matches('.stage')),ns=st.filter(Boolean).length;if(ns>3)add(-1,'무대 쪽이 '+ns+'쪽입니다 — 덱당 2~3쪽만(나머지는 근거 쪽으로)');
 st.forEach((v,i)=>{if(!v)return;if(st[i-1])add(i,'무대 쪽이 이어집니다 — 사이에 근거 쪽을 둔다');const b=beats[i];if(BEAT[b]&&!['open','turn','peak','act','close'].includes(b))add(i,'무대 쪽은 열기·전환·정점·행동·닫기 쪽에 쓴다(지금 '+BEAT[b].n+')');
  const hero=s=>s.querySelector('.stage-num,.stage-word,.stage-pair');if(!hero(S[i]))add(i,'무대 쪽에 주인공(.stage-num·.stage-word·.stage-pair)이 없습니다');if(S[i].querySelectorAll('.stage-num,.stage-word,.stage-pair').length>1)add(i,'무대 쪽의 주인공은 하나만')});
 S.forEach((s,i)=>{const h=s.querySelector('h2');if(h&&h.querySelectorAll('em').length>1)add(i,'제목 강조(em)는 한 곳만');
  const b=beats[i];if(b==='peak'&&!s.querySelector('[data-mo]')&&!s.dataset.transition)add(i,'정점 쪽에 연출(data-mo·전환)이 없습니다');
  const n=s.querySelector('.notes');if(document.querySelector('.sheet .notes')){if(!n)add(i,'발표 스크립트가 없습니다');else if(i<S.length-1&&n.querySelectorAll('p').length<2)add(i,'스크립트가 한 문단뿐입니다 — 다음 쪽으로 건너가는 문장을 끝에 둔다')}});
 const mo=S.map(s=>!!s.querySelector('[data-motif]'));if(C&&C.motif){const k=mo.filter(Boolean).length;if(k<3)add(-1,'모티프([data-motif])가 '+k+'쪽에만 있습니다 — 열기·전환·닫기 쪽에 반복한다');
  [0,S.length-1].forEach(i=>{if(S[i]&&!mo[i])add(i,'열기·닫기 쪽에 모티프가 없습니다')})}
 if(open)panel(S,C,beats,mo,out);return out}
function panel(S,C,beats,mo,out){let p=document.getElementById('ptp-plan');if(p)p.remove();p=document.createElement('div');p.id='ptp-plan';
 const esc=t=>String(t==null?'':t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const W=Math.max(320,S.length*28),H=90,x=i=>14+i*(W-28)/Math.max(1,S.length-1),y=i=>H-12-((BEAT[beats[i]]||{e:0}).e)*(H-24)/5;
 const pts=S.map((s,i)=>x(i)+','+y(i)).join(' ');
 const svg='<svg viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'"><polyline points="'+pts+'" fill="none" stroke="#ffd166" stroke-width="2"/>'+S.map((s,i)=>'<circle cx="'+x(i)+'" cy="'+y(i)+'" r="'+(beats[i]==='peak'?6:3.5)+'" fill="'+(beats[i]?'#ffd166':'#ff7a6b')+'"><title>'+(i+1)+' '+esc((BEAT[beats[i]]||{n:'역할 없음'}).n)+'</title></circle>'+(mo[i]?'<rect x="'+(x(i)-3)+'" y="'+(H-6)+'" width="6" height="4" fill="#7fd1ff"/>':'')).join('')+'</svg>';
 const card=C?['concept:컨셉','promise:청중이 얻는 것','motif:모티프','palette:색','motion:움직임','voice:말투'].map(k=>{const [a,b]=k.split(':');return '<div><small>'+b+'</small><b>'+esc(C[a]||'—')+'</b></div>'}).join(''):'<div><b>컨셉 카드가 없습니다</b></div>';
 const rows=S.map((s,i)=>'<tr data-i="'+i+'"><td>'+String(i+1).padStart(2,'0')+'</td><td><span class="bt b-'+esc(beats[i]||'none')+'">'+esc((BEAT[beats[i]]||{n:'—'}).n)+'</span></td><td>'+esc(title(s))+'</td><td><code>'+esc(sig(s))+'</code></td><td>'+esc(s.dataset.transition||'')+'</td><td>'+(s.querySelectorAll('[data-mo]').length||'')+'</td><td>'+(mo[i]?'●':'')+'</td><td>'+(chars(s)?Math.round(chars(s)/280*60)+'초':'')+'</td></tr>').join('');
 p.innerHTML='<style>#ptp-plan{position:fixed;inset:0;z-index:2147483000;overflow:auto;background:#0d1219;color:#e9ecf4;font:14px/1.5 "Pretendard Variable",Pretendard,"Malgun Gothic",sans-serif;padding:22px 28px;letter-spacing:0}#ptp-plan *{letter-spacing:0}#ptp-plan h2{font-family:inherit!important;font-size:20px!important;font-weight:800!important;line-height:1.3!important;color:#fff!important;text-align:left!important;margin:0 0 12px!important;padding:0!important;border:0!important;display:flex;gap:12px;align-items:center}#ptp-plan h2 button{margin-left:auto;font:inherit;font-size:13px;padding:6px 12px;border-radius:8px;border:1px solid #ffffff40;background:#ffffff12;color:#fff;cursor:pointer}'
 +'#ptp-plan .card{display:grid;grid-template-columns:2fr repeat(5,1fr);gap:10px;margin-bottom:14px}#ptp-plan .card div{background:#141b26;border-radius:8px;padding:10px 12px;box-shadow:inset 0 0 0 1px #ffffff14}#ptp-plan .card small{display:block;color:#8a96ad;font-size:12px}#ptp-plan .card div:first-child b{font-size:17px;color:#ffd166}'
 +'#ptp-plan .arc{overflow:auto;background:#141b26;border-radius:8px;padding:8px 10px;margin-bottom:14px}#ptp-plan .warn{margin:0 0 14px;padding:10px 14px 10px 30px;background:#2a1a17;border-radius:8px;color:#ffb4a8}#ptp-plan .warn:empty{display:none}#ptp-plan .ok{color:#8fd6a8;margin:0 0 14px}'
 +'#ptp-plan table{width:100%;border-collapse:collapse;font-size:13px!important;background:transparent!important;color:#e9ecf4!important;box-shadow:none!important;border:0!important}#ptp-plan tr,#ptp-plan tbody{background:transparent!important}#ptp-plan td{padding:6px 8px!important;border:0!important;border-bottom:1px solid #ffffff14!important;vertical-align:top;background:transparent!important;color:inherit!important;font-size:13px!important;text-align:left!important}#ptp-plan tr{cursor:pointer}#ptp-plan tr:hover td{background:#ffffff0d}#ptp-plan code{font-size:11.5px;color:#9fb0c8}#ptp-plan .bt{display:inline-block;min-width:3em;text-align:center;padding:1px 8px;border-radius:99px;background:#ffffff1a;font-size:12px}#ptp-plan .b-peak{background:#ffd166;color:#111}#ptp-plan .b-turn,#ptp-plan .b-act{background:#7fd1ff33}#ptp-plan .b-none{background:#ff7a6b33;color:#ffb4a8}</style>'
 +'<h2>기획 점검 <small style="font-weight:500;color:#8a96ad;font-size:13px">'+S.length+'쪽 · 줄을 누르면 그 쪽으로</small><button type="button" data-x>닫기</button></h2><div class="card">'+card+'</div><div class="arc">'+svg+'</div>'
 +(out.length?'<ol class="warn">'+out.map(o=>'<li>'+(o.page?o.page+'쪽 · ':'')+esc(o.msg)+'</li>').join('')+'</ol>':'<p class="ok">점검 항목 모두 통과</p>')
 +'<table><tbody>'+rows+'</tbody></table>';
 p.addEventListener('click',e=>{if(e.target.closest('[data-x]')){p.remove();return}const r=e.target.closest('tr[data-i]');if(r){p.remove();typeof show==='function'&&show(+r.dataset.i,true)}});
 p.addEventListener('keydown',e=>e.stopPropagation());document.body.appendChild(p)}
if(typeof cleanHtml==='function'){const bc=cleanHtml;window.cleanHtml=cleanHtml=function(){const n=document.getElementById('ptp-plan'),pa=n&&n.parentNode;if(n)n.remove();try{return bc.apply(this,arguments)}finally{if(n)pa.appendChild(n)}}}
window.deckPlan=deckPlan;
if(/[?&]plan\b/.test(location.search))setTimeout(()=>deckPlan(true),600);
})();
