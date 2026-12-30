# The challenge | project preview

This is an isolated action edit of the existing Telugu duel. No publisher or scheduling entry points. The local action kit includes the existing WAV, captions, cast and depth, two Wan-generated action clips, and memory inserts. There are no API keys. No network calls are required to rerender after installing dependencies.

Use Python 3.12 with numpy, pillow, imageio-ffmpeg and opencv-python-headless. On Windows install Nirmala UI and a C++17 compiler, or pip install ziglang==0.14.1. Run in the unpacked kit directory:

    python -m ziglang c++ -O3 -std=c++17 -nostdlib++ -shared stage.cpp -o stage.dll
    python action.py
    python check_action.py

On Linux build with g++ -std=c++17 -O3 -shared -fPIC stage.cpp -o stage.so. Install Noto Sans Telugu and replace Nirmala UI in duel.ass with Noto Sans Telugu. Outputs Kurukshetra.mp4, action.ass, master.wav and action-review.jpg. The original dialogue mix stays intact. Scripts use the precise input timings and pixel locations of this cast.

For new inputs only: the repository module experiments.duel.motion_test uses motion_clips.wan_segment with the project's Cloudflare-generated cast references. Run from the repo with python -m experiments.duel.motion_test PATH_TO_KIT 0 1. Only missing clips are requested. Wan generation depends on free GPU capacity. The two motion inserts are 480 x 832 at 16 fps, motion-compensated and upscaled into the 720 x 1280, 24 fps edit. Dialogue uses a C++ depth mesh with amplitude and spectral controls for the lips. This is not phoneme tracking or a full-body skeletal system. The Abhimanyu cutaways are individual depth-animated plates generated with memory.py and planes.py. Source depth model details are in CINEMA.md.
