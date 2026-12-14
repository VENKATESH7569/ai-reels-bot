"""Original instrumental accompaniment for the devotional story catalogue."""
import random
import wave

import numpy as np

RATE = 44100

# Tempo, tonic (Hz), melodic intervals in semitones, low drum accents per bar.
SCORES = {
    "Krishna lifts Govardhana": (78, 147, (0, 2, 4, 7, 9, 7, 4, 2), (0, 3)),
    "Shiva drinks the poison": (60, 110, (0, 7, 5, 3, 2, 3, 2, 0), ()),
    "Vishnu frees Gajendra": (68, 131, (7, 5, 3, 2, 0, 3, 5, 7), (0,)),
    "Hanuman crosses the ocean": (104, 147, (0, 4, 7, 9, 12, 9, 7, 4), (0, 1.5, 2, 3.5)),
    "Varaha raises the earth": (72, 98, (0, 2, 3, 5, 7, 10, 12, 7), (0, 2)),
    "Krishna subdues Kaliya": (96, 165, (7, 9, 7, 4, 2, 4, 7, 0), (0, 1, 2.5)),
    "Vamana asks for three steps": (76, 123, (0, 2, 4, 2, 7, 9, 12, 7), (0, 2.5)),
    "Narasimha appears from the pillar": (88, 110, (0, 1, 5, 7, 12, 7, 5, 1), (0, 0.75, 2)),
}


def compose(script, starts, seconds, path):
    topic = script.get("topic_title", "")
    rng = random.Random(topic + script.get("display_title", ""))
    bpm, root, motif, accents = SCORES.get(topic, (70, 131, (0, 2, 5, 7, 9, 7, 5, 2), (0,)))
    beat = 60 / (bpm + rng.randint(-3, 3))
    peak = starts[len(starts) * 2 // 3]
    ending = starts[-1]
    samples = np.zeros(round(seconds * RATE), dtype=np.float32)

    def note(start, length, pitch, level, lead=False):
        offset = round(start * RATE)
        target = samples[offset:offset + round(length * RATE)]
        if not target.size:
            return
        t = np.arange(target.size) / RATE
        phase = 2 * np.pi * pitch * t
        if lead:
            phase += 0.13 * np.sin(2 * np.pi * 4.7 * t)
        attack = 0.12 if lead else 0.55
        envelope = np.minimum(1, t / attack) * np.clip((length - t) / (attack * 1.6), 0, 1)
        tone = np.sin(phase) + 0.19 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)
        target += level * envelope * tone

    for bar, start in enumerate(np.arange(0, seconds, 4 * beat)):
        resolving = start >= ending
        intensity = 1.0 if peak <= start < ending else 0.68
        bass = root if resolving else root * (1, 0.75, 0.667, 1)[bar % 4]
        note(start, beat * 4 + 0.75, bass, 0.065)
        note(start, beat * 4 + 0.75, bass * 1.501, 0.036)
        # Alternate a phrase and its response, then settle on the tonic.
        phrase = motif[:4] if bar % 2 == 0 else motif[4:]
        if resolving:
            phrase = (7, 2, 0, 0)
        rhythm = rng.choice(((1.5, 0.5, 1, 1), (1, 1, 1.5, 0.5), (1, 0.5, 0.5, 2)))
        cursor = start
        for interval, beats in zip(phrase, rhythm):
            note(cursor, beat * beats + 0.09, 2 * root * 2 ** (interval / 12), 0.064 * intensity, True)
            cursor += beat * beats
        for accent in accents:
            hit = start + accent * beat
            if hit >= ending:
                break
            offset = round(hit * RATE)
            target = samples[offset:offset + round(0.35 * RATE)]
            t = np.arange(target.size) / RATE
            phase = 2 * np.pi * (78 * t + 1.7 * (1 - np.exp(-35 * t)))
            target += 0.12 * intensity * np.sin(phase) * np.exp(-19 * t)

    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", ""))
        output.writeframes((samples * 32767).astype("<i2").tobytes())
    print(f"[music] {topic}: {60 / beat:.0f} BPM, tonic {root} Hz")
