"""Generate a narration take and timed Telugu lettering. No artwork or publication."""

from pathlib import Path
import json, subprocess, os
import audio_mix, voice, music, video
from PIL import features


def build():
    assert features.check("raqm")
    s = json.loads(Path("saved/story.json").read_text(encoding="utf8"))["story"]
    assert s["topic_title"]=="Rama lifts the bow at Mithila"
    lines="""ఐదు వేల మంది తెచ్చిన శివధనుస్సు!
రాముడొక్కడే ఎలా ఎత్తాడు?
మిథిలలో జనకుడి ఆజ్ఞతో ఐదు వేల మంది బలవంతులు ఎనిమిది చక్రాలున్న పెద్ద ఇనుప పెట్టెను లాక్కొచ్చారు. అందులోనే ఉంది ఆ ధనుస్సు.
దాన్ని ఎక్కుపెట్టిన వీరుడికే సీతనిచ్చి పెళ్లి చేస్తానని మాటిచ్చాడు జనకుడు. ఎందరో రాజులు ప్రయత్నించారు. కనీసం దాన్ని కదపలేకపోయారు.
విశ్వామిత్రుడి అనుమతి తీసుకున్నాడు రాముడు. ధనుస్సును చేతిలోకి తీసుకుని ఎక్కుపెట్టడానికి ప్రయత్నిస్తానని వినయంగా చెప్పి, పెట్టె దగ్గరికి నడిచాడు.
అందరూ చూస్తుండగా ధనుస్సు మధ్యలో పట్టుకున్నాడు. అంతమంది కలిసి తెచ్చిన ఆ ధనుస్సుని రాముడు ఆటలాడుతున్నంత తేలిగ్గా పైకెత్తాడు.
అల్లెతాడు బిగించి లాగాడు. అంతే! శివధనుస్సు నడిమధ్యలో విరిగిపోయింది!
పిడుగు పడినట్టుగా పెద్ద శబ్దం వినిపించింది. భూమి కంపించింది. ఆ దెబ్బకి సభలో దాదాపు అందరూ స్పృహ కోల్పోయారు.
తేరుకున్న జనకుడు రాముడి పరాక్రమం చూసి పొంగిపోయాడు. ఇన్నాళ్లకు తన మాట నిలబెట్టుకునే రోజు వచ్చిందని విశ్వామిత్రుడితో చెప్పాడు.
సీతకు తగిన వరుడు దొరికాడు. జనకుడు వెంటనే దశరథ మహారాజుకి ఈ శుభవార్త పంపడానికి అనుమతి కోరాడు. అలా సీతారాముల కల్యాణానికి దారి తెరుచుకుంది.""".splitlines()
    assert len(lines)==len(s["scenes"])==10
    for row,line in zip(s["scenes"],lines):
        row["narration"]=line
    s.update(title="ఐదు వేల మంది తెచ్చిన శివధనుస్సును శ్రీరాముడు ఒక్కడే ఎలా ఎత్తాడు?",
             cover_title="శ్రీరాముడు ఒక్కడే ఎలా ఎత్తాడు?",
             description="మిథిలలో శివధనుస్సును తీసుకురావడానికే ఐదు వేల మంది కావాల్సి వచ్చింది. శ్రీరాముడు దాన్ని ఎక్కుపెట్టగానే జనకుడి ప్రతిజ్ఞ ఎలా నెరవేరిందో చూడండి.",
             instagram_hook="ఐదు వేల మంది తెచ్చిన శివధనుస్సును శ్రీరాముడు ఒక్కడే ఎలా ఎత్తాడు?",
             discussion_question="శ్రీరాముడి వినయం, పరాక్రమం రెండింటిలో మీ మనసుకు దగ్గరైనది ఏది?")
    s["display_title"]=s["title"]
    s["language"]="te"
    s["review_slot"]="reels-slots/2026-12-18-evening"
    Path("work").mkdir(exist_ok=True)
    Path("take").mkdir(exist_ok=True)
    video.WORK = "take"
    audio = video.paced_voice(s)
    assert len(audio) == len(s["scenes"])
    marks = []
    t = 0
    for i, (scene, file) in enumerate(zip(s["scenes"], audio)):
        d = voice.duration(file)
        if audio_mix.measure(file)[0] < -50:
            raise ValueError("Silent scene")
        marks.append(t)
        scene.update(start=t, duration=d, captions=[])
        plan = video.caption_plan(
            i, scene["narration"], d, "devotional", scene["captions"]
        )
        for cue, item in zip(scene["captions"], plan):
            cue["file"] = Path(item[0]).name
        t += d
        print(i, scene["image_prompt"], round(d, 2), flush=True)
    Path("work/list.txt").write_text(
        "".join("file '" + str(Path(a).resolve()) + "'\n" for a in audio)
    )
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            "work/list.txt",
            "-c:a",
            "pcm_s16le",
            "work/narration.wav",
        ],
        check=True,
    )
    music.compose(s, marks, t, "work/bed.wav", gentle=False)
    s["audio_mix"] = audio_mix.mix(
        "work/narration.wav", "work/bed.wav", "take/story.m4a"
    )
    level, peak = audio_mix.measure("take/story.m4a")
    print("Measured:", level, peak)
    assert -21 <= level <= -12 and peak < 0
    s.update(
        length=t, music_selection=dict(track="original"), loudness=level, peak=peak
    )
    Path("take/script.json").write_text(
        json.dumps(s, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    build()
