"""Publish private counters and build a static sign-in shell. Do not copy raw responses or working files."""
import copy, json, os, re, shutil, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests
from server import ART, IST
from previews import schedule, generation_status

env = os.getenv
repo = env('GITHUB_REPOSITORY','')
site = Path('_site')
now = datetime.now(timezone.utc)
stamp = now.isoformat()
channels = ('youtube','instagram')
def get(url, params=None, token=None):
    # Never log exception strings, URLs or response bodies containing credentials.
    try:
        r=requests.get(url,params=params,headers={'Authorization':'Bearer '+token} if token else {},timeout=18)
        if r.ok:
            return r.json()
        error = r.json().get('error',{}) if 'application/json' in r.headers.get('content-type','') else {}
        code=error.get('code') if isinstance(error,dict) else None
        print('Read unavailable, HTTP',r.status_code,'API code',code if isinstance(code,int) else 'unknown')
        if isinstance(error,dict) and 'insights' in url and 'permission' in str(error.get('message','')).lower():
            print('Permission for Instagram insights unavailable')
        if isinstance(error,dict) and error.get('errors'):
            reason=error['errors'][0].get('reason','')
            if reason in ('insufficientPermissions','accessNotConfigured','quotaExceeded','forbidden','keyInvalid'):
                print('YouTube API:', reason)
    except (requests.RequestException,ValueError):
        print('Read timed out or returned invalid data')
    return {}

def numbers(*vals):
    return [int(v) if isinstance(v,(int,float,str)) and str(v).split('.')[0].isdigit() and str(v).replace('.','',1).isdigit() else None for v in vals]

def update(row,p,values,source):
    if values[0] is None and values[1] is None: return
    row.setdefault(p,[None]*3)
    for i,v in enumerate(values):
        if v is not None:
            row[p][i]=v
            row.setdefault('updated',{})[p+str(i)]=stamp
            row.setdefault('sources',{})[p+str(i)]=source

def windsor(rows,p,media):
    key=env('WINDSOR_API_KEY')
    if not key: return
    yt=p=='youtube'
    if yt and not any(r.get('yt') and needs(r,p) for r in rows):return
    fields='video,video_view_count,video_like_count,video_comment_count' if yt else 'media_shortcode,media_views,media_like_count,media_comments_count'
    params=dict(api_key=key,fields=fields,date_preset='last_30dT')
    account=env('WINDSOR_'+p.upper()+'_ACCOUNT')
    if account: params['accounts']=account
    lookup={r['yt' if yt else 'ig']:r for r in rows if r.get('yt' if yt else 'ig')}
    if not yt:params['fields']+=',media_id'
    by_id={str(r.get('igMediaId') or media.get(r['title'])):r for r in rows
           if r.get('igMediaId') or media.get(r['title'])}
    result=get('https://connectors.windsor.ai/'+p,params)
    for v in result.get('data') or []:
        r=lookup.get(v.get('video')) if yt else by_id.get(str(v.get('media_id')))
        if not yt:
            r=r or lookup.get(v.get('media_shortcode'))
            if r and r.get('igMediaId') and v.get('media_id') and r['igMediaId']!=str(v['media_id']):continue
            if r and re.fullmatch(r'[A-Za-z0-9_-]+',str(v.get('media_shortcode') or '')):r['ig']=v['media_shortcode']
        if r:
            values=numbers(*(v.get(k) for k in fields.split(',')[1:4]))
            if yt:fill(r,p,values,'Windsor.ai')
            else:merge_insights(r,values,result)

def merge_insights(row,values,result):
    age=result.get('cache_age')
    if isinstance(age,dict):age=age.get('instagram')
    known=isinstance(age,(int,float)) and age>=0
    observed=(now-timedelta(seconds=age) if known else now).isoformat()
    if known:row['igCachedAt']=now.timestamp()-age
    snap=row.setdefault('igSnapshot',{})
    for i,v in enumerate(values):
        if v is None:continue
        key='instagram'+str(i)
        prior=snap.get(key)
        if row.get('updated',{}).get(key)==stamp and row['sources'][key]=='Instagram':continue
        if prior:
            if known and observed<prior['at']:continue
            if not known and i==0 and v<prior['value']:continue
            if v==prior['value'] and not known:observed_at=prior['at']
            else:observed_at=observed
        else:observed_at=observed
        if row.get('updated',{}).get(key)==stamp and (not known or not prior or observed_at<=prior['at']):continue
        snap[key]=dict(value=v,at=observed_at)
        row.setdefault('instagram',[None]*3)[i]=v
        row.setdefault('sources',{})[key]='Windsor.ai'
        row.setdefault('updated',{})[key]=stamp

def needs(r,p):
    return any(r.get('updated',{}).get(p+str(i))!=stamp for i in (0,1))

