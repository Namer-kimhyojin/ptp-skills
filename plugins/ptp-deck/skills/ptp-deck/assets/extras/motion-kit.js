/* ptp-deck 선택: 모션 키트 (references/motion.md)
   쓰는 법: motion-kit.css는 <style> 안 DECK_CSS 자리표시 뒤에, 이 파일은 DECK_JS 자리표시 뒤에 덧붙인다.
   시안 파일(덱 JS가 없는 compare 화면)에서는 시안 JS 뒤에 이 파일만 넣으면 된다.
   - [data-mo="rise|mask|fill|draw|rule|rule-y|pop|focus|gauge|bar|bar-y|dolly|lift|iris|wipe|type|glow|orbit"]: 쪽이 나타날 때 실행되는 개체 연출.
     순서는 문서 순서대로 --i가 자동으로 붙는다(style에 --i를 직접 쓰면 그 값). 시작 지연은 --mo-d, 길이는 --mo-dur.
   - [data-regrid="f1 f2 f3"]: 격자 상태 클래스를 차례로 바꾸며 FLIP으로 타일이 미끄러지듯 재배치된다. [data-focus="f1"] 자식이 그 상태에서 .on.
   - 빠르기: --mo-tempo(기본 1)가 길이·지연에 곱해진다. story-kit.js가 쪽의 data-beat에 맞춰 넣는다(정점 1.35·근거 .85 등).
   - 쪽 전환: section.sheet의 data-transition="morph|flood|iris". morph는 앞뒤 쪽의 같은 data-morph 개체가 이어서 변한다(View Transitions API).
   인쇄·편집 모드·움직임 줄이기 설정에서는 연출 없이 마지막 모습이다. 연출이 없는 브라우저에서도 내용은 그대로 보인다. */
