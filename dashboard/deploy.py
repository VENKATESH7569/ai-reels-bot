"""Manual backend deployment only. Scheduled updates never use Cloudflare credentials."""
import json, os, re
from pathlib import Path
import requests

env=os.environ
name=env['API'].split('.')[0][8:]
assert re.fullmatch('reelscope-[a-z0-9-]+',name)
def call(method,path,**kwargs):
    url='https://api.cloudflare.com/client/v4/accounts/'+env['ACCOUNT']+'/'+path
    r=requests.request(method,url,headers={'Authorization':'Bearer '+env['TOKEN']},timeout=45,allow_redirects=False,**kwargs)
    if not r.ok:
        print('Deployment error',path,r.status_code,[e.get('code') for e in r.json()['errors']])
        raise SystemExit(1)
    return r.json()['result']

kv='storage/kv/namespaces'
ns=next((n for n in call('GET',kv+'?per_page=100') if n['title']==name),None)
if not ns:ns=call('POST',kv,json={'title':name})
bindings=[dict(type='kv_namespace',name='REPORTS',namespace_id=ns['id'])]
for k in ('PUBLISH','VAULT','CLIENT','OWNER_HASH','IG','YT','ORIGIN','VIDEO_KEY','REEL_KEY'):
    assert env[k], k
    bindings.append(dict(type='secret_text',name=k,text=env[k].lower() if k=='ORIGIN' else env[k]))
for k in ('META_TOKEN','META_USER','IG_DIRECT_TOKEN'):
    if env.get(k):bindings.append(dict(type='secret_text',name=k,text=env[k]))
script='workers/scripts/'+name
metadata=dict(main_module='worker.mjs',compatibility_date='2025-09-01',bindings=bindings)
call('PUT',script,files={'metadata':(None,json.dumps(metadata),'application/json'),
    'worker.mjs':('worker.mjs',Path('dashboard/worker.mjs').read_bytes(),'application/javascript+module')})
call('POST',script+'/subdomain',json={'enabled':True,'previews_enabled':False})
print('Private backend deployed')

