"use strict";
const $=s=>document.querySelector(s), N=D.days.length, S=288;
const C={a:"#2743d8",c:"#d98300",m:"#0c9a72",s:"#83838e",p:"#b9b9c2",o:"#d4d4db"};
const NAME={a:"AI chat",c:"Coding",m:"Course material",s:"Phone feeds and video",p:"Other phone use",o:"Other laptop use"};
/* piles only use days when both laptop and phone were logging, so they can be compared */
const BOTH=D.days.indexOf("2026-11-08"),count=l=>D.slots.slice(BOTH).join("").split(l).length-1;
const ORDER="aspcom".split("").sort((x,y)=>count(y)-count(x));
const date=i=>new Date(D.days[i]+"T12:00Z"), fmt=(i,o={day:"numeric",month:"short"})=>date(i).toLocaleDateString("en-GB",{...o,timeZone:"UTC"});
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length, sgn=(v,d=0)=>(v<0?"\u2212":"+")+Math.abs(v).toFixed(d);
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- statistics: same steps as src/exam_effects.py ---------- */
function clusters(ds,gap=2){const s=[...ds].sort((a,b)=>a-b),o=[[s[0],s[0]]];for(const d of s.slice(1)){const l=o[o.length-1];d-l[1]<=gap?l[1]=d:o.push([d,d])}return o}
function perCluster(v,ds,{pre=3,radius=10,gap=2,examDays=true}={}){
 const cl=clusters(ds,gap),inW=new Set();for(const[a,b]of cl)for(let d=a-pre;d<=b;d++)inW.add(d);
 const ok=d=>d>=0&&d<N&&v[d]!=null,out=[];
 for(const[a,b]of cl){const w=[],n=[];
  for(let d=a-pre;d<=b;d++)if(ok(d)&&(examDays||!ds.includes(d)))w.push(v[d]);
  for(let d=a-radius;d<=b+radius;d++)if(ok(d)&&!inW.has(d))n.push(v[d]);
  if(w.length>=2&&n.length>=3)out.push({a,window:mean(w),nearby:mean(n),diff:mean(w)-mean(n)})}
 return out}
function flips(d){const o=[];for(let m=0;m<1<<d.length;m++)o.push(mean(d.map((x,i)=>m>>i&1?-x:x)));return o}
function flipP(d){const o=Math.abs(mean(d));return flips(d).filter(x=>Math.abs(x)>=o-1e-9).length/(1<<d.length)}
function noWeekday(v){const g=[[],[],[],[],[],[],[]];v.forEach((x,i)=>x!=null&&g[date(i).getUTCDay()].push(x));const m=g.map(mean);return v.map((x,i)=>x==null?null:x-m[date(i).getUTCDay()])}
const EX=D.exams.map(e=>D.days.indexOf(e.date)), base=perCluster(D.m.claude_msgs,EX), CL=clusters(EX);
const near=new Set();for(const[a,b]of CL)for(let d=a-3;d<=b;d++)near.add(d);
const clName=k=>D.exams.filter((e,i)=>EX[i]>=CL[k][0]&&EX[i]<=CL[k][1]).map(e=>e.course).join(", ");

/* ---------- the marks ---------- */
const M=[];D.slots.forEach((s,d)=>{for(let t=0;t<S;t++)if(C[s[t]])M.push({d,t,c:s[t],h:((d*7919+t*104729)%1000)/1000})});
const seen={},packed=D.days.map(()=>0);
[...M].sort((x,y)=>x.d-y.d||x.t-y.t).forEach(m=>{if(m.d>=BOTH)m.k=seen[m.c]=(seen[m.c]??-1)+1;if(m.c==="a")m.pk=packed[m.d]++});
const maxAI=Math.max(...packed);
const rowsBy=[...Array(N).keys()].sort((x,y)=>near.has(y)-near.has(x)||x-y),rank=[];rowsBy.forEach((d,i)=>rank[d]=i);
const nNear=near.size,byCol="omcpsa".split("").map(c=>[c,M.filter(m=>m.c===c)]);

