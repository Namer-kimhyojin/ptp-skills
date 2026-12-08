/* ptp-deck 보관용: 표지 배경 움직임 모티프 (wave 물결선 · orbit 궤도 · net 연결망)
   기본 덱에는 넣지 않는다. 표지 배경(장면 또는 사용자 사진)과 어울리는 "배경 효과"로만, 사용자가 원할 때 쓴다.
   쓰는 법: 표지 <section class="sheet cover ..."> 안 맨 앞에 <canvas class="motif" data-motif="wave|orbit|net" aria-hidden="true"></canvas>를 넣고,
   cover-motifs.css는 <style> 안 DECK_CSS 자리표시 뒤에, 이 파일은 DECK_JS 자리표시 뒤에 덧붙인다. 색은 그 쪽의 --blue를 따른다.
   보이는 동안만 초당 30장 그리고, 화면 밖·인쇄·움직임 줄이기 설정에서는 멈춘 한 장면이다.
   (2026. 12. 포항시 주요현황 표지 시안에서 만든 코드. 표지 글자 배치용 CSS(.cm-*)는 예시이며 기본 표지 마크업에는 필요 없다.) */

/* ===== 움직이는 표지 모티프: canvas.motif[data-motif="wave|orbit|net"] =====
 색은 그 쪽의 --blue에서 가져온다. 쪽이 화면에 보일 때만 그리고(초당 30장), 움직임 줄이기 설정·인쇄에서는 멈춘 한 장면을 그린다. */
const MOT_RM=matchMedia('(prefers-reduced-motion: reduce)');
function motRGB(c){c=c.trim();if(c.length===4)c='#'+[...c.slice(1)].map(x=>x+x).join('');const n=parseInt(c.slice(1,7),16);return[n>>16&255,n>>8&255,n&255]}
function motif(cv){const ctx=cv.getContext('2d'),type=cv.dataset.motif,sheet=cv.closest('.sheet'),[R,G,B]=motRGB(getComputedStyle(sheet).getPropertyValue('--blue')||'#1F78D1'),col=a=>`rgba(${R},${G},${B},${a})`;
 let W=0,H=0,t0=performance.now(),raf=0,last=0,on=false,nodes=[];
 function size(){const dpr=Math.min(2,window.devicePixelRatio||1);W=cv.offsetWidth;H=cv.offsetHeight;cv.width=W*dpr;cv.height=H*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);if(type==='net')seed()}
 function seed(){const n=Math.round(W*H/9000);nodes=Array.from({length:n},(_,i)=>({x:W*(.35+Math.random()*.65),y:Math.random()*H,vx:(Math.random()-.5)*.25,vy:(Math.random()-.5)*.25,r:i%9===0?4.5:2}))}
 function draw(t){const s=t/1000,intro=Math.min(1,(t)/1600),ease=1-Math.pow(1-intro,3);ctx.clearRect(0,0,W,H);
  if(type==='wave'){const N=18;for(let i=0;i<N;i++){const k=i/(N-1),base=H*(.18+k*.72),amp=H*(.035+.05*Math.sin(i*.7+1)),fr=(1.6+k*1.2)/W*Math.PI*2,ph=s*(.35+k*.25)+i*.55;ctx.beginPath();const xEnd=W*ease;for(let x=W*.28;x<=xEnd;x+=6){const y=base+amp*Math.sin(x*fr+ph)+amp*.45*Math.sin(x*fr*2.3-ph*1.3);x===W*.28?ctx.moveTo(x,y):ctx.lineTo(x,y)}ctx.strokeStyle=col(i%5===2?.55:.12+.18*k);ctx.lineWidth=i%5===2?2.2:1.2;ctx.stroke()}}
  else if(type==='orbit'){const cx=W*.74,cy=H*.5,rings=7;for(let i=0;i<rings;i++){const r=(H*.1+i*H*.075)*ease;ctx.beginPath();ctx.ellipse(cx,cy,r*1.25,r,0,0,Math.PI*2);ctx.strokeStyle=col(i===3?.45:.13);ctx.lineWidth=i===3?2:1;ctx.setLineDash(i%2?[2,7]:[]);ctx.stroke()}ctx.setLineDash([]);
   for(let i=0;i<rings;i++){const r=(H*.1+i*H*.075)*ease,sp=(.5-i*.05)*(i%2?-1:1),n=i%3+1;for(let j=0;j<n;j++){const a=s*sp+j*Math.PI*2/n+i;const x=cx+Math.cos(a)*r*1.25,y=cy+Math.sin(a)*r;ctx.beginPath();ctx.arc(x,y,i===3?6:3.2,0,Math.PI*2);ctx.fillStyle=col(i===3?.9:.5);ctx.fill()}}
   const p=(s%4)/4;ctx.beginPath();ctx.ellipse(cx,cy,(H*.1+p*H*.5)*1.25,H*.1+p*H*.5,0,0,Math.PI*2);ctx.strokeStyle=col(.35*(1-p));ctx.lineWidth=2;ctx.stroke();ctx.beginPath();ctx.arc(cx,cy,9,0,Math.PI*2);ctx.fillStyle=col(1);ctx.fill()}
  else if(type==='net'){const L=Math.min(W,H)*.2;for(const n of nodes){n.x+=n.vx;n.y+=n.vy;if(n.x<W*.3||n.x>W)n.vx*=-1;if(n.y<0||n.y>H)n.vy*=-1}
   for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){const a=nodes[i],b=nodes[j],d=Math.hypot(a.x-b.x,a.y-b.y);if(d<L){ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.strokeStyle=col((1-d/L)*.35*ease);ctx.lineWidth=1;ctx.stroke()}}
   for(const n of nodes){ctx.beginPath();ctx.arc(n.x,n.y,n.r,0,Math.PI*2);ctx.fillStyle=col((n.r>3?.85:.45)*ease);ctx.fill()}}}
 function loop(now){raf=on?requestAnimationFrame(loop):0;if(now-last<33)return;last=now;draw(now-t0)}
 function start(){if(on)return;on=true;if(MOT_RM.matches){draw(4000);on=false;return}raf=requestAnimationFrame(loop)}
 function stop(){on=false;cancelAnimationFrame(raf)}
 cv._replay=()=>{t0=performance.now();if(type==='net')seed();sheet.classList.remove('play');void sheet.offsetWidth;sheet.classList.add('play')};
 size();draw(MOT_RM.matches?4000:0);new ResizeObserver(()=>{size();draw(4000)}).observe(cv);
 new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting?start():stop()),{threshold:.1}).observe(cv);
 addEventListener('beforeprint',()=>{stop();draw(4000)});sheet.classList.add('play')}
document.querySelectorAll('canvas.motif').forEach(motif);
