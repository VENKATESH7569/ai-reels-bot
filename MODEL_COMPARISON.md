# Choosing models for Telugu devotional Shorts and Reels

December 16, 2026 • Target: two vertical stories per day, under one minute each, with the laptop off.

The [Berzaf video](https://youtu.be/XJqrOlR_bzg) lists seven services in its description. I checked those alongside the supplied shortlist. The tables use blind human preference ratings where available. Elo scores only compare entries on the same board. A dash means I found no comparable score for that exact variant. A high score does not establish Telugu pronunciation, mythological accuracy, commercial rights or free API access.

## Production choices

| Stage | Selected approach | Why |
|---|---|---|
| Illustration | [Cloudflare FLUX.2 klein 4B](https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/) | [Lumenfall](https://lumenfall.ai/models/black-forest-labs/flux.2-klein-4b/benchmarks) reports 1212 for text-to-image and 1194 for editing. Its reference input lets us reuse a reviewed face and costume in later shots with a matching cast. |
| Motion | [Depth Anything V2 Small](https://huggingface.co/onnx-community/depth-anything-v2-small) and FFmpeg | The CPU model separates foreground and background for a moving camera. It preserves the supplied artwork. Character limbs and facial expressions do not animate independently. Standard camera moves are the fallback. |
| Speech | Gemini 3.8 Flash TTS, then Flash-Lite and existing fallback voices | The project has successfully rendered Telugu narration with Gemini. Keep one storyteller across scenes, split at pauses, and let the score stay at least 21.5 LU below narration. |
| Music | Existing original score or qualified, credited tracks | Keep speech clear and avoid depending on trial music rights. |

The [Cloudflare allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/) is 10,000 neurons daily across the account, resetting at 05:30 IST. Both early attempts may share yesterday's quota. The 06:00 retry falls after reset. Each render allows up to 12 klein calls. It stops on a rate limit. The existing FLUX.1, Pollinations and local DreamShaper paths can then handle missing scenes. All new images must pass review. The first live klein test returned HTTP 429, so image quality with this account remains unverified.

## Video options

Scores come from [Artificial Analysis text-to-video v2.1](https://artificialanalysis.ai/video/leaderboard/text-to-video). Its leader PixVerse V7 scored 1209. The prices below are benchmark API estimates per finished minute, before discards. An initial grant of credits is insufficient for a recurring schedule.

| Model | Elo | USD/min | Decision for this runner |
|---|---:|---:|---|
| MiniMax H3 768p | 1161 | 4.80 | Strong hosted candidate if a recurring budget becomes available. No compatible GPU runner configured. |
| Seedance 2.5 | 1151 | 34.12 | Close to H3 in blind preference, much higher benchmark cost. |
| PixVerse V6 | 973 | 6.13 | The V7 rating cannot be assigned to V6. |
| Veo 3.1 / Fast | 962 / 950 | 24 / 7.20 | No verified recurring free API allowance for this workload. |
| LTX-2.5 Fast / Pro | 932 / 931 | 7.80 / 10.20 | Local GPU speed and memory would need testing before scheduling. |
| [Wan 2.2 TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B/blob/main/README.md) | — | — | Official example specifies 24 GB GPU memory. Community offload setups may differ. |
| [HunyuanVideo 1.5](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/blob/main/README.md) | — | — | Official minimum with offload is 14 GB GPU memory. |
| [VEED Fabric 1.0](https://api.veed.io/models/fabric-1.0) | — | — | Lip sync is a poor match for a narrator describing changing action. |
| [Renderforest](https://www.renderforest.com/ai-video-generator) / [Firefly](https://helpx.adobe.com/creative-cloud/apps/generative-ai/generative-credits-faq.html) | — | — | Renderforest free export is watermarked 480p. Firefly credits are a scheduling dependency. |

MoneyPrinterTurbo duplicates the project's editing and subtitle stages. ComfyUI, WanGP and Pinokio are tools for running models. Installing a UI does not provide the required compute.

## Speech and music

| Model | Elo | Assessment |
|---|---:|---|
| Eleven v4 Turbo | 1345 | Higher [speech rating](https://artificialanalysis.ai/text-to-speech/leaderboard/provider-voice), but [commercial licensing starts on a paid plan](https://elevenlabs.io/pricing/api). |
| Gemini 3.8 Flash / Lite / 3.1 Flash | 1286 / 1269 / 1219 | Best fit among speech options already configured. These scores are general listener preferences. |
| MiniMax Speech 2.8 HD / Turbo | 1171 / 1150 | No demonstrated advantage for this channel or existing key. |
| Deepgram Flux TTS | 1047 | [Initial credit](https://deepgram.com/pricing) followed by usage pricing. |
| Suno v6 | 1145 | Leads this [instrumental board](https://artificialanalysis.ai/music/leaderboard/instrumental), but [free songs are for noncommercial use](https://help.suno.com/en/articles/9601601). |
| Lyria 3 Pro / MiniMax Music 3.0 | 1072 / 1000 | Instrumental ratings. Pro's score does not rate Lyria 3 Clip. No recurring free commercial workflow verified. |
| ACE Music v1 | 1157 | [Vocal music score](https://artificialanalysis.ai/embed/music-generation-leaderboard/leaderboard/vocals), a different test from instrumental backing. No equivalent finding for Flash. |

Other tools from the video and notes

- [deAPI](https://deapi.ai/pricing) offers $5 to start. [NVIDIA FLUX 3 Image Klein](https://build.nvidia.com/black-forest-labs/flux-3-image-klein) requires a separate integration. Neither has a verified recurring allocation for this account.
- [Groq Orpheus](https://console.groq.com/docs/text-to-speech/orpheus) does not list Telugu. Whisper is useful for transcription, not narration.
- [MOSS-TTS](https://github.com/OpenMOSS/MOSS-TTS/blob/main/README.md), Ultimate TTS Studio and AudioCPP need a verified Telugu voice and runtime test. HeartMuLa and local music weights need a measured CPU render time and output-rights review. Browser offers from Audo, Mellow Studio, AISong, AIMusicGen, FreeMusic AI and Crreo lack a verified unattended workflow here.

## Reproducing the checks

Run `python -m unittest discover`. Use the Portrait model trial workflow with a saved story run to test Cloudflare. For a motion comparison, select benchmark mode in the reviewed-story workflow using the recorded slot's exact script and illustration hashes. The result is a separate benchmark-only artifact that cannot be scheduled. Set `DEPTH_CAMERA=0` to compare standard camera movement.
