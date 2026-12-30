# Karna and Arjuna performance preview

This experiment renders one 36-second Telugu exchange. It has no publishing step.
The two actors alternate across six voice takes. Ditto animates their faces,
Wan supplies two bow draws, and clash.cpp draws the arrow impact and lighting.
The close-ups reuse two portraits. Gestures and scenery are not generated anew for each line.

## Replay with the local kit

Extract the ZIP to a writable folder and run these commands there using Python 3.11.
Windows needs Nirmala UI. Linux needs g++ and a Telugu font such as Noto Sans Telugu
(substitute the installed font name in duel.ass).

    python -m pip install numpy opencv-python-headless imageio-ffmpeg ziglang==0.14.1
    python build_performance.py . --offline

The build reads cast/, poses/, film/, move0.mp4, move1.mp4, duel.wav and duel.ass.
Keep those inputs together. It recompiles the C++ library and replaces Karna-Arjuna.mp4,
performance-review.jpg and intermediate files. The checks decode the export,
measure audio across all 12 caption intervals, and scan for freezes and black frames.
Inspect the review sheet and watch the movie to assess acting and sync.

## Regenerating actor frames in the repository

Use a separate working directory with the same cast, voice mix, subtitles and action inputs
plus the original six untrimmed mono recording files audio/takes/0.wav through 5.wav.
Use a fresh poses/ and film/ for changed inputs. Timing and facial masks are specific to this cast.
Put antgroup/ditto-talkinghead revision c3e47eee2e626500017a0556b470d6d4182f85e8
on PYTHONPATH with its CPU dependencies including torch, onnxruntime, librosa and scipy.
neural.py downloads ONNX weights from digital-avatar/ditto-talkinghead on Hugging Face.
Check upstream model terms before reuse. Run from the repository root.

    python experiments/duel/build_performance.py PATH_TO_WORK

If action clips are absent, the online build attempts the motion_test provider.
New Wan generation depends on external GPU availability. The offline kit contains
the rendered intermediate assets and requires no model service or API credentials.
