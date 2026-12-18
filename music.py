"""Original instrumental accompaniment for the devotional story catalogue."""
from devotional import REVEALS
import random
import wave

import numpy as np

RATE = 44100

# Tempo, tonic (Hz), melodic intervals in semitones, low drum accents per bar.
SCORES = {
    "Hanuman meets Surasa": (92, 131, (0, 3, 7, 10, 7, 5, 3, 0), (0, 2.5)),
    "Krishna welcomes Sudama": (68, 147, (4, 2, 0, 2, 4, 7, 4, 0), ()),
    "Rama lifts the bow at Mithila": (88, 110, (0, 5, 7, 12, 9, 7, 5, 0), (0, 2)),
    "Matsya guides the boat": (66, 131, (2, 5, 7, 9, 7, 2, 5, 0), (0,)),
    "Hanuman gives Sita the ring": (70, 147, (7, 4, 2, 0, 2, 4, 9, 7), ()),
    "Krishna shows Yashoda the universe": (78, 165, (0, 4, 7, 11, 12, 11, 7, 4), (0, 3)),
    "Shiva receives the Ganga": (76, 110, (12, 10, 7, 5, 3, 5, 2, 0), (0, 1.5)),
    "Kurma supports Mount Mandara": (80, 98, (0, 3, 5, 7, 5, 7, 10, 12), (0, 2)),
    "Krishna lifts Govardhana": (78, 147, (0, 2, 4, 7, 9, 7, 4, 2), (0, 3)),
    "Shiva drinks the poison": (60, 110, (0, 7, 5, 3, 2, 3, 2, 0), ()),
    "Vishnu frees Gajendra": (68, 131, (7, 5, 3, 2, 0, 3, 5, 7), (0,)),
    "Hanuman crosses the ocean": (104, 147, (0, 4, 7, 9, 12, 9, 7, 4), (0, 1.5, 2, 3.5)),
    "Varaha raises the earth": (72, 98, (0, 2, 3, 5, 7, 10, 12, 7), (0, 2)),
    "Krishna subdues Kaliya": (96, 165, (7, 9, 7, 4, 2, 4, 7, 0), (0, 1, 2.5)),
    "Vamana asks for three steps": (76, 123, (0, 2, 4, 2, 7, 9, 12, 7), (0, 2.5)),
    "Narasimha appears from the pillar": (88, 110, (0, 1, 5, 7, 12, 7, 5, 1), (0, 0.75, 2)),
}


def compose(script, starts, seconds, path, *, gentle=False):
    topic = script.get("topic_title", "")
    rng = random.Random(topic + script.get("display_title", ""))
    bpm, root, motif, accents = SCORES.get(topic, (70, 131, (0, 2, 5, 7, 9, 7, 5, 2), (0,)))
    if not gentle and topic in REVEALS:
        scene, event = REVEALS[topic]
        index = min(scene - 1, len(starts) - 1)
        climax = starts[index]
        if topic == "Rama lifts the bow at Mithila" and index+1 < len(starts):
            # The first clause describes the draw, then the bow snaps.
            climax += .54 * (starts[index+1]-climax)
        print(f"[music] {event} at {climax:.2f}s")
        return cinematic(root, motif, max(86, bpm + 10), climax, starts[-1], seconds, path)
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


