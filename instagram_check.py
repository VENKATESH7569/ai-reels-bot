"""Exercise the production preparation path without invoking media_publish."""
import os
import tempfile
from pathlib import Path

import requests

from uploaders import prepare_instagram


def main():
    direct = os.environ.get("IG_DIRECT_TOKEN")
    api = "https://graph.instagram.com/v24.0" if direct else "https://graph.facebook.com/v24.0"
    node = "me" if direct else os.environ["IG_USER_ID"]
    headers = {"Authorization": "Bearer " + (direct or os.environ["IG_ACCESS_TOKEN"])}
    profile = requests.get(f"{api}/{node}", headers=headers, params={"fields": "username"}, timeout=30)
    if not profile.ok:
        error=profile.json().get("error",{})
        print("Profile HTTP",profile.status_code,"code",error.get("code"),"subcode",error.get("error_subcode"),"transient",bool(error.get("is_transient")))
        import re
        message=error.get("error_user_msg") or error.get("message","")
        print("Meta reason",re.sub(r"\S{26,}|[0-9]{6,}", "[redacted]", message)[:230])
        if not direct:
            linked=requests.get(api+"/me/accounts",headers=headers,params={"fields":"instagram_business_account{username}","limit":50},timeout=25)
            print("Matching linked accounts",sum(r.get("instagram_business_account",{}).get("username")==os.environ["IG_EXPECTED_USERNAME"] for r in linked.json().get("data",[])),linked.status_code)
        raise RuntimeError("Profile unavailable before upload")
    if profile.ok and profile.json().get("username") == os.environ["IG_EXPECTED_USERNAME"]:
        recent = requests.get(f"{api}/{node}/media", headers=headers, params={
            "fields": "permalink,caption,timestamp,media_product_type", "limit": 20}, timeout=30)
        print("Recent media lookup HTTP", recent.status_code, flush=True)
        for media in recent.json().get("data", []):
            print(media.get("timestamp"), media.get("media_product_type"), media.get("permalink"),
                  (media.get("caption") or "")[:110].replace("\n", " "), flush=True)
    repo = "VENKATESH7569/ai-reels-bot"
    revision = "032e67912be9ce82e9f66546d98fa4db281be9b3"
    url = f"https://raw.githubusercontent.com/{repo}/{revision}/Govardhana-corrected.mp4"
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "sample.mp4"
        with requests.get(url, stream=True, timeout=60) as response:
            response.raise_for_status()
            with path.open("wb") as dest:
                for chunk in response.iter_content(1024 * 1024):
                    dest.write(chunk)
        prepare_instagram(str(path), {"display_title": "తెలుగు పురాణ కథ", "description": "గోవర్ధన గిరి కథ"}, media_url=url)
    print("The configured account processed the unpublished test reel.")


if __name__ == "__main__":
    main()
