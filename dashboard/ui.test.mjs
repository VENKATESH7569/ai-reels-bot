import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const source=['account.js','preview.js','insights.js','app.js'].map(name=>readFileSync(new URL(name,import.meta.url),'utf8')).join('\n')
const posts=[
 {platforms:['instagram','youtube'],instagram:[40,2,0],youtube:[10,1,0]},
 {platforms:['youtube'],youtube:[5,0,0]},
 {platforms:['instagram'],instagram:[null,1,0]}
].map((r,id)=>({...r,title:'Private video',topic:'Video',date:new Date(Date.now()-1000*id).toISOString()}))
function tab(storage,ok=true){
 const handlers={},elements={},requests=[]
 const el=id=>elements[id]??={value:'30',dataset:{},textContent:'',insertAdjacentHTML(){},close(){},replaceChildren(){this.innerHTML=''},querySelector(){return null}}
 const context=vm.createContext({
   config:{client:'demo',api:'https://example.org'},crypto,Date,console,
   sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},
   location:{hash:'',replace(){}},setInterval(){},setTimeout(){},clearTimeout(){},
   window:{addEventListener:(k,v)=>handlers[k]=v},
   document:{head:{append(){}},createElement:()=>({}),body:{className:'locked'},querySelectorAll:()=>[],querySelector:()=>el('nav'),
     getElementById:id=>id==='graph'?null:el(id),addEventListener:(k,v)=>handlers[k]=v},
   fetch:async(url,opts)=>{
     requests.push(opts.headers.Authorization)
     return Response.json(ok?{role:'owner',user:{name:'Test',exp:Math.floor(Date.now()/1000)+3600},report:{sync:Date.now()/1000,rows:posts}}:{},{status:ok?200:401})
   }
 })
 const run=code=>vm.runInContext(code,context)
 run(source)
 return {run,el,handlers,requests}
}
const tick=()=>new Promise(resolve=>setImmediate(resolve))
test('a stale rolling count cannot replace a newer daily insight',()=>{
 const t=tab(new Map())
 const r=t.run("(()=>{const r={instagram:[4,3,0],sources:{instagram0:'Windsor.ai'},updated:{},igSnapshot:{instagram0:{value:102,at:'earlier'}}};reconcileInstagram(r);return r})()")
 assert.equal(r.instagram[0],102)
 assert.equal(r.updated.instagram0,'earlier')
})
test('details follow the same Instagram receipt when a refresh reorders posts',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 t.el('detail').open=true
 t.run("openReceipt='receipt';data.rows[0].igMediaId=openReceipt;data.rows.reverse();refreshDetails()")
 assert.match(t.el('liveCounts').innerHTML,/40<small>Views/)
 t.run('data.rows.find(r=>r.igMediaId===openReceipt).instagram=[55,0,0];refreshDetails()')
 assert.match(t.el('liveCounts').innerHTML,/55<small>Views/)
 assert.match(t.el('liveCounts').innerHTML,/0<small>Likes/)
})
test('overview keeps Instagram in the platform controls without a duplicate banner',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 const html=t.el('body').innerHTML
 assert.doesNotMatch(html,/igSummary|Windsor cache may lag Instagram/)
 assert.match(html,/data-platform="instagram"/)
})
test('each metric splits by platform without duplicating a cross-post',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 for(const [platform,expected] of [['',[55,4,4]],['youtube',[15,1,2]],['instagram',[40,3,2]]]){
   t.run("network='"+platform+"';render()")
   for(let m=0;m<3;m++){
     t.run('metric='+m+';render()')
     assert.equal(t.run('total(rows,metric)'),expected[m])
     assert.match(t.el('body').innerHTML,/data-platform="instagram"/)
     assert.match(t.el('body').innerHTML,/data-platform="youtube"/)
   }
 }
 assert.equal(t.run("total([{platforms:['youtube']}],0)"),null)
})
test('reload revalidates before displaying counts, sign-out clears the session',async()=>{
 const storage=new Map(),a=tab(storage)
 await a.run("credential='demo';metric=1;network='instagram';sync()")
 assert.ok(![...storage.values()][0].includes('Private video'))
 a.handlers.pagehide()
 const b=tab(storage)
 assert.equal(b.run('document.body.className'),'locked')
 await tick()
 assert.deepEqual(b.requests,['Bearer demo'])
 assert.equal(b.run('network'), 'instagram')
 assert.equal(b.run('metric'),1)
 assert.equal(b.run('document.body.className'),'')
 b.run('logout()')
 assert.equal(storage.size,0)
 assert.equal(tab(storage).requests.length,0)
})
test('expired or rejected credentials cannot restore data',async()=>{
 const storage=new Map()
 await tab(storage).run("credential='demo';sync()")
 const rejected=tab(storage,false)
 await tick()
 assert.equal(rejected.run('document.body.className'),'locked')
 assert.equal(storage.size,0)
 storage.set('reelscope:demo:session',JSON.stringify({credential:'old',exp:1}))
 assert.equal(tab(storage).requests.length,0)
 assert.equal(storage.size,0)
})
test('owner can open the scheduled story with both captions',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 t.run("location.hash='#schedule';data.upcoming=[{date:new Date().toISOString(),slot:day(Date.now()+86400000*(Date.now()>=Date.parse(day(Date.now())+'T07:45:00+05:30')))+'-morning',run:'123',id:-1,topic:'Varaha',title:'Story',video:{},scenes:8,length:'00:33',captions:{youtube:'Shorts description',instagram:'IG caption'}}];render()")
 assert.match(t.el('body').innerHTML,/Varaha/)
 assert.match(t.el('body').innerHTML,/Preview & details/)
 assert.match(t.el('body').innerHTML,/Awaiting preparation/)
 t.el('detail').showModal=()=>{}
 t.el('detail').querySelector=()=>({})
 await t.run('previewDetails(data.upcoming[0])')
 for(const part of ['<video controls','Shorts description','IG caption','00:33','8 scenes'])assert.ok(t.el('detail').innerHTML.includes(part))
})

test('failed video links to its workflow without a fake preview',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 const html=t.run("upcomingCard(null,{run:'123',state:'failure'})")
 assert.ok(html.includes('Generation or upload failed')&&html.includes('/actions/runs/123'))
 assert.ok(!html.includes('Awaiting preparation'))
})

test('older Reels keep refreshing by shortcode when media IDs are missing',async()=>{
 const t=tab(new Map())
 await t.run("credential='demo';sync()")
 t.el('detail').open=true
 t.run("data.rows[0].ig='abc';openReceipt=receiptKey(data.rows[0]);data.rows.reverse()")
 t.run("Object.assign(data.rows.find(r=>r.ig==='abc'),{igMediaId:'123',instagram:[78,7,0]});refreshDetails()")
 assert.match(t.el('liveCounts').innerHTML,/78<small>Views/)
 assert.match(t.el('liveCounts').innerHTML,/7<small>Likes/)
 t.run("document.activeElement={matches:()=>false};lastCheck=Date.now()-31000;checkReport()")
 await tick()
 assert.equal(t.requests.length,2)
})
test('direct Instagram readings take precedence over cached views',()=>{
 const t=tab(new Map())
 const r=t.run("(()=>{const r={instagram:[12,0,0],sources:{instagram0:'Instagram'},updated:{},igSnapshot:{instagram0:{value:102,at:'earlier'}}};reconcileInstagram(r);return r})()")
 assert.equal(r.instagram[0],12)
})
