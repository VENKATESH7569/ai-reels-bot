"""Only fixed descriptions and numeric scene IDs may leave the job logs."""
import os
import re
import json
import subprocess
from checks import gh, alert


def reason(log):
    missing_clip=re.search(r"No matching motion clip for scene ([0-9]+)",log)
    if missing_clip:
        return "No matching animated video passed review for scene "+missing_clip[1][:2]+". Upload held."
    if "Runner model output failed validation" in log and ("write_standalone" in log or "validation for story" in log):
        cause = "Gemini timed out or returned HTTP 503. " if re.search(r"\[gemini\].*(503|ReadTimeout)",log) else ""
        return cause + "The backup story failed validation. Video generation stopped before either upload."
    match=re.search(r"Could not verify illustrations for scenes ([0-9, ]+)",log)
    if match:
        return "Illustration review failed for scene(s) "+match[1][:40].strip()+". Rendering stopped before upload."
    for pattern,message in [
        ("GPU quota unavailable","Free video generation quota exhausted. No verified replacement clip available."),
        ("Clip review unavailable|Unverified motion scene","A motion clip could not be verified. Upload held."),
        ("Natural Telugu narration unavailable|outside natural tempo adjustment|expected 75 to 85 seconds",
         "The narrator could not produce a safely timed 75–85 second video. Rendering stopped before upload."),
        ("Runner model output failed validation","The local AI response failed validation."),
        ("No usable character joints","The artwork had no reliable character poses to animate. The video was held for a fresh render."),
        ("slot already reserved","The slot is already reserved. Check existing posts before retrying."),
        ("5258005|Meta API access blocked","Meta blocked Instagram API access."),
        ("Scheduled upload incomplete. Missing: youtube","YouTube did not confirm the upload. Instagram may still be scheduled."),
        ("Unmatched Reel","Another Reel was found on Instagram. The duplicate check stopped publication."),
        ("connection does not match","Windsor did not confirm the expected Instagram profile."),
        ("checksum mismatch|Saved story changed","The saved video failed its integrity check."),
        ("Public video URL unavailable|could not push video","Instagram could not be given a working video URL."),
        ("Missing publication receipt|execute_action|ReadTimeout","Delivery was not confirmed. Check for an existing post before retrying."),
        ("Windsor","Windsor access or the Instagram history check failed."),
        ("RESOURCE_EXHAUSTED|quota exceeded","The provider reported a quota limit."),
        ("overloaded|UNAVAILABLE","The provider reported a service outage or overload."),
        ("black frame|black screen","The video failed the black frame check."),
    ]:
        if re.search(pattern,log[-3500:],re.I):
            return message
    return "The job stopped without a recognized error. Open the linked run to inspect the failed step."


def notify(repo,slot,instagram=False):
    job="morning-release" if instagram else "make-and-post"
    detail="The Instagram release job failed." if instagram else "The video preparation or upload job failed."
    try:
        base=f"repos/{repo}/actions"
        jobs=json.loads(gh("api",f"{base}/runs/{os.environ['GITHUB_RUN_ID']}/jobs"))["jobs"]
        failed=next(j for j in jobs if j["name"]==job and j["conclusion"]=="failure")
        # Some runner logs contain ANSI color sequences. Capture only, never print or forward raw logs.
        detail=reason(gh("api",f"{base}/jobs/{failed['id']}/logs","--allow-escape-sequences"))
    except (ValueError,KeyError,StopIteration,subprocess.SubprocessError):
        detail+=" GitHub has no error details available yet."
    platform="Instagram" if instagram else "YouTube and Instagram workflow"
    title=f"Posting failed | {platform} | {slot} IST"
    if "clip" in detail.lower() or "quota" in detail.lower():
        title+=" | "+detail.split(".")[0][:85]
    alert(repo,title,"**Reason** — "+detail+"\n\nCheck platform receipts before rerunning. A partial upload may already be live.")
