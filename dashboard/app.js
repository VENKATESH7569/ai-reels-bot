const $=id=>document.getElementById(id), names=['YouTube','Instagram'], platforms=['youtube','instagram']
const paths={
 account:'M20 21v-2a5 5 0 0 0-5-5H9a5 5 0 0 0-5 5v2 M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 library:'M3 7h18v14H3z M6 3h12 M10 11l5 3-5 3z',
 calendar:'M4 5h16v16H4z M8 3v4m8-4v4M4 10h16',
 refresh:'M20 10a8 8 0 1 0-1.5 7 M20 4v6h-6',
 down:'M6 9l6 6 6-6',right:'M5 12h14m-6-6 6 6-6 6',
 eye:'M2 12Q12 -3 22 12Q12 27 2 12z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 heart:'M12 21 4 13C-2 6 7 0 12 7 17 0 26 6 20 13Z',
 play:'M7 4l13 8-13 8z',close:'M5 5l14 14M5 19 19 5',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',
 export:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l3 2',
 arrow:'M5 19 19 5M6 5h13v13', check:'M4 13l5 5L20 6'
}
const icon=n=>`<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[n]}"/></svg>`
const logo=i=>i?'<i class="insta" title="Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="white" stroke="none"/></svg></i>':'<i class="yt" title="YouTube"><svg viewBox="0 0 24 24"><rect y="4" width="24" height="16" rx="5" fill="#ff303d"/><path fill="white" d="M10 8v8l6-4z"/></svg></i>'
document.querySelectorAll('[data-icon]').forEach(e=>e.insertAdjacentHTML('afterbegin',icon(e.dataset.icon)))
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const fmt=n=>n==null?'—':n.toLocaleString('en-US')
const time=(d,options={month:'short',day:'numeric'})=>new Date(d).toLocaleString('en-US',{timeZone:'Asia/Kolkata',...options})
const hour=d=>time(d,{hour:'numeric',minute:'2-digit'})
const day=d=>new Date(new Date(d).getTime()+19800000).toISOString().slice(0,10)
const keys=['Views','Likes','Uploads'], colors=['#aa89ff','#ff719f','#4edcc3']
let data, page,rows=[],metric=0,search='',network='',sort='new'
const count=(r,p,m)=>m===2?+r.platforms.includes(p):r.platforms.includes(p)?r[p]?.[m]:null
const sum=(list,m,i)=>list.reduce((s,r)=>s+platforms.reduce((n,p,j)=>n+((i===undefined||i===j)?count(r,p,m)||0:0),0),0)
const img=r=>r.art||(/^[\w-]{11}$/.test(r.yt)?'https://i.ytimg.com/vi/'+r.yt+'/hqdefault.jpg':'')
const photo=r=>img(r)?`<img src="${img(r)}" alt="">`:''
const badges=r=>platforms.map((p,i)=>r.platforms.includes(p)?logo(i):'').join('')
const has=(r,m,i)=>platforms.some((p,k)=>(i==null||k===i)&&count(r,p,m)!=null)
const dates=(m=metric)=>[...new Set(rows.filter(r=>has(r,m)).map(r=>day(r.date)))].sort()
const bucket=d=>rows.filter(r=>day(r.date)===d)
const status=r=>new Date(r.date)>new Date()?'Scheduled':r.platforms.length===2?'Published':r.platforms.length?(isOwner?'Partial':'Published'):'Pending'
const link=(r,i)=>i?r.ig?'https://www.instagram.com/reel/'+encodeURIComponent(r.ig)+'/':'':r.yt?'https://youtube.com/shorts/'+encodeURIComponent(r.yt):''
const action=(url,label)=>`<a class="control" href="${url}" target="_blank" rel="noopener noreferrer">${label} ${icon('arrow')}</a>`
function path(points){
 return points.map(([x,y],i)=>{if(!i)return `M${x} ${y}`
 let [a,b]=points[i-1],mid=(a+x)/2
 return `C${mid} ${b} ${mid} ${y} ${x} ${y}`}).join(' ')
}
function spark(m){
 let vals=dates(m).map(d=>sum(bucket(d),m)),max=Math.max(...vals,1)
 let pts=vals.map((v,i)=>[i*96/Math.max(1,vals.length-1),36-32*v/max])
 if(vals.length<2)return ''
 let l=path(pts)
 return `<svg class="spark" viewBox="0 0 96 42" preserveAspectRatio="none"><defs><linearGradient id="s${m}" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".28"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs><path d="${l}V42H0Z" fill="url(#s${m})"/><path class="line" d="${l}" pathLength="1" fill="none" stroke="currentColor" stroke-width="2"/></svg>`
}
function total(list,m,i){
 return m===2||list.some(r=>has(r,m,i))?sum(list,m,i):null
}
function platformRows(list,selected){
 if(!selected)return list
 return list.filter(r=>r.platforms.includes(selected)).map(r=>({...r,platforms:[selected]}))
}
function switches(list){
 const label=keys[metric].toLowerCase()
 return `<div class="switches" role="group" aria-label="Total ${label} by platform">
 ${['',...platforms].map((p,k)=>`<button data-platform="${p}" aria-pressed="${p===network}">
 <span>${k?logo(k-1)+names[k-1]:'All platforms'}</span>
 <strong>${fmt(total(list,metric,k?k-1:undefined))}</strong></button>`).join('')}</div>`
}
function overview(list){
 let r=rows[0]
 let platform=network?names[platforms.indexOf(network)]:'All platforms'
 return `<section class="overview"><div class="stats">${keys.map((name,m)=>`<button class="card kpi" style="--accent:${colors[m]}" data-m="${m}" aria-pressed="${metric===m}" aria-controls="breakdown"><span><b>${icon(['eye','heart','library'][m])}</b>Total ${name.toLowerCase()}</span><strong>${fmt(total(rows,m))}</strong>${spark(m)}<small>${platform}</small></button>`).join('')}</div>
 <div class="card performance" id="breakdown"><div class="top"><h2 aria-live="polite">${keys[metric]} by platform</h2><small>By upload date</small></div>
 ${switches(list)}
 <div id="graph"></div></div>
 ${!r?'<article class="hero card empty">No '+platform+' uploads in this period.</article>':`
 <article class="hero card">${photo(r)}<div class="shade"></div><div class="heroHead"><span class="latest"><b></b> Latest upload</span><span class="duration">${esc(r.length||hour(r.date))}</span></div>
 <button aria-label="Open latest upload" class="play" data-r="${r.id}" data-play="1">${icon(r.movie?'play':'arrow')}</button>
 <div class="heroText"><div class="badges">${badges(r)}<span>${time(r.date)} · ${hour(r.date)} IST</span></div><h2>${esc(r.topic)}</h2><div class="mini">${icon('eye')} ${has(r,0)?fmt(sum([r],0)):'—'} views ${icon('heart')} ${has(r,1)?fmt(sum([r],1)):'—'} likes</div></div></article>`}</section>
 <div class="subhead"><h2>Recent uploads</h2><a href="#uploads">View all ${icon('right')}</a></div>${table(rows.slice(0,5))}`
}
function graph(){
 let el=$('graph');if(!el)return
 let ds=dates(),W=el.clientWidth-65,H=el.clientHeight-40
 if(!ds.length){el.textContent='Waiting for metrics for these uploads.';el.onpointermove=el.onpointerdown=el.onpointerleave=null;return}
 let series=platforms.map((p,i)=>network&&network!==p?[]:ds.map(d=>bucket(d).some(r=>has(r,metric,i))?sum(bucket(d),metric,i):null))
 let peak=Math.max(1,...series.flat()),unit=10**Math.floor(Math.log10(peak/4))
 let step=Math.ceil(peak/4/unit)*unit
 if(peak<4)step=1
 let X=i=>ds.length===1?W/2:W*i/(ds.length-1),Y=v=>H-v*H/(4*step)
 el.innerHTML=`<svg width="100%" height="100%" role="img" aria-label="${keys[metric]} per publishing date"><g transform="translate(44 10)">${Array.from({length:5},(_,i)=>`<text x="-12" y="${Y(i*step)+4}" text-anchor="end">${fmt(i*step)}</text><path d="M0 ${Y(i*step)}h${W}" stroke="#343441" stroke-dasharray="4 5"/>`).join('')}
 ${series.map((vs,k)=>{if(network&&network!==platforms[k])return ''
 let pts=vs.flatMap((v,i)=>v==null?[]:[[X(i),Y(v)]]),l=path(pts)
 if(!pts.length)return ''
 return `<g style="color:${colors[k]}"><defs><linearGradient id="shade${k}" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".29"/><stop offset="1" stop-color="currentColor" stop-opacity=".01"/></linearGradient></defs><path d="${l} L${pts.at(-1)[0]} ${H} L${pts[0][0]} ${H} Z" fill="url(#shade${k})"/><path class="line" pathLength="1" d="${l}" fill="none" stroke="currentColor" stroke-width="3"/>${pts.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="4" stroke="currentColor" stroke-width="2.5" fill="#181821"/>`).join('')}</g>`}).join('')}
 ${ds.map((d,i)=>i%Math.max(1,Math.ceil(ds.length*60/W))?'':`<text x="${X(i)}" y="${H+25}" text-anchor="middle">${time(d)}</text>`).join('')}</g></svg><div id="tip" hidden></div>`
 el.onpointermove=el.onpointerdown=e=>{
 let i=Math.min(ds.length-1,Math.max(0,Math.round((e.clientX-el.getBoundingClientRect().left-44)/W*(ds.length-1))))
 $('tip').hidden=false;$('tip').style.left=Math.min(W-100,X(i)+5)+'px'
 $('tip').innerHTML='<b>'+time(ds[i])+'</b>'+names.map((n,k)=>(!network||network===platforms[k])?`<div style="color:${colors[k]}">${n} · ${fmt(series[k][i])}</div>`:'').join('')
 }
 el.onpointerleave=()=>$('tip').hidden=true
}
function scoped(r,m){
 let i=page==='uploads'&&network?platforms.indexOf(network):undefined
 return has(r,m,i)?sum([r],m,i):null
}
function table(list){
 return list.length?`<div class="card table"><div class="row labels"><span>Video</span><span>Platforms</span><span>Published · IST</span><span>Views</span><span>Likes</span><span>Status</span></div>${list.map(r=>`<button class="row" data-r="${r.id}"><span class="video"><i>${photo(r)}</i><span>${esc(r.topic)}<small>${esc(r.title)}</small></span></span><span class="badges">${page==="uploads"&&network?logo(platforms.indexOf(network)):badges(r)}</span><span>${time(r.date)}<small>${hour(r.date)}</small></span><span>${fmt(scoped(r,0))}</span><span>${fmt(scoped(r,1))}</span><span><b class="pill ${status(data.rows[r.id])}">${status(data.rows[r.id])}</b></span>${icon('right')}</button>`).join('')}</div>`:'<p class="card empty">No matching uploads.</p>'
}
function filtered(){
 return rows.filter(r=>(r.topic+' '+r.title).toLowerCase().includes(search.toLowerCase())&&(!network||r.platforms.includes(network))).sort((a,b)=>sort==='new'?0:(scoped(b,+sort)??-1)-(scoped(a,+sort)??-1))
}
function library(){
 return `<div class="tools"><label class="control">${icon('search')}<input id="search" placeholder="Search titles…" value="${esc(search)}"></label><select class="control" id="network" aria-label="Platform"><option value="">All platforms</option><option value="youtube">YouTube</option><option value="instagram">Instagram</option></select><select class="control" id="sort" aria-label="Sort"><option value="new">Newest first</option><option value="0">Most views</option><option value="1">Most likes</option></select><button id="export" class="control">${icon('export')} Export CSV</button></div><div id="list">${table(filtered())}</div>`
}
function schedule(){
 let now=Date.now()
 return `<div class="subhead"><h2>Daily publishing windows</h2><span>India Standard Time</span></div><div class="slots">${['07:45','20:00'].sort((a,b)=>Number(Date.parse(day(now)+'T'+a+':00+05:30')<now)-Number(Date.parse(day(now)+'T'+b+':00+05:30')<now)).map(t=>{
 let i=t==='20:00',first=day(now)+'T'+t+':00+05:30',next=Date.parse(first)+(Date.parse(first)<now?86400000:0)
 let r=(data.upcoming||[]).find(r=>r&&r.slot===day(next)+(i?'-evening':'-morning'))
 return `<article class="card slot ${r?.poster?'illustrated':''}">
 ${r?.poster?'<img hidden id="poster'+r.id+'" alt="Scheduled cover">':''}
 <div>${i?'Evening':'Morning'} · ${time(next)}<h2>${hour(next)}</h2>
 <div class="badges">${logo(0)} YouTube ${logo(1)} Instagram</div>
 ${upcomingCard(r,isOwner&&data.generation?.[day(next)+(i?'-evening':'-morning')])}</div></article>`
 }).join('')}</div><div class="subhead"><h2>Recent publishing slots</h2>${action('https://github.com/'+data.repo+'/actions','Workflow runs')}</div>${table(data.rows.filter(r=>r.slot).slice(0,8))}`
}
function modal(html){
 $('detail').innerHTML=`<button id="close" aria-label="Close">${icon('close')}</button>`+html
 $('detail').showModal()
}
let openReceipt
function receiptKey(r){
 return r.ig?'ig:'+r.ig:r.igMediaId||(r.yt?'yt:'+r.yt:null)
}
function platformDetails(r){
 return names.map((n,i)=>{let a=r[platforms[i]],url=link(r,i)
 return `<section><div class="badges">${logo(i)} ${n} ${url?action(url,'Open'):''}</div>${r.sources?`<small>${[0,1].map(j=>{let d=r.updated?.[platforms[i]+j];return keys[j]+' '+(d?esc(r.sources[platforms[i]+j]==='Windsor.ai'?'Windsor snapshot':r.sources[platforms[i]+j]||r.sources[platforms[i]]||'')+' · '+time(d)+', '+hour(d)+' IST':'pending')}).join(' · ')}</small>`:''}${a?`<div class="numbers">${a.map((v,j)=>`<div>${fmt(v)}<small>${['Views','Likes','Comments'][j]}</small></div>`).join('')}</div>`:`<p>${r.platforms.includes(platforms[i])?'Published · Waiting for platform counts':'No confirmed upload'}</p>`}${i===1&&r.saves!=null&&r.shares!=null?`<small>${fmt(r.saves)} saves · ${fmt(r.shares)} shares</small>`:''}</section>`}).join('')
}
function refreshDetails(){
 if(!openReceipt||!$('detail').open)return
 const target=$('liveCounts')
 const row=data.rows.find(r=>receiptKey(r)===openReceipt)
 if(row&&target){
   const html=platformDetails(row)
   if(target.innerHTML!==html)target.innerHTML=html
 }
}
function details(r,play){
 openReceipt=receiptKey(r)
 let upcoming=r===data.prepared
 modal(`<div class="details"><div class="media">${r.movie?`<video controls playsinline ${play?'autoplay':''} poster="${img(r)}" src="${r.movie}"></video>`:photo(r)}</div><div class="info"><small>${upcoming?'Prepared':status(r)} · ${time(r.date)} · ${hour(r.date)} IST</small><h2>${esc(r.topic)}</h2><p>${esc(r.title)}</p>
 ${upcoming?'<p>Queued for both platforms. Publication has not been confirmed.</p>':'<div id="liveCounts">'+platformDetails(r)+'</div>'}
 ${r.watch!=null?`<small>Reel average watch · ${(r.watch/1000).toFixed(1)}s<br>Skip rate · ${r.skip==null?'—':(100*r.skip).toFixed(1)+'%'} &nbsp; Saves · ${fmt(r.saves)}</small>`:''}
 ${r.run?action('https://github.com/'+data.repo+'/actions/runs/'+encodeURIComponent(r.run),'Workflow run'):''}</div></div>`)
}
function render(){
 if(!data)return
 refreshDetails()
 remember()
 page=(isOwner?['insights','uploads','schedule']:['insights','uploads']).includes(location.hash.slice(1))?location.hash.slice(1):'overview'
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('selected',a.hash==='#'+page))
 $('title').textContent={overview:'Channel overview',insights:'Audience insights',uploads:'Uploads',schedule:'Schedule'}[page]
 $('dates').hidden=page==='schedule'
 let days=+$('range').value,from=day(Date.now()-86400000*(days-1))
 rows=data.rows.filter(r=>new Date(r.date)<=new Date()&&(!days||day(r.date)>=from))
 const allRows=rows
 if(page==='overview')rows=platformRows(allRows,network)
 const checked=data.coverage?'Counts checked':data.online?'Report updated':'Cached history'
 const clock=new Date(data.sync*1000).toLocaleTimeString('en-US',{timeZone:'Asia/Kolkata',hour:'numeric',minute:'2-digit',second:'2-digit'})
 const partial=Object.values(data.coverage||{}).some(([v,l,n])=>v<n||l<n)
 $('status').innerHTML=`<b class="dot ${data.online&&!partial?'':'offline'}"></b>${checked} ${clock} IST <em>/</em> ${esc(data.channel||'ReelScope')}`
 if(isOwner&&data.coverage){
   const descriptions=platforms.map((p,i)=>{
     const [views,likes,n]=data.coverage[p]
     return names[i]+' · '+views+'/'+n+' views and '+likes+'/'+n+' likes checked'
   })
   $('sources').hidden=false
   const cached=data.rows.some(r=>r.sources?.instagram0==='Windsor.ai')
   $('sources').textContent=descriptions.join('   /   ')+(cached?'. Some Instagram views come from Windsor.':'.')
 }
 $('body').innerHTML=page==='insights'?insights(rows):page==='schedule'?schedule():page==='uploads'?library():allRows.length?overview(allRows):!isOwner&&!data.rows.length?'':'<p class="card empty">No uploads in this period. Try All uploads.</p>'
 if(page==='insights')bindInsights()
 if(page==='schedule')showPosters()
 if(page==='uploads'){
 $('sort').value=sort;$('network').value=network
 $('search').oninput=$('network').onchange=$('sort').onchange=()=>{search=$('search').value;sort=$('sort').value;network=$('network').value;remember();$('list').innerHTML=table(filtered())}
 $('export').onclick=()=>{
 let records=[['Video','Date','Platform','Views','Likes','Comments','Link'],...filtered().flatMap(r=>platforms.flatMap((p,i)=>r.platforms.includes(p)&&(!network||p===network)?[[r.topic,r.date,p,...(r[p]||['','','']),link(r,i)]]:[]))]
 let csv=records.map(row=>row.map(v=>'"'+String(v??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n')
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download='reelscope.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }
 }
 graph()
 const stale=rows.some(r=>r.platforms.some(p=>[0,1].some(k=>!r.updated?.[p+k]||Date.parse(r.updated[p+k])<data.sync*1000-120000)))
 if((partial||stale)&&page==='overview')$('status').insertAdjacentHTML('beforeend','<span class="cached">Saved counts</span>')
 const history=data.historySync?'Upload list synced '+time(data.historySync*1000)+' at '+hour(data.historySync*1000)+' IST. ':''
 $('foot').textContent=history+(data.asof?'Latest metrics · '+time(data.asof)+' at '+hour(data.asof)+' IST. ':'Metrics pending. ')+(isOwner?'Checks counts every 30 seconds while open. Instagram views from Windsor may be cached. ':'')+'Platform view counts use different definitions. Totals exclude unavailable metrics. Open a video for source and update times.'
}
$('refresh').onclick=()=>sync(true)
$('range').onchange=render
$('profile').onclick=()=>{if(typeof accounts==='function')accounts()}
$('detail').onclose=()=>{
 openReceipt=null
 $('detail').replaceChildren()
 if(movieUrl)URL.revokeObjectURL(movieUrl)
 movieUrl=null
}
document.addEventListener('click',e=>{
 let btn=e.target.closest('button')
 if(e.target===$('detail')||btn?.id==='close')$('detail').close()
 if(!btn||!data)return
 let {m,platform,r,play}=btn.dataset
 if(m!=null||platform!=null){
   if(m!=null)metric=+m
   if(platform!=null)network=platform
   render()
   const target=document.querySelector(m!=null?'[data-m][aria-pressed=true]':'[data-platform][aria-pressed=true]')
   target?.focus({preventScroll:true})
   if(m!=null)document.querySelector('.switches')?.scrollIntoView({block:'nearest'})
 }
 if(r!=null){
   if(+r<0&&isOwner){
     const story=data.upcoming?.[-Number(r)-1]
     if(story)previewDetails(story)
   }else if(data.rows[r])details(data.rows[r],play)
 }
})
window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0)})
window.addEventListener('resize',graph)
let lastCheck=0
function checkReport(){
 if(!data||document.hidden||($('detail').open&&!openReceipt)||document.activeElement.matches('input,select')||
    $('connections').querySelector('details[open]')||busy)return
 if(Date.now()-lastCheck>=(isOwner?30000:300000))sync({background:true})
}
startLogin()
setInterval(checkReport,5000)
document.addEventListener('visibilitychange',checkReport)
window.addEventListener('focus',checkReport)
