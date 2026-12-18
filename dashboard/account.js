let credential='', user, isOwner=false, timer, busy=false
// Keep a short-lived, tab-scoped credential. Never cache the report or Windsor keys.
const sessionKey='reelscope:'+config.client+':session'
let sessionID=crypto.randomUUID()
const exits=typeof BroadcastChannel==='function'?new BroadcastChannel(sessionKey):null
function forget(){
  try{sessionStorage.removeItem(sessionKey)}catch{}
}
function remember(){
  if(!user||!credential)return
  try{
    sessionStorage.setItem(sessionKey,JSON.stringify({credential,sessionID,exp:user.exp,network,metric,range:$('range').value}))
  }catch{} // Storage may be disabled. The in-memory login still works.
}
function restore(){
  try{
    const saved=JSON.parse(sessionStorage.getItem(sessionKey))
    if(!saved||typeof saved.credential!=='string'||!Number.isFinite(saved.exp)||saved.exp*1000<=Date.now()){
      forget()
      return false
    }
    credential=saved.credential
    if(typeof saved.sessionID==='string')sessionID=saved.sessionID
    if(platforms.includes(saved.network))network=saved.network
    if([0,1,2].includes(saved.metric))metric=saved.metric
    if(['0','1','7','30','90'].includes(saved.range))$('range').value=saved.range
    return true
  }catch{forget();return false}
}
function startLogin(){
  if(restore())sync()

  const js=document.createElement('script')
  js.src='https://accounts.google.com/gsi/client'
  js.onerror=()=>{ if(!credential)$('notice').textContent='Google sign-in unavailable. Reload to retry.' }
  js.onload=()=>{
    google.accounts.id.initialize({client_id:config.client,auto_select:false,callback:result=>{
      if(busy||data)return
      sessionID=crypto.randomUUID()
      credential=result.credential
      sync()
    }})
    if(!credential&&$('notice').textContent.includes('Loading Google'))$('notice').textContent=''
    google.accounts.id.renderButton($('google'),{theme:'filled_black',size:'large',shape:'pill'})
  }
  document.head.append(js)
}
function lock(){
  clearTimeout(timer)
  clearPreviews()
  credential=''
  user=data=null
  rows=[]
  document.body.className='locked'
  $('detail').close()
  $('sources').hidden=true
  for(const id of ['detail','body','connections','status','profile','foot','sources'])$(id).replaceChildren()
}
function logout(announce=true){
  if(announce&&user)exits?.postMessage(sessionID)
  forget()
  lock()
  window.google?.accounts.id.disableAutoSelect()
  location.replace(location.pathname+'?signedout='+Date.now())
}
if(exits)exits.onmessage=e=>{if(e.data===sessionID)logout(false)}
window.addEventListener('pagehide',lock)
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
document.addEventListener('visibilitychange',()=>{if(user&&Date.now()>=user.exp*1000)logout()})

