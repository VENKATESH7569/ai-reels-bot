// Optional Google profiles. Public data never depends on a browser-side access check.
let user=null, expire, authPending=false
const prefKey=()=> 'reelscope:'+data.repo+':'+user.sub
function paintUser(){
 const btn=$('profile')
 if(!user){
   btn.innerHTML='<i>'+icon('account')+'</i><span>Sign in<small>Google account</small></span>'+icon('down')
   btn.setAttribute('aria-label','Sign in with Google')
   return
 }
 btn.setAttribute('aria-label','Google account '+user.name)
 btn.innerHTML='<span>'+esc(user.name)+'<small>'+(user.owner?'Channel owner':'Viewer')+'</small></span>'+icon('down')
 if(/^https:\/\/[a-z0-9.-]+\.googleusercontent\.com\//.test(user.picture)){
   const photo=new Image();photo.alt='';photo.referrerPolicy='no-referrer';photo.src=user.picture;btn.prepend(photo)
 }else btn.insertAdjacentHTML('afterbegin','<b>'+esc(user.name[0])+'</b>')
}
function signOut(){
 clearTimeout(expire);user=null
 $('range').value='30';metric=0;active=[true,true];network=search='';sort='new'
 paintUser();$('detail').close();render()
}
function savePrefs(){
 if(user)try{localStorage.setItem(prefKey(),JSON.stringify({range:$('range').value,metric}))}catch{}
}
async function login(result){
 try{
   if(!result.access_token||result.error)throw Error()
   const res=await fetch('https://openidconnect.googleapis.com/v1/userinfo',{headers:{Authorization:'Bearer '+result.access_token},cache:'no-store'})
   if(!res.ok)throw Error()
   const p=await res.json()
   if(!p.sub||!p.email_verified||!p.email)throw Error()
   const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(p.email.toLowerCase()))
   const owner=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')===data.owner
   user={name:p.name||p.email,sub:p.sub,picture:p.picture,owner}
   let prefs={}
   try{prefs=JSON.parse(localStorage.getItem(prefKey())||'{}')}catch{}
   $('range').value=['0','1','7','30'].includes(prefs.range)?prefs.range:'30'
   metric=[0,1,2].includes(prefs.metric)?prefs.metric:0
   clearTimeout(expire);expire=setTimeout(signOut,Math.min(3600,Number(result.expires_in)||3600)*1000)
   paintUser();$('detail').close();render();savePrefs()
 }catch{if($('notice'))$('notice').textContent='Google sign-in did not complete. Please try again.'}
 finally{authPending=false}
}
function accounts(){
 const ready=Boolean(data?.client)
 const note=ready?'Your first sign-in creates a Google-linked profile. Chart preferences stay in this browser.':'Google sign-in needs a Web client ID from the site owner. Public metrics are available now.'
 modal('<div class="info"><h2>'+esc(data?.channel||'ReelScope')+'</h2><p id="notice">'+(user?'Signed in as '+esc(user.name):note)+'</p>'+
 (ready?'<button class="control" id="google">'+(user?'Switch Google account':'Continue with Google')+'</button>':'')+
 (user?' <button class="control" id="logout">Sign out</button>':'')+
 '<p>This site shows public post counts. Sign-in cannot grant publishing access.</p>'+
 (data?.handle?action('https://www.instagram.com/'+encodeURIComponent(data.handle)+'/',logo(1)+' Instagram'):'')+' '+action('https://studio.youtube.com/',logo(0)+' YouTube Studio')+'</div>')
 if($('logout'))$('logout').onclick=signOut
 if($('google'))$('google').onclick=()=>{
   if(authPending)return
   if(!window.google?.accounts?.oauth2){$('notice').textContent='Google is unavailable. Try a regular browser window.';return}
   authPending=true
   google.accounts.oauth2.initTokenClient({client_id:data.client,scope:'openid email profile',include_granted_scopes:false,
    callback:login,error_callback:()=>{authPending=false}}).requestAccessToken({prompt:'select_account'})
 }
}
function setupProfile(){
 if(!data.repo)return
 document.title='ReelScope · '+data.channel
 if(data.client&&!document.getElementById('gis')){
   const script=document.createElement('script');script.id='gis';script.src='https://accounts.google.com/gsi/client';document.head.append(script)
 }
 paintUser();$('profile').onclick=accounts
}
