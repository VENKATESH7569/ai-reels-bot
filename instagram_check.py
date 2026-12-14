"""Verify account identity and media processing without publishing."""
import os
import time

import requests

expected = os.environ["IG_EXPECTED_USERNAME"]
token = os.environ.get("IG_DIRECT_TOKEN") or os.environ["IG_ACCESS_TOKEN"]
headers = {"Authorization": "Bearer " + token}
routes = [("https://graph.facebook.com/v24.0", os.environ["IG_USER_ID"], "id,username", token),
          ("https://graph.facebook.com/v27.0", os.environ["IG_USER_ID"], "id,username", token)]
base = routes[0][0]
for endpoint in ("me/permissions", os.environ["IG_USER_ID"] + "/content_publishing_limit"):
    resp = requests.get(f"{base}/{endpoint}", headers=headers, timeout=30)
    doc = resp.json()
    print(endpoint.split("/")[-1], resp.status_code, doc.get("data", doc.get("error", {}).get("code")))
pages = requests.get(base + "/me/accounts", headers=headers, params={
    "fields": "instagram_business_account{username,id},access_token,tasks", "limit": 100}, timeout=30).json()
for page in pages.get("data", []):
    acct = page.get("instagram_business_account", {})
    if acct.get("username") == expected:
        print("Matched linked page, tasks", page.get("tasks"))
        routes.insert(0, (base, acct["id"], "id,username", page["access_token"]))
routes.append(("https://graph.instagram.com/v24.0", "me", "user_id,username", token))
for api, node, fields, auth in routes:
    host = api.split("//")[1]
    headers = {"Authorization": "Bearer " + auth}
    response = requests.get(f"{api}/{node}", params={"fields": fields}, headers=headers, timeout=30)
    account = response.json()
    print(host, "profile HTTP", response.status_code, "Meta code", account.get("error", {}).get("code"))
    if account.get("username", "").casefold() != expected.casefold():
        continue
    print("Confirmed profile", expected, flush=True)
    user_id = account.get("user_id") or account["id"]
    url = "https://raw.githubusercontent.com/VENKATESH7569/ai-reels-bot/032e67912be9ce82e9f66546d98fa4db281be9b3/Govardhana-corrected.mp4"
    response = requests.post(f"{api}/{user_id}/media", headers=headers, data={
        "media_type": "REELS", "video_url": url, "caption": "తెలుగు పురాణ కథ", "share_to_feed": "true"
    }, timeout=60)
    container = response.json()
    if "id" not in container:
        print("Container rejected", response.status_code, container.get("error", {}).get("code"))
        continue
    for _ in range(40):
        status = requests.get(f"{api}/{container['id']}", headers=headers, params={"fields":"status_code"}, timeout=30).json().get("status_code")
        if status == "FINISHED":
            print("Meta finished processing the unpublished reel via", host)
            raise SystemExit(0)
        if status in ("ERROR", "EXPIRED"):
            break
        time.sleep(8)
raise SystemExit("Could not verify a publishable video container")
