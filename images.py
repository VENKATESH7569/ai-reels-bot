"""Generate one illustration per narrated scene, with per-scene provider fallback."""
import base64, io, os, re, subprocess, time, urllib.parse
import requests
from config import *
from devotional import STYLE, ART_DIRS
import art_reference
from pathlib import Path
from PIL import Image, ImageOps
from scriptgen import gemini_json

W, H = 864, 1536

IDENTITY = {
    "Kaliya": "giant black cobra with many raised cobra hoods, serpent body",
    "Hanuman": "divine monkey face, long curved tail, saffron dhoti, gold ornaments",
    "Shiva": "ash-blue skin, crescent moon in matted topknot, third eye",
    "Varaha": "boar head with white tusks, divine human torso",
    "Prahlada": "small Indian boy, short black hair, white dhoti, prayer beads",
    "Narasimha": "Lord Vishnu as Narasimha, golden lion face with broad feline muzzle and full flowing mane, ornate tall gold kirita crown, vertical Vaishnava tilak, powerful human torso, exactly two muscular human arms, heavy gold armlets and cuffs, red sash, round gold belt and ivory dhoti, long red and white flower garland. No animal body, no human face, no gore",
}

def cast_details(script,scene):
    chars=script.get("characters") or {}
    details=[]
    for name in scene.get("characters") or []:
        desc=IDENTITY.get(name) or chars.get(name,"")
        if name=="Krishna" and any(x in script.get("topic_title","") for x in ("Kaliya","Govardhana","Yashoda")):
            desc="young blue-skinned boy, black curls, peacock feather, yellow silk dhoti"
        if script.get("topic_title")=="Krishna welcomes Sudama":
            if name=="Krishna":
                desc="adult, blue skin, black curls, peacock feather crown, yellow silk dhoti, flower garland"
            elif name in ("Sudama","Kuchela"):
                desc="elderly slender Brahmin, white topknot, short white beard, sacred thread, ivory dhoti"
        if desc:
            details.append(f"{name}: {desc}")
    return "; ".join(details)

def framing(scene):
    """Keep the action readable after portrait framing and subtitle placement."""
    shot=scene.get("image_prompt","")
    action = shot.lower()
    if re.search(r"\bdanc(?:e|es|ing|er)\b", action):
        return "Full body, crown to toes, distinct bent knees, show the surface under the supporting foot"
    if re.search(r"\b(?:leap|jump)(?:s|ing|ed)?\b", action):
        return "Full body, head and feet in frame, show the gap between the feet and the ground"
    if re.search(r"\b(?:walks?|walking|runs?|running|strides?|striding|marches|marching|steps forward|stepping|sprints?|sprinting|strolling)\b(?! water| river| stream)", action):
        return "Full body, head and both feet visible, clear ground below, separated legs mid-stride"
    if re.search(r"\b(?:embrac|hug|grasp|hold|offer|lift|rais|hand|reach|touch|wash|prayi|bless|accept|receiv|tak|eat)\w*",action):
        return "Show wrists, fingers and contact point clearly above the subtitle area, separated silhouettes"
    return ""


def compose_shot(scene):
    shot=scene["image_prompt"]
    guidance=framing(scene)
    if guidance.startswith("Full body"):
        shot=re.sub(r"^(?:extreme )?(?:close[- ]?up|close view|tight portrait)(?: of)?[,: ]*","",shot,flags=re.I)
    return f"{shot}. {guidance}" if guidance else shot


