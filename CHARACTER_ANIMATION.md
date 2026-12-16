# Krishna and Kaliya animation

The supplied 1330 × 1182 storyboard uses four columns and two rows. The masks, bone pivots and action timing are specific to these poses. Other character designs need their own rig. The repository contains code only. The original panels and prepared layers stay local.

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
