"""One-click setup wizard (started by setup.bat). Keys are kept in memory only and sent
straight to GitHub Secrets. Nothing is written to disk."""
import os, subprocess, sys, time
import requests

GRAPH = "https://graph.facebook.com/v24.0"

def say(t=""): print(t, flush=True)
def hr(t): print(f"\n{'=' * 66}\n  {t}\n{'=' * 66}", flush=True)

def ask(prompt, optional=False):
    while True:
        v = input(f"{prompt}{' (press Enter to skip)' if optional else ''}: ").strip().strip('"').strip("'")
        if v or optional:
            return v
        say("  This one is required.")

def run(*args, input=None, check=True):
    return subprocess.run(list(args), input=input, text=True, capture_output=True, check=check)

# ---------------------------------------------------------------- 1. Gemini
def step_gemini(secrets):
    hr("1/4  Gemini API key (free)   ->  GUIDE.md section 1")
    say("Create it at https://aistudio.google.com/apikey")
    while True:
        key = ask("Paste your Gemini API key")
        try:
            r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                             params={"key": key}, timeout=30)
        except requests.RequestException as e:
            say(f"  Network problem: {e}"); continue
        if r.ok:
            say("  OK, the key works."); secrets["GEMINI_API_KEY"] = key; return
        say(f"  Key rejected ({r.status_code}). Check you copied the whole key.")

# ---------------------------------------------------------------- 2. YouTube
def step_youtube(secrets):
    hr("2/4  YouTube upload access   ->  GUIDE.md section 2")
    cid = ask("YouTube OAuth Client ID", optional=True)
    if not cid:
        say("  Skipping YouTube."); return
    sec = ask("YouTube OAuth Client secret")
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_config(
        {"installed": {"client_id": cid, "client_secret": sec,
                       "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                       "token_uri": "https://oauth2.googleapis.com/token",
                       "redirect_uris": ["http://localhost"]}},
        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    say("\n  A browser window opens now. Sign in with the Google account that owns your")
    say("  YouTube channel. If it says 'Google hasn't verified this app', click")
    say("  Advanced -> Go to <app name> (unsafe) -> Allow. That is expected: it is YOUR app.\n")
    try:
        creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    except Exception as e:
        say(f"  YouTube sign-in failed: {e}\n  Skipping YouTube. You can re-run setup.bat later."); return
    if not creds.refresh_token:
        say("  Google did not return a refresh token. Skipping YouTube; re-run setup.bat."); return
    secrets.update(YT_CLIENT_ID=cid, YT_CLIENT_SECRET=sec, YT_REFRESH_TOKEN=creds.refresh_token)
    say("  YouTube connected.")

# ---------------------------------------------------------------- 3. Instagram
def step_instagram(secrets):
    hr("3/4  Instagram upload access   ->  GUIDE.md section 3")
    app_id = ask("Meta App ID", optional=True)
    if not app_id:
        say("  Skipping Instagram."); return
    app_secret = ask("Meta App Secret")
    short = ask("Access token from Graph API Explorer")
    r = requests.get(f"{GRAPH}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id,
        "client_secret": app_secret, "fb_exchange_token": short}, timeout=30)
    if not r.ok:
        say(f"  Token exchange failed: {r.text}\n  Skipping Instagram."); return
    long_tok = r.json()["access_token"]
    pages = requests.get(f"{GRAPH}/me/accounts", params={
        "fields": "name,access_token,instagram_business_account{id,username}",
        "access_token": long_tok}, timeout=30).json().get("data", [])
    pages = [p for p in pages if p.get("instagram_business_account")]
    if not pages:
        say("  No Facebook Page with a linked Instagram Professional account was found.")
        say("  Check GUIDE.md section 3 (steps 1-3) and that you ticked the Page AND the")
        say("  Instagram account when generating the token. Skipping Instagram."); return
    pick = pages[0]
    if len(pages) > 1:
        for i, p in enumerate(pages, 1):
            say(f"  {i}) {p['name']}  (@{p['instagram_business_account'].get('username')})")
        pick = pages[int(ask("Which one? number")) - 1]
    ig = pick["instagram_business_account"]
    secrets.update(IG_USER_ID=ig["id"], IG_ACCESS_TOKEN=pick["access_token"])
    say(f"  Instagram connected: @{ig.get('username')}")