const cv=$("#cv"),g=cv.getContext("2d");let W,H,dpr,G,pos=reduce?1:0,target=0,intro=reduce?1:0,guess=new Set(),checked=false,hover=-1;
function size(){dpr=Math.min(2,devicePixelRatio||1);const r=cv.getBoundingClientRect();const cs=getComputedStyle(cv);W=cv.clientWidth;H=cv.clientHeight;cv.width=W*dpr;cv.height=H*dpr;
 const sm=W<620;G={sm,l:sm?46:64,r:sm?22:34,t:22,b:4};G.w=W-G.l-G.r;G.h=H-G.t-G.b;G.rw=G.w/S;G.rh=G.h/N;
 const big=count(ORDER[0]);G.bh=G.h/ORDER.length;const area=(G.bh-(sm?22:34))*(G.w);G.q=Math.sqrt(area/big)*.985;G.qr=Math.max(1,Math.floor((G.bh-(sm?22:34))/G.q));G.q=Math.min(G.q,G.w/Math.ceil(big/G.qr));
 G.pw=G.w/(maxAI+1);G.gap=sm?16:26;G.sh=(G.h-G.gap*2)/N;draw()}
const ease=x=>x<0?0:x>1?1:x*x*(3-2*x), mix=(a,b,t)=>a+(b-a)*t;
/* where a mark sits, its size and how visible it is, in each arrangement */
function place(m,s){
 if(s<=2||s===4){const vis=s===4?(m.c==="a"?1:0):s===2?.32:1;return[G.l+m.t*G.rw,G.t+m.d*G.rh,G.rw*.8,G.rh*.72,vis]}
 if(s===3&&m.d<BOTH)return[G.l+m.t*G.rw,G.t+m.d*G.rh,G.rw*.8,G.rh*.72,0];
 if(s===3){const b=ORDER.indexOf(m.c);return[G.l+Math.floor(m.k/G.qr)*G.q,G.t+b*G.bh+(G.sm?18:28)+(m.k%G.qr)*G.q,G.q*.78,G.q*.78,1]}
 if(m.c!=="a")return[G.l,G.t+m.d*G.rh,G.pw*.8,1,0];
 if(s===5)return[G.l+m.pk*G.pw,G.t+m.d*G.rh,G.pw*.8,G.rh*.72,1];
 return[G.l+m.pk*G.pw,rowY(m.d),G.pw*.8,G.sh*.72,1]}
