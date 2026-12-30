# Dialogue screen test

Experimental worktree only. The branch variation of voice-preview.yml outputs a review artifact and has no publishing stage. Never promote the workflow over the normal voice preview workflow on main. To generate from scratch on this branch use the voice preview dispatch with source 1. The actor choices are internal to the experiment.

1. The project assembles six fictional lines from the authored Telugu phrase templates in write.py using a fixed seed. It does not rely on an LLM for Telugu grammar. No quotation from the epic or the reference film is intended.
2. The existing voice.gemini_tts function generates individual Karna (Charon) and Arjuna (Achird) takes.
3. Build with g++ -O2 -std=c++17 experiments/duel/duel.cpp -o duel
4. Run python experiments/duel/render.py takes ./duel with numpy, pillow, resvg-py, imageio-ffmpeg and Noto Sans Telugu installed. The input directory contains lines.json and 0.wav through 5.wav. Generated files are Duel.mp4, duel.wav and duel.ass. Windows accepts a compiled duel.exe and uses Nirmala UI.
5. Check the clip before reuse. The 2D C++ vector rigs use a speech envelope for jaw shapes and procedural eye, hair and camera movements. Mouth movement is approximate. Characters, language, shot order and final arrow clash are specific to this preview.
