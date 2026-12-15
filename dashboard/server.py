import webbrowser
from datetime import timedelta, timezone
import subprocess

IST = timezone(timedelta(hours=5, minutes=30))
ART = {'Hanuman crosses the ocean':'hanuman/02','Shiva drinks the poison':'neelakantha/11',
       'Vishnu frees Gajendra':'gajendra/09','Krishna lifts Govardhana':'govardhana/08',
       'Varaha raises the earth':'varaha/05'}

if __name__=='__main__':
    repo=subprocess.check_output(['gh','repo','view','--json','nameWithOwner','--jq','.nameWithOwner'],text=True).strip()
    owner,name=repo.split('/')
    webbrowser.open(f'https://{owner.lower()}.github.io/{name}/')
