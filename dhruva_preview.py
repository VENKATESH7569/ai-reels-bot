"""Narrate the ten-scene 3D rehearsal. No publication or account access."""

from pathlib import Path
import os
import subprocess
import wave

import audio_mix
import music
import voice

LINES = [
    "ఐదేళ్ల బాలుడు అడవికి ఒంటరిగా ఎందుకు వెళ్లాడు? ఆ చిన్నారి పేరు ధ్రువుడు. అతను ఓ రాజ కుమారుడు.",
    "తండ్రి ఒడిలో కూర్చోవాలనుకున్న ధ్రువుణ్ణి, సవతి తల్లి అడ్డుకుంది. ఆ మాటలు అతని మనసును గాయపరిచాయి.",
    "తల్లి సునీతి చెప్పిన దారి ఒక్కటే. నాయనా, శ్రీహరిని ఆశ్రయించు. ఆయన నీకు దారి చూపుతాడు.",
    "నారదుడు నేర్పిన మంత్రాన్ని ధ్రువుడు ఏకాగ్రతతో జపించాడు. ఓం నమో భగవతే వాసుదేవాయ.",
    "నెలలు గడిచాయి. ఒక రోజు ధ్యానంలో కనిపిస్తున్న శ్రీహరి రూపం అకస్మాత్తుగా మాయమైంది.",
    "కళ్లు తెరిచి చూస్తే, ఇన్నాళ్లూ తన హృదయంలో చూసిన ఆ స్వామి, ఎదురుగా నిలబడి ఉన్నాడు!",
    "ఆనందంతో ధ్రువుడికి మాట రాలేదు. అప్పుడు విష్ణుమూర్తి తన శంఖంతో ఆ బాలుడి చెక్కిలిని మృదువుగా తాకాడు.",
    "అంతే, ధ్రువుడి నోటి నుంచి స్తోత్రాలు పొంగాయి. తాను అడగాలనుకున్న రాజ్యం కూడా చిన్నదిగా అనిపించింది.",
    "స్వామీ, నేను గాజు ముక్క కోసం వెతికాను. కానీ అమూల్యమైన రత్నంలా నువ్వే దొరికావు. ఇంకేం కోరుకోను?",
    "శ్రీహరి ధ్రువుడికి శాశ్వతమైన స్థానాన్ని అనుగ్రహించాడు. అదే ఆకాశంలో మనకు కనిపించే ధ్రువ నక్షత్రం. ఇంటికి తిరిగొచ్చిన ఆ బాలుణ్ణి తల్లి గుండెలకు హత్తుకుంది.",
]


def wav_length(path):
    with wave.open(str(path)) as stream:
        return stream.getnframes() / stream.getframerate()


def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def assemble(script, paths):
    if script.get("narrator") != "Achird" or len(paths) != len(LINES):
        raise ValueError("Missing Achird narration")
    lengths = [wav_length(p) for p in paths]
    if min(lengths) < 0.8 or any(audio_mix.measure(p)[0] < -50 for p in paths):
        raise ValueError("Missing scene speech")
    tempo = sum(lengths) / 80
    if not 0.70 <= tempo <= 1.35:
        raise ValueError("Take too far from natural pacing")
    starts = []
    elapsed = 0
    for i, (src, length) in enumerate(zip(paths, lengths)):
        starts.append(elapsed)
        seconds = length / tempo
        elapsed += seconds
        run(
            "-i",
            f"source-{i}.mp4",
            "-i",
            src,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            f"setpts={seconds/8:.8f}*PTS,fps=24,tpad=stop_mode=clone:stop_duration=0.2",
            "-af",
            f"atempo={tempo:.8f},aresample=44100,apad",
            "-t",
            seconds,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-c:a",
            "pcm_s16le",
            f"take{i}.mkv",
        )
    Path("list.txt").write_text(
        "".join(f"file 'take{i}.mkv'\n" for i in range(len(paths)))
    )
    run("-f", "concat", "-safe", 0, "-i", "list.txt", "-c", "copy", "joined.mkv")
    if script.get("continuous_take"):
        run(
            "-i",
            "joined.mkv",
            "-i",
            script["continuous_take"],
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-af",
            f"atempo={tempo:.8f},aresample=44100",
            "-c:a",
            "pcm_s16le",
            "continuous.mkv",
        )
        Path("continuous.mkv").replace("joined.mkv")
    music.compose(script, starts, elapsed, "bed.wav", gentle=True)
    audio_mix.mix("joined.mkv", "bed.wav", "Dhruva-cloud.mp4")
    loudness, peak = audio_mix.measure("Dhruva-cloud.mp4")
    if not (
        -21 <= loudness <= -12
        and peak < 0
        and 79 <= voice.duration("Dhruva-cloud.mp4") <= 81
    ):
        raise ValueError("Bad audio level or duration")
    print(
        "Achird Telugu", len(paths), "scenes, integrated LUFS", loudness, "peak", peak
    )


def record(script):
    # Keep one performance. The final mix fits it to the 80-second animation.
    scenes = script["scenes"]
    whole = "dhruva.wav"
    if not voice.gemini_tts(
        voice.narration_text(scenes), "devotional", "male", whole, target=75
    ):
        return voice.make_voice(script, ".")
    script["narrator"] = voice.narrator("devotional", "male")
    chunks = voice.split_by_scenes(whole, scenes, ".")
    if not chunks:
        # Keep speech continuous if the actor didn't pause at all nine cuts.
        # Estimated boundaries affect only the picture in this case.
        seconds = wav_length(whole)
        total = voice.speech_weight(scenes)
        chunks = []
        start = 0
        for i in range(len(scenes)):
            end = seconds * voice.speech_weight(scenes[: i + 1]) / total
            name = f"estimated-{i}.wav"
            run("-i", whole, "-ss", start, "-to", end, name)
            chunks.append(name)
            start = end
        script["continuous_take"] = whole
    return chunks


if __name__ == "__main__":
    os.chdir("rehearsal")
    script = dict(
        topic_title="Dhruva's forest prayer",
        mood="devotional",
        scenes=[dict(narration=line) for line in LINES],
    )
    paths = record(script)
    assemble(script, paths)
