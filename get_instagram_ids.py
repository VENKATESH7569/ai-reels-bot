"""Run ONCE. Turns a long-lived Facebook user token into a NON-EXPIRING Page token + your IG user id.
Usage: python get_instagram_ids.py <LONG_LIVED_USER_TOKEN>"""
import sys, requests
tok = sys.argv[1]
r = requests.get("https://graph.facebook.com/v24.0/me/accounts", params={
    "fields": "name,access_token,instagram_business_account", "access_token": tok}).json()
for p in r.get("data", []):
    ig = p.get("instagram_business_account", {}).get("id")
    print(f"Page: {p['name']}\n  IG_USER_ID      = {ig}\n  IG_ACCESS_TOKEN = {p['access_token']}\n")
if not r.get("data"): print(r)