def full_prompt(script, scene):
    cdesc = cast_details(script,scene)
    ref=art_reference.match(script,scene)
    if script.get("topic_title")=="Narasimha appears from the pillar":
        if scene.get("characters")==["Hiranyakashipu"]:
            return ("Side view of one mustached king in a gold crown and golden chest armour at the left. Both hands grasp the long shaft of one horizontal heavy golden mace. The round metal head touches the stone pillar on the right. Tiny stone chips at the point of contact. Wide view. Empty dark slate Indian palace, blue shadows and amber torchlight, detailed realistic devotional painting, no text.")
        if scene.get("characters")==["Prahlada"]:
            return scene["image_prompt"]+" Only one small Indian boy with short black hair, folded hands, wearing white kurta, ivory dhoti and prayer beads. No other figures. Dark slate palace pillars, warm rim light, detailed realistic devotional painting, no text."
    if script.get("topic_title")=="Narasimha appears from the pillar" and not scene.get("characters"):
        return (scene["image_prompt"]+". One enormous carved granite pillar alone in an EMPTY ancient Indian palace hall, "
                "sparks and luminous dust, blue shadows, gold ornamentation, realistic richly painted devotional illustration. "
                "No human figures, gods, statues, faces or text.")
    if ref and ref[0]=="Narasimha":
        shot=scene["image_prompt"]
        if "Prahlada" in shot and "protect" in shot:
            shot="The pillar splits behind Narasimha. He steps out towering directly behind little Prahlada, who prays with eyes closed and palms together in front of him. Frontal, both heads clear."
        elif "Hiranyakashipu" in shot and "pins" in shot:
            shot="Side view at sunset in the stone palace doorway. Exactly two figures: seated lion-headed Narasimha restrains one defeated adult king with black moustache and golden armour lying across his lap. Both hands visibly grip the king by the shoulders. Peaceful, no wounds."
        elif "Prahlada" in shot and "bless" in shot:
            shot="Side profile close-up. Narasimha bends down from the left and places his right palm directly on the black hair of a praying Indian boy on the right. His bent elbow and wrist connect naturally to his shoulder. Only two figures, intimate amber temple light."
        return (shot+" "+IDENTITY["Narasimha"]+". Premium realistic devotional illustration, symmetrical feline eyes, "
                "bright white muzzle, sacred forehead mark, detailed amber fur, radiant blue-white aura, dark slate palace. "
                "Only the requested people. New composition, no collage, text, symbols in corners, watermark or border.")
    return (f"{compose_shot(scene)}. Characters: {cdesc}. {STYLE}. Single continuous scene, edge-to-edge portrait, clear silhouette, painted rim light. "
            "Masterpiece, sharp focus, rich detail, professional composition, vertical 9:16, no text, no letters, no watermark")[:1500]

def action_prompt(script, scene, variant=0):
    """Use a single visible action for difficult shots, without changing narration."""
    shot=scene["image_prompt"]
    if script.get("topic_title")!="Krishna welcomes Sudama":
        return None
    for pattern,options in [
        (r"gates", ("Rear view, thin elderly Indian man in plain white dhoti carrying a small cloth bundle, standing before towering carved golden palace gates of Dwarka",
                    "Grand ornate Hindu palace gateway above a lone white haired Brahmin in white robes seen from behind on the steps, sunrise")),
        (r"washing", ("Close detail of blue hands wearing gold bangles gently pouring water over an old man's bare feet in a golden basin, splashing water, marble palace floor",
                      "Blue skinned Krishna with peacock feather crown kneeling to wash the feet of a seated old Indian man in white robes, brass bowl filled with water")),
        (r"eating", ("Close portrait of joyful blue skinned Hindu Lord Krishna with peacock feather crown bringing white rice flakes to his smiling lips with his fingers",
                     "Smiling Krishna with blue skin, gold crown and peacock feather tasting a pinch of white rice from a small white cloth pouch in his hand")),
        (r"mansion", ("Old white haired Indian man in white cloth seen from behind gazing at a magnificent golden palace with carved balconies amid palm trees",
                       "Sunlit golden mansion in a village, a tiny white robed old man standing in wonder outside")),
        (r"taking", ("Blue hand with gold bracelets accepting a small knotted white cloth pouch from wrinkled brown hands, palace interior",
                     "Blue Krishna with peacock feather gently receives a small cloth bundle from elderly white haired Brahmin in white robes")),
    ]:
        if re.search(pattern,shot,re.I):
            return options[variant%len(options)]
    return None