# ---------------------------------------------------------------- 4. Optional
def step_optional(secrets):
    hr("4/4  Optional keys   ->  GUIDE.md section 4")
    say("Both are optional. Press Enter to skip each.")
    v = ask("Pexels API key (image fallback)", optional=True)
    if v: secrets["PEXELS_API_KEY"] = v
    v = ask("YouTube Data API key (RECOMMENDED: finds trending Shorts)", optional=True)
    if v: secrets["YOUTUBE_API_KEY"] = v
    v = ask("Cloudflare Account ID (optional, better images)", optional=True)
    if v:
        t = ask("Cloudflare API token (Workers AI)")
        secrets["CF_ACCOUNT_ID"] = v; secrets["CF_API_TOKEN"] = t

# ---------------------------------------------------------------- GitHub
def step_github(secrets):
    hr("Uploading everything to GitHub")
    st = run("gh", "auth", "status", check=False)
    if "workflow" not in (st.stdout + st.stderr):
        say("Adding the 'workflow' permission to your GitHub login...")
        subprocess.run(["gh", "auth", "refresh", "-h", "github.com", "-s", "repo,workflow"])
    run("gh", "auth", "setup-git", check=False)
    login = run("gh", "api", "user", "-q", ".login").stdout.strip()
    name = input("Repository name [ai-reels-bot]: ").strip() or "ai-reels-bot"
    repo = f"{login}/{name}"

    if not os.path.isdir(".git"):
        run("git", "init", "-b", "main")
    if not run("git", "config", "user.name", check=False).stdout.strip():
        run("git", "config", "user.name", login)
        run("git", "config", "user.email", f"{login}@users.noreply.github.com")
    run("git", "add", "-A")
    run("git", "commit", "-m", "Initial commit", check=False)

    exists = run("gh", "repo", "view", repo, check=False).returncode == 0
    if exists:
        vis = run("gh", "repo", "view", repo, "--json", "visibility", "-q", ".visibility").stdout.strip()
        if vis != "PUBLIC":
            if input(f"{repo} is private. Instagram needs a public repo. Make it public? [y/N] ").lower() == "y":
                run("gh", "repo", "edit", repo, "--visibility", "public", "--accept-visibility-change-consequences")
        if "origin" not in run("git", "remote").stdout.split():
            run("git", "remote", "add", "origin", f"https://github.com/{repo}.git")
        p = run("git", "push", "-u", "origin", "main", check=False)
    else:
        p = run("gh", "repo", "create", repo, "--public", "--source=.", "--remote=origin", "--push", check=False)
    if p.returncode:
        say(p.stderr); sys.exit("Could not push to GitHub (see message above).")
    say(f"  Code is on https://github.com/{repo}")

    for k, v in secrets.items():
        run("gh", "secret", "set", k, "--repo", repo, input=v)   # value goes via stdin
        say(f"  secret saved: {k}")
    r = run("gh", "api", "-X", "PUT", f"repos/{repo}/actions/permissions/workflow",
            "-f", "default_workflow_permissions=write", check=False)
    say("  workflow permissions: read and write" if r.returncode == 0 else
        "  (!) Set Settings > Actions > General > Workflow permissions to 'Read and write' manually.")

    say("\nFirst test run:")
    say("  1) Dry run: builds the video, does NOT post (recommended first)")
    say("  2) Real run: builds AND posts now")
    say("  3) Nothing now, wait for the schedule")
    c = input("Choose [1]: ").strip() or "1"
    if c in ("1", "2"):
        time.sleep(5)
        for _ in range(3):
            r = run("gh", "workflow", "run", "reels.yml", "--repo", repo,
                    "-f", "language=te", "-f", "mode=story", "-f", f"dry_run={'true' if c == '1' else 'false'}", check=False)
            if r.returncode == 0: break
            time.sleep(8)
        say("  Started." if r.returncode == 0 else "  Could not start it; use Actions > Run workflow.")
    say(f"\nDONE.  Watch runs here: https://github.com/{repo}/actions")
    say("Dry run video: open the finished run and download the 'reel' artifact to review it.")
    say("From now on it posts automatically (08:00 IST trending remix, 19:30 IST story, both in Telugu).")

def main():
    say("Keys are kept in memory only and sent directly to GitHub Secrets.\n")
    secrets = {}
    step_gemini(secrets)
    step_youtube(secrets)
    step_instagram(secrets)
    step_optional(secrets)
    if not ("YT_REFRESH_TOKEN" in secrets or "IG_ACCESS_TOKEN" in secrets):
        sys.exit("\nNeither YouTube nor Instagram was connected, so there is nothing to post to. Re-run setup.bat.")
    step_github(secrets)

if __name__ == "__main__":
    main()