const rowY=d=>{const r=rank[d];return G.t+G.gap+r*G.sh+(r>=nNear?G.gap:0)};
const show=(...ss)=>{let a=0;for(const s of ss)a=Math.max(a,1-Math.min(1,Math.abs(pos-s)*2.2));return a};
const flatA=()=>Math.max(show(0),show(1),show(2),show(4),pos<2?1:0);
function txt(s,x,y,{a=1,c="#5d5d68",w=500,z=13,al="left"}={}){if(a<=.02)return;g.globalAlpha=a;g.fillStyle=c;g.font=`${w} ${z}px Archivo,sans-serif`;g.textAlign=al;g.textBaseline="middle";g.fillText(s,x,y)}
function draw(){
 if(!G)return;g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);
 const fa=flatA(),pa=show(5),sa=show(6),ra=Math.max(fa,pa),rev=checked?Math.max(pos<1?1:0,show(1,4)):Math.min(1,Math.max(0,pos*2-1))*show(1,4);
 /* empty form */
 if(fa>.02){g.globalAlpha=fa;g.fillStyle="#fbe6ee";
  for(let d=0;d<N;d++){const s=D.slots[d];let a=-1;for(let t=0;t<=S;t++){const on=t<S&&s[t]!==" "&&s[t]!=="?";if(on&&a<0)a=t;if(!on&&a>=0){g.fillRect(G.l+a*G.rw,G.t+d*G.rh+G.rh*.28,(t-a)*G.rw,Math.max(.6,G.rh*.16));a=-1}}}
  for(let h=0;h<=24;h+=G.sm?6:3)txt(h===24?"":String(h).padStart(2,"0")+":00",G.l+h*12*G.rw,9,{a:fa,al:h?"center":"left",z:G.sm?11:13})}
 /* shaded rows near exams */
 const band=Math.max(pa,sa,0);if(band>.02){g.fillStyle="#f9dbe7";for(const d of near){g.globalAlpha=band;const y=mix(G.t+d*G.rh,rowY(d),ease(pos-5)),h=mix(G.rh,G.sh,ease(pos-5));g.fillRect(G.l-4,y-h*.14,G.w+8,h+.4)}}
 /* exam rows */
 if(rev>.02){EX.forEach(d=>{g.globalAlpha=rev;g.fillStyle="#f6bfd5";g.fillRect(G.l-4,G.t+d*G.rh-G.rh*.14,G.w+8,G.rh)})}
 /* quiet windows */
 const qa=show(2);if(qa>.02)D.quiet.forEach((q,d)=>{if(!q)return;g.globalAlpha=qa;g.fillStyle=near.has(d)?"#b92766":"#eb9dbb";const x0=Math.max(0,q[0]);g.fillRect(G.l+x0*12*G.rw,G.t+d*G.rh+G.rh*.02,(q[1]-x0)*12*G.rw,G.rh*.7)});
 /* marks */
 const s0=Math.min(6,Math.floor(pos)),s1=Math.min(6,s0+1),f=pos-s0;
 for(const[c,ms]of byCol){g.fillStyle=C[c];let last=-1;
  for(const m of ms){if(intro<1&&m.d/N>intro*1.05)continue;
   const A=place(m,s0);let x=A[0],y=A[1],w=A[2],h=A[3],v=A[4];
   if(f>0&&s1!==s0){const B=place(m,s1),e=ease((f-m.h*.3)/.7);x=mix(x,B[0],e);y=mix(y,B[1],e);w=mix(w,B[2],e);h=mix(h,B[3],e);v=mix(v,B[4],e)}
   if(v<.02)continue;if(v!==last){g.globalAlpha=v;last=v}g.fillRect(x,y,w,h)}}
 /* row marks and dates */
 if(ra>.02){for(let d=0;d<N;d++){g.globalAlpha=ra;g.fillStyle=d===hover?"#b92766":"#1e1e24";g.fillRect(G.l-(d===hover?14:11),G.t+d*G.rh+G.rh*.12,d===hover?9:6,Math.max(1.5,G.rh*.5));
   if(date(d).getUTCDate()===1||d===0||date(d).getUTCDate()===15)txt(fmt(d),G.l-16,G.t+d*G.rh+G.rh*.4,{a:ra,al:"right",z:G.sm?10:12})}}
 /* answer bubbles on the right */
 const ba=Math.max(pos<1?1-pos*.6:0,show(1));if(ba>.02){const r=Math.min(4.2,G.rh*.4),x=W-G.r/2;for(let d=0;d<N;d++){g.globalAlpha=ba;g.beginPath();g.arc(x,G.t+d*G.rh+G.rh*.38,r,0,7);if(guess.has(d)){g.fillStyle="#1e1e24";g.fill()}else{g.strokeStyle=d===hover?"#b92766":"#e58fb1";g.lineWidth=1;g.stroke()}
   if(rev>.02&&EX.includes(d)){g.globalAlpha=rev*ba;g.beginPath();g.arc(x,G.t+d*G.rh+G.rh*.38,r+2.6,0,7);g.strokeStyle="#b92766";g.lineWidth=2;g.stroke()}}}
 if(rev>.02&&!G.sm)CL.forEach(([a,b],k)=>{const y=G.t+(a+b)/2*G.rh+G.rh*.38,s=clName(k);g.font="700 13px Archivo,sans-serif";const w=g.measureText(s).width,x=G.l+3.1*12*G.rw;g.globalAlpha=rev*Math.max(show(1),pos<1?1:0);if(g.globalAlpha>.02){const A=g.globalAlpha;g.fillStyle="#b92766";g.fillRect(x,y-9,w+14,18);txt(s,x+7,y+1,{a:A,c:"#fff",w:700})}});
 const pile=show(3);if(pile>.02)ORDER.forEach((c,b)=>{const y=G.t+b*G.bh+(G.sm?7:13);txt(`${NAME[c]}, ${Math.round(count(c)/12)} h`,G.l,y,{a:pile,c:"#1e1e24",w:700,z:G.sm?13:18})});
 if(sa>.02){txt("Exam days and the three days before",G.l,G.t+G.gap*.42,{a:sa,c:"#b92766",w:700,z:G.sm?13:17});txt("All other days",G.l,G.t+G.gap+nNear*G.sh+G.gap*.5,{a:sa,c:"#1e1e24",w:700,z:G.sm?13:17});
  [[D.v.ai_win,G.t+G.gap,nNear],[D.v.ai_oth,G.t+G.gap*2+nNear*G.sh,N-nNear]].forEach(([h,y,n])=>{const x=G.l+h*12*G.pw;g.globalAlpha=sa;g.fillStyle="#1e1e24";g.fillRect(x-1.5,y,3,n*G.sh);const s=`${h} h a day`;g.font="700 15px Archivo,sans-serif";const w=g.measureText(s).width;g.fillRect(x+4,y+n*G.sh/2-13,w+16,26);txt(s,x+12,y+n*G.sh/2+1,{a:sa,c:"#fff",w:700,z:15})})}
 if(pa>.02)for(let h=0;h<=7;h++)if(h*12<=maxAI)txt(h+" h",G.l+h*12*G.pw,9,{a:pa,al:h?"center":"left"});
 g.globalAlpha=1}
