function routes(D,select){
 const panel=document.createElement('details');
 panel.innerHTML=`<summary style="cursor:pointer;padding:12px 0">Explore connections · tours & shortest paths</summary>
 <div class="ctl"><button id="wander">Surprise me</button><button id="nearby">Unexpected neighbor</button>
 <select aria-label="Choose a tour" id="tour"><option>Music</option><option>Ancient worlds</option><option>Basketball</option></select><button id="tourNext">Next stop</button></div>
 <p id="stop"></p>
 <form class="ctl"><input required aria-label="First article" placeholder="Taylor Swift" list="articles"><input required aria-label="Second article" placeholder="Roman Empire" list="articles"><datalist id="articles"></datalist><button>Find connection</button></form>
 <small>Shortest path in a sample of article links, followed in either direction. First search downloads the index.</small>
 <p id="routeResult" role="status"></p>`;
 document.querySelector('#wrap').before(panel);
 const find=s=>panel.querySelector(s),random=l=>l[Math.floor(Math.random()*l.length)];
 let current;
 function visit(i){
  current=i;find('#stop').textContent=D.t[i];select(i,true);
 }
 find('#wander').onclick=()=>visit(random(D.on));
 find('#nearby').onclick=async()=>{
  const i=SEL??current??random(D.on);
  try{
   const [a,b]=await D.nb(i),links=[...a,...b].filter(j=>Number.isFinite(D.x[j]));
   const other=links.filter(j=>D.comm[j]!==D.comm[i]);
   if(!links.length){find('#stop').textContent='No links here. Try another article.';return}
   const j=random(other.length?other:links);visit(j);find('#stop').textContent=D.t[i]+' → '+D.t[j];
  }catch{find('#stop').textContent='Could not load links.'}
 };
 const tours=[['The Beatles','Liverpool','Rock music','Electric guitar'],['Ancient Egypt','Alexandria','Ancient Greece','Roman Empire'],['Basketball','National Basketball Association','Chicago Bulls','Michael Jordan']];
 let step=0;find('#tour').onchange=()=>step=0;
 find('#tourNext').onclick=()=>{
  const ids=tours[find('#tour').selectedIndex].map(t=>D.t.indexOf(t)).filter(i=>Number.isFinite(D.x[i]));
  if(ids.length)visit(ids[step++%ids.length]);
 };
 const form=find('form'),result=find('#routeResult');
 form.oninput=e=>{
  const q=e.target.value.trim().toLowerCase(),list=find('datalist');list.replaceChildren();
  if(!q)return;
  for(let i=0;i<D.n&&list.children.length<10;i++)if(D.lc[i].startsWith(q))list.append(new Option(D.t[i],D.t[i]));
 };
 let graph;
 form.onsubmit=async e=>{
  e.preventDefault();
  const [a,b]=Array.from(form.querySelectorAll('input'),x=>D.lc.indexOf(x.value.trim().toLowerCase()));
  if(a<0||b<0){result.textContent='Choose two article titles from the suggestions.';return}
  result.textContent='Finding a route…';find('form button').disabled=true;
  try{
   if(!graph){
    const response=await fetch('data/paths.bin');if(!response.ok)throw Error();
    graph=new Uint32Array(await response.arrayBuffer());
   }
   const parent=new Int32Array(D.n).fill(-1),queue=[a];parent[a]=a;
   for(let k=0;k<queue.length&&parent[b]<0;k++){
    const i=queue[k];
    for(let n=graph[i];n<graph[i+1];n++){
     const j=graph[D.n+1+n];if(parent[j]!==-1)continue;
     parent[j]=i;queue.push(j);
    }
   }
   if(parent[b]<0){result.textContent='No path in this sample.';return}
   const path=[b];while(path[0]!==a)path.unshift(parent[path[0]]);
   result.textContent=(path.length-1)+' links · ';
   path.forEach((i,k)=>{const btn=document.createElement('button');btn.textContent=D.t[i];btn.className='lnk';btn.onclick=()=>visit(i);if(k)result.append(' → ');result.append(btn)});
  }catch{result.textContent='Index unavailable. Try again.'}finally{find('form button').disabled=false}
 };
}
