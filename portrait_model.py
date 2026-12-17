"""Bounded Cloudflare FLUX.2 generation. Only reviewed frames can supply identity."""
import base64
import io
import os
from pathlib import Path
import requests
import workers_budget
from PIL import Image


class PortraitModel:
    def __init__(self,account,token):
        self.url=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
        self.headers={"Authorization":f"Bearer {token}"}
        self.left=12 if account and token else 0
        self.references={}
        self.failures=0

    def remember(self,scene,path):
        cast=frozenset(scene.get("characters") or [])
        if not cast or cast in self.references:
            return
        with Image.open(path) as im:
            im.thumbnail((480,480))
            data=io.BytesIO()
            im.convert("RGB").save(data,"JPEG",quality=93)
        self.references[cast]=data.getvalue()

    def draw(self,scene,prompt,path,seed,*,guide=None):
        if self.left<=0 or self.failures>=2:
            return False
        if not workers_budget.reserve():
            self.left=0
            return False
        self.left-=1
        cast=set(scene.get("characters") or [])
        key=max((k for k in self.references if k<=cast),key=len,default=None)
        fields={}
        if guide:
            name,code,data=guide
            fields["input_image_0"]=("identity.jpg",data,"image/jpeg")
            print("[portrait] character guide",name,code)
            prompt=("Use image 0 for "+name+"'s face, proportions, jewellery and costume only. Paint a new, rich full-colour Indian devotional scene. "
                    "Ignore the reference's pose, medium, background, borders and other figures. "+prompt)
        elif key:
            fields["input_image_0"]=("cast.jpg",self.references[key],"image/jpeg")
            prompt=("Keep only the face, age, skin tone, clothing and painting style of "
                    +", ".join(sorted(key))+" from image 0. Change the pose, location and camera. "+prompt)
        fields.update({k:(None,str(v)) for k,v in dict(prompt=prompt,width=720,height=1280,
                                                     seed=int(seed)%2147483647).items()})
        status=None
        try:
            r=requests.post(self.url,headers=self.headers,files=fields,timeout=(10,60),allow_redirects=False)
            status=r.status_code
            if r.status_code!=200:
                if status in (400,429) and workers_budget.quota_response(r):
                    self.left=0
                if r.status_code in (401,402,403,404,429):
                    self.left=0
                raise ValueError(f"HTTP {r.status_code}")
            raw=r.content if r.headers.get("Content-Type","").startswith("image/") else base64.b64decode(r.json()["result"]["image"])
            with Image.open(io.BytesIO(raw)) as im:
                if im.width<512 or im.height<896 or abs(im.width/im.height-9/16)>0.04:
                    raise ValueError("wrong dimensions")
                im.convert("RGB").save(path,quality=97,subsampling=0)
            self.failures=0
            print("[portrait] FLUX.2 klein 4B, reference:",bool(guide or key))
            return True
        except (requests.RequestException,ValueError,TypeError,KeyError,OSError) as exc:
            self.failures+=1
            print("[portrait] unavailable",type(exc).__name__,status)
            return False


if __name__=="__main__":
    import json
    from images import full_prompt
    model=PortraitModel(os.getenv("CF_ACCOUNT_ID"),os.getenv("CF_API_TOKEN"))
    story=json.loads(Path("saved/story.json").read_text(encoding="utf8"))["story"]
    for i in (2,6):
        scene=story["scenes"][i]
        if not model.draw(scene,full_prompt(story,scene),f"trial-{i}.jpg",100+i):
            raise SystemExit("Portrait trial unavailable. No upload.")
        # This pair is for offline inspection only.
        model.remember(scene,f"trial-{i}.jpg")