const steps=[...document.querySelectorAll(".step")];
function onScroll(){const y=innerHeight*(innerWidth<=900?.8:.5);let p=0;steps.forEach((el,i)=>{const r=el.getBoundingClientRect(),c=innerWidth<=900?r.top+20:r.top+r.height/2;if(i===0)return;const pr=steps[i-1].getBoundingClientRect(),pc=innerWidth<=900?pr.top+20:pr.top+pr.height/2;
  const f=(y-pc)/(c-pc);if(f>0)p=Math.max(p,i-1+Math.min(1,Math.max(0,(f-.28)/.5)))});target=reduce?Math.round(p):p;kick()}
let raf=0,t0=0;function kick(){if(!raf)raf=requestAnimationFrame(tick)}
function tick(t){raf=0;let more=false;if(intro<1){t0=t0||t;intro=Math.min(1,(t-t0)/2200);more=true}const d=target-pos;if(Math.abs(d)>.002){pos=reduce?target:pos+d*.2;more=true}else pos=target;draw();if(more)kick()}
if(reduce)pos=0;
const rowAt=e=>{const r=cv.getBoundingClientRect(),d=Math.floor((e.clientY-r.top-G.t)/G.rh);return d>=0&&d<N?d:-1};
const raster=()=>pos<2.3||Math.abs(pos-4)<.2, tip=$("#tip");
cv.addEventListener("pointermove",e=>{const r=cv.getBoundingClientRect();if(!raster()&&Math.abs(pos-5)>.2){hover=-1;tip.style.opacity=0;return}
 const d=rowAt(e),t=Math.floor((e.clientX-r.left-G.l)/G.rw);if(d!==hover){hover=d;kick()}cv.style.cursor=pos<.5&&d>=0?"pointer":"default";
 if(d<0){tip.style.opacity=0;return}
 let s=fmt(d,{weekday:"long",day:"numeric",month:"long"});if(raster()&&t>=0&&t<S){const c=D.slots[d][t];s+=`<br>${String(Math.floor(t/12)).padStart(2,"0")}:${String(t%12*5).padStart(2,"0")} ${NAME[c]||(c==="."?"Nothing on":"Phone not logged yet")}`}
 tip.innerHTML=s;tip.style.opacity=1;tip.style.left=Math.min(innerWidth-230,e.clientX+14)+"px";tip.style.top=(e.clientY+16)+"px"});
cv.addEventListener("pointerleave",()=>{hover=-1;tip.style.opacity=0;kick()});
cv.addEventListener("click",e=>{if(pos>.5||checked)return;const d=rowAt(e);if(d<0)return;guess.has(d)?guess.delete(d):guess.add(d);const n=guess.size;$("#gcount").textContent=n?`${n} day${n>1?"s":""} marked`:"Nothing marked yet";kick()});
$("#check").onclick=()=>{checked=true;const n=guess.size,h=[...guess].filter(d=>EX.includes(d)).length,ex=(n*9/N).toFixed(1);
 if(n){$("#gres").innerHTML=`You marked ${n} day${n>1?"s":""} and <b>${h} ${h===1?"was an exam":"were exams"}</b>. Marking ${n} at random would get you about ${ex}. Three of the nine landed on three days in a row.`;
  $("#you").textContent=`You marked ${n} day${n>1?"s":""} at the top of this page and found ${h} of the 9 exam days.`}
 steps[1].scrollIntoView({behavior:reduce?"auto":"smooth",block:innerWidth<=900?"start":"center"});kick()};
