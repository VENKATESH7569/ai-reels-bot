"""Measure speech and music independently. Keep the voice in front even during pauses."""
import json
import math
import subprocess
from pathlib import Path

VOICE_TARGET = -16.0
MUSIC_GAP = 22.0


def measure(path, ffmpeg="ffmpeg"):
    p = subprocess.run([ffmpeg, "-nostats", "-hide_banner", "-i", str(path), "-vn",
                        "-af", "aformat=channel_layouts=stereo,loudnorm=print_format=json",
                        "-f", "null", "-"], check=True, text=True, capture_output=True)
    stats = json.loads(p.stderr[p.stderr.rindex("{"):].split("}", 1)[0] + "}")
    levels = float(stats["input_i"]), float(stats["input_tp"])
    if not all(map(math.isfinite, levels)):
        raise ValueError("Silent or unreadable audio track")
    return levels


def mix(joined, bed, out, ffmpeg="ffmpeg"):
    voice_i, _ = measure(joined, ffmpeg)
    bed_i, bed_peak = measure(bed, ffmpeg)
    if voice_i < -50:
        raise ValueError("Narration too quiet to normalize safely")
    voice_gain = VOICE_TARGET - voice_i
    music_gain = min(VOICE_TARGET - MUSIC_GAP - bed_i, -26 - bed_peak)
    quiet = Path(joined).with_name("ducked.wav")
    # One constant gain per track keeps the soundtrack from swelling in the gaps.
    filters = (f"[0:a]volume={voice_gain:.3f}dB[key];"
               f"[1:a]aformat=channel_layouts=stereo,volume={music_gain:.3f}dB,"
               "highpass=f=65,equalizer=f=2300:t=q:w=1:g=-3[bed];"
               "[bed][key]sidechaincompress=threshold=0.055:ratio=1.6:attack=12:release=450[quiet]")
    def run(args):
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(joined), *args], check=True)
    run(["-i", str(bed), "-filter_complex", filters, "-map", "[quiet]", "-ar", "44100", str(quiet)])
    quiet_i, quiet_peak = measure(quiet, ffmpeg)
    # Restore audibility after ducking without letting short percussion peaks dominate.
    if quiet_i < VOICE_TARGET - MUSIC_GAP - 1:
        lift = min(12, VOICE_TARGET - MUSIC_GAP - quiet_i)
        balanced = quiet.with_name("balanced.wav")
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(quiet), "-af",
                        f"volume={lift+6.02:.3f}dB,alimiter=limit=0.1:level=false:latency=1,volume=0.5",
                        str(balanced)], check=True)
        quiet = balanced
        quiet_i, quiet_peak = measure(quiet, ffmpeg)
    if quiet_i > VOICE_TARGET - MUSIC_GAP + 0.5 or quiet_peak > -24:
        raise ValueError("Background exceeds speech mix limits")
    filters = (f"[0:a]volume={voice_gain:.3f}dB[voice];"
               "[1:a]afade=t=in:d=0.45,areverse,afade=t=in:d=1.6,areverse[m];"
               "[voice][m]amix=inputs=2:duration=first:normalize=0,"
               "aresample=192000,alimiter=limit=0.68:level=false:latency=1,aresample=48000[a]")
    run(["-i", str(quiet), "-filter_complex", filters, "-map", "0:v?", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", str(out)])
    levels = dict(voice_target=VOICE_TARGET, original_voice_lufs=voice_i,
                  music_lufs=quiet_i, gap_lu=round(VOICE_TARGET-quiet_i, 1))
    print("[mix]", levels)
    return levels

