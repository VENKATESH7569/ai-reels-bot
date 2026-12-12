"""Run ONCE on your own PC to get the YouTube refresh token.
Usage: python get_youtube_token.py <CLIENT_ID> <CLIENT_SECRET>"""
import sys
from google_auth_oauthlib.flow import InstalledAppFlow
cid, secret = sys.argv[1], sys.argv[2]
flow = InstalledAppFlow.from_client_config(
    {"installed": {"client_id": cid, "client_secret": secret,
                   "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                   "token_uri": "https://oauth2.googleapis.com/token",
                   "redirect_uris": ["http://localhost"]}},
    scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_REFRESH_TOKEN =", creds.refresh_token)