def repair_shots(script, pending):
    """Plan tight, drawable alternatives. Review still uses the original script."""
    targets={str(i):dict(action=script["scenes"][i]["image_prompt"],
                         cast=cast_details(script,script["scenes"][i])) for i in pending
             if not action_prompt(script,script["scenes"][i])}
    if not targets:
        return {}
    def valid(result):
        return isinstance(result,dict) and result.keys()==targets.keys() and all(
            isinstance(v,str) and 5<=len(v.split())<=38 and len(v)<=260 for v in result.values())
    try:
        import json
        return gemini_json("Rewrite these failed Hindu devotional illustration shots as one clear pose each. "
            "Use only visible facts. Start with the action, keep the exact props, age, deity features and location. "
            "Use a close view of the interaction, no bystanders. Each shot 20-32 English words. "
            "Return JSON mapping the same ID strings directly to prompt strings. "+json.dumps(targets),valid,0.25)
    except (RuntimeError,ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError,requests.RequestException):
        print("[img] shot planner unavailable; using alternate framing")
        return {}


def short_prompt(script, scene):
    """Keep the depicted action ahead of optional lighting or style tokens."""
    if scene.get("_shot"):
        return compose_shot(dict(scene,image_prompt=scene["_shot"]))+". Indian devotional painting, saturated colours, golden light."
    action=action_prompt(script,scene,scene.get("_variant",0))
    if action:
        return compose_shot(dict(scene,image_prompt=action))+". Vibrant Indian devotional painting, gold rim lighting, intricate detail, vertical composition."

    shot = compose_shot(scene)
    # Repeating the names in a second cast list often creates an extra figure.
    if script.get("topic_title")=="Krishna subdues Kaliya":
        shot=re.sub(r"(?i)(?:young )?(?:lord )?krishna\b","one small blue child Krishna in yellow dhoti with peacock feather",shot)
        shot=re.sub(r"(?i)(?:giant )?(?:multi-hooded )?(?:serpent )?kaliya\b","giant black multi-hooded cobra",shot)
        if "dancing" in shot.lower() and "hood" in shot.lower():
            shot="Dynamic side view, one small blue child Krishna dancing barefoot atop raised black cobra hoods, one knee raised, yellow dhoti, peacock feather, splashing Yamuna river"
    else:
        for entry in cast_details(script,scene).split("; "):
            name,sep,detail=entry.partition(": ")
            if sep:
                # Keep the verb and location intact before adding cast detail.
                if re.search(r"\b"+re.escape(name)+r"\b",shot,re.I):
                    shot+=". "+name+": "+" ".join(detail.split()[:9])
    close="Wide view, " if framing(scene).startswith("Full body") else "Close view, "
    angle=("","Side view, ",close,"Low angle, ")[scene.get("_variant",0)%4]
    return f"{angle}{shot}. Vibrant Indian devotional painting, golden rim light, jewel colours."


def _save(data, path):
    open(path, "wb").write(data)
    return True

# ---------------------------------------------------------------- tier 1: Cloudflare
flux_limited=False

def cloudflare(script, paths, seed):
    global flux_limited
    import workers_budget
    import backup_ai
    if flux_limited or backup_ai.exhausted or not (CF_ACCOUNT_ID and CF_API_TOKEN):
        return
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    hdr = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    fails = 0
    for i, sc in enumerate(script["scenes"]):
        got = False
        try:
            prompt = full_prompt(script, sc)
            if "flux_" in Path(paths[i]).name:
                prompt = sc["image_prompt"] + ". " + prompt
            body = {"prompt": "Center all subjects in the middle half of the canvas. "+prompt,
                    "steps": 6, "seed":(int(seed)+i)%2147483647}
            if not workers_budget.reserve():
                return
            r = requests.post(url, headers=hdr, json=body, timeout=(15, 90))
            if r.ok and r.json().get("result", {}).get("image"):
                got = _save(base64.b64decode(r.json()["result"]["image"]), paths[i])
            elif r.status_code in (400,429) and (workers_budget.quota_response(r) or r.status_code==429):
                flux_limited=True
                return
            else:
                print(f"[img] cloudflare scene {i + 1}: HTTP {r.status_code}")
        except (requests.RequestException, ValueError, OSError) as e:
            print(f"[img] cloudflare scene {i + 1}: {type(e).__name__}")
        fails = 0 if got else fails + 1
        if not got and fails >= 2:
            print("[img] cloudflare giving up"); return