def recent_reels(rows, client=None):
    """Resolve new receipts before the rolling report has indexed their shortcodes."""
    today=now.astimezone(IST).date()
    targets={}
    for r in rows:
        if not r.get('igMediaId') or 'instagram' not in r['platforms']:continue
        day=datetime.fromisoformat(r['date']).astimezone(IST).date()
        if day < today-timedelta(days=1) or day>today:continue
        targets.setdefault(str(day),{})[r['igMediaId']]=r
    if not targets:return
    if client is None:
        if not env('WINDSOR_INSTAGRAM_ACCOUNT') or not env('WINDSOR_API_KEY'):return
        from windsor_publish import Windsor
        client=Windsor()
    for day,lookup in sorted(targets.items(),reverse=True):
        result=client.tool('get_data',connector='instagram',accounts=[client.account],
            fields=['media_shortcode','media_views','media_like_count','media_id','media_comments_count','media_permalink','media_saved','media_shares'],
            date_from=day,date_to=day,reasoning='Read views, engagement, saves and shares on recent ReelScope uploads')
        if result.get('status')!='done':continue
        for item in result.get('data',[]):
            row=lookup.get(str(item.get('media_id')))
            if not row:continue
            code=item.get('media_shortcode') or ''
            if not code:
                match=re.search(r'instagram\.com/(?:reel|p)/([\w-]+)',item.get('media_permalink') or '')
                if match:code=match[1]
            if not re.fullmatch(r'[A-Za-z0-9_-]+',code) or row.get('ig') not in (None,'',code):continue
            row['ig']=code
            values=numbers(item.get('media_views'),item.get('media_like_count'),item.get('media_comments_count'))
            merge_insights(row,values,result)
            for field,value in zip(('saves','shares'),numbers(item.get('media_saved'),item.get('media_shares'))):
                if value is not None:row[field]=value
        print('Recent Reel matches',sum(not needs(r,'instagram') for r in lookup.values()),'of',len(lookup))

def missing_recent(rows):
    return [r for r in rows if r.get('igMediaId') and 'instagram' in r['platforms']
            and datetime.fromisoformat(r['date'])>=now-timedelta(hours=12)
            and (not r.get('ig') or any(v is None for v in (r.get('instagram') or [None,None])[:2]))]

def fill(r,p,values,source):
    update(r,p,[v if r.get('updated',{}).get(p+str(i))!=stamp else None for i,v in enumerate(values)],source)

def youtube(rows):
    ids={r['yt']:r for r in rows if r.get('yt') and needs(r,'youtube')}
    if not ids:return
    api='https://www.googleapis.com/youtube/v3/videos'
    key=env('YT_DATA_API_KEY')
    token=None
    if not key and env('YT_REFRESH_TOKEN'):
        response=requests.post('https://oauth2.googleapis.com/token',timeout=15,data={
            'refresh_token':env('YT_REFRESH_TOKEN'),'client_id':env('YT_CLIENT_ID'),
            'client_secret':env('YT_CLIENT_SECRET'),'grant_type':'refresh_token'})
        token=response.json().get('access_token')
    if not (token or key):return
    for offset in range(0,len(ids),50):
        params=dict(id=','.join(list(ids)[offset:offset+50]),part='statistics,status,contentDetails')
        if key:params['key']=key
        result=get(api,params,token)
        for v in result.get('items',[]):
            if v['status']['privacyStatus']!='public':continue
            duration=re.fullmatch(r'PT(?:(\d+)M)?(?:(\d+)S)?',v.get('contentDetails',{}).get('duration',''))
            if duration:ids[v['id']]['length']='%02d:%02d'%tuple(int(t or 0) for t in duration.groups())
            s=v['statistics']
            fill(ids[v['id']],'youtube',numbers(s.get('viewCount'),s.get('likeCount'),s.get('commentCount')),'YouTube')

def public_feed(rows):
    import xml.etree.ElementTree as ET
    channel=env('YT_CHANNEL_ID','')
    ids={r['yt']:r for r in rows if r.get('yt') and needs(r,'youtube')}
    if not ids or not re.fullmatch(r'UC[\w-]{22}',channel):return
    res=requests.get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':channel},timeout=20)
    if not res.ok:
        print('Public feed response',res.status_code)
        return
    for entry in ET.fromstring(res.content).findall('{*}entry'):
        row=ids.get(entry.findtext('{*}videoId'))
        stats=entry.find('.//{*}statistics')
        if row and stats is not None:
            fill(row,'youtube',numbers(stats.get('views'),None,None),'YouTube feed')

