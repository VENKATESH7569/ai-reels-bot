# Run your own devotional Reels bot

For a contribution, fork the repository and follow [the contribution guide](CONTRIBUTING.md). For an independent channel, use the starter below. It copies committed project files, resets posting history and series progress, and assigns review requests to your GitHub username. Credentials, hosted services, timers, branch rules and private Krishna artwork are separate. The automatic character renderer is included. Check media licences before reuse.

Install Git, Python 3.11 or later, and GitHub CLI. Run these commands with your own GitHub username and the exact name you want for your new repository. Use a personal account for this setup.

```sh
git clone --depth 1 https://github.com/VENKATESH7569/ai-reels-bot.git source
python source/create_starter.py YourUsername/your-reels starter.zip
python -m zipfile -e starter.zip your-reels
cd your-reels
```

## Install the starter

Check that `.github/CODEOWNERS` names you. Sign in to GitHub CLI with permission to create a repository and push workflows. Use the same repository name you supplied above. The following example creates a **public** project. Code, workflow logs, publication receipts and rendered artifacts can be visible to others. Keep credentials outside the repository.

```sh
gh auth login
git init -b main
git add .
git commit -m "Initialize my video automation"
gh repo create YourUsername/your-reels --public --source=. --remote=origin --push
python -c "import subprocess as s; g=lambda *a,**k:s.check_output(['git',*a],**k); tree=g('mktree',input=g('ls-tree','HEAD','posted.json','series.json')).decode().strip(); commit=g('commit-tree',tree,'-m','Initialize empty publishing records').decode().strip(); g('push','origin',commit+':refs/heads/publishing-state')"
```

1. In GitHub Settings enable Actions and Issues. Require one approving code owner on main, dismiss stale approvals and allow your admin account to bypass the review rule. Block deletion and force pushes on both branches. Allow normal Actions writes on publishing-state. Do not merge the data branch into main.
2. In Settings → Secrets and variables → Actions, add the following credentials for your own accounts. Keep automation disabled during setup.

| Purpose | Secrets | Variables |
|---|---|---|
| Gemini and Cloudflare Workers AI | GEMINI_API_KEY, CF_ACCOUNT_ID, CF_API_TOKEN | |
| YouTube | YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, YT_DATA_API_KEY | YT_CHANNEL_ID |
| Instagram through Windsor | WINDSOR_API_KEY | IG_PROVIDER set to windsor, WINDSOR_INSTAGRAM_ACCOUNT set to the numeric account ID, IG_EXPECTED_USERNAME without @ |

Use a YouTube Data API key for statistics and the intended channel's Google desktop OAuth credentials for uploading. The repository includes get_youtube_token.py for initial authorization. Connect your own professional Instagram account in Windsor and check that Reel publishing is available. Free quotas, provider delays and account eligibility may affect performance.

3. In Settings → Environments create these environments with the specified wait timers in minutes. Leave required reviewers off for unattended releases.

| Environment | Minutes |
|---|---|
| ist-batch-26h, ist-batch-23h, ist-batch-20h, ist-batch-16h, ist-batch-7h | 1560, 1380, 1200, 960, 420 respectively |
| ist-release-12h, ist-release-11h, ist-release-10h | 720, 660, 600 respectively |
| ist-morning-8h, ist-morning-5h, ist-morning-2h | 480, 300, 120 respectively |
| ist-morning-ready | 0 |

4. Follow the [ReelScope setup](dashboard/README.md#deploy-your-own-instance) for your own Google sign-in, private analytics Worker and GitHub Pages site. The starter already has blank records. Do not reset a working installation.
5. In Actions run **Test publishing record permissions** and **Verify Windsor publishing access** with the slot blank. Run **Auto AI Reels** with dry_run set to true, language te and mode auto. Inspect the reel artifact before enabling publication.
6. When ready to publish, set DAILY_BATCH_ENABLED to true. Run **Daily video batch** once with the next IST date in YYYY-MM-DD format within 24 hours of 04:00 IST. Check that the timer jobs are waiting. Preparation starts at 04:00, missing work retries at 05:00 and 06:00, and the preparation audit runs at 07:25. Publication targets are 07:45 and 19:30 IST.
7. Inspect **Verify completed releases** and ReelScope after each release. The check looks for a public YouTube video on your channel and an Instagram media receipt. If a receipt is missing, check the platforms before attempting recovery. Keep reservation tags intact.