$("#keys").innerHTML=ORDER.map(c=>`<span><i class="k" style="background:${C[c]}"></i>${NAME[c]}</span>`).join("");
document.querySelectorAll("[data-v]").forEach(e=>e.textContent=D.v[e.dataset.v]);
addEventListener("scroll",onScroll,{passive:true});addEventListener("resize",()=>{size();onScroll()});

/* ---------- small charts ---------- */
const el=(t,a,p,s)=>{const e=document.createElementNS("http://www.w3.org/2000/svg",t);for(const k in a)e.setAttribute(k,a[k]);if(s!=null)e.textContent=s;p&&p.append(e);return e};
const clear=s=>{s=$(s);s.replaceChildren();return s};

/* flip the seven exams */
{const diffs=base.map(r=>r.diff),obs=mean(diffs),F=flips(diffs),sg=diffs.map(()=>1),filled=new Set([0]);
 const max=Math.max(...base.map(r=>Math.max(r.window,r.nearby)));
 const box=$("#exams");box.insertAdjacentHTML("beforeend",`<p class="small" style="margin:0 0 6px"><i class="k" style="background:#9a9aa6"></i>nearby days &nbsp; <i class="k" style="background:#2743d8"></i>close to the exam &nbsp; (messages a day)</p>`);
 const rows=base.map((r,k)=>{const b=document.createElement("button");b.className="exam";box.append(b);b.onclick=()=>{sg[k]*=-1;upd()};return b});
 const bin=v=>Math.round((v+obs)/(2*obs)*24),stack={},P=F.map((v,i)=>{const b=bin(v),n=stack[b]=(stack[b]||0)+1;return[18+b*16.4,196-(n-1)*15]});
 const h=$("#hist");const dots=P.map(([x,y])=>el("circle",{cx:x,cy:y,r:6.2,"stroke-width":1.3,stroke:"#e58fb1",fill:"#fff"},h));
 el("line",{x1:8,x2:422,y1:206,y2:206,stroke:"#1e1e24"},h);[-60,-30,0,30,60].forEach(v=>el("text",{x:18+(v+obs)/(2*obs)*24*16.4,y:226,"text-anchor":"middle","font-size":14,fill:"#5d5d68"},h,v?sgn(v):"0"));
 const key=()=>sg.reduce((m,s,i)=>s<0?m|1<<i:m,0);
 function upd(){const k=key();filled.add(k);const m=mean(diffs.map((d,i)=>d*sg[i]));
  rows.forEach((b,i)=>{const r=base[i],w=sg[i]>0?r.window:r.nearby,n=sg[i]>0?r.nearby:r.window,x=v=>6+v/max*88;b.setAttribute("aria-pressed",sg[i]<0);
   b.innerHTML=`<span><strong>${clName(i)}</strong><small>${CL[i][0]===CL[i][1]?fmt(CL[i][0]):fmt(CL[i][0],{day:"numeric"})+" to "+fmt(CL[i][1])}</small></span><svg viewBox="0 0 100 12" preserveAspectRatio="none" style="height:22px"><line x1="${x(n)}" x2="${x(w)}" y1="6" y2="6" stroke="${sg[i]>0?"#2743d8":"#b92766"}" stroke-width="2.4" vector-effect="non-scaling-stroke"/><rect x="${x(n)-.8}" y="1.5" width="1.6" height="9" fill="#9a9aa6"/><rect x="${x(w)-.8}" y="0" width="1.6" height="12" fill="${sg[i]>0?"#2743d8":"#b92766"}"/></svg><span class="d">${sgn(r.diff*sg[i])}</span>`});
  dots.forEach((c,i)=>{const on=i===k;c.setAttribute("fill",on?"#2743d8":filled.has(i)?"#1e1e24":"#fff");c.setAttribute("stroke",on?"#2743d8":filled.has(i)?"#1e1e24":"#e58fb1");c.setAttribute("r",on?7.4:6.2)});
  const ex=F.filter(v=>Math.abs(v)>=Math.abs(obs)-1e-9).length;
  $("#flipread").textContent=k===0?`What happened: ${sgn(m)} a day. Only ${ex} of 128 combinations are this extreme, so p = ${(ex/128).toFixed(3)}.`:filled.size===128?`All 128 filled in. Only ${ex} reach ${Math.round(obs)} in either direction: p = ${(ex/128).toFixed(3)}.`:`This combination averages ${sgn(m)} a day. ${filled.size} of 128 filled in.`}
 $("#rnd").onclick=()=>{let k;do{k=Math.floor(Math.random()*128)}while(k===key());sg.forEach((_,i)=>sg[i]=k>>i&1?-1:1);upd()};
 $("#all").onclick=()=>{for(let i=0;i<128;i++)filled.add(i);sg[0]=-1;for(let i=1;i<7;i++)sg[i]=1;upd()};
 $("#real").onclick=()=>{sg.fill(1);upd()};upd()}