def cinematic(root, motif, bpm, climax, ending, seconds, path):
    """Anchor the downbeat to the reveal, even when narration speed changes."""
    beat = 60 / bpm
    bar = beat * 4
    rng = np.random.default_rng(root + bpm)
    mix = np.zeros(round(seconds * RATE), dtype=np.float32)

    def add(at, sound):
        start = round(at * RATE)
        a, b = max(0, -start), min(len(sound), len(mix) - start)
        if b > a:
            mix[start+a:start+b] += sound[a:b]

    def ensemble(at, beats, interval, gain, horn=False):
        length = beats * beat
        t = np.arange(round((length + .35) * RATE)) / RATE
        env = np.minimum(1, t / (.075 if horn else .28)) * np.exp(-7 * np.maximum(t-length, 0))
        pitch = root * 2 ** (interval / 12)
        # Detuned players with independent vibrato and a slow increase in brightness.
        tone = np.zeros_like(t)
        for drift in (-.004, 0, .004):
            phase = 2*np.pi * pitch * (1+drift)*t + .08*np.sin(30*t + rng.uniform(0, 6))
            colour = (.85, .54, .37, .21, .1) if horn else (1, .36, .18, .1, .07)
            for n, weight in enumerate(colour, 1):
                tone += weight * np.sin(n*phase + drift * 100*n)
        add(at, gain * env * tone / 3)

    def drum(at, pitch, power):
        t = np.arange(round(.85*RATE)) / RATE
        phase = 2*np.pi*(pitch*t + 1.45*(1-np.exp(-32*t)))
        skin = np.sin(phase) + .52*np.sin(1.53*phase)*np.exp(-6*t) + .24*np.sin(2.32*phase)
        strike = rng.normal(size=t.size) * np.exp(-85*t)
        add(at, power*(skin*np.exp(-6*t) + .24*strike)*np.minimum(1, 450*t))

    # Open fifths under the narration, a rising pulse, then an answering horn phrase.
    for k in range(-int(np.ceil(climax/bar)), int(np.ceil((seconds-climax)/bar))):
        at = climax + k*bar
        active = 0 <= k < 4 and at < ending
        resolve = at >= ending - beat
        bass = 0 if resolve else (0, -5, -2, 0)[k % 4]
        strength = .20 if active else .115
        ensemble(at, 4, bass-12, strength)
        ensemble(at, 4, bass, strength*.76)
        ensemble(at, 4, bass+7, strength*.58)
        if resolve:
            ensemble(at, 4, 12, .09)
            continue
        if active or k % 2 == 0:
            phrase = motif[:4] if k % 2 == 0 else motif[4:]
            for pos, duration, note in zip((0, 1.5, 2, 3), (1.45, .42, .92, .95), phrase):
                ensemble(at+pos*beat, duration, note+12, .16 if active else .066, True)
        for pos in ((0, .75, 1.5, 2, 2.5, 3.5) if active else (0, 2.5)):
            when = at + pos*beat
            if climax - beat < when < climax or when >= ending:
                continue
            drum(when, 73 if pos in (0, 2) else 133, (.48 if active else .23) * (1 if pos == 0 else .64))

    # A short opening pulse, space for the question and a soft flute answer.
    drum(.08, 72, .31)
    drum(.38, 111, .13)
    for j, degree in enumerate(motif[:5]):
        length = beat * (1.7 if j == 4 else .85)
        z = np.arange(round(length * RATE)) / RATE
        phase = 2*np.pi*root*2**((degree+12)/12)*z+.09*np.sin(2*np.pi*5*z)
        breath = np.sin(np.pi*z/length)**.7
        add(ending+j*beat, .095*breath*(np.sin(phase)+.12*np.sin(2*phase)))
    for i in range(12):
        drum(climax - (3.6-i*.25)*beat, 115+26*(i%2), .08+.018*i)
    # Leave a breath of silence before the impact. No bells or stock sound effects.
    t = np.arange(mix.size) / RATE
    mix *= np.interp(t, [climax-.41, climax-.18, climax-.025, climax+.02], [1, .07, .07, 1])
    drum(climax, 54, .78)
    ensemble(climax, 6, 19, .13)
    for delay, level in ((.071, .19), (.126, .14), (.243, .10), (.39, .065)):
        shift = round(delay*RATE)
        mix[shift:] += level * mix[:-shift].copy()
    mix *= np.clip(t/.06, 0, 1) * np.clip((seconds-t)/1.2, 0, 1)
    mix = np.tanh(mix)
    mix *= min(.94 / max(.001, np.max(np.abs(mix))), .125 / max(.001, np.sqrt(np.mean(mix**2))))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", ""))
        output.writeframes((mix * 32767).astype("<i2").tobytes())
