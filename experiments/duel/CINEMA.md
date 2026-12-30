# Karna and Arjuna | cinematic portrait test

This experiment is isolated from the publisher. Original artwork came from the project PortraitModel via paint.py and inserts.py. The six Charon and Achird voice takes, mix and captions are from the original dialogue test. The older vector version is preserved on experiment/anime-dialogue.

The local preview kit includes the five generated JPEG plates, two computed depth maps, timed duel.ass and mixed duel.wav. No network, hosted model, compiler subscription or API key is required to replay those inputs. Install Python with numpy, pillow, imageio-ffmpeg and opencv-python-headless. Use Nirmala UI on Windows or install Noto Sans Telugu elsewhere and change Nirmala UI in duel.ass to Noto Sans Telugu. From the extracted kit directory:

    g++ -std=c++17 -O3 -fPIC -shared relief.cpp -o relief.so
    python cinema.py
    python check.py

On Windows compile with clang++ -O3 -std=c++17 -shared relief.cpp -o relief.dll or use the Zig C++ driver. The test writes Duel.mp4 and frames.jpg. The source tree stores code only, the kit stores the media for this specific preview.

To rebuild the depth maps use onnxruntime, place the quantized ONNX model from https://huggingface.co/onnx-community/depth-anything-v2-small/blob/main/onnx/model_quantized.onnx at depth.onnx and run depth.py. For new designs recalibrate eyelids, nose pivot and mouth seam coordinates in relief.cpp. The animated depth surfaces can turn a few degrees. They have no back side or whole-body skeleton. Speech energy and spectral balance animate the jaw and lips without phoneme alignment. This test does not automate new characters or change daily uploads.