# ---------------------------------------------------------------- tier 2: Pollinations (paced, with circuit breaker)
def pollinations(script, paths, seed):
    fails = 0
    for i, sc in enumerate(script["scenes"]):
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(full_prompt(script, sc))
        got = False
        for attempt in range(2):
            try:
                r = requests.get(url, params={"width": W, "height": H, "nologo": "true", "seed": seed, "model": "flux",
                                              "enhance": "false"}, timeout=(10, 75))
                if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                    got = _save(r.content, paths[i]); break
                print(f"[img] pollinations scene {i + 1}: HTTP {r.status_code}")
                if r.status_code in (401,402,403,429):
                    return
            except requests.RequestException as e:
                print(f"[img] pollinations scene {i + 1}: {type(e).__name__}")
            time.sleep(8)
        fails = 0 if got else fails + 1
        if fails >= 2:
            print("[img] pollinations giving up"); return
        time.sleep(3)

# ---------------------------------------------------------------- tier 3: local Stable Diffusion on the runner
_pipe = None
def _local_pipe():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import DiffusionPipeline
        torch.set_num_threads(os.cpu_count() or 4)
        p = DiffusionPipeline.from_pretrained("SimianLuo/LCM_Dreamshaper_v7", torch_dtype=torch.float32)
        p.set_progress_bar_config(disable=True)
        _pipe = p
    return _pipe

def local_sd(script, paths, seed):
    if env("LOCAL_IMAGES", "1") == "0":
        return
    try:
        import torch
        import cv2
        import numpy as np
        pipe = _local_pipe()
        faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except Exception as e:
        print("[img] local model unavailable:", type(e).__name__, str(e)[:160]); return
    for i, sc in enumerate(script["scenes"]):
        try:
            cast = sc.get("characters", [])
            for attempt in range(3):
                g = torch.Generator("cpu").manual_seed(seed + i + attempt * len(paths))
                img = pipe(prompt=short_prompt(script, sc), num_inference_steps=6, guidance_scale=8.0,
                           width=512, height=768, generator=g).images[0]
                grey = np.asarray(img.convert("L"))
                if cast and len(faces.detectMultiScale(grey, 1.12, 6, minSize=(50, 50))) > len(cast):
                    print(f"[img] scene {i + 1}: extra visible faces, retrying")
                    continue
                img.save(paths[i], quality=97,subsampling=0)
                print(f"[img] local scene {i + 1}/{len(paths)} done")
                break
        except Exception as e:
            print(f"[img] local scene {i + 1} failed: {type(e).__name__}: {str(e)[:120]}")

# ---------------------------------------------------------------- orchestration
def usable(path):
    try:
        with Image.open(path) as image:
            image.load()
            if min(image.size) < 192:
                return False
            levels = ImageOps.grayscale(image).resize((96, 96)).histogram()
            pixels = sum(levels)
            return sum(levels[30:]) > pixels * 0.10 and max(levels) < pixels * 0.95
    except (OSError, ValueError):
        return False


def portrait_candidate(path):
    """Review the actual composition that will fill the phone screen."""
    if not usable(path):
        return False
    with Image.open(path) as original:
        rgb=ImageOps.exif_transpose(original).convert("RGB")
        width=min(rgb.width,round(rgb.height*9/16))
        height=min(rgb.height,round(width*16/9))
        if width<400 or height<700:
            return False
        if rgb.size==(width,height):
            return True
        frame=ImageOps.fit(rgb,(width,height),method=Image.Resampling.LANCZOS)
    frame.save(path,quality=97,subsampling=0)
    return usable(path)


