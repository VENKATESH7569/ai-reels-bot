"""Compare generated narration and timing to a second listening pass."""
import base64,json,os,requests
from pathlib import Path
root=Path('take')
s=json.loads((root/'script.json').read_text())
lines=[c['text'] for scene in s['scenes'] for c in scene['captions']]
data=base64.b64encode((root/'story.m4a').read_bytes()).decode()
prompt="Listen carefully to this Telugu story. For each caption below give its actual audible onset in seconds (decimal seconds, not mm:ss). Return JSON object with starts (array of numbers in order, one per caption), issues (missing, repeated or mispronounced words). Pay attention to the washing feet line. "+json.dumps(lines,ensure_ascii=False)
for model in ('gemini-2.5-flash','gemini-flash-latest'):
    r=requests.post('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']},json={'contents':[{'parts':[{'inline_data':{'mime_type':'audio/mp4','data':data}},{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json'}},timeout=130)
    if r.ok:
        print('Listen:',r.json()['candidates'][0]['content']['parts'][-1]['text'])
        break
    print(model,r.status_code)
