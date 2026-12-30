# Abhimanyu | offline concept film
Battle.cs generates original 3D frames in memory with a CPU triangle rasterizer. Six workers render 432 x 768 RGB at 24 fps. render.py upscales to 720 x 1280, typesets the supplied Telugu captions and copies the project's existing sound mix. The geometry and the ten cuts are specific to this story. story_plan.py is a separate proposed editorial rotation, not a generator for new scenes.

To recreate locally on Windows, put the project reel.mp4 and script.json from run 52628699902 in input/. Requires Python with imageio-ffmpeg, Nirmala UI and .NET Framework 4.
 
    C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /optimize+ Battle.cs
    python render.py
    python verify.py

No deployment, uploads, or API credentials are included.
