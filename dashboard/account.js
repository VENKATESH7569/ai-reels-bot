// The Google credential stays in this page's memory only.
let credential='', user, isOwner=false, timer, busy=false
function startLogin(){
  const js=document.createElement('script')
  js.src='https://accounts.google.com/gsi/client'
  js.onerror=()=>{ $('notice').textContent='Google sign-in unavailable. Reload to retry.' }
  js.onload=()=>{
    google.accounts.id.initialize({client_id:config.client,auto_select:false,callback:result=>{
      if(busy||data)return
      credential=result.credential
      sync()
    }})
    $('notice').textContent=''
    google.accounts.id.renderButton($('google'),{theme:'filled_black',size:'large',shape:'pill'})
  }
  document.head.append(js)
}
function lock(){
  clearTimeout(timer)
  credential=''
  user=data=null
  rows=[]
  document.body.className='locked'
  $('detail').close()
  for(const id of ['detail','body','connections','status','profile','foot'])$(id).replaceChildren()
}
function logout(){
  lock()
  window.google?.accounts.id.disableAutoSelect()
  location.replace(location.pathname+'?signedout='+Date.now())
}
window.addEventListener('pagehide',lock)
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
document.addEventListener('visibilitychange',()=>{if(user&&Date.now()>=user.exp*1000)logout()})

function accounts(){
  modal('<section class="identity"><h2>'+esc(user.name)+'</h2><p>'+esc(user.email)+'</p><button class="control" id="out">Sign out</button></section>')
  $('out').onclick=logout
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
async function sync(payload={}){
  if(!credential||busy)return
  busy=true
  $('refresh').disabled=true
  $('notice').textContent=$('status').textContent='Checking your workspace…'
  const current=credential
  try{
    const res=await fetch(config.api+'/me',{method:'POST',cache:'no-store',redirect:'error',credentials:'omit',
      headers:{Authorization:'Bearer '+current,'Content-Type':'application/json'},body:JSON.stringify(payload===true?{}:payload)})
    if(res.status===401){lock();$('notice').textContent='Sign in again to continue. Check '+((await res.json()).stage||'origin');return}
    if(!res.ok)throw Error('Connection failed')
    const result=await res.json()
    if(credential!==current)return
    if(payload.action==='disconnect'){logout();return}
    user=result.user
    clearTimeout(timer)
    timer=setTimeout(logout,Math.max(0,user.exp*1000-Date.now()))
    isOwner=result.role==='owner'
    data=result.report
    data.rows.sort((a,b)=>new Date(b.date)-new Date(a.date)).forEach((r,i)=>r.id=i)
    if(data.prepared)data.prepared.id=-1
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
    $('notice').textContent=$('status').textContent=payload.action==='connect'?
      'No eligible uploads found. Check your key, selected accounts and last 30 days of uploads.':'Unable to refresh. Please retry.'
  }finally{busy=false;$('refresh').disabled=false}
}