/* examined course against everything else */
function drawOwn(){const s=clear("#own"),w=innerWidth<=900?380:1080,l=w<600?96:210,h=7*54+34;s.setAttribute("viewBox",`0 0 ${w} ${h}`);const x=v=>l+(v+30)/125*(w-l-40);
 [-25,0,25,50,75].forEach(v=>{el("line",{x1:x(v),x2:x(v),y1:30,y2:h,stroke:v?"#f9dbe7":"#1e1e24"},s);el("text",{x:x(v),y:16,"text-anchor":"middle","font-size":14},s,v?sgn(v):"0")});
 D.own.forEach((r,i)=>{const y=42+i*54;el("text",{x:0,y:y+12,"font-size":16,"font-weight":650},s,w<600&&clName(i).length>12?"3 courses":clName(i));el("text",{x:0,y:y+30,"font-size":14,style:"fill:#5d5d68"},s,fmt(CL[i][0]));
  [[r[0],"#2743d8",0],[r[1],"#b9b9c2",18]].forEach(([v,c,dy])=>{el("rect",{x:Math.min(x(0),x(v)),y:y+dy,width:Math.max(1,Math.abs(x(v)-x(0))),height:15,fill:c},s);if(dy===0||Math.abs(v)>=0)el("text",{x:x(v)+(v<0?-6:6),y:y+dy+12.5,"font-size":14,"text-anchor":v<0?"end":"start"},s,sgn(v))})})}

/* move the calendar */
const msgs=D.m.claude_msgs,shifted=k=>EX.map(p=>(p+k)%N),eff=[...Array(N).keys()].map(k=>mean(perCluster(msgs,shifted(k)).map(r=>r.diff)));
function drawCal(){const s=clear("#cal"),sm=innerWidth<=900,w=sm?380:1080,x=i=>i*w/76,bw=w/76*.78,y=v=>210-v/210*190,bars=msgs.map((v,i)=>el("rect",{x:x(i),y:y(v),width:bw,height:210-y(v)},s)),marks=EX.map(()=>el("path",{d:sm?"M0 214l4 11h-8z":"M0 214l7 12h-14z",fill:"#b92766"},s));s.setAttribute("viewBox",`0 0 ${w} 250`);
 D.days.forEach((d,i)=>{if(date(i).getUTCDate()===1||date(i).getUTCDate()===15)el("text",{x:x(i),y:246,"font-size":15},s,fmt(i))});[100,200].forEach(v=>{el("text",{x:w-2,y:y(v)-5,"font-size":14,"text-anchor":"end"},s,v===200?"200 messages a day":v);s.prepend(el("line",{x1:0,x2:w,y1:y(v),y2:y(v),stroke:"#f9dbe7"}))});
 const st=clear("#strip"),sx=v=>20+(v+50)/115*390,cnt={},dots=eff.map(v=>{const b=Math.round(sx(v)/9),n=cnt[b]=(cnt[b]||0)+1;return el("circle",{cx:b*9,cy:74-(n-1)*9,r:4},st)});
 el("line",{x1:10,x2:425,y1:82,y2:82,stroke:"#1e1e24"},st);[-30,0,30,60].forEach(v=>el("text",{x:sx(v),y:102,"font-size":14,"text-anchor":"middle"},st,v?sgn(v):"0"));
 const real=eff[0],beat=eff.slice(1).filter(v=>Math.abs(v)>=Math.abs(real)).length;
 const upd=()=>{const k=+$("#shift").value,ex=shifted(k),w=new Set();for(const[a,b]of clusters(ex))for(let d=a-3;d<=b;d++)w.add(d);
  bars.forEach((b,i)=>b.setAttribute("fill",w.has(i)?"#2743d8":"#c9c9d2"));marks.forEach((m,i)=>m.setAttribute("transform",`translate(${x(ex[i])+bw/2} 0)`));
  dots.forEach((c,i)=>{c.setAttribute("fill",i===k?"#2743d8":i===0?"#b92766":"#c9c9d2");c.setAttribute("r",i===k||i===0?5.5:4);if(i===k)st.append(c)});
  $("#shiftread").textContent=k?`Moved by ${k} day${k>1?"s":""}: ${sgn(eff[k])} messages a day near the fake exams.`:`Real dates: ${sgn(real)} messages a day. ${beat?beat:"None"} of the 75 moved calendars get${beat===1?"s":""} that far.`};
 $("#shift").oninput=upd;upd()}