def reviewed(script, indexes, paths, *, review=None):
    """Review actual images in small batches, retaining only clearly matching scenes."""
    approved = set()
    for start in range(0, len(indexes), 2):
        group = indexes[start:start + 2]
        parts = []
        for i in group:
            scene = script["scenes"][i]
            desc=f"Scene {i+1}: {scene['narration']} | {full_prompt(script, scene)}"
            buf = io.BytesIO()
            with Image.open(paths[i]) as image:
                image.thumbnail((512, 768))
                pair,criteria=art_reference.compare(script,scene,image.convert("RGB"))
                pair.save(buf,"JPEG",quality=91)
            parts.append({"text":desc+criteria})
            parts.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}})
        prompt = ("Inspect the actual images against each scene's narration, action and cast. "
                  "Accept only if visible action and setting match, and any depicted Hindu deity is "
                  "recognizable in the correct form, with appropriate age, features and attributes. "
                  "Reject dark blanks, placeholder cards, incorrect anatomy, generic people substituted "
                  "for gods, mismatched props, cropped heads, doubled bodies and unrelated seated portraits. "
                  "For full-body walking and dancing shots verify both feet remain inside the frame, "
                  "the weight-bearing foot meets the stated surface and the pose shows the requested action. "
                  "Trace each arm from shoulder through elbow to hand. Reject floating hands, disconnected limbs and extra people. Verify physical contact and exact positions. Reject a missing interaction even if the art is beautiful. Return JSON with approved as a list of accepted scene numbers.")
        prompt += (' Reject swapped identities, including Krishna blue skin transferred to a defeated opponent. '
                   'Return JSON {"approved":[],"repairs":{}}. Use only accepted integer IDs in approved. '
                   'For each rejected ID supply a short corrected English drawing instruction in repairs keyed by its '
                   'scene number. Focus on one decisive action, exact cast, clothing and props, with clear left/right positions.')

        res = (review or gemini_json)(prompt, lambda r: isinstance(r.get("approved"), list) and
                          all(type(n) is int and n in [i+1 for i in group] for n in r["approved"]),
                          temperature=0, image_parts=parts)
        approved.update(n-1 for n in res["approved"])
        hints=res.get("repairs")
        if isinstance(hints,dict) and isinstance(script.get("_redraw"),dict):
            for i in group:
                hint=hints.get(str(i+1))
                if i not in approved and isinstance(hint,str) and 10<=len(hint.strip())<=650:
                    script["_redraw"][str(i)]=hint.strip()
    return approved


def shot_order(script):
    """Prioritize the first deity appearance and interactions before establishing shots."""
    scenes=script["scenes"]
    return sorted(range(len(scenes)), key=lambda i: (
        not bool(art_reference.match(script,scenes[i])),
        not bool(scenes[i].get("characters"))))


def approved_shots(script,indexes,paths):
    accepted=reviewed(script,indexes,paths)
    for i in sorted(accepted):
        scene=script["scenes"][i]
        if not art_reference.match(script,scene) or len(scene.get("characters",[]))<2:
            continue
        # Check the full candidate alone so a good guide cannot mask a bad hand or extra actor.
        with Image.open(paths[i]) as image:
            image.thumbnail((640,800))
            buf=io.BytesIO()
            image.convert("RGB").save(buf,"JPEG",quality=92)
        text=(f"Scene {i+1}: Inspect the depicted interaction: {scene['image_prompt']}. "
              "Trace visible hands to wrists, elbows and shoulders. Verify contact with the correct person or object. "
              "Reject detached or extra limbs, duplicate people, and a character standing idle instead of acting.")
        parts=[{"text":text},{"inlineData":{"mimeType":"image/jpeg","data":base64.b64encode(buf.getvalue()).decode()}}]
        result=gemini_json("Audit anatomy and the exact interaction. Return JSON with approved containing only "
                           f"the integer {i+1} if correct, otherwise an empty list.",
                           lambda r:isinstance(r,dict) and r.get("approved") in ([],[i+1]),
                           temperature=0,image_parts=parts)
        if not result["approved"]:
            print("[img] interaction needs repair",i+1)
            accepted.discard(i)
    return accepted


