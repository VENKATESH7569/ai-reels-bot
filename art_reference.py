"""Open-access reference material only. These images never become output frames."""
from pathlib import Path
import re, os, base64
from io import BytesIO
import requests
from PIL import Image

ROOT=Path(__file__).parent/"assets"/"references"
# Cleveland Museum of Art CC0 accessions. Tortoise supplies anatomy only.
CAST={"Krishna":"1989.339","Shiva":"1989.369","Vishnu":"1961.46",
      "Hanuman":"2003.120","Varaha":"2011.148","Narasimha":"met688473",
      "Vamana":"2009.315","Rama":"2003.134.a","Matsya":"2003.102","Kurma":"1952.569"}
STORIES={"Krishna lifts Govardhana":"2018.134","Krishna subdues Kaliya":"2018.141",
         "Krishna shows Yashoda the universe":"2003.160"}
def sources(code):
    if code=="met688473":
        return ("https://www.metmuseum.org/art/collection/search/688473",
                "https://images.metmuseum.org/CRDImages/as/web-large/DP-37144-001.jpg")
    if code not in set(CAST.values())|set(STORIES.values()):
        raise ValueError("Unknown accession")
    return ("https://www.clevelandart.org/art/"+code,
            f"https://openaccess-cdn.clevelandart.org/{code}/{code}_web.jpg")

def fetch(code):
    url=sources(code)[1]
    r=requests.get(url,timeout=(5,18),allow_redirects=False)
    if r.status_code!=200 or not r.headers.get("Content-Type","").startswith("image/"):
        raise ValueError("Reference unavailable: "+code)
    with Image.open(BytesIO(r.content)) as original:
        image=original.convert("RGB")
        image.thumbnail((840,840))
        ROOT.mkdir(parents=True,exist_ok=True)
        image.save(ROOT/(code+".jpg"),quality=92)

if __name__=="__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as workers:
        list(workers.map(fetch,sorted(set(CAST.values())|set(STORIES.values()))))

# Normalized detail regions exclude unrelated figures and inscriptions.
DETAIL={"met688473":(.36,.28,.64,.52),"2003.120":(.13,0,.93,.70),
        "2003.134.a":(.18,.17,.56,.70),"1989.339":(.35,.23,.65,.87)}
def match(script,scene):
    names=" ".join(scene.get("characters",[]))+" "+scene.get("image_prompt","")
    if re.search(r"\b(?:nara?simha|nrisimha|narasingha)\b",names,re.I):
        return "Narasimha",CAST["Narasimha"]
    for name,code in CAST.items():
        pattern=r"\b"+name+r"\b"
        if re.search(pattern,names,re.I):
            return name,STORIES.get(script.get("topic_title"),code) if name=="Krishna" else code
    return None

def detail(code):
    if code=="met688473" and os.getenv("NARASIMHA_REFERENCE_JPEG"):
        raw=base64.b64decode(os.environ["NARASIMHA_REFERENCE_JPEG"],validate=True)
        with Image.open(BytesIO(raw)) as original:
            im=original.convert("RGB")
            im.thumbnail((480,480))
            return im
    file=ROOT/(code+".jpg")
    if not file.is_file():
        fetch(code)
    with Image.open(file) as img:
        region=DETAIL.get(code,(0,0,1,1))
        im=img.crop(tuple(round(n*size) for n,size in zip(region,img.size*2))).convert("RGB")
    im.thumbnail((480,480))
    return im

def guide(script,scene):
    ref=match(script,scene)
    if not ref:
        return None
    name,code=ref
    buf=BytesIO()
    image=detail(code)
    if name=="Narasimha" and os.getenv("NARASIMHA_REFERENCE_JPEG") and "protect" not in scene.get("image_prompt","").lower():
        # The configured guide is a frontal standing pose. Keep only the crown,
        # face and mane when the next beat needs a different arm or body position.
        w,h=image.size
        image=image.crop((round(w*.30),round(h*.115),round(w*.73),round(h*.395)))
        image=image.resize((336,352),Image.Resampling.LANCZOS)
    image.save(buf,"JPEG",quality=94)
    return name,code,buf.getvalue()

def compare(script,scene,frame):
    ref=match(script,scene)
    if not ref:
        return frame,""
    name,code=ref
    left=detail(code)
    left.thumbnail((235,300))
    sheet=Image.new("RGB",(left.width+12+frame.width,max(left.height,frame.height)),(70,70,70))
    sheet.paste(left,(0,(sheet.height-left.height)//2))
    sheet.paste(frame,(left.width+12,0))
    return sheet,(" Left is a character reference for "+name+" only. Evaluate ONLY the right picture. "
                  "Compare the deity's identifying features, not pose, medium or background. "
                  "Reject generic humans, animal substitutes, unrelated bystanders and missing participants.")