/* every setup */
{const MEAS={claude_msgs:["Claude messages","messages a day",0],ai_chat_h:["AI hours","AI hours a day",2],coding_h:["Coding hours","coding hours a day",2],study_material_h:["Course material","reading hours a day",2]};
 const st={meas:"claude_msgs",adj:0,pre:3,radius:10,gap:2,ed:1},cache={};
 const Q=[["meas","What I look at",Object.entries(MEAS).map(([k,v])=>[k,v[0]])],["pre","Days before an exam",[1,2,3,4,5].map(v=>[v,v])],["radius","Nearby means within",[7,10,14].map(v=>[v,v+" days"])],["gap","Merge exams up to",[[2,"2 days apart"],[4,"4 days apart"]]],["ed","Count the exam day",[[1,"Yes"],[0,"No"]]],["adj","Correct for weekday",[[0,"No"],[1,"Yes"]]]];
 $("#ctl").innerHTML=Q.map(([n,l,o])=>`<fieldset><legend>${l}</legend><div class="seg">${o.map(([v,t])=>`<label><input type="radio" name="${n}" value="${v}" ${st[n]==v?"checked":""}><span>${t}</span></label>`).join("")}</div></fieldset>`).join("");
 function specs(k){if(cache[k])return cache[k];const o=[];for(const adj of[0,1]){const v=adj?noWeekday(D.m[k]):D.m[k];for(const pre of[1,2,3,4,5])for(const radius of[7,10,14])for(const gap of[2,4])for(const ed of[1,0]){const d=perCluster(v,EX,{pre,radius,gap,examDays:!!ed}).map(r=>r.diff);if(d.length>=4)o.push({adj,pre,radius,gap,ed,e:mean(d),p:flipP(d),n:d.length})}}return cache[k]=o.sort((a,b)=>a.e-b.e)}
 function upd(){const sm=innerWidth<=900,w=sm?380:1080,l=sm?6:150,R=specs(st.meas),[nm,unit,dg]=MEAS[st.meas],s=clear("#spec"),hi=Math.max(...R.map(r=>Math.abs(r.e)))*1.12,y=v=>135-v/hi*120,x=i=>l+4+i*(w-l-12)/107;s.setAttribute("viewBox",`0 0 ${w} 270`);
  el("line",{x1:sm?0:135,x2:w,y1:135,y2:135,stroke:"#1e1e24"},s);el("text",{x:0,y:sm?152:140,"font-size":sm?13:15},s,"No difference");el("text",{x:0,y:sm?14:32,"font-size":15},s,"More near exams");el("text",{x:0,y:252,"font-size":15},s,"Less near exams");
  let cur=null;R.forEach((r,i)=>{const on=r.adj==st.adj&&r.pre==st.pre&&r.radius==st.radius&&r.gap==st.gap&&r.ed==st.ed;if(on)cur=[r,i];el("circle",{cx:x(i),cy:y(r.e),r:sm?1.7:3.4,fill:"#9a9aa6"},s)});
  const pos=R.filter(r=>r.e>0).length,all=pos===R.length?`All ${R.length} setups say more`:pos===0?`All ${R.length} setups say less, but some land almost on zero`:`${pos} of ${R.length} setups say more, the rest say less`;
  if(cur){const[r,i]=cur;el("line",{x1:x(i),x2:x(i),y1:135,y2:y(r.e),stroke:"#2743d8","stroke-width":2},s);el("circle",{cx:x(i),cy:y(r.e),r:8,fill:"#2743d8"},s);const end=i>70;el("text",{x:x(i)+(end?-14:14),y:y(r.e)+(r.e>0?-8:20),"font-size":18,"font-weight":700,"text-anchor":end?"end":"start"},s,sgn(r.e,dg));
   $("#specread").textContent=`Your setup: ${sgn(r.e,dg)} ${unit}, p = ${r.p.toFixed(3)} from ${r.n} exam periods. ${all}.`}
  else $("#specread").textContent=`One day before without the exam day leaves a single day to average, so this setup is skipped. ${all}.`}
 window.drawSpec=upd;$("#ctl").onchange=e=>{st[e.target.name]=e.target.name==="meas"?e.target.value:+e.target.value;upd()};upd()}

