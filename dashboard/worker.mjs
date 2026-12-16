const utf = new TextEncoder()
const bytes = s => Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(s.length/4)*4,'=')),c=>c.charCodeAt(0))
const decode = s => JSON.parse(new TextDecoder().decode(bytes(s)))
const digest = async s => new Uint8Array(await crypto.subtle.digest('SHA-256',utf.encode(s)))
const hash = async s => Array.from(await digest(s),b=>b.toString(16).padStart(2,'0')).join('')
let jwks, until=0

async function verify(token,client,check,storage) {
  check.stage='format'
  if (!client || token.length>8192) return
  const parts=token.split('.')
  if(parts.length!==3)return
  const [h,p,s]=parts, header=decode(h)
  if(header.alg!=='RS256'||typeof header.kid!=='string')return
  check.stage='certificates'
  if(Date.now()>until){
    try {
      const r=await fetch('https://www.googleapis.com/oauth2/v3/certs',{redirect:'manual'})
      if(!r.ok)throw Error()
      jwks=(await r.json()).keys
      if(!Array.isArray(jwks))throw Error()
    }catch{
      // Only the trusted publisher can supply the bounded Google key cache.
      const cached=await storage.get('google-keys','json')
      if(!cached||cached.expires<=Date.now())return
      jwks=cached.keys
    }
    until=Date.now()+300000
  }
  check.stage='key'
  const key=jwks.find(k=>k.kid===header.kid&&k.kty==='RSA')
  if(!key)return
  check.stage='import'
  const rsa=await crypto.subtle.importKey('jwk',key,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify'])
  check.stage='signature'
  if(!await crypto.subtle.verify('RSASSA-PKCS1-v1_5',rsa,bytes(s),utf.encode(h+'.'+p)))return
  const c=decode(p), now=Date.now()/1000
  check.stage='issuer'
  if(!['https://accounts.google.com','accounts.google.com'].includes(c.iss))return
  check.stage='audience'
  if(c.aud!==client||(c.azp&&c.azp!==client))return
  check.stage='expiry'
  if(!Number.isInteger(c.exp)||c.exp<=now||!Number.isInteger(c.iat)||c.iat>now+60)return
  check.stage='identity'
  if(!c.sub||typeof c.sub!=='string'||!c.email||c.email_verified!==true)return
  return c
}

// Bind each saved connection to the signed Google subject, even if ciphertext is moved.
async function vault(env,id,value,encrypt){
  const key=await crypto.subtle.importKey('raw',await digest(env.VAULT),'AES-GCM',false,['encrypt','decrypt'])
  const iv=encrypt?crypto.getRandomValues(new Uint8Array(12)):bytes(value.iv)
  const params={name:'AES-GCM',iv,additionalData:utf.encode(id)}
  if(encrypt){
    const blob=await crypto.subtle.encrypt(params,key,utf.encode(value))
    return {iv:btoa(String.fromCharCode(...iv)),data:btoa(String.fromCharCode(...new Uint8Array(blob)))}
  }
  return new TextDecoder().decode(await crypto.subtle.decrypt(params,key,bytes(value.data)))
}

async function metrics(platform,key,env){
  const yt=platform==='youtube'
  const counters=yt?['video_view_count','video_like_count','video_comment_count']:['media_views','media_like_count','media_comments_count']
  const fields=yt?'video,video_title,published_at,channel_id,video_length':'media_shortcode,media_caption,date,media_product_type,media_owner_username'
  const query=new URLSearchParams({fields:fields+','+counters.join(','),api_key:key,date_preset:'last_30dT'})
  const res=await fetch('https://connectors.windsor.ai/'+platform+'?'+query,{redirect:'manual',cache:'no-store'})
  if(!res.ok)throw Error()
  const {data}=await res.json()
  if(!Array.isArray(data))throw Error()
  const rows=new Map(), now=new Date().toISOString()
  for(const v of data){
    const code=yt?v.video:v.media_shortcode, owner=yt?v.channel_id:v.media_owner_username
    if(!owner||String(owner).toLowerCase()===env[yt?'YT':'IG'].toLowerCase())continue
    if(!code||!/^[\w-]{4,32}$/.test(code)||(!yt&&!/^reels?$/i.test(v.media_product_type))||(yt&&Number(v.video_length)>180))continue
    const dt=Date.parse(yt?v.published_at:v.date)
    if(!Number.isFinite(dt))continue
    const title=String((yt?v.video_title:v.media_caption)||code).slice(0,180)
    const r={topic:title,title,date:new Date(dt).toISOString(),platforms:[platform],[yt?'yt':'ig']:code,sources:{},updated:{}}
    r[platform]=counters.map((k,i)=>{
      if(v[k]==null||!Number.isFinite(+v[k]))return null
      r.sources[platform+i]='Windsor.ai'
      r.updated[platform+i]=now
      return +v[k]
    })
    rows.set(code,r)
  }
  return [...rows.values()]
}

// Run only for the authenticated owner. Refresh known posts, never arbitrary IDs.
async function source(url,headers={}){
  const controller=new AbortController()
  const timer=setTimeout(()=>controller.abort(),8500)
  try{
    const response=await fetch(url,{headers,redirect:'manual',cache:'no-store',signal:controller.signal})
    if(!response.ok)throw Error()
    return await response.json()
  }finally{clearTimeout(timer)}
}
function applyCounts(row,p,values,label,stamp){
  row[p]??=[null,null,null]
  row.updated??={}
  row.sources??={}
  values.forEach((v,i)=>{
    if(v==null||v===''||!Number.isSafeInteger(+v)||+v<0)return
    row[p][i]=+v
    row.updated[p+i]=stamp
    row.sources[p+i]=label
  })
}
async function refreshVideoCounts(report,env,stamp){
  const ids=new Map(report.rows.filter(r=>r.yt&&r.platforms.includes('youtube')).map(r=>[r.yt,r]))
  const recent=[...ids.keys()].slice(-150)
  for(let i=0;i<recent.length;i+=50){
    const params=new URLSearchParams({part:'snippet,statistics,status',fields:'items(id,snippet/channelId,status/privacyStatus,statistics)',id:recent.slice(i,i+50).join(',')})
    const url='https://www.googleapis.com/youtube/v3/videos?'+params+'&key='+encodeURIComponent(env.VIDEO_KEY)
    for(const item of (await source(url)).items||[]){
      if(!ids.has(item.id)||item.snippet?.channelId!==env.YT||item.status?.privacyStatus!=='public')continue
      const s=item.statistics||{}
      applyCounts(ids.get(item.id),'youtube',[s.viewCount,s.likeCount,s.commentCount],'YouTube',stamp)
    }
  }
}
async function refreshReelCounts(report,env,stamp){
  if(!env.REEL_KEY)return
  const codes=new Map(report.rows.filter(r=>r.ig&&r.platforms.includes('instagram')).map(r=>[r.ig,r]))
  if(!codes.size)return
  const params=new URLSearchParams({api_key:env.REEL_KEY,date_preset:'last_30dT',
    fields:'media_shortcode,media_views,media_like_count,media_comments_count'})
  for(const item of (await source('https://connectors.windsor.ai/instagram?'+params)).data||[]){
    const r=codes.get(item.media_shortcode)
    if(!r)continue
    const values=[item.media_views,item.media_like_count,item.media_comments_count]
    applyCounts(r,'instagram',values.map((v,i)=>{
      if(r.sources?.['instagram'+i]==='Instagram')return null
      if(i===0&&r.instagram?.[0]!=null&&+v<r.instagram[0])return null
      return v
    }),'Windsor.ai',stamp)
  }
}
// One expanded request per refresh. Never let the browser choose an account.
async function directInsights(report,env,stamp){
  const direct=!!env.IG_DIRECT_TOKEN
  if(!direct&&(!env.META_TOKEN||!/^\d+$/.test(env.META_USER)))return
  const base=direct?'https://graph.instagram.com/v24.0/me':'https://graph.facebook.com/v24.0/'+env.META_USER
  const headers={Authorization:'Bearer '+(direct?env.IG_DIRECT_TOKEN:env.META_TOKEN)}
  const fields='id,shortcode,like_count,comments_count,media_product_type'
  const url=base+'/media?limit=50&fields='+fields
  let result
  try{
    result=await source(url+encodeURIComponent(',insights.metric(views){name,values}'),headers)
  }catch{
    result=await source(url,headers)
  }
  const codes=new Map(report.rows.filter(r=>r.ig&&r.platforms.includes('instagram')).map(r=>[r.ig,r]))
  const media=new Map(report.rows.filter(r=>r.igMediaId&&r.platforms.includes('instagram')).map(r=>[r.igMediaId,r]))
  for(const item of result.data||[]){
    const row=media.get(item.id)||codes.get(item.shortcode)
    if(!row||item.media_product_type!=='REELS')continue
    if(row.igMediaId&&item.id&&row.igMediaId!==item.id)continue
    if(row.ig&&item.shortcode&&row.ig!==item.shortcode)continue
    if(!row.ig&&/^[\w-]+$/.test(item.shortcode||''))row.ig=item.shortcode
    const views=item.insights?.data?.find(v=>v.name==='views')?.values?.[0]?.value
    applyCounts(row,'instagram',[views,item.like_count,item.comments_count],'Instagram',stamp)
  }
}
let recentReport
async function currentReport(env,manual){
  const report=await env.REPORTS.get('report','json')
  if(!report||(!env.VIDEO_KEY&&!env.REEL_KEY&&!env.META_TOKEN&&!env.IG_DIRECT_TOKEN))return report
  if(recentReport?.historySync===report.sync&&Date.now()-recentReport.sync*1000<(manual?5000:29000))return recentReport
  const stamp=new Date().toISOString()
  const sources=[refreshReelCounts(report,env,stamp),directInsights(report,env,stamp)]
  if(env.VIDEO_KEY)sources.push(refreshVideoCounts(report,env,stamp))
  await Promise.allSettled(sources)
  // A transient source error should never revert a fresher measurement.
  if(recentReport?.historySync===report.sync){
    for(const [i,r] of report.rows.entries()){
      const old=recentReport.rows[i]
      for(const p of r.platforms)for(const j of [0,1,2]){
        const key=p+j
        if(old?.updated?.[key]&&(!r.updated?.[key]||old.updated[key]>r.updated[key])){
          applyCounts(r,p,Array(j).fill(null).concat(old[p][j]),old.sources[key],old.updated[key])
        }
      }
    }
  }
  report.coverage={}
  for(const p of ['youtube','instagram']){
    const posts=report.rows.filter(r=>r.platforms.includes(p))
    report.coverage[p]=[0,1].map(i=>posts.filter(r=>r.updated?.[p+i]===stamp).length)
    report.coverage[p].push(posts.length)
  }
  report.historySync=report.sync
  report.sync=Date.now()/1000
  if(Object.values(report.coverage).some(([views,likes])=>views||likes))report.asof=stamp
  recentReport=report
  return report
}

export default {async fetch(req,env){
  const origin=req.headers.get('Origin'), path=new URL(req.url).pathname
  const headers={'Cache-Control':'private, no-store','Vary':'Origin','X-Content-Type-Options':'nosniff'}
  const send=(body,status=200)=>Response.json(body,{headers,status})
  const denied=()=>send({error:'Unauthorized'},401)
  try{
    const token=/^Bearer (.+)$/.exec(req.headers.get('Authorization')||'')?.[1]||''
    if(path==='/report'){
      if(origin||!env.PUBLISH||!token||await hash(token)!==await hash(env.PUBLISH))return denied()
      if(req.method==='POST'){
        const report=await currentReport(env,true)
        return send({coverage:report?.coverage||{},checked:report?.sync})
      }
      if(req.method==='GET')return send(await env.REPORTS.get('report','json')||{})
      if(req.method!=='PUT')return denied()
      const report=await req.json()
      if(!Array.isArray(report.rows)||!report.repo)return send({},400)
      if(Array.isArray(report.googleKeys)){
        await env.REPORTS.put('google-keys',JSON.stringify({keys:report.googleKeys,expires:Date.now()+14400000}),{expirationTtl:14400})
        delete report.googleKeys
      }
      await env.REPORTS.put('report',JSON.stringify(report))
      return send({ok:true})
    }
    if(!origin||origin!==env.ORIGIN||path!=='/me')return denied()
    headers['Access-Control-Allow-Origin']=origin
    headers['Access-Control-Allow-Headers']='Authorization, Content-Type'
    headers['Access-Control-Allow-Methods']='POST, OPTIONS'
    if(req.method==='OPTIONS')return new Response(null,{headers,status:204})
    if(req.method!=='POST')return denied()
    const check={}
    const c=await verify(token,env.CLIENT,check,env.REPORTS).catch(()=>null)
    if(!c)return send({stage:check.stage},401)
    const user={name:c.name||c.email,email:c.email,picture:c.picture,exp:c.exp}
    if(await hash(c.email.toLowerCase())===env.OWNER_HASH){
      const report=await currentReport(env,(await req.json()).refresh===true)
      return report?send({user,role:'owner',report}):send({error:'Report pending'},503)
    }
    const id='member:'+await hash(c.sub)
    const {action,key,platform}=await req.json()
    const platforms=['instagram','youtube']
    if(action==='disconnect'){
      await env.REPORTS.delete(id)
      return send({ok:true})
    }
    const saved=await env.REPORTS.get(id,'json')||{}
    const connected=[],failed=[],rows=[]
    if(action==='connect'){
      if(!platforms.includes(platform)||typeof key!=='string'||!env.VAULT||!/^[A-Za-z0-9_.-]{12,256}$/.test(key))return send({},400)
      const result=await metrics(platform,key,env).catch(()=>null)
      if(!result?.length)return send({},422)
      rows.push(...result)
      saved[platform]=await vault(env,id+platform,key,true)
      await env.REPORTS.put(id,JSON.stringify(saved))
    }
    for(const p of platforms){
      if(!saved[p])continue
      connected.push(p)
      if(action==='connect'&&p===platform)continue
      try{rows.push(...await metrics(p,await vault(env,id+p,saved[p],false),env))}
      catch{failed.push(p)}
    }
    return send({role:'member',user,connected,failed,report:{rows,channel:'My uploads',online:true,sync:Date.now()/1000,asof:rows.length?new Date().toISOString():null}})
  }catch{return send({error:'Unavailable'},503)}
}}
