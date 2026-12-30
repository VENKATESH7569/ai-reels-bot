# Karna's last battle

A preview only. Telugu adaptation of the Mahabharata, Karna Parva, Ganguli sections
[90](https://indike.org/pramana/in.lit.mahabharata.vyasa~en-ganguli.8.90) and
[91](https://indike.org/pramana/in.lit.mahabharata.vyasa~en-ganguli.8.91).
The opening previews a later event. The dialogue is paraphrased and Karna's death is symbolic.

Extract the local kit into a writable Windows folder with Nirmala UI installed.
Use Python 3.11 and the following commands from that folder.

    python -m pip install numpy opencv-python-headless imageio-ffmpeg ziglang==0.14.1
    python replay_ending.py

The offline kit includes the rendered Wan shots, the FLUX artwork and depth maps,
the two original duel portraits, the earlier memory shots and the new Gemini takes.
The build compiles stage.cpp and clash.cpp and replaces Karna-Final-Battle.mp4,
karna.ass, karna.wav and check-ending.jpg in that directory. Check the last image for
framing, then watch the MP4 to judge motion and speech. The motion in the illustrations
uses a depth projection. Only the bow draws, flight of the arrow and wheel struggle
use Wan. The timing table is specific to these recordings. Re-time it for different takes.
The repository's fall.py and fall_motion.py are source generation experiments and
require external services. Neither is invoked as a generation job during replay.
