import {test} from 'node:test'
import assert from 'node:assert/strict'
import {generateKeyPairSync,sign,createHash} from 'node:crypto'
import worker from './worker.mjs'

const {privateKey,publicKey}=generateKeyPairSync('rsa',{modulusLength:2048})
const encode=v=>Buffer.from(JSON.stringify(v)).toString('base64url')
const now=Math.floor(Date.now()/1000)
const owner='creator@example.com'
function jwt(overrides={}){
  const message=encode({alg:'RS256',kid:'test'})+'.'+encode({iss:'accounts.google.com',
    sub:'1',email:owner,email_verified:true,aud:'example',iat:now,exp:now+3600,...overrides})
  return message+'.'+sign('RSA-SHA256',Buffer.from(message),privateKey).toString('base64url')
}
const db=new Map([['report',JSON.stringify({rows:[{topic:'owner only'}]})]])
const env={CLIENT:'example',ORIGIN:'https://example.org',PUBLISH:'test',VAULT:'test-only',IG:'private',YT:'owner',
  OWNER_HASH:createHash('sha256').update(owner).digest('hex'),
  REPORTS:{get:k=>JSON.parse(db.get(k)||'null'),put:(k,v)=>db.set(k,v),delete:k=>db.delete(k)}}
globalThis.fetch=async url=>{
  if(url==='https://www.googleapis.com/oauth2/v3/certs')return Response.json({keys:[{kid:'test',...publicKey.export({format:'jwk'})}]})
  assert.equal(new URL(url).hostname,'connectors.windsor.ai')
  return Response.json({data:[{media_product_type:'REELS',media_owner_username:'guest',media_shortcode:'abcd1234',date:'2026-12-12',media_views:22}]})
}
const call=(token,body={},path='/me',origin=env.ORIGIN)=>worker.fetch(new Request('https://api.example.org'+path,
  {method:'POST',headers:{Authorization:'Bearer '+token,Origin:origin},body:JSON.stringify(body)}),env)
test('reject invalid, stale, unverified, wrong issuer or audience, and browser publish attempts',async()=>{
  for(const t of ['',jwt()+'fake',jwt({exp:now-10}),jwt({email_verified:false}),jwt({iss:'other'}),jwt({aud:'other'}),'test'])
    assert.equal((await call(t)).status,401)
  assert.equal((await call(jwt(),{},'/report')).status,401)
  assert.equal((await call(jwt(),{},'/me','https://wrong.example')).status,401)
})
test('only verified owner receives private report',async()=>{
  const result=await call(jwt())
  assert.match(result.headers.get('Cache-Control'),/no-store/)
  assert.equal((await result.json()).report.rows[0].topic,'owner only')
})
test('two members cannot choose each other or owner by request parameters',async()=>{
  const a=jwt({email:'a@example.com',sub:'2'}),b=jwt({email:'b@example.com',sub:'3'})
  const key='dummy-test-value'
  const read=async(token,body)=> (await call(token,body)).json()
  assert.equal((await read(a,{action:'connect',platform:'instagram',key})).report.rows.length,1)
  assert.ok(!JSON.stringify([...db.values()]).includes(key))
  const result=await read(b,{role:'owner',email:owner,sub:'2'})
  assert.equal(result.role,'member')
  assert.deepEqual(result.report.rows,[])
  assert.deepEqual(result.connected,[])
  assert.equal((await read(a)).report.rows[0].instagram[0],22)
  await read(a,{action:'disconnect'})
  assert.deepEqual((await read(a)).report.rows,[])
})

test('owner reads known posts directly and failed sources keep saved counts',async t=>{
  const previous=globalThis.fetch
  const saved=db.get('report')
  t.after(()=>{globalThis.fetch=previous;db.set('report',saved)})
  let hits=0
  globalThis.fetch=async url=>{
    hits++
    const host=new URL(url).hostname
    if(host==='www.googleapis.com')return Response.json({items:[{id:'videoID',snippet:{channelId:'owner'},status:{privacyStatus:'public'},statistics:{viewCount:'20',likeCount:'0'}}]})
    if(host==='graph.facebook.com')return Response.json({data:[{shortcode:'code',media_product_type:'REELS',like_count:8}]})
    if(host==='connectors.windsor.ai')return Response.json({data:[{media_shortcode:'code',media_views:41,media_like_count:4}]})
    throw Error('unexpected source')
  }
  const config={...env,VIDEO_KEY:'test',REEL_KEY:'test',META_USER:'123',META_TOKEN:'test'}
  const request=async token=> (await worker.fetch(new Request('https://api.example.org/me',{
    method:'POST',headers:{Authorization:'Bearer '+token,Origin:env.ORIGIN},body:'{"refresh":true}'}),config)).json()
  const record={sync:1,rows:[{yt:'videoID',ig:'code',platforms:['youtube','instagram'],youtube:[1,1,null],instagram:[3,2,null]}]}
  db.set('report',JSON.stringify(record))
  await request(jwt({email:'other@example.com',sub:'22'}))
  assert.equal(hits,0)
  const {report}=await request(jwt())
  assert.deepEqual(report.rows[0].youtube,[20,0,null])
  assert.deepEqual(report.rows[0].instagram,[41,8,null])
  assert.deepEqual(report.coverage.instagram,[1,1,1])
  assert.equal(report.historySync,1)
  globalThis.fetch=async()=>new Response('failed',{status:503})
  record.sync=2
  db.set('report',JSON.stringify(record))
  const fallback=(await request(jwt())).report
  assert.deepEqual(fallback.coverage.youtube,[0,0,1])
  assert.deepEqual(fallback.rows[0].instagram,[3,2,null])
  config.IG_DIRECT_TOKEN='test'
  record.sync=3
  record.rows[0].igMediaId='123'
  db.set('report',JSON.stringify(record))
  globalThis.fetch=async url=>{
    const u=new URL(url)
    if(u.hostname==='graph.instagram.com'&&u.searchParams.get('fields').includes('insights.metric(views)')){
      return Response.json({data:[
        {id:'123',shortcode:'code',media_product_type:'REELS',like_count:7,insights:{data:[{name:'views',values:[{value:102}]}]}},
        {id:'456',shortcode:'code',media_product_type:'REELS',like_count:500}
      ]})
    }
    if(u.hostname==='connectors.windsor.ai')return Response.json({data:[{media_shortcode:'code',media_views:4,media_like_count:3}]})
    throw Error('unavailable')
  }
  const direct=(await request(jwt())).report
  assert.deepEqual(direct.rows[0].instagram,[102,7,null])
  assert.equal(direct.rows[0].sources.instagram0,'Instagram')
})
