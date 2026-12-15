"""Private local dashboard. Only expose the curated fields and allowlisted files."""
import os, json, subprocess, mimetypes, webbrowser, sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent
BOT = BASE.parent
ROOT = BOT.parent
IST = timezone(timedelta(hours=5, minutes=30))
ART = {'Hanuman crosses the ocean':'hanuman/02','Shiva drinks the poison':'neelakantha/11',
       'Vishnu frees Gajendra':'gajendra/09','Krishna lifts Govardhana':'govardhana/08',
       'Varaha raises the earth':'varaha/05'}
VIDEOS = {'Hanuman crosses the ocean':'dashboard-media','Varaha raises the earth':'varaha-final'}
FILES = {'/'+name:BASE/name for name in ('app.js','account.js','icon.svg','style.css','manrope.ttf')}
FILES['/'] = BASE/'index.html'
for art in ART.values():
    FILES['/'+art+'.jpg']=BOT/'assets'/(art+'.jpg')
for folder in VIDEOS.values():
    FILES['/'+folder+'.mp4']=ROOT/folder/'reel.mp4'

def gh(*args):
    return json.loads(subprocess.check_output(['gh',*args],cwd=BOT,timeout=12,stderr=subprocess.DEVNULL))

def item(row, metrics):
    m = next((v for v in metrics if v['title']==row['title'] or v['yt']==row.get('youtube_video_id')), {})
    topic=row['topic']
    slot=(row.get('slot_tag') or '').split('/')[-1]
    date=row.get('youtube_publish_at') or m.get('date') or datetime.fromtimestamp(row['time'],IST).isoformat()
    platforms=['youtube','instagram'] if m else row['platforms']
    return {**m,'title':row['title'],'topic':topic[:1].upper()+topic[1:],'slot':slot,
            'date':date,'platforms':platforms,'yt':m.get('yt',row.get('youtube_video_id')),
            'run':row.get('run_id'),'art':'/'+ART[topic]+'.jpg' if topic in ART else '',
            'movie':'/'+VIDEOS[topic]+'.mp4' if topic in VIDEOS and topic in ('Hanuman crosses the ocean','Varaha raises the earth') and FILES['/'+VIDEOS[topic]+'.mp4'].exists() and (row.get('run_id')=='49338559382' or row.get('preview')=='49470832070') else ''}

def repository():
    try:
        return subprocess.check_output(['gh','repo','view','--json','nameWithOwner','-q','.nameWithOwner'],cwd=BOT,timeout=10,stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.SubprocessError):
        return ''
lock=threading.Lock()
cache=None
def data(force=False):
    global cache
    with lock:
        now=time.time()
        if cache and now-cache['sync'] < (5 if force else 120):
            return cache
        snapshot=json.loads((BASE/'metrics.json').read_text(encoding='utf8')) if (BASE/'metrics.json').exists() else dict(rows=[],asof=None)
        repo=repository()
        online=False
        prepared=None
        try:
            history=gh('api',f'repos/{repo}/contents/posted.json?ref=main','-H','Accept: application/vnd.github.raw+json')
            online=True
        except (OSError,ValueError,subprocess.SubprocessError):
            if cache:
                return dict(cache,online=False)
            history=json.loads((BOT/'posted.json').read_text(encoding='utf8'))
        rows=[item(r,snapshot['rows']) for r in history]
        try:
            var={x['name']:x['value'] for x in gh('variable','list','--json','name,value')}
            slot=var.get('PREPARED_SLOT','')
            if slot and not any(r['slot']==slot for r in rows):
                day,period=slot.rsplit('-',1)
                when=day+('T08:00:00' if period=='morning' else 'T19:30:00')+'+05:30'
                run=var.get('PREPARED_REEL_RUN')
                if run=='49470832070' and (ROOT/'varaha-final/script.json').is_file():
                    prepared=item(dict(title='వరాహావతారం | వేలి కొన నుంచి భూమి దాకా', topic='Varaha raises the earth',platforms=[],slot_tag=slot,preview=run,run_id=run,youtube_publish_at=when),[])
                else:
                    prepared=dict(title='',topic='Prepared video',platforms=[],slot=slot,date=when,run=run)
        except (OSError, ValueError,subprocess.SubprocessError):
            pass
        cache=dict(repo=repo,channel=os.getenv("CHANNEL_NAME",repo.split("/")[0] or "Local"),client=os.getenv("GOOGLE_WEB_CLIENT_ID"),rows=rows,prepared=prepared,online=online,sync=now,asof=snapshot['asof'])
        return cache

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765'):
            return self.send_error(403)
        path=urlsplit(self.path).path
        if path=='/api':
            content=json.dumps(data('refresh' in self.path)).encode()
            mime='application/json'
        elif path in FILES and FILES[path].is_file():
            content=FILES[path].read_bytes()
            mime=mimetypes.guess_type(FILES[path].name)[0] or 'application/octet-stream'
        else:
            return self.send_error(404)
        status=200
        size=len(content)
        if mime=='video/mp4' and self.headers.get('Range','').startswith('bytes='):
            try:
                a,b=self.headers['Range'][6:].split('-')
                start=int(a) if a else max(0,size-int(b))
                end=min(size-1,int(b)) if a and b else size-1
                if not 0<=start<=end: return self.send_error(416)
            except ValueError: return self.send_error(416)
            content=content[start:end+1]
            status=206
        self.send_response(status)
        if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store' if path in ('/api','/','/app.js','/style.css') else 'private, max-age=3600')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' https://accounts.google.com; connect-src 'self' https://accounts.google.com https://openidconnect.googleapis.com; frame-src https://accounts.google.com; img-src 'self' https://i.ytimg.com https://*.googleusercontent.com data:; frame-ancestors 'none'")
        self.end_headers()
        try:self.wfile.write(content)
        except ConnectionError:pass

if __name__=='__main__':
    url='http://127.0.0.1:8765/'
    try:server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    except OSError:
        if '--open' in sys.argv: webbrowser.open(url)
        raise SystemExit
    if '--open' in sys.argv:webbrowser.open(url)
    server.serve_forever()
