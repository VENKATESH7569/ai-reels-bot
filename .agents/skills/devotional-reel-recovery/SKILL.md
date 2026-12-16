---
name: devotional-reel-recovery
description: Diagnose a missed IST slot in ai-reels-bot, recover reviewed Telugu story frames, inspect captions and audio, and verify authorized YouTube and Instagram delivery.
---

Work from the repository with the matching GitHub remote. Resolve the IST date and slot first. A successful daily timer is evidence of dispatch only. Compare reels.yml jobs, posted.json on main, the reels-slots and instagram-publish tags, current channel feeds and media receipts. Treat an existing claim with missing receipts as ambiguous. Reconcile before any upload. Do not erase a claim to retry.

For saved project artwork, dispatch inspect-scenes.yml with slot YYYY-MM-DD-morning or YYYY-MM-DD-evening. Read progress/story.json, compare each illustration to the narrated action and look for extra limbs, incorrect attributes, reused frames and mismatched age. Use candidates.yml with source set to the inspection run ID for replacements. Inspect the numbered options. Saved numbers are zero-based. For assemble.yml supply story and candidates run IDs and comma-separated file stems in scene order. Rendering does not publish.

Inspect the actual MP4. Check each scene boundary, cover and last frame, and verify the speech/music gap, peak and blank-frame checks. Check Telugu caption pages with their startMs and endMs against rendered speech. The timing approach follows the Remotion captions skill at https://github.com/remotion-dev/remotion/tree/main/packages/skills/skills/remotion-captions and uses the repository FFmpeg renderer. For account reads, resolve the account and date before interpreting Windsor results. Use direct platform data to confirm recent posts when available.

Publish only when requested. Hash the reviewed MP4 with SHA256. For one current eligible late slot run reels.yml once on main with slot, reviewed_run, review_sha and dry_run=false, leaving batch_day empty. Confirm the reviewed story matches the target. Check both platform IDs separately. If an upload response is lost, stop further writes to that platform until reconciled. Report actual links, delays and unresolved failures. Keep credentials in the existing secrets store.
