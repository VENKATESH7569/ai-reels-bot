# Daily character animation – 3D and shadow theatre

The hosted render installs the locked Three.js dependency and ModernGL with Mesa EGL.
The project converts English scene prompts into a restricted cast, action, prop and location
for each narration duration. It never executes code from prompts. Catalogue beats have
explicit role assignments. New stories share motion cycles and stylized figures. Unrecognized
details can be simplified or omitted. The renderer cannot infer arbitrary new anatomy or
precise choreography. No Claude installation, external skill download or laptop GPU is used.

The 3D pass has a 12 minute budget. On setup, render or motion validation failure, the
entire film is rebuilt with the previous shadow theatre renderer. Set the repository variable
DISABLE_STAGE_3D=true to use shadow theatre only. Prepared uploads keep their original files.
Check animation_engine in the generated script for project-3d or project-2d.

Run “Check 3D animation without publishing” to render an 80-second Telugu rehearsal from new
scene descriptions on Linux. A manual run on main uses Gemini Achird and the project score. Branch checks test the visuals only. Neither path has publishing credentials.
On Linux with the existing media dependencies, run bash stage3d/install.sh then
RENDER_STAGE_TEST=rehearsal python -m unittest test_stage3d.

## Existing publishing and fallback

The hosted daily batch prepares both Telugu episodes on GitHub Actions. Preparation windows are 04:00, 05:00 and 06:00 IST. The intended release times are 07:45 and 20:00 IST. These jobs work with the laptop off. Keep DAILY_BATCH_ENABLED enabled and platform and Gemini credentials current. Slot reservations and separate Instagram publishing tags guard against duplicates. Check the publishing-state branch and platform status before retrying an uncertain upload.

The reels.yml render step sets REQUIRE_MOTION_CLIPS=1 and SHADOW_THEATRE=1. The fallback draws animated actors in ink and gold, including a custom Narasimha sequence with a procedurally drawn pillar. The 16 built-in stories have scripted choreography. Additional stories use live_stage to interpret supported actors, settings, props and actions. Different stories may reuse movements. This path needs no Pinterest access, private artwork or local GPU.

Telugu devotional narration uses Gemini Achird on every attempt. If narration or motion checks fail, inspect the run before retrying. The scheduler can retry missing work. Existing prepared videos keep their original audio and frames.

For a non-publishing check, run reels.yml with dry_run=true, mode=auto and language=te. Download the reel artifact and check the scene timing, narration and motion. Run python -m unittest test_shadow_stage test_narration test_cloud_animation for local coverage.

## Optional legacy illustration motion

GitHub Actions installs requirements-motion.txt for new renders and enables AUTO_CHARACTER_MOTION. The CPU renderer in story_motion.py estimates poses, separates visible parts and rotates them around detected joints. Results vary by illustration. A shot can have only a head turn or use camera motion when the pose is unclear. A video with zero articulated shots fails before upload. The next batch attempt can regenerate up to three illustrations. Replaying an already prepared file preserves its original frames.

Run the **Test automatic character animation** workflow to check five example scenes without publishing. The test also exercises the custom poses when the owner has configured the encrypted layers.

## Krishna and Kaliya

The supplied 1330 × 1182 storyboard uses four columns and two rows. The masks, bone pivots and action timing are specific to these poses. The original storyboard stays local. The owner’s workflow restores 16 prepared layers from a pinned, encrypted bundle with the KALIYA_RIG_KEY repository secret. Forks without that secret and stories with different actions use automatic pose detection. Keep decrypted layers out of version control.

## Local rendering

Install the normal project dependencies. The Windows preview also uses uharfbuzz, freetype-py, imageio-ffmpeg and the Nirmala UI Bold font. Prepare clean plates once with [LaMa FP32](https://huggingface.co/Carve/LaMa-ONNX/tree/c3c0c9e468934d62e79c329e35d82dd09ff8c444). The preparer checks the weight digest before inference.

```powershell
python kaliya_art.py storyboard.png private-art/kaliya lama_fp32.onnx
python kaliya_preview.py private-art/kaliya source-folder preview.mp4
```

The source folder for this exact edit must contain the 44-second project render reel.mp4 and its matching script.json with Telugu caption cues. The preview reuses its audio. This command has no upload or scheduling capability.

For new project renders, video.py uses local layers in private-art/kaliya or KALIYA_ART_DIR only when the episode and scene descriptions match. It maps the actions to the new narration durations. Other stories and runners without these layers keep their existing visual pipeline. The custom rig moves rigid parts at their joints. Small seams are possible where the original drawing hides a body part. It does not synthesize unseen viewpoints.

## Free account quota

In the scheduled workflow, backup text and visual review run on the GitHub CPU after Gemini. Workers AI is reserved for images. A shared maximum of 12 Cloudflare image calls applies per staged slot per UTC day, persisted in the failed-render checkpoint. The ledger resets at UTC midnight. Code 4006 suppresses further calls for the saved slot until reset. Cache eviction, new slots and independent tools can still use the account's shared allowance. A local render using the prepared layers skips illustration requests entirely.
