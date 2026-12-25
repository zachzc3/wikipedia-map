/* Wikipedia map renderer.
   more opts: boost(i) -> radius multiplier, labelList (indexes, least important first), labelBase (labels at full view), bg Used by this site and by other pages that want to place things on the map
   (e.g. Celebrities Are Just Like Us loads this file and its data, then draws its people on top).
   WikiMap.load(base) -> data {n, x, y, comm, size, q, t, comms, qi (QID -> index), setLayout('a'|'b')}
   new WikiMap.View(canvas, data, opts) -> view with .draw(), .fly(x,y,k), .hit(sx,sy), .focus(i)
   opts: color(i) -> css, alpha(i) -> 0..1, overlay(ctx, view), onHover(i, sx, sy), onClick(i), labels(i) -> bool */
(function(){
const PAL=['#4e9bff','#ff5a5f','#2fd47f','#ffc233','#a27bff','#ff7ec7','#2ad3e6','#ff8f3f','#c9a06b','#b8e04a','#ff4f9a','#7d8cff','#9fbf5f','#ffa04d','#3fe0c8','#c89bff','#f2d24a','#5fd16b','#f56b9e','#59b6d8','#c08a6a','#4fd1b0','#ff86b3','#9a86ff'];
const ccol=c=>c===65535?'#555':c<PAL.length?PAL[c]:`hsl(${(c*137.5)%360},55%,58%)`;
// layouts: a = continents laid out one by one and packed (dots sized by PageRank);
// b = whole-map pass seeded from a (dots sized by how many articles link in). D.setLayout('a'|'b') switches in place.
const LAYOUTS={a:['xy.bin','size.bin'],b:['xy_b.bin','size_in.bin']};
async function load(base){
  base=base.replace(/\/$/,'');
  const bin=async(f,T)=>new T(await (await fetch(`${base}/data/${f}`)).arrayBuffer());
  const [xy,comm,size,ids,comms]=await Promise.all([bin('xy.bin',Float32Array),bin('comm.bin',Uint16Array),bin('size.bin',Uint8Array),fetch(`${base}/data/ids.json`).then(r=>r.json()),fetch(`${base}/data/comms.json`).then(r=>r.json())]);
  const n=comm.length,x=new Float32Array(n),y=new Float32Array(n);
  const qi=new Map();ids.q.forEach((q,i)=>qi.set(q,i));
  const on=[],cell=6,grid=new Map(),cen=comms.map(()=>null);
  const cache={a:[xy,size.slice()]};
  const index=(xy2,size2)=>{
    for(let i=0;i<n;i++){x[i]=xy2[2*i];y[i]=xy2[2*i+1]}size.set(size2);
    on.length=0;for(let i=0;i<n;i++)if(!isNaN(x[i]))on.push(i);
    on.sort((a,b)=>size[a]-size[b]); // big ones drawn last
    grid.clear();for(const i of on){const k=Math.floor(x[i]/cell)*4096+Math.floor(y[i]/cell);(grid.get(k)||grid.set(k,[]).get(k)).push(i)}
    // continent centers: mean of members
    const sx=new Float64Array(comms.length),sy=new Float64Array(comms.length),sn=new Float64Array(comms.length);
    for(const i of on){const c=comm[i];if(c<comms.length){sx[c]+=x[i];sy[c]+=y[i];sn[c]++}}
    comms.forEach((c,ci)=>{cen[ci]=sn[ci]?[sx[ci]/sn[ci],sy[ci]/sn[ci]]:null});
  };
  index(xy,size);
  const D={base,n,x,y,comm,size,q:ids.q,t:ids.t,comms,qi,on,grid,cell,cen,ccol,layout:'a',
    setLayout:async name=>{
      if(!cache[name]){const [f1,f2]=LAYOUTS[name];cache[name]=await Promise.all([bin(f1,Float32Array),bin(f2,Uint8Array)])}
      index(...cache[name]);D.layout=name},
    name:c=>comms[c]?comms[c].top.slice(0,3).map(i=>ids.t[i]).join(', '):'',
    nb:async i=>{const s=Math.floor(i/2000);const sh=await fetch(`${base}/data/nb/${s}.json`).then(r=>r.json());return sh[i-s*2000]||[[],[],0,0]}};
  return D;
}
function View(can,D,o={}){
  const V=this;V.D=D;V.o=o;V.can=can;V.k0=1;V.k=1;V.cx=500;V.cy=500;V.W=0;V.H=0;
  const fit=()=>{const r=can.getBoundingClientRect();V.W=r.width;V.H=r.height;can.width=Math.round(r.width*devicePixelRatio);can.height=Math.round(r.height*devicePixelRatio)};
  fit();V.k0=Math.min(V.W,V.H)/1030;V.k=V.k0;
  V.resize=()=>{fit();V.draw()};
  V.toW=(sx,sy)=>[(sx-V.W/2)/V.k+V.cx,(sy-V.H/2)/V.k+V.cy];
  V.toS=(wx,wy)=>[(wx-V.cx)*V.k+V.W/2,(wy-V.cy)*V.k+V.H/2];
  V.zoom=(f,sx=V.W/2,sy=V.H/2)=>{const [wx,wy]=V.toW(sx,sy);V.k=Math.max(V.k0*.7,Math.min(V.k0*400,V.k*f));V.cx=wx-(sx-V.W/2)/V.k;V.cy=wy-(sy-V.H/2)/V.k;V.draw()};
  V.rad=i=>{const z=Math.pow(V.k/V.k0,.45);const r=Math.max(.7,(.5+3.2*Math.pow(D.size[i]/255,2.2))*z);return o.boost?r*o.boost(i):r};
  V.hit=(sx,sy)=>{const [wx,wy]=V.toW(sx,sy),c=D.cell,gx=Math.floor(wx/c),gy=Math.floor(wy/c);let best=null,bd=1e9;
    const R=Math.max(1,Math.ceil(10/V.k/c));
    for(let dx=-R;dx<=R;dx++)for(let dy=-R;dy<=R;dy++){const l=D.grid.get((gx+dx)*4096+gy+dy);if(!l)continue;
      for(const i of l){if(o.alpha&&o.alpha(i)<.3)continue;const [px,py]=V.toS(D.x[i],D.y[i]);const d=Math.hypot(px-sx,py-sy);if(d<Math.max(5,V.rad(i)+3)&&(d<bd-2||(Math.abs(d-bd)<=2&&D.size[i]>D.size[best]))){bd=d;best=i}}}
    return best};
  V.fly=(x,y,k)=>{const s={cx:V.cx,cy:V.cy,k:V.k},t0=performance.now();const st=t=>{const f=Math.min(1,(t-t0)/550),e=f*(2-f);V.cx=s.cx+(x-s.cx)*e;V.cy=s.cy+(y-s.cy)*e;V.k=s.k*Math.pow(k/s.k,e);V.draw();if(f<1)requestAnimationFrame(st)};requestAnimationFrame(st)};
  V.focus=(i,z=40)=>V.fly(D.x[i],D.y[i],V.k0*z);
  let raf=0;V.draw=()=>{if(!raf)raf=requestAnimationFrame(()=>{raf=0;V.paint()})};
  const colCache=new Map();const rgb=c=>{if(colCache.has(c))return colCache.get(c);const cv=document.createElement('canvas').getContext('2d');cv.fillStyle=c;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;const v=[d[0],d[1],d[2]];colCache.set(c,v);return v};
  V.paint=()=>{
    const ctx=can.getContext('2d'),dpr=devicePixelRatio,W=can.width,H=can.height;
    ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle=o.bg||'#0c0f16';ctx.fillRect(0,0,W,H);
    // 1) every article as a soft dot, written straight into pixels (fast for 200k points)
    const img=ctx.getImageData(0,0,W,H),px=img.data,kd=V.k*dpr,ox=(V.W/2-V.cx*V.k)*dpr,oy=(V.H/2-V.cy*V.k)*dpr;
    const big=[];
    for(const i of D.on){
      const sx=D.x[i]*kd+ox,sy=D.y[i]*kd+oy;if(sx<0||sy<0||sx>=W||sy>=H)continue;
      const r=V.rad(i)*dpr,a=o.alpha?o.alpha(i):1;if(a<=0)continue;
      if(r>2.2){big.push(i);continue}
      const [cr,cg,cb]=rgb(o.color?o.color(i):ccol(D.comm[i])),A=.55*a;
      const s=Math.max(1,Math.round(r));
      for(let yy=0;yy<s;yy++)for(let xx=0;xx<s;xx++){const X=(sx|0)+xx,Y=(sy|0)+yy;if(X>=W||Y>=H)continue;const p=(Y*W+X)*4;
        px[p]=Math.min(255,px[p]+cr*A);px[p+1]=Math.min(255,px[p+1]+cg*A);px[p+2]=Math.min(255,px[p+2]+cb*A)}
    }
    ctx.putImageData(img,0,0);
    // 2) bigger dots as circles
    ctx.setTransform(dpr,0,0,dpr,0,0);
    for(const i of big){const [sx,sy]=V.toS(D.x[i],D.y[i]);ctx.globalAlpha=.85*(o.alpha?o.alpha(i):1);ctx.fillStyle=o.color?o.color(i):ccol(D.comm[i]);ctx.beginPath();ctx.arc(sx,sy,V.rad(i),0,7);ctx.fill()}
    ctx.globalAlpha=1;
    if(o.overlay)o.overlay(ctx,V);
    // 3) labels: the most important visible articles, more as you zoom in
    if(o.labels!==false){
      ctx.font='600 12px system-ui,sans-serif';ctx.textAlign='center';ctx.lineWidth=3;ctx.strokeStyle='rgba(12,15,22,.9)';ctx.fillStyle='#f2f4f8';
      const want=Math.round((o.labelBase||10)*Math.pow(V.k/V.k0,1.25)),taken=[];let n=0;const LL=o.labelList||D.on;
      for(let j=LL.length-1;j>=0&&n<want&&j>LL.length-60000;j--){const i=LL[j];if(o.alpha&&o.alpha(i)<.5)continue;
        const [sx,sy]=V.toS(D.x[i],D.y[i]);if(sx<0||sy<0||sx>V.W||sy>V.H)continue;
        const t=D.t[i],w=ctx.measureText(t).width/2+3,ly=sy-V.rad(i)-4;
        if(taken.some(q=>Math.abs(q[0]-sx)<q[2]+w&&Math.abs(q[1]-ly)<14))continue;taken.push([sx,ly,w]);ctx.strokeText(t,sx,ly);ctx.fillText(t,sx,ly);n++}
    }
  };
  // interaction
  const pts=new Map();let moved=0,pinch=null,mid=null,from=null;
  // Up or down swipes scroll the page, sideways drags move the map, two fingers do both.
  for(const t of ['touchstart','touchmove'])can.addEventListener(t,e=>{if(e.touches.length>1)e.preventDefault()},{passive:false});
  can.addEventListener('wheel',e=>{e.preventDefault();const r=can.getBoundingClientRect();V.zoom(Math.exp(-e.deltaY*.0015),e.clientX-r.left,e.clientY-r.top)},{passive:false});
  can.addEventListener('pointerdown',e=>{can.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY]);moved=0;from=pts.size===1?[V.cx,V.cy]:null;if(pts.size===2){const [a,b]=[...pts.values()];pinch=Math.hypot(a[0]-b[0],a[1]-b[1]);mid=[(a[0]+b[0])/2,(a[1]+b[1])/2]}});
  can.addEventListener('pointermove',e=>{const r=can.getBoundingClientRect();
    if(pts.has(e.pointerId)){const [px_,py_]=pts.get(e.pointerId);
      if(pts.size===2){pts.set(e.pointerId,[e.clientX,e.clientY]);const [a,b]=[...pts.values()];const d=Math.hypot(a[0]-b[0],a[1]-b[1]),m=[(a[0]+b[0])/2,(a[1]+b[1])/2];if(mid){V.cx-=(m[0]-mid[0])/V.k;V.cy-=(m[1]-mid[1])/V.k}mid=m;if(pinch)V.zoom(d/pinch,(a[0]+b[0])/2-r.left,(a[1]+b[1])/2-r.top);pinch=d;moved+=5;return}
      V.cx-=(e.clientX-px_)/V.k;V.cy-=(e.clientY-py_)/V.k;moved+=Math.abs(e.clientX-px_)+Math.abs(e.clientY-py_);pts.set(e.pointerId,[e.clientX,e.clientY]);V.draw();return}
    if(o.onHover)o.onHover(V.hit(e.clientX-r.left,e.clientY-r.top),e.clientX-r.left,e.clientY-r.top)});
  const up=e=>{if(e.type==='pointercancel'&&from){[V.cx,V.cy]=from;V.draw()}pts.delete(e.pointerId);if(pts.size<2)pinch=null;if(moved<5&&e.type==='pointerup'&&o.onClick){const r=can.getBoundingClientRect();o.onClick(V.hit(e.clientX-r.left,e.clientY-r.top))}};
  can.addEventListener('pointerup',up);can.addEventListener('pointercancel',up);
  can.addEventListener('pointerleave',()=>o.onHover&&o.onHover(null));
  V.draw();
}
// switchLayout(D, name, wrap, btn): load and apply a layout, with a "Loading layout…" spinner over the map (shown if it takes >120 ms)
// and the pressed button marked busy. Clicks while a layout is loading are ignored. Resolves true when the layout changed.
let cssDone = false;
function busyCss(){if(cssDone)return;cssDone=true;const st=document.createElement('style');
  st.textContent='.wm-busy{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:flex;align-items:center;gap:10px;background:rgba(12,15,22,.88);color:#fff;padding:10px 16px;border-radius:10px;font:14px system-ui,sans-serif;pointer-events:none;z-index:4;box-shadow:0 4px 16px rgba(0,0,0,.4)}.wm-busy i{width:16px;height:16px;border:2px solid rgba(255,255,255,.3);border-top-color:#fff;border-radius:50%;animation:wmspin .8s linear infinite}@keyframes wmspin{to{transform:rotate(360deg)}}[aria-busy=true]{cursor:progress!important;opacity:.7}@media (prefers-reduced-motion:reduce){.wm-busy i{animation-duration:2.4s}}';
  document.head.appendChild(st)}
async function switchLayout(D,name,wrap,btn){
  if(D.busy||name===D.layout)return false;
  busyCss();D.busy=true;if(btn)btn.setAttribute('aria-busy','true');
  let el=null;const show=msg=>{if(!el){el=document.createElement('div');el.className='wm-busy';el.setAttribute('role','status');wrap.appendChild(el)}el.innerHTML=msg};
  const t=setTimeout(()=>show('<i></i>Loading layout…'),120);
  try{await D.setLayout(name);return true}
  catch(e){clearTimeout(t);show('Could not load that layout. Check your connection and try again.');await new Promise(r=>setTimeout(r,2500));return false}
  finally{clearTimeout(t);if(el)el.remove();D.busy=false;if(btn)btn.removeAttribute('aria-busy')}
}
window.WikiMap={load,View,PAL,ccol,switchLayout};
})();