def generate_all(script, seed, workdir):
    scenes = script["scenes"]
    art_dir = ART_DIRS.get(script.get("topic_title"))
    if art_dir and all("art_id" in sc for sc in scenes):
        paths = [str(Path(__file__).parent / "assets" / art_dir / f"{int(sc['art_id']):02}.jpg") for sc in scenes]
        if all(usable(path) for path in paths):
            return paths
        raise RuntimeError("Devotional storyboard contains a missing or unreadable illustration")
    import checkpoint
    root = checkpoint.art(script)
    out = [None] * len(scenes)
    if root:
        for i in range(len(scenes)):
            saved=root/f"{i}.jpg"
            if not (root/f"{i}.retry").exists() and saved.is_file() and usable(saved):
                out[i]=str(saved)
        print("[resume] approved images restored",sum(bool(path) for path in out))
    # First pass is sequential so the next shot can reuse an approved cast reference.
    import backup_ai
    from portrait_model import PortraitModel
    model=PortraitModel(CF_ACCOUNT_ID,CF_API_TOKEN)
    for i,path in enumerate(out):
        if path:
            model.remember(scenes[i],path)
    run_seed=int(seed)+int(os.getenv("GITHUB_RUN_ID","0"))%1000003
    order=shot_order(script)
    for attempt in range(2):
        for i in order:
            scene=scenes[i]
            if backup_ai.exhausted or not model.left or model.failures>=2:
                break
            if out[i]:
                continue
            path=f"{workdir}/klein_{attempt}_{i}.jpg"
            prompt=full_prompt(script,scene)
            if attempt:
                prompt=short_prompt(script,dict(scene,_variant=1))
            # A rejected reference can lock in the previous location or pose.
            # Keep the original cast in the text and review, omit the image on retry.
            guide=art_reference.guide(script,scene)
            kwargs={"guide":guide} if guide else {}
            if guide and attempt:
                prompt=compose_shot(scene)+". "+cast_details(script,scene)+". Gold and sapphire, dynamic Indian temple painting, complete figures."
            if not model.draw(scene if not attempt else {},prompt,path,run_seed+i+1009*attempt,**kwargs):
                continue
            if portrait_candidate(path) and i in approved_shots(script,[i],{i:path}):
                checkpoint.remember(root,i,path)
                model.remember(scene,path)
                out[i]=path
    for name, provider in (("cloudflare", cloudflare), ("flux_retry", cloudflare),
                           ("pollinations", pollinations),
                           ("local", local_sd), ("local_retry", local_sd),
                           ("repair_one",local_sd), ("repair_two",local_sd)):
        pending = [i for i, path in enumerate(out) if path is None]
        if not pending or (name.startswith("repair_") and len(pending)>3):
            break
        paths = {i: f"{workdir}/{name}_{i}.jpg" for i in pending}
        # A later batch restores the same story. Don't regenerate rejected artwork from identical seeds.
        offset=2048 if name=="flux_retry" else 0
        if provider is local_sd:
            offset=int(os.getenv("GITHUB_RUN_ID","0"))%1000003 + 10007*int(os.getenv("GITHUB_RUN_ATTEMPT","1"))
            offset+=dict(local=0,local_retry=10007,repair_one=20014,repair_two=30021)[name]
        for file in paths.values():
            Path(file).unlink(missing_ok=True)
        batch=[dict(scenes[i]) for i in pending]
        if provider is local_sd:
            variant=("local","local_retry","repair_one","repair_two").index(name)
            rewrites=repair_shots(script,pending) if name=="repair_one" else {}
            for i,sc in zip(pending,batch):
                sc.update(_variant=variant,_shot=rewrites.get(str(i)))
        provider(dict(script, scenes=batch), list(paths.values()), (int(seed) if provider is local_sd else run_seed) + offset)
        candidates = [i for i in pending if portrait_candidate(paths[i])]
        print(f"[img] {name}: reviewing {len(candidates)} usable images")
        for start in range(0,len(candidates),2):
            for i in approved_shots(script, candidates[start:start+2], paths):
                checkpoint.remember(root,i,paths[i])
                out[i] = paths[i]
    missing = [str(i + 1) for i, path in enumerate(out) if not path]
    if missing:
        raise RuntimeError("Could not verify illustrations for scenes " + ", ".join(missing))
    return out
