/* ptp-deck 선택: 배경 루프 (references/motion.md "배경 루프")
   쓰는 법: bg-loop.css는 <style> 안 DECK_CSS 자리표시 뒤에, 이 파일은 DECK_JS 자리표시 뒤에 덧붙인다(시안 파일은 시안 JS 뒤).
   쪽에 data-loop="이름"만 주면 그 쪽 맨 뒤 층에 캔버스를 깔고 배경이 계속 돈다(마크업 추가 없음).
   이름: constellation 연결망 · starfield 별 비행 · waves 물결선 · orbits 궤도 · dust 빛 먼지 · grid 원근 격자 ·
         flow 데이터 흐름 · ripple 파문 · aurora 오로라 · rain 코드 비 · bokeh 빛망울
   색: 어두운 쪽은 포인트 색·흰색, 밝은 쪽은 주색·포인트 색. --loop-c·--loop-c2로 바꾸고, 진하기는 --loop-o.
   data-loop-side="right|left|bottom"이면 글자 쪽을 비우고 그쪽에만 보인다.
   쪽이 화면에 보이는 동안만 초당 30장 그린다. 인쇄·움직임 줄이기 설정에서는 멈춘 한 장면이다. 저장할 때 캔버스는 빠진다. */
(()=>{
const RM=matchMedia('(prefers-reduced-motion: reduce)'),TAU=Math.PI*2,R=(a,b)=>a+Math.random()*(b-a);
const rgba=(c,a)=>`rgba(${c[0]},${c[1]},${c[2]},${Math.max(0,Math.min(1,a))})`;
const FX={
 constellation:{init(W,H,u){const n=Math.round(70*W*H/921600);return{p:Array.from({length:n},(_,i)=>({x:R(0,W),y:R(0,H),vx:R(-.3,.3)*u,vy:R(-.3,.3)*u,big:i%11===0}))}},
  frame(x,s,W,H,u,k,t,A,B){const L=150*u;for(const p of s.p){p.x+=p.vx*k;p.y+=p.vy*k;if(p.x<0||p.x>W)p.vx*=-1;if(p.y<0||p.y>H)p.vy*=-1}
   x.lineWidth=u;for(let i=0;i<s.p.length;i++)for(let j=i+1;j<s.p.length;j++){const a=s.p[i],b=s.p[j],d=Math.hypot(a.x-b.x,a.y-b.y);if(d<L){x.strokeStyle=rgba(A,(1-d/L)*.8);x.beginPath();x.moveTo(a.x,a.y);x.lineTo(b.x,b.y);x.stroke()}}
   for(const p of s.p){x.fillStyle=p.big?rgba(B,.95):rgba(A,.95);x.beginPath();x.arc(p.x,p.y,(p.big?3.2:1.8)*u,0,TAU);x.fill()}}},
 starfield:{init(){const z=()=>({x:R(-1,1),y:R(-1,1),z:R(.05,1)});return{st:Array.from({length:300},z)}},
  frame(x,s,W,H,u,k,t,A,B){const cx=W/2,cy=H/2;x.lineCap='round';s.st.forEach((p,i)=>{const pz=p.z;p.z-=.005*k;if(p.z<=.03){p.x=R(-1,1);p.y=R(-1,1);p.z=1;return}
   const X=cx+p.x/p.z*cx,Y=cy+p.y/p.z*cy,PX=cx+p.x/pz*cx,PY=cy+p.y/pz*cy;if(X<0||Y<0||X>W||Y>H)return;
   x.strokeStyle=rgba(i%7?B:A,Math.min(1,(1-p.z)*1.5+.15));x.lineWidth=Math.max(1,(1-p.z)*3.4)*u;x.beginPath();x.moveTo(PX,PY);x.lineTo(X+.01,Y);x.stroke()})}},
 waves:{init(){return{}},frame(x,s,W,H,u,k,t,A,B){const N=14;for(let i=0;i<N;i++){const q=i/(N-1),base=H*(.48+q*.44),amp=H*(.03+.04*Math.sin(i*.7+1)),fr=(1.4+q*1.1)/W*TAU,ph=t*(.35+q*.25)+i*.55,hi=i%5===2;
   x.beginPath();for(let X=0;X<=W+8;X+=8){const Y=base+amp*Math.sin(X*fr+ph)+amp*.45*Math.sin(X*fr*2.3-ph*1.3);X?x.lineTo(X,Y):x.moveTo(X,Y)}
   x.strokeStyle=hi?rgba(B,.6):rgba(A,.12+.22*q);x.lineWidth=(hi?2:1.1)*u;x.stroke()}}},
 orbits:{init(){return{}},frame(x,s,W,H,u,k,t,A,B){const cx=W*.75,cy=H*.5,n=7,r0=H*.1,dr=H*.075;
   for(let i=0;i<n;i++){const r=r0+i*dr;x.beginPath();x.ellipse(cx,cy,r*1.25,r,0,0,TAU);x.strokeStyle=rgba(A,i===3?.6:.26);x.lineWidth=(i===3?1.8:1)*u;x.setLineDash(i%2?[2*u,7*u]:[]);x.stroke()}x.setLineDash([]);
   for(let i=0;i<n;i++){const r=r0+i*dr,sp=(.5-i*.05)*(i%2?-1:1),m=i%3+1;for(let j=0;j<m;j++){const a=t*sp+j*TAU/m+i;x.beginPath();x.arc(cx+Math.cos(a)*r*1.25,cy+Math.sin(a)*r,(i===3?5:3)*u,0,TAU);x.fillStyle=i===3?rgba(B,.95):rgba(A,.75);x.fill()}}
   const p=(t%4)/4,rr=r0+p*H*.5;x.beginPath();x.ellipse(cx,cy,rr*1.25,rr,0,0,TAU);x.strokeStyle=rgba(A,.5*(1-p));x.lineWidth=2*u;x.stroke();x.beginPath();x.arc(cx,cy,8*u,0,TAU);x.fillStyle=rgba(B,1);x.fill()}},
 dust:{init(W,H,u){return{p:Array.from({length:70},()=>({x:R(0,W),y:R(0,H),r:R(.8,3.4)*u,vy:-R(.15,.6)*u,ph:R(0,TAU),sw:R(.2,.8),b:Math.random()<.3}))}},
  frame(x,s,W,H,u,k,t,A,B){for(const p of s.p){p.y+=p.vy*k;p.x+=Math.sin(t*.8+p.ph)*p.sw*.3*k*u;if(p.y<-10*u){p.y=H+10*u;p.x=R(0,W)}
   const a=.3+.5*(.5+.5*Math.sin(t*2+p.ph)),c=p.b?B:A;x.fillStyle=rgba(c,a*.18);x.beginPath();x.arc(p.x,p.y,p.r*3,0,TAU);x.fill();x.fillStyle=rgba(c,a);x.beginPath();x.arc(p.x,p.y,p.r,0,TAU);x.fill()}}},
 grid:{init(){return{}},frame(x,s,W,H,u,k,t,A,B){const hz=H*.58,vx=W/2,g=x.createLinearGradient(0,hz,0,H);g.addColorStop(0,rgba(A,0));g.addColorStop(1,rgba(A,.6));
   x.strokeStyle=g;x.lineWidth=u;const M=20;for(let j=-M;j<=M;j++){x.beginPath();x.moveTo(vx,hz);x.lineTo(vx+j*W/M*1.7,H);x.stroke()}
   const N=14,off=(t*.35)%1;for(let i=0;i<N;i++){const f=(i+off)/N,Y=hz+(H-hz)*f*f;x.strokeStyle=rgba(A,.6*f);x.beginPath();x.moveTo(0,Y);x.lineTo(W,Y);x.stroke()}
   const h=x.createLinearGradient(0,hz-H*.2,0,hz);h.addColorStop(0,rgba(B,0));h.addColorStop(1,rgba(B,.16));x.fillStyle=h;x.fillRect(0,hz-H*.2,W,H*.2);x.strokeStyle=rgba(B,.7);x.lineWidth=1.4*u;x.beginPath();x.moveTo(0,hz);x.lineTo(W,hz);x.stroke()}},
 flow:{init(W,H,u){const K=7;return{l:Array.from({length:K},(_,i)=>({base:H*(.18+.64*i/(K-1)),A:H*R(.03,.07),f:R(1,2.4)/W*TAU,ph:R(0,TAU),sp:R(.7,1.6)*u,d:Array.from({length:4},()=>R(0,W))}))}},
  frame(x,s,W,H,u,k,t,A,B){const Y=(l,X)=>l.base+l.A*Math.sin(X*l.f+l.ph+t*.3);x.lineWidth=u;
   for(const l of s.l){x.beginPath();for(let X=0;X<=W+10;X+=10)X?x.lineTo(X,Y(l,X)):x.moveTo(X,Y(l,X));x.strokeStyle=rgba(A,.22);x.stroke();
    l.d=l.d.map(X=>{X+=l.sp*k;if(X>W+30*u)X=-30*u;for(let j=8;j>0;j--){const q=X-j*7*u;x.fillStyle=rgba(A,.7*(1-j/8));x.beginPath();x.arc(q,Y(l,q),1.6*u,0,TAU);x.fill()}x.fillStyle=rgba(B,.95);x.beginPath();x.arc(X,Y(l,X),2.6*u,0,TAU);x.fill();return X})}}},
 ripple:{init(){return{}},frame(x,s,W,H,u,k,t,A,B){const cx=W*.72,cy=H*.52,Rm=Math.max(W,H)*.62,life=7.2,gap=2.4;
   for(const f of[.2,.4,.6]){x.beginPath();x.arc(cx,cy,Rm*f,0,TAU);x.strokeStyle=rgba(A,.07);x.lineWidth=u;x.stroke()}
   for(let n=Math.floor(t/gap);n>Math.floor(t/gap)-Math.ceil(life/gap)-1;n--){const p=(t-n*gap)/life;if(p<0||p>1)continue;x.beginPath();x.arc(cx,cy,p*Rm,0,TAU);x.strokeStyle=rgba(A,.65*Math.pow(1-p,1.5));x.lineWidth=1.6*u;x.stroke()}
   const b=.5+.5*Math.sin(t*2.6);x.fillStyle=rgba(B,.25*b);x.beginPath();x.arc(cx,cy,(10+8*b)*u,0,TAU);x.fill();x.fillStyle=rgba(B,1);x.beginPath();x.arc(cx,cy,6*u,0,TAU);x.fill()}},
 aurora:{init(){return{}},frame(x,s,W,H,u,k,t,A,B){[[.26,A,0],[.4,B,2.1],[.55,A,4.2]].forEach(([b,c,ph],i)=>{const base=H*b,amp=H*.07,th=H*.2,f=(1.1+i*.3)/W*TAU,sp=.25+i*.06;
   const top=X=>base+amp*Math.sin(X*f+t*sp+ph)+amp*.5*Math.sin(X*f*2.1-t*sp*1.4),bot=X=>top(X)+th*(.6+.4*Math.sin(X*f*.7+t*.2+ph));
   const g=x.createLinearGradient(0,base-amp*1.5,0,base+th+amp*1.5);g.addColorStop(0,rgba(c,0));g.addColorStop(.45,rgba(c,.26));g.addColorStop(1,rgba(c,0));
   x.beginPath();for(let X=0;X<=W+12;X+=12)X?x.lineTo(X,top(X)):x.moveTo(X,top(X));for(let X=Math.ceil(W/12)*12;X>=0;X-=12)x.lineTo(X,bot(X));x.closePath();x.fillStyle=g;x.fill()})}},
 rain:{init(W,H,u){const fs=14*u,set='0101100111010<>/{}=+';const ch=()=>set[Math.random()*set.length|0];return{fs,ch,c:Array.from({length:Math.floor(W/(fs*1.7))},(_,i)=>{const len=R(8,22)|0;return{X:(i+.5)*fs*1.7,y:R(-H*.5,H*1.2),sp:R(.5,1.6)*u,s:Array.from({length:len},ch)}})}},
  frame(x,s,W,H,u,k,t,A,B){x.font=`${s.fs}px ui-monospace,Consolas,"Noto Sans KR","Malgun Gothic",monospace`;x.textAlign='center';for(const c of s.c){c.y+=c.sp*k;if(c.y-c.s.length*s.fs>H)c.y=-R(0,H*.4);if(Math.random()<.03*k)c.s[Math.random()*c.s.length|0]=s.ch();
   c.s.forEach((g,j)=>{const Y=c.y-j*s.fs;if(Y<-s.fs||Y>H+s.fs)return;x.fillStyle=j?rgba(A,(1-j/c.s.length)*.5):rgba(B,.95);x.fillText(g,c.X,Y)})}}},
 bokeh:{init(W,H,u){return{p:Array.from({length:16},()=>({x:R(0,W),y:R(0,H),r:R(24,90)*u,vx:R(-.15,.15)*u,vy:R(-.12,.12)*u,a:R(.12,.3),b:Math.random()<.35,ph:R(0,TAU)}))}},
  frame(x,s,W,H,u,k,t,A,B){for(const p of s.p){p.x+=p.vx*k;p.y+=p.vy*k;if(p.x<-p.r)p.x=W+p.r;if(p.x>W+p.r)p.x=-p.r;if(p.y<-p.r)p.y=H+p.r;if(p.y>H+p.r)p.y=-p.r;
   const c=p.b?B:A,a=p.a*(.75+.25*Math.sin(t*.5+p.ph)),g=x.createRadialGradient(p.x,p.y,0,p.x,p.y,p.r);g.addColorStop(0,rgba(c,a));g.addColorStop(.7,rgba(c,a*.6));g.addColorStop(1,rgba(c,0));x.fillStyle=g;x.beginPath();x.arc(p.x,p.y,p.r,0,TAU);x.fill()}}}
};
let probe;
function rgbOf(str){probe=probe||document.createElement('canvas').getContext('2d',{willReadFrequently:true});probe.clearRect(0,0,1,1);probe.fillStyle='#000';probe.fillStyle=str;probe.fillRect(0,0,1,1);const d=probe.getImageData(0,0,1,1).data;return[d[0],d[1],d[2]]}
function cssColor(s,v,fb){const i=document.createElement('i');i.style.cssText=`position:absolute;color:${fb}`;i.style.color=`var(${v},${fb})`;s.appendChild(i);const c=getComputedStyle(i).color;i.remove();return rgbOf(c)}
const lum=c=>(.2126*c[0]+.7152*c[1]+.0722*c[2])/255;
const all=[];
function mount(s){const f=FX[s.dataset.loop];if(!f||s._loop)return;let cv=s.querySelector(':scope>canvas.bg-loop');if(!cv){cv=document.createElement('canvas');cv.className='bg-loop';cv.setAttribute('aria-hidden','true');s.prepend(cv)}
 const L={s,cv,x:cv.getContext('2d'),f,on:false,raf:0,last:0,t:R(0,20),st:null,W:0,H:0,u:1};s._loop=L;all.push(L);
 L.colors=()=>{const dark=lum(rgbOf(getComputedStyle(s).color))>.6,cs=getComputedStyle(s);L.A=cssColor(s,'--loop-c',dark?'var(--accent,#9fb4ff)':'var(--blue,#005BAC)');L.B=cssColor(s,'--loop-c2',dark?'#ffffff':'var(--accent,#F5821E)');
  if(!cs.getPropertyValue('--loop-o').trim())cv.style.opacity=.6};
 L.size=()=>{const W=s.offsetWidth,H=s.offsetHeight;if(!W||!H)return false;const sc=s.getBoundingClientRect().width/W||1,r=Math.max(.5,Math.min(2.5,(devicePixelRatio||1)*sc));
  if(W!==L.W||H!==L.H||Math.abs(cv.width-W*r)>2){cv.width=W*r|0;cv.height=H*r|0;L.x.setTransform(r,0,0,r,0,0);const re=W!==L.W||H!==L.H;L.W=W;L.H=H;L.u=W/1280;if(re||!L.st)L.st=f.init(W,H,L.u)}return true};
 L.draw=k=>{L.x.clearRect(0,0,L.W,L.H);f.frame(L.x,L.st,L.W,L.H,L.u,k,L.t,L.A,L.B)};
 L.still=()=>{if(!L.size())return;for(let i=0;i<40;i++){L.t+=1/30;L.draw(1)}};
 const tick=now=>{if(!L.on)return;L.raf=requestAnimationFrame(tick);if(L.last&&now-L.last<31)return;const dt=L.last?Math.min(.1,(now-L.last)/1000):1/30;L.last=now;L.t+=dt;L.draw(dt*60)};
 L.start=()=>{if(L.on||RM.matches||document.hidden)return;if(!L.size())return;L.on=true;L.last=0;cv.classList.add('on');L.raf=requestAnimationFrame(tick)};
 L.stop=()=>{L.on=false;cancelAnimationFrame(L.raf)};
 L.colors();L.still();cv.classList.add('on');io.observe(s)}
const io=new IntersectionObserver(es=>es.forEach(e=>{const L=e.target._loop;if(!L)return;e.isIntersecting?L.start():L.stop()}),{threshold:.15});
function unmount(s){const L=s&&s._loop;if(!L)return;L.stop();io.unobserve(s);L.cv.remove();all.splice(all.indexOf(L),1);s._loop=null}
function scan(root=document){root.querySelectorAll('.sheet[data-loop]').forEach(mount)}
document.addEventListener('visibilitychange',()=>all.forEach(L=>document.hidden?L.stop():(L.s.getBoundingClientRect().width&&L.start())));
addEventListener('resize',()=>all.forEach(L=>{if(L.on)L.size()}));
addEventListener('beforeprint',()=>all.forEach(L=>{L.stop();L.still()}));
RM.addEventListener&&RM.addEventListener('change',()=>all.forEach(L=>{L.stop();L.still()}));
/* 발표 보기에서 쪽이 바뀌면 크기(배율)가 달라지므로 다시 맞춘다 */
new MutationObserver(()=>all.forEach(L=>{if(L.on)L.size()})).observe(document.body,{attributes:true,attributeFilter:['class']});
if(typeof cleanHtml==='function'){const bc=cleanHtml;window.cleanHtml=cleanHtml=function(){const out=[...document.querySelectorAll('canvas.bg-loop')].map(n=>[n,n.parentNode]);out.forEach(([n])=>n.remove());try{return bc.apply(this,arguments)}finally{out.forEach(([n,p])=>p.prepend(n))}}}
window.ptpLoop={mount,unmount,scan,names:Object.keys(FX)};
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',()=>scan()):scan();
})();
