// Data is read exclusively from the current authenticated report.
const lens={platform:'instagram',slot:'',length:'',video:'',rank:'views'}
const numeric=v=>typeof v==='number' && Number.isFinite(v)
const present=(list,field)=>list.map(d=>d[field]).filter(numeric)
const totalOf=(list,field)=>{const a=present(list,field);return a.length?a.reduce((x,y)=>x+y,0):null}
const meanOf=(list,field)=>{const a=present(list,field);return a.length?totalOf(list,field)/a.length:null}
const pct=x=>numeric(x)?x.toFixed(1)+'%':'—'
const elapsed=x=>numeric(x)?Math.floor(x/60)+':'+String(Math.floor(x%60)).padStart(2,'0'):'—'
const watch=x=>!numeric(x)?'—':x>=3600?(x/3600).toFixed(1)+' h':x>=60?(x/60).toFixed(1)+' min':Math.round(x)+' s'
function insightRows(list){
 const ig=lens.platform==='instagram'
 return list.filter(r=>r.platforms.includes(lens.platform)).map(r=>{
  const [views,likes,comments]=r[lens.platform]||[]
  const stats=(ig?r.igStats:r.ytStats)||{}
  const length=typeof r.length==='string'&&/^\d+:\d+$/.test(r.length)?r.length.split(':').reduce((x,y)=>60*x+Number(y),0):null
  const shares=stats.shares??(ig?r.shares:null), saves=ig?(stats.saves??r.saves):null
  const engagement=views>0&&numeric(likes)&&numeric(comments)?100*(likes+comments)/views:null
  return {...stats,r,id:r.yt||r.igMediaId||r.ig||r.date,length,views,likes,comments,shares,saves,engagement}
 }).filter(d=>(!lens.slot||d.r.slot?.endsWith('-'+lens.slot))&&(!lens.length||(d.length>0&&(lens.length==='short'?d.length<=60:d.length>60))))
 .sort((a,b)=>new Date(b.r.date)-new Date(a.r.date))
}
function dropPoint(curve){
 let best=null
 for(let i=1;i<curve.length;i++){
  const [x,y]=curve[i], [prev,z]=curve[i-1], fall=z-y
  if(fall>0&&x>prev&&x-prev<.051&&(!best||fall>best.fall))best={prev,x,fall}
 }
 return best
}
function playback(d){
 const curve=d?.curve||[],toTime=x=>d?.length?elapsed(x*d.length):Math.round(100*x)+'%'
 const drop=dropPoint(curve)
 if(curve.length<5)return '<p class="noReport">'+(data.audience?.youtubeStatus==='permission'?'YouTube needs read-only Analytics access for watch time and retention.':'YouTube has not supplied a retention curve for this selection.')+'</p>'
 const mx=Math.max(1,...curve.map(p=>p[1]))
 const pts=curve.map(([x,y])=>[x*500,142-136*y/mx])
 const line=pts.map(([x,y])=>x+','+y).join(' ')
 return '<div class="retention"><svg viewBox="0 0 500 150" role="img" aria-label="Retention from start to finish"><path d="M0 6H500 M0 74H500 M0 142H500" stroke="#454658" stroke-dasharray="4 5"/><polyline fill="none" stroke="#b699ff" stroke-width="3" points="'+line+'"/><circle id="cursor" r="5" fill="#53e2c6" cx="'+pts[0][0]+'" cy="'+pts[0][1]+'"/></svg><input type="range" aria-label="Inspect video retention" id="seekInsight" value="0" max="'+(curve.length-1)+'"><output id="point">'+toTime(curve[0][0])+' · '+pct(100*curve[0][1])+' retained</output></div>'+
 (drop?'<p>Steepest observed drop <b>'+toTime(drop.prev)+' – '+toTime(drop.x)+'</b> · '+(100*drop.fall).toFixed(1)+' percentage points</p>':'')+
 '<small>Retention includes replays. A drop can reflect exits or skips.</small>'
}
function agePanel(ig){
 const profile=data.audience?.[lens.platform], buckets=Object.entries(profile?.ages||{})
 return '<section class="card reportPane"><h2>Age distribution</h2><small>'+esc(profile?.label||'Channel audience')+' · Independent of upload filters</small>'+
 (buckets.length?'<div class="ageList">'+buckets.map(([band,n])=>'<div><span>'+esc(band)+'</span><meter min="0" max="100" value="'+Number(n)+'"></meter><strong>'+pct(n)+'</strong></div>').join('')+'</div><small>Reported '+time(profile.at)+'</small>':
 '<p class="noReport">'+(ig?'Instagram has not returned age groups. Audience size and privacy limits can restrict this report.':data.audience?.youtubeStatus==='permission'?'Connect YouTube Analytics to read age groups.':'No YouTube age breakdown is available yet.')+'</p>')+'</section>'
}
function selector(id,label,options,value){
 return '<label>'+label+'<select id="'+id+'">'+options.map(([key,name])=>'<option value="'+esc(key)+'" '+(key===value?'selected':'')+'>'+esc(name)+'</option>').join('')+'</select></label>'
}
function insights(list){
 const ig=lens.platform==='instagram', all=insightRows(list)
 if(!all.some(d=>d.id===lens.video))lens.video=''
 const selected=all.filter(d=>!lens.video||d.id===lens.video)
 const active=selected.find(d=>ig?numeric(d.skip):d.curve?.length)||selected[0]
 const views=totalOf(selected,'views'), engagement=meanOf(selected,'engagement')
 const avg=meanOf(selected,'avg'), avgSkip=meanOf(selected,'skip')
 const metrics=[['Watch time',watch(totalOf(selected,'seconds')),present(selected,'seconds').length+' uploads reporting'],
 ['Avg. view duration',watch(avg),'Mean of video averages'],
 [ig?'Skipped in 3s':'Avg. viewed',pct(ig?avgSkip:meanOf(selected,'percent')),'Mean across reporting videos'],
 ['Interaction rate',pct(engagement),'Likes + comments per view'],
 [ig?'Saves':'Subscribers gained',fmt(totalOf(selected,ig?'saves':'subs')),fmt(totalOf(selected,'shares'))+' shares']]
 const controls='<div class="insFilters">'+selector('insPlatform','Platform',[['instagram','Instagram'],['youtube','YouTube']],lens.platform)+selector('insSlot','Publishing slot',[['','All slots'],['morning','Morning'],['evening','Evening']],lens.slot)+selector('insLength','Duration',[['','Any length'],['short','Up to 60 sec'],['long','Over 60 sec']],lens.length)+selector('insVideo','Video',[['','All videos'],...all.map(d=>[d.id,d.r.topic])],lens.video)+'<button id="insReset" class="control">Reset</button></div>'
 const stat='<div class="insKpis">'+metrics.map(([title,value,note])=>'<article class="card"><small>'+title+'</small><strong>'+value+'</strong><small>'+note+'</small></article>').join('')+'</div>'
 const detail=ig?(numeric(avgSkip)?'<div class="skipNumbers"><div><strong>'+pct(100-avgSkip)+'</strong> stayed past 3s</div><div><strong>'+pct(avgSkip)+'</strong> skipped</div></div><div class="splitBar"><i style="width:'+(100-avgSkip)+'%"></i></div><p>Instagram reports the opening three seconds. Exact exit timestamps are unavailable.</p>':'<p class="noReport">No three-second skip data for this selection.</p>'):playback(active)
 const by=[...selected].sort((a,b)=>(b[lens.rank]??-1)-(a[lens.rank]??-1))
 const ranks=[['views','Views'],['seconds','Watch time'],['avg','Avg. duration'],['engagement','Interactions'],[ig?'skip':'percent',ig?'Skip rate':'Avg. viewed']]
 const ranking='<div class="insHead"><h2>Compare uploads</h2>'+selector('insRank','Sort by',ranks,lens.rank)+'</div><div class="card insTable"><div><span>Video</span><span>Views</span><span>Watch time</span><span>Avg. view</span><span>'+(ig?'3s skip':'Viewed')+'</span><span>'+(ig?'Reach':'Subs')+'</span></div>'+by.map(d=>'<button data-ins="'+esc(d.id)+'"><span>'+esc(d.r.topic)+'<small>'+time(d.r.date)+' · '+esc(d.r.length||'Duration pending')+'</small></span><span>'+fmt(d.views)+'</span><span>'+watch(d.seconds)+'</span><span>'+watch(d.avg)+'</span><span>'+pct(ig?d.skip:d.percent)+'</span><span>'+fmt(ig?d.reach:d.subs)+'</span></button>').join('')+'</div>'
 const updated=selected.map(d=>d.at).filter(Boolean).sort().at(-1)
 return '<div class="insights">'+controls+(selected.length?'<p class="insMeta">'+selected.length+' uploads · '+fmt(views)+' views · Filtered by publication date'+(updated?' · Watch metrics last received '+time(updated)+' at '+hour(updated)+' IST':'')+'</p>'+stat:'<p class="card empty">No matching uploads. Change a filter or reset.</p>')+
 '<div class="insPanels"><section class="card reportPane"><h2>'+(ig?'Opening retention':'Audience retention')+'</h2><small>'+esc(ig?(lens.video?active?.r.topic:'Mean across videos reporting skips'):active?.r.topic||'Choose a video')+'</small>'+detail+
 (lens.video?'<button class="control" data-r="'+data.rows.indexOf(active.r)+'">Open video details</button>':'')+'</section>'+agePanel(ig)+'</div>'+(selected.length?ranking:'')+'<p class="insMeta">Unavailable values appear as a dash. Select a row to inspect that video.</p></div>'
}
function bindInsights(){
 for(const [id,key] of Object.entries({insPlatform:'platform',insVideo:'video',insLength:'length',insSlot:'slot',insRank:'rank'})){
  if($(id))$(id).onchange=()=>{lens[key]=$(id).value;if(!['video','rank'].includes(key))lens.video='';if(key==='platform')lens.rank='views';render();$(id)?.focus({preventScroll:true})}
 }
 $('insReset').onclick=()=>{Object.assign(lens,{slot:'',video:'',length:'',rank:'views'});$('range').value='30';render()}
 document.querySelectorAll('[data-ins]').forEach(b=>b.onclick=()=>{lens.video=b.dataset.ins;render();$('insVideo').focus()})
 if($('seekInsight')){
  const d=insightRows(rows).find(x=>(!lens.video||x.id===lens.video)&&x.curve?.length)
  $('seekInsight').oninput=e=>{
    const [x,y]=d.curve[+e.target.value]
    $('point').textContent=(d.length?elapsed(x*d.length):pct(100*x))+' · '+pct(y*100)+' retained'
    $('cursor').setAttribute('cx',x*500)
    $('cursor').setAttribute('cy',142-136*y/Math.max(1,...d.curve.map(p=>p[1])))
  }
 }
}