/* all measures */
function drawFlat(){const s=clear("#flat"),sm=innerWidth<=900,w=sm?380:1080,l=sm?205:300,h=D.flat.length*29+44;s.setAttribute("viewBox",`0 0 ${w} ${h}`);const x=v=>l+(v+.95)/2.25*(w-l-(sm?10:200));
 [-.5,0,.5,1].forEach(v=>{el("line",{x1:x(v),x2:x(v),y1:26,y2:h,stroke:v?"#f9dbe7":"#1e1e24"},s);el("text",{x:x(v),y:14,"font-size":14,"text-anchor":"middle"},s,v?sgn(v,1):sm?"0":"no change")});
 D.flat.forEach((r,i)=>{const y=44+i*29,c=r.pass?"#2743d8":"#83838e";el("text",{x:0,y:y+5,"font-size":16,"font-weight":r.pass?700:400},s,r.name);el("line",{x1:x(0),x2:x(r.sd),y1:y,y2:y,stroke:c,"stroke-width":2},s);el("circle",{cx:x(r.sd),cy:y,r:6.5,fill:r.pass?c:"#fff",stroke:c,"stroke-width":2},s);if(!sm)el("text",{x:w,y:y+5,"font-size":15,"text-anchor":"end"},s,`${r.w} vs ${r.n}`)});
 if(!sm)el("text",{x:w,y:14,"font-size":14,"text-anchor":"end"},s,"near exams vs nearby")}

/* confusion matrix, by true class */
{const s=$("#cm"),c=D.cm;["Said ordinary","Said exam close"].forEach((t,j)=>el("text",{x:180+j*128,y:16,"font-size":15,"text-anchor":"middle"},s,t));
 ["Ordinary","Exam close"].forEach((t,i)=>{el("text",{x:0,y:86+i*116,"font-size":16,"font-weight":650},s,t);el("text",{x:0,y:106+i*116,"font-size":14},s,`${c[i][0]+c[i][1]} days`);
  c[i].forEach((n,j)=>{const f=n/(c[i][0]+c[i][1]);el("rect",{x:120+j*128,y:28+i*116,width:122,height:110,rx:2,fill:`rgba(39,67,216,${(.08+f*.92).toFixed(2)})`},s);const k=f>.45?"#fff":"#1e1e24";el("text",{x:181+j*128,y:84+i*116,"font-size":28,"font-weight":750,"text-anchor":"middle",style:`fill:${k}`},s,Math.round(f*100)+"%");el("text",{x:181+j*128,y:108+i*116,"font-size":15,"text-anchor":"middle",style:`fill:${k}`},s,n+" days")})})}
const redraw=()=>{drawOwn();drawFlat();drawCal();drawSpec()};addEventListener("resize",redraw);redraw();
window.__seek=p=>{intro=1;pos=target=p;draw()};window.__stats={eff,diffs:base.map(r=>r.diff),p:flipP(base.map(r=>r.diff))};
(document.fonts?document.fonts.ready:Promise.resolve()).then(()=>{size();onScroll();kick()});
