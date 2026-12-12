# How to get every key (do this BEFORE running setup.bat)

Have these ready: Gemini API key, YouTube Client ID + Secret, and (for Instagram) Meta App ID + App Secret + Graph Explorer token.
You can skip YouTube or Instagram if you only want one platform.

## Do the keys expire?
| Item | Lasts | What can break it |
|---|---|---|
| Gemini key | No expiry | You delete it, or Google changes free-tier limits |
| YouTube refresh token | Long-term **if the OAuth app is set to "In production"** (step 2.4). In "Testing" mode it dies after 7 days | Revoking access, changing the Google password, deleting the Cloud project |
| Instagram Page token | Does not expire by time | Changing the Facebook password, removing the app, unlinking Page/Instagram, converting the account back to personal |
| GitHub schedule | Runs forever | GitHub pauses schedules in a public repo with 60 days of no activity. The bot commits `posted.json` on every post, which should keep it active. Check the Actions tab now and then |

So you do not rotate keys on a timer. If posting ever stops, open the Actions tab, read the failed run, and re-run setup.bat to refresh only the key that broke.

---
## 1. Gemini API key (free, 2 minutes)
1. Open https://aistudio.google.com/apikey and sign in with Google.
2. Click **Create API key** (pick or create a project if asked).
3. Copy the key. No credit card needed.

## 2. YouTube: Client ID and Client secret (~10 minutes)
1. Go to https://console.cloud.google.com, click the project picker at the top, then **New project**, name it, **Create**.
2. Menu -> **APIs & Services -> Library**, search **YouTube Data API v3**, click **Enable**.
3. Menu -> **APIs & Services -> OAuth consent screen** (may be called *Google Auth Platform*). Click **Get started**:
   - App name: anything. Support email: yours.
   - Audience: **External**. Contact email: yours. Accept, **Create**.
   - Under **Audience**, add your own Google address as a **Test user**.
4. Still under **Audience**, click **Publish app -> Confirm** so the status is **In production**. This is what stops the token expiring after 7 days.
5. Go to **Clients** (or **Credentials -> Create credentials -> OAuth client ID**). Application type: **Desktop app**. Name it, **Create**.
6. Copy the **Client ID** and **Client secret**. Setup.bat will ask for them, then open a browser for you to sign in with the account that owns the channel.
7. **Public uploads:** videos uploaded by a brand-new API project are forced to **Private** until Google audits it. Submit the free form at https://support.google.com/youtube/contact/yt_api_form (explain it is your own channel's upload automation). Until approval, open YouTube Studio and set the videos to Public by hand. I can't tell you how long Google takes.

## 3. Instagram: Meta App ID, Secret and token (~20 minutes)
1. **Professional account:** Instagram app -> Settings -> *Account type and tools* -> **Switch to professional account** -> Creator (or Business).
2. **Facebook Page:** create one at https://www.facebook.com/pages/create (any name).
3. **Link them:** Instagram -> Edit profile -> **Page** (or Facebook Page -> Settings -> Linked accounts -> Instagram) and connect.
4. **Meta developer app:** go to https://developers.facebook.com, register as a developer, **My Apps -> Create app**. Choose the use case **Other**, app type **Business**, give it a name, **Create**.
5. In the app dashboard add the **Instagram** product / use case (*Manage messaging and content on Instagram*). Meta moves menus around often; if you can't find it, search the dashboard for the permission names below.
6. **App ID and secret:** App settings -> **Basic**. Copy **App ID**, click **Show** next to **App Secret** and copy it.
7. **Token:** open https://developers.facebook.com/tools/explorer
   - Meta App: select your app. User or Page: **Get User Access Token**.
   - Tick permissions: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
   - Click **Generate Access Token**, and in the popup select your **Page and your Instagram account**.
   - Copy the token.
8. Give App ID, App Secret and this token to setup.bat. It converts them into a non-expiring Page token and finds your Instagram ID for you.

You don't need App Review: your own account works while the app is in Development mode with you as admin.

## 4. Optional keys
- **Pexels (image fallback):** https://www.pexels.com/api/ -> sign up -> request API key -> copy it. Instant and free.
- **YouTube Data API key (trend inspiration):** Cloud Console, same project -> **APIs & Services -> Credentials -> Create credentials -> API key**. Copy it.

- **Cloudflare Workers AI (RECOMMENDED, free, best visuals):** FLUX-1-schnell images, far better than the backup models.
  1. Sign up free at https://dash.cloudflare.com (no card needed).
  2. Account ID: open **Workers & Pages** (or the account home) and copy the **Account ID** shown on the right side.
  3. API token: top-right profile icon -> **My Profile -> API Tokens -> Create Token** -> use the template **Workers AI** -> Continue -> Create Token -> copy it (shown once).
  4. Run `setup.bat` and paste them when it asks, or add GitHub Secrets named `CF_ACCOUNT_ID` and `CF_API_TOKEN`.
  The free daily allowance should cover about 100 images a day; the bot uses roughly 16 per video.