def instagram(rows,media,*,counts_only=False):
    token=env('IG_DIRECT_TOKEN') or env('IG_ACCESS_TOKEN')
    if not token or not any('instagram' in r['platforms'] and needs(r,'instagram') for r in rows):return
    root='https://graph.instagram.com/v24.0/' if env('IG_DIRECT_TOKEN') else 'https://graph.facebook.com/v24.0/'
    uid='me' if env('IG_DIRECT_TOKEN') else env('IG_USER_ID')
    if not uid:return
    profile=get(root+uid,{'fields':'username'},token)
    if not profile.get('username') or profile['username'].lower()!=env('IG_EXPECTED_USERNAME','').lower():return
    posts=get(root+uid+'/media',{'fields':'id,shortcode,like_count,comments_count,media_product_type','limit':100},token)
    lookup={str(v['id']):v for v in posts.get('data',[]) if v.get('media_product_type')=='REELS'}
    codes={v.get('shortcode'):v for v in lookup.values() if v.get('shortcode')}
    can_read=True
    for r in reversed(rows):
        v=lookup.get(str(r.get('igMediaId') or media.get(r['title']))) or codes.get(r.get('ig'))
        if not v:continue
        r['ig']=v['shortcode']
        if not needs(r,'instagram'):continue
        views=None
        if not counts_only and can_read and r.get('updated',{}).get('instagram0')!=stamp:
            insight=get(root+v['id']+'/insights',{'metric':'views'},token)
            if not insight:can_read=False
            for stat in insight.get('data',[]):
                if stat.get('name')=='views' and stat.get('values'):views=stat['values'][0]['value']
        fill(r,'instagram',numbers(views,v.get('like_count'),v.get('comments_count')),'Instagram')

