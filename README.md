# Auto AI Reels & Shorts Bot

**New installation** — [Create a clean copy for your channel](RECREATE.md). Use this guide for the protected-branch setup. The older Windows wizard below predates the separate publishing-state branch.

[Set up the mobile ReelScope dashboard, automatic metrics and Google profiles](dashboard/README.md). Forks must set their own IG_EXPECTED_USERNAME variable before publishing.

## Advance scheduling

The daily video batch checks the latest saved upload records at 04:00, 05:00 and 06:00 IST. It starts the morning build first when both are missing, then the evening build using fresh story history. Once both videos are staged, later checks skip generation. A failed 06:00 build immediately opens an assigned GitHub issue for that slot. The 07:25 check separately audits preparation. It opens a GitHub issue assigned to the repository owner if any video, YouTube schedule or Instagram container is unconfirmed. A failed Instagram release also raises an issue. Notifications follow GitHub settings. Public issues include only the affected slot, check result and links.

### Catch-up scheduler

GitHub may delay or drop any single `schedule` event, by minutes or by hours, so no build depends on one cron event landing inside a one-hour window. `.github/workflows/catchup.yml` ticks every 10 minutes from 03:37 to 08:27 IST and every 30 minutes until 19:13 IST, then every 10 minutes through 21:13 IST. Each tick runs `python3 batch.py catchup`, which looks only at the IST clock, the saved receipts and the `reels-slots` tags, and dispatches at most one missing build. Ticks are idempotent: they share the `reels-batches` claims used by the 04:00, 05:00 and 06:00 timers, so an armed timer and a tick never build the same attempt twice.

| IST time | Missing slot | Action |
| --- | --- | --- |
| 04:00 to 06:59 | morning, or evening when the morning exists | Same 04:00, 05:00 and 06:00 attempts as the timers, morning first |
| 07:00 to 17:59 | evening | Rebuild with `attempt=recovery`, still staged for 19:30 |
| 07:45 to 11:59 | morning | Late build, published immediately |
| 19:30 to 21:19 | evening | Late build, published immediately |

Morning and evening preparation retries use three-hour windows. Evening posting retries use 30-minute windows until 21:20 IST. Active renders and existing reservations block new attempts. Set the repository variables `LATE_MORNING_UNTIL` or `LATE_EVENING_UNTIL` (HH:MM, IST) to move those limits, or `off` to disable late publishing. A claim is released only when `gh workflow run` itself failed, so a failed lookup cannot burn an attempt. The publishing tags `reels-slots/*` and `instagram-publish/*` are never created or removed by the scheduler. To see what the next tick would do without dispatching, run **Catch-up scheduler** manually with `dry_run` left on.

The project uses Gemini for scripts and image review, with Cloudflare Workers AI Gemma and Llama as backups. On a hosted GitHub runner an on-demand Ollama container can run Gemma 3 4B for text and image checks when cloud requests fail. It binds only to localhost and receives no platform credentials. The runner needs sufficient disk space, CPU time and outbound access to pull the model. Both must pass the same checks. FLUX or a local model generates images. Speech uses Gemini TTS with Edge TTS as backup. YouTube receives private scheduled uploads. Instagram containers are released at 07:45 and 19:30 IST. A partial upload never authorizes a second upload of the whole video. Platform delays, outages and free quotas can affect publication.

For a personal fork, enable Issues, provide CF_ACCOUNT_ID and CF_API_TOKEN with Workers AI access, and set GitHub environment wait timers in minutes for ist-batch-{26,23,20,16,7}h, ist-release-{12,11,10}h and ist-morning-{8,5,2}h (hours times 60), with no wait on ist-morning-ready. Set DAILY_BATCH_ENABLED=true and dispatch Daily video batch with the next IST date within 24 hours. The 04:00 check arms the following date. Cron backups and timers share one claim per date and hour. Manual Auto AI Reels runs default to preview only.