function accounts(){
  modal('<section class="identity"><h2>'+esc(user.name)+'</h2><p>'+esc(user.email)+'</p><button class="control" id="out">Sign out</button></section>')
  $('out').onclick=()=>logout()
}
function connections({connected,failed}){
  const el=$('connections')
  el.hidden=isOwner
  if(isOwner)return
  el.innerHTML='<h2>'+(connected.length?'Connected channels':'Connect your first channel')+'</h2>'+
    '<p>'+(connected.length?connected.map(esc).join(' · ')+' · Last 30 days':'Only channels you authorize will appear here.')+'</p>'+
    (failed.length?'<p>Refresh unavailable for '+failed.map(esc).join(', ')+'. Reconnect or try again later.</p>':'')+
    '<details '+(!connected.length?'open':'')+'><summary>Manage connections</summary>'+
    '<p>Authorize your own <a href="https://onboard.windsor.ai?datasource=instagram" target="_blank" rel="noopener">Instagram</a> or <a href="https://onboard.windsor.ai?datasource=youtube" target="_blank" rel="noopener">YouTube</a> in Windsor. Select one source, then enter your personal Windsor API key. Use a dedicated read-only key where available.</p>'+
    '<p>ReelScope saves this key encrypted for your Google account to refresh metrics. Windsor plan limits apply.</p>'+
    '<form id="connect"><select class="control" aria-label="Platform"><option value="instagram">Instagram</option><option value="youtube">YouTube</option></select><input class="control" type="password" required autocomplete="off" aria-label="Windsor API key" placeholder="Windsor API key"><button class="control">Connect</button></form>'+
    (connected.length?'<button class="control" id="disconnect">Remove saved connections</button>':'')+'</details>'
  $('connect').onsubmit=e=>{
    e.preventDefault()
    const [platform,key]=e.target.elements
    sync({action:'connect',platform:platform.value,key:key.value.trim()})
    key.value=''
  }
  if($('disconnect'))$('disconnect').onclick=async()=>{
    if(confirm('Remove your saved Windsor keys for both channels?'))await sync({action:'disconnect'})
  }
}
function reconcileInstagram(row){
  if(!row.igSnapshot||!row.instagram)return
  for(const i of [0,1,2]){
    const k='instagram'+i, snap=row.igSnapshot[k]
    if(!snap||row.sources?.[k]!=='Windsor.ai')continue
    // The rolling feed can be older than the publication-day report.
    if(row.instagram[i]==null||row.instagram[i]===snap.value||(i===0&&row.instagram[i]<snap.value)){
      row.instagram[i]=snap.value
      row.updated[k]=snap.at
    }
  }
}
async function sync(payload={}){
  if(!credential||busy)return
  busy=true
  $('refresh').disabled=true
  lastCheck=Date.now()
  if(!payload.background)$('notice').textContent=$('status').textContent='Checking your workspace…'
  const current=credential
  try{
    const res=await fetch(config.api+'/me',{method:'POST',cache:'no-store',redirect:'error',credentials:'omit',
      headers:{Authorization:'Bearer '+current,'Content-Type':'application/json'},body:JSON.stringify(payload===true?{refresh:true}:payload)})
    if(credential!==current)return
    if(res.status===401){
      forget()
      lock()
      metric=0
      network=''
      $('range').value='30'
      $('notice').textContent='Your session ended. Sign in again to continue.'
      return
    }
    if(!res.ok)throw Error('Connection failed')
    const result=await res.json()
    if(credential!==current)return
    if(payload.action==='disconnect'){logout();return}
    if(!(result.user.exp*1000>Date.now())){logout();return}
    user=result.user
    clearTimeout(timer)
    timer=setTimeout(logout,Math.max(0,user.exp*1000-Date.now()))
    isOwner=result.role==='owner'
    if(payload.background&&data&&data.sync===result.report.sync&&!$('status').dataset.error)return
    delete $('status').dataset.error
    const previous=data
    data=result.report
    if(isOwner)data.rows.forEach(reconcileInstagram)
    if(previous&&data.coverage){
      const prior=new Map()
      for(const r of previous.rows)for(const p of r.platforms){
        const code=p==='instagram'?r.ig:r.yt
        if(code)prior.set(p+code,r)
      }
      for(const r of data.rows)for(const p of r.platforms){
        const old=prior.get(p+(p==='instagram'?r.ig:r.yt))
        for(const i of [0,1,2]){
          const key=p+i
          const olderViews=key==='instagram0'&&r.sources?.[key]==='Windsor.ai'&&old?.instagram?.[0]>=r.instagram?.[0]
          if(old?.updated?.[key]&&((olderViews&&old.instagram[0]>r.instagram[0])||!r.updated?.[key]||Date.parse(old.updated[key])>Date.parse(r.updated[key]))){
            r[p]??=[null,null,null]
            r.updated??={}
            r.sources??={}
            r[p][i]=old[p][i]
            r.updated[key]=old.updated[key]
            r.sources[key]=old.sources[key]
          }
        }
      }
    }
    data.rows.sort((a,b)=>new Date(b.date)-new Date(a.date)).forEach((r,i)=>r.id=i)
    data.upcoming=isOwner?(data.upcoming||(data.prepared?[data.prepared]:[])):[]
    data.upcoming.forEach((r,i)=>r.id=-1-i)
    document.querySelector('a[href="#schedule"]').hidden=!isOwner
    $('profile').innerHTML='<span>'+esc(user.name)+'</span>'
    if(user.picture&&/^https:\/\/lh[0-9]+\.googleusercontent\.com\//.test(user.picture)){
      const pic=new Image(32,32)
      pic.alt=''
      pic.referrerPolicy='no-referrer'
      pic.src=user.picture
      $('profile').prepend(pic)
    }
    connections(result)
    document.body.className=''
    render()
  }catch{
    if(current!==credential)return
    $('status').dataset.error='true'
    $('notice').textContent=$('status').textContent=payload.action==='connect'?
      'No eligible uploads found. Check your key, selected accounts and last 30 days of uploads.':'Unable to refresh. Please retry.'
  }finally{busy=false;$('refresh').disabled=false}
}
