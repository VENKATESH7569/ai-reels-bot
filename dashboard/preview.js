// Only authenticated owner reports carry the decryption material.
const covers=new Map()
let movieUrl,previewEpoch=0
function clearPreviews(){
  previewEpoch++
  if(movieUrl)URL.revokeObjectURL(movieUrl)
  movieUrl=null
  for(const url of covers.values())URL.revokeObjectURL(url)
  covers.clear()
}
async function decryptMedia(asset,type){
  if(!isOwner||!data||!asset||!(/^[a-f0-9]{64}\.bin$/.test(asset.file)))throw Error()
  const raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
  const key=await crypto.subtle.importKey('raw',raw(asset.key),'AES-GCM',false,['decrypt'])
  const response=await fetch('./'+asset.file,{credentials:'omit',redirect:'error'})
  if(!response.ok)throw Error()
  const content=await crypto.subtle.decrypt({name:'AES-GCM',iv:raw(asset.iv)},key,await response.arrayBuffer())
  return new Blob([content],{type})
}
async function showPosters(){
  const epoch=previewEpoch
  for(const r of data.upcoming||[]){
    if(!r.poster)continue
    const image=$('poster'+r.id)
    if(!image)continue
    const file=r.poster.file
    try{
      if(!covers.has(file)){
        const blob=await decryptMedia(r.poster,'image/jpeg')
        if(epoch!==previewEpoch||!image.isConnected)continue
        covers.set(file,URL.createObjectURL(blob))
      }
      image.src=covers.get(file)
      image.hidden=false
    }catch{image.hidden=true}
  }
}
function upcomingCard(r,job){
  if(!r&&job&&/^\d+$/.test(job.run)){
    const label=({failure:'Generation or upload failed',cancelled:'Generation cancelled',timed_out:'Generation timed out',in_progress:'Preparing video',waiting:'Checking release status',success:'Waiting for upload confirmation'})[job.state]||'Generation queued'
    return `<p>${esc(label)}</p>${action('https://github.com/'+data.repo+'/actions/runs/'+job.run,'View workflow')}`
  }
  if(!r)return '<p>Awaiting preparation</p><small>The preview will appear after rendering.</small>'
  return `<div class="story"><h3>${esc(r.topic)}</h3>
  ${r.title&&r.title!==r.topic?'<p>'+esc(r.title)+'</p>':''}
  <small>${[r.staged?'YouTube scheduled':'Prepared',r.length,r.scenes?r.scenes+' scenes':''].filter(Boolean).map(esc).join(' · ')}</small>
  <button class="control watch" data-r="${r.id}">${icon(r.video?'play':'right')}${r.video?'Preview & details':'View details'}</button></div>`
}
async function previewDetails(r){
  const captionFields=names.map((name,i)=>{
    const text=r.captions?.[platforms[i]]
    if(!text)return ''
    return `<details class="copy" ${i?'open':''}><summary>${logo(i)}${name} ${i?'caption':'description'}</summary><p>${esc(text)}</p></details>`
  }).join('')
  modal(`<div class="details planned"><div class="media">
    ${r.video?'<video controls playsinline preload="metadata" aria-label="Scheduled video"></video>':''}
    <p role="status" class="load">${r.video?'Loading preview…':'Preview unavailable. Check the preparation run.'}</p></div>
    <div class="info"><small>${time(r.date)} · ${hour(r.date)} IST · ${r.staged?'YouTube scheduled':'Prepared'}</small>
    <h2>${esc(r.topic)}</h2><p>${esc(r.title||'')}</p>
    <div class="badges">${logo(0)} YouTube ${logo(1)} Instagram</div>
    <p>${[r.length,r.scenes?r.scenes+' scenes':'',r.source].filter(Boolean).map(esc).join(' · ')}</p>
    ${captionFields}
    ${r.run?action('https://github.com/'+data.repo+'/actions/runs/'+encodeURIComponent(r.run),'Preparation run'):''}</div></div>`)
  if(!r.video)return
  const player=$('detail').querySelector('video'),notice=$('detail').querySelector('.load')
  const poster=covers.get(r.poster?.file)
  if(poster)player.poster=poster
  const epoch=previewEpoch
  const fail=()=>{notice.hidden=false;notice.textContent='Preview unavailable. Close and retry after the dashboard finishes syncing.'}
  player.onerror=fail
  try{
    const movie=await decryptMedia(r.video,'video/mp4')
    if(epoch!==previewEpoch||!player.isConnected||!$('detail').open)return
    movieUrl=URL.createObjectURL(movie)
    player.src=movieUrl
    notice.hidden=true
    player.play().catch(()=>{}) // Mobile browsers may require a second tap.
  }catch{fail()}
}