def validate_site(folder):
    from html.parser import HTMLParser
    from urllib.parse import urlsplit

    class LocalAssets(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in ('script','link','img'):
                return
            url = dict(attrs).get('href' if tag=='link' else 'src','')
            path = urlsplit(url)
            if url and not path.netloc and not path.scheme:
                file = folder / path.path
                if not file.is_file() or not file.stat().st_size:
                    raise RuntimeError('Missing dashboard asset: '+path.path)
    LocalAssets().feed((folder/'index.html').read_text(encoding='utf8'))

def build():
    assert re.fullmatch(r'[\w.-]+/[\w.-]+',repo)
    start=env('DASHBOARD_START') or now.date().isoformat()
    api=env('REELSCOPE_API','')
    assert re.fullmatch(r'https://[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev',api)
    headers={'Authorization':'Bearer '+os.environ['REELSCOPE_PUBLISH_KEY']}
    def report(method,**kwargs):
        response=requests.request(method,api+'/report',headers=headers,allow_redirects=False,timeout=30,**kwargs)
        if response.status_code!=200:raise RuntimeError('Private sync failed',response.status_code)
        return response.json()
    previous=report('GET')
    if previous.get('repo')!=repo:previous={}
    stored=[r for r in previous.get('rows',[]) if 'instagram' in r['platforms']]
    print('Dashboard readback with link, views and likes',
          sum(bool(r.get('ig')) and len(r.get('instagram') or [])>=2 and
              all(x is not None for x in r['instagram'][:2]) for r in stored),'of',len(stored))
    seed=json.loads(env('REPORT_SEED') or '{}')
    saved=seed.get('rows',[])+copy.deepcopy(previous.get('rows',[]))
    cache={r['title']:r for r in saved}
    by_receipt={r['igMediaId']:r for r in saved if r.get('igMediaId')}
    rows=[]
    media={}
    history=json.loads(Path('posted.json').read_text(encoding='utf8'))
    for raw in history:
        date=datetime.fromtimestamp(raw['time'],IST)
        m=by_receipt.get(str(raw.get('instagram_media_id')),cache.get(raw['title'],{}))
        if m.get('igMediaId') and m['igMediaId']!=str(raw.get('instagram_media_id')):m={}
        if raw.get('youtube_video_id') and m.get('yt')!=raw['youtube_video_id']:m={}
        when=raw.get('youtube_publish_at') or m.get('date') or date.isoformat()
        dt=datetime.fromisoformat(when)
        if dt>now or dt.astimezone(IST).date().isoformat()<start:continue
        if not raw['platforms']:continue
        row={k:m[k] for k in ('yt','ig','length','youtube','instagram','sources','updated','igSnapshot','saves','shares','ytStats','igStats') if k in m}
        if raw.get('youtube_video_id'):row['yt']=raw['youtube_video_id']
        if raw.get('instagram_media_id'):
            media[raw['title']]=raw['instagram_media_id']
            row['igMediaId']=str(raw['instagram_media_id'])
        row.update(topic=raw['topic'].capitalize() if raw['topic'][0].islower() else raw['topic'],title=raw['title'],
                   run=raw.get('run_id'),slot=(raw.get('slot_tag') or '').split('/')[-1],date=when,
                   platforms=[p for p in channels if p in raw['platforms'] or m.get(p)])
        if raw['topic'] in ART:row['art']=ART[raw['topic']]+'.jpg'
        for p in channels:
            if row.get(p) and row.get('sources',{}).get(p):
                old=row['sources'].pop(p)
                for i in range(3):
                    row['sources'][p+str(i)]=old if row['updated'][p+str(i)]!=seed.get('asof') else 'Windsor.ai'
            if row.get(p) and not any(p+str(i) in row.get('updated',{}) for i in range(3)):
                for i in range(3):
                    row.setdefault('sources',{})[p+str(i)]='Windsor.ai'
                    row.setdefault('updated',{})[p+str(i)]=seed.get('asof')
        rows.append(row)
    # Preserve the single free Windsor source for Instagram when a YouTube API key is present.
    sources=[('Instagram',lambda:instagram(rows,media)),
             ('Recent Reel lookup',lambda:recent_reels(rows)),
             ('Windsor Instagram',lambda:windsor(rows,'instagram',media)),
             ('YouTube',lambda:youtube(rows)),
             ('Windsor YouTube',lambda:windsor(rows,'youtube',media)),
             ('YouTube feed',lambda:public_feed(rows))]
    for label,fn in sources:
        try:fn()
        except Exception as e:print(label,'unavailable',type(e).__name__)
    if env('GITHUB_EVENT_NAME') in ('workflow_dispatch','push'):
        try:
            print('Owner refresh coverage',report('POST').get('coverage',{}))
        except Exception:print('Live refresh unavailable')
    prior={r['ig']:r for r in previous.get('rows',[]) if r.get('ig')}
    matched=[r for r in rows if r.get('ig') in prior and r.get('instagram')]
    print('Stored Instagram views and likes matching source',
          sum((prior[r['ig']].get('instagram') or [])[:2]==r['instagram'][:2] for r in matched),'of',len(matched))
    for p in channels:
        print(p,'view sources',sorted({r['sources'][p+'0'] for r in rows if r.get('updated',{}).get(p+'0')==stamp}))
        print(p,'fresh views / likes',*[sum(r.get('updated',{}).get(p+str(i))==stamp for r in rows) for i in (0,1)])
    upcoming,assets,build_site=schedule(repo,history,rows,previous,now,env('BUILD_SITE')!='false')
    print('Scheduled previews ready',sum('video' in r for r in upcoming),'of',len(upcoming))
    if env('GITHUB_OUTPUT'):
        with open(env('GITHUB_OUTPUT'),'a') as out:print('deploy='+str(build_site).lower(),file=out)
    dates=[d for r in rows for d in r.get('updated',{}).values() if d]
    output=dict(rows=rows,repo=repo,channel=env('CHANNEL_NAME') or repo.split('/')[0],handle=env('IG_EXPECTED_USERNAME'),
                upcoming=upcoming,prepared=None,generation=generation_status(repo,previous),
                sync=time.time(),online=True,asof=max(dates,default=None))
    import insights
    output["audience"]=insights.refresh(rows,previous,now,get)
    # A short-lived signing key fallback needs far fewer refreshes than the counters.
    key_sync=previous.get('key_sync',0)
    if now.timestamp()-key_sync>=3600:
        keys=get('https://www.googleapis.com/oauth2/v3/certs').get('keys')
        if keys:
            output['googleKeys']=keys
            key_sync=now.timestamp()
    output['key_sync']=key_sync
    report('PUT',json=output)
    output.pop('googleKeys',None)
    if env('GITHUB_EVENT_NAME')=='workflow_run' and missing_recent(rows):
        for delay in (30,60,90):
            time.sleep(delay)
            try:recent_reels(missing_recent(rows))
            except Exception as exc:
                print('Recent Reel retry unavailable',type(exc).__name__)
                continue
            output.update(sync=time.time())
            report('PUT',json=output)
            if not missing_recent(rows):break
    if missing_recent(rows):
        print('::warning::Instagram has not returned both counts for a recent receipt. Retaining prior data.')
    if not build_site:return
    site.mkdir(exist_ok=False)
    for name,encrypted in assets.items():
        (site/name).write_bytes(encrypted)
    for file in ['index.html','app.js','insights.js','account.js','preview.js','style.css','manrope.ttf','OFL.txt','icon.svg']:
        shutil.copy(Path('dashboard')/file,site/file)
    for art in ART.values():
        out=site/(art+'.jpg')
        out.parent.mkdir(exist_ok=True)
        shutil.copy(Path('assets')/(art+'.jpg'),out)
    config=dict(client=os.environ['GOOGLE_WEB_CLIENT_ID'],api=api)
    (site/'config.js').write_text('const config='+json.dumps(config),encoding='utf8')

    validate_site(site)

if __name__=='__main__':build()