(()=>{
const MK_RM=matchMedia('(prefers-reduced-motion: reduce)');
const mkOrder=root=>{let n=0;root.querySelectorAll('[data-mo]').forEach(e=>{if(!e.style.getPropertyValue('--i'))e.style.setProperty('--i',n);n++})};
function moFlip(box,mutate,ms){const kids=[...box.children],sh=box.closest('.sheet')||box,k=sh.getBoundingClientRect().width/sh.offsetWidth||1,a=kids.map(e=>e.getBoundingClientRect());mutate();kids.forEach((e,i)=>{const b=e.getBoundingClientRect();if(!b.width||!b.height)return;const dx=(a[i].left-b.left)/k,dy=(a[i].top-b.top)/k,sx=a[i].width/b.width,sy=a[i].height/b.height;if(Math.abs(dx)+Math.abs(dy)<.5&&Math.abs(sx-1)<.01&&Math.abs(sy-1)<.01)return;e.animate([{transformOrigin:'0 0',transform:`translate(${dx}px,${dy}px) scale(${sx},${sy})`},{transformOrigin:'0 0',transform:'none'}],{duration:ms||700,easing:'cubic-bezier(.16,1,.3,1)'})})}
function moRegrid(box,on){clearTimeout(box._mk);const seq=(box.dataset.regrid||'').split(/\s+/).filter(Boolean),all=seq.slice(),ms=+box.dataset.regridMs||1500;const set=c=>moFlip(box,()=>{box.classList.remove(...all);box.querySelectorAll('[data-focus]').forEach(x=>x.classList.toggle('on',!!c&&x.dataset.focus===c));if(c)box.classList.add(c)});
 if(!on){box.classList.remove(...all);box.querySelectorAll('[data-focus]').forEach(x=>x.classList.remove('on'));return}
 const q=[...seq,''];let n=0;const step=()=>{set(q[n++]);if(n<q.length)box._mk=setTimeout(step,ms)};box._mk=setTimeout(step,900)}
/* 한 쪽(또는 시안 한 안)의 연출을 처음부터 다시 실행한다 */
function moPlay(root,on=true){if(!root)return;const sheets=root.matches&&root.matches('.sheet')?[root]:[...root.querySelectorAll('.sheet')];sheets.forEach(s=>{mkOrder(s);s.classList.remove('mo-run');if(on&&!MK_RM.matches){void s.offsetWidth;s.classList.add('mo-run')}s.querySelectorAll('[data-regrid]').forEach(b=>moRegrid(b,on&&!MK_RM.matches))})}
window.moPlay=moPlay;window.moFlip=moFlip;

/* ===== 발표 보기와 연결 (덱 JS가 있을 때만) ===== */
const deckOK=typeof show==='function'&&typeof wraps!=='undefined';
if(deckOK){
 const _show=show;
 const pending=(w,d)=>d>0?!!w.querySelector('[data-step]:not(.is-on)'):!!w.querySelector('[data-step].is-on');
 const modeOf=w=>{const s=w.firstElementChild;return s.dataset.transition||document.getElementById('deck').dataset.transition||''};
 const names=(w,on)=>w.querySelectorAll('[data-morph]').forEach(e=>{e.style.viewTransitionName=on?'mo-'+e.dataset.morph:''});
 const flood=(from,to,go)=>{const s=to.firstElementChild,cs=getComputedStyle(s),c=cs.getPropertyValue('--flood').trim()||cs.getPropertyValue('--blue').trim()||'#005BAC',o=document.createElement('div');o.className='mo-flood';o.style.background=c;document.body.appendChild(o);
  const t=to.querySelector('[data-flood-to]');const a=o.animate([{clipPath:'circle(0% at 50% 50%)'},{clipPath:'circle(75% at 50% 50%)'}],{duration:380,easing:'cubic-bezier(.65,0,.35,1)',fill:'forwards'});
  a.onfinish=()=>{go();let x='50%',y='50%';if(t){const r=t.getBoundingClientRect();x=(r.left+r.width/2)+'px';y=(r.top+r.height/2)+'px'}o.animate([{clipPath:'circle(75% at 50% 50%)'},{clipPath:`circle(0% at ${x} ${y})`}],{duration:520,easing:'cubic-bezier(.16,1,.3,1)',fill:'forwards'}).onfinish=()=>o.remove()}};
 show=function(i,raw){
  if(!presenting||MK_RM.matches)return _show(i,raw);
  const from=current,to=Math.max(0,Math.min(wraps.length-1,i)),d=to-from;
  if(to===from||(!raw&&Math.abs(d)===1&&pending(wraps[from],d))){const r=_show(i,raw);return r}
  const fw=wraps[from],tw=wraps[to],m=modeOf(tw);
  const after=()=>{tw.classList.remove('tp-next','tp-prev','tp-fade','tp-zoom','tp-up','tp-wipe');moPlay(tw.firstElementChild);moPlay(fw.firstElementChild,false)};
  if(m==='morph'&&document.startViewTransition&&fw.querySelector('[data-morph]')){names(fw,true);const vt=document.startViewTransition(()=>{names(fw,false);_show(i,raw);names(tw,true);after()});vt.finished.finally(()=>names(tw,false));return}
  if(m==='flood'){flood(fw,tw,()=>{_show(i,raw);after()});return}
  _show(i,raw);
  if(m==='iris'){tw.classList.remove('tp-fade','tp-zoom','tp-up','tp-wipe','tp-next','tp-prev');tw.animate([{clipPath:'circle(0% at 50% 50%)'},{clipPath:'circle(75% at 50% 50%)'}],{duration:800,easing:'cubic-bezier(.65,0,.35,1)'})}
  moPlay(tw.firstElementChild);moPlay(fw.firstElementChild,false)};
 /* 발표를 시작할 때 첫 쪽도 연출 */
 let wasP=false;new MutationObserver(()=>{const p=document.body.classList.contains('present');if(p&&!wasP)moPlay(wraps[current].firstElementChild);if(!p&&wasP)wraps.forEach(w=>moPlay(w.firstElementChild,false));wasP=p}).observe(document.body,{attributes:true,attributeFilter:['class']});
}

/* ===== 시안 화면(body.compare): 안마다 '연출 미리보기' 버튼과 처음 자동 재생 ===== */
if(document.body.classList.contains('compare')){
 document.querySelectorAll('.variant').forEach(v=>{const h=v.querySelector('.variant-head');if(!h||h.querySelector('.play')||!v.querySelector('[data-mo],[data-regrid]'))return;const b=document.createElement('button');b.type='button';b.className='play';b.textContent='▶ 연출 미리보기';h.appendChild(b)});
 document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.variant .play');if(!b)return;e.stopPropagation();moPlay(b.closest('.variant'))},true);
 (document.fonts?document.fonts.ready:Promise.resolve()).then(()=>setTimeout(()=>document.querySelectorAll('.variant').forEach(v=>moPlay(v)),400));
}
})();