## v4: one complete story per video (no parts)
- **Two posts a day** (07:45 and 19:30 IST) on YouTube and Instagram. Each video is ONE complete story, about 90 to 120 seconds, with a real ending.
- **Content:** Every reel retells a Hindu deity story from an assigned episode in the Bhagavata Purana or Valmiki Ramayana. The bot rotates through the episode list using posted history.
- **Visuals:** Each narration line gets its own 2D devotional illustration. Cloudflare, Pollinations and the local model can fill missing scenes. If all three miss a scene, the reel stops before upload.
- **Voice:** Google Gemini voices with acting directions (backup: Microsoft voices). **Edit:** camera moves, colour grade, shaped Telugu captions, generated music and sound effects.
- Series mode still exists but is OFF. To turn it on, add the repo variable/env `SERIES_ENABLED=1`.
- Manual run: Actions -> Run workflow -> `dry_run=true` builds a video without posting.
- Your own royalty-free music: `assets/music/horror/`, `assets/music/devotional/`, `assets/music/warm/` (check each licence).
- Update an existing install: extract this zip over your old folder, double-click `update.bat`.

## Quick start (Windows)
1. Extract the zip. 2. Follow **GUIDE.md** to get your keys. 3. Double-click **setup.bat**.
It installs what is missing, asks for each key, uploads everything to GitHub and starts a test run.
The manual steps below are only for reference.

## One-time setup (manual, ~30 min)

### 1. GitHub
Create a **public** repo, upload all these files. (Public = free unlimited Actions minutes, and Instagram needs a public video URL.)
Repo -> Settings -> Actions -> General -> Workflow permissions -> **Read and write**.

### 2. Gemini key (free)
https://aistudio.google.com/apikey -> create key -> secret `GEMINI_API_KEY`.

### 3. YouTube
1. https://console.cloud.google.com -> new project -> enable **YouTube Data API v3**.
2. OAuth consent screen: External, add yourself as test user, then click **Publish app** (otherwise the token expires in 7 days).
3. Credentials -> Create OAuth client ID -> **Desktop app** -> copy ID and secret.
4. On your PC: `pip install google-auth-oauthlib` then `python get_youtube_token.py CLIENT_ID CLIENT_SECRET`, log in, copy the refresh token.
5. Secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
6. **Important:** new API projects upload as *private* until Google audits them. Submit the free form: https://support.google.com/youtube/contact/yt_api_form

### 4. Instagram
1. Instagram account -> switch to **Professional (Creator/Business)**, link it to a Facebook Page.
2. https://developers.facebook.com -> create app (Business type) -> add **Instagram Graph API**; permissions `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
3. Graph API Explorer -> generate a user token with those permissions -> exchange for a long-lived token (Access Token Debugger -> "Extend").
4. `python get_instagram_ids.py LONG_LIVED_TOKEN` prints `IG_USER_ID` and a non-expiring `IG_ACCESS_TOKEN`. Save both as secrets.

### 5. Optional secrets
`YOUTUBE_API_KEY` (YouTube trend inspiration), `PEXELS_API_KEY` (free image fallback), 

### Where to keep the keys
Never put keys in the code or commit them. Store them as **GitHub Secrets**:
repo -> **Settings -> Secrets and variables -> Actions -> New repository secret**. Add one per name below (the name must match exactly; paste only the value):

| Secret name | From |
|---|---|
| `GEMINI_API_KEY` | Google AI Studio |
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | Google Cloud + `get_youtube_token.py` |
| `IG_USER_ID`, `IG_ACCESS_TOKEN` | `get_instagram_ids.py` |
| `YOUTUBE_API_KEY`, `PEXELS_API_KEY` | optional |

Secrets are encrypted and hidden in logs. `GITHUB_TOKEN` is created automatically, so you don't add it.
For local testing, set them as environment variables in your terminal instead of writing them into files.

### Languages
Default schedule: 09:30 IST English, 18:30 IST Hindi. For Telugu, uncomment the third cron line in `reels.yml`.
You can also run any language manually: Actions -> Run workflow -> type `en`, `hi` or `te`.

### 6. Run
Actions tab -> **Auto AI Reels** -> Run workflow. After that it runs by itself on the cron schedule in `.github/workflows/reels.yml`.
Test without posting: set `DRY_RUN=1` locally (`python main.py`).

## Copyright safety
- Nothing from other creators is downloaded or re-uploaded; trending videos only inspire a topic.
- Script, voice and images are generated fresh. Music is off by default; only add tracks to `assets/music/` if they are CC0 / royalty-free.
- Uploads are flagged as AI-generated (YouTube synthetic-media setting + #AIgenerated).

## Honest caveats
- Both platforms can limit mass-produced, low-effort content. Keep to 1-2 posts/day and check output occasionally.
- LLM scripts can contain mistakes; the prompt restricts facts to the trend context, but review now and then.
- Free-service names (Gemini model, Pollinations) change over time; adjust `GEMINI_MODEL` or image source if one breaks.
