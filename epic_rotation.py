"""Curated actions for the Telugu channel. IDs are stable across retellings."""

# ref, setting, protagonist, title, source, visual turning point and outcome
STORIES = [
    (
        "mb.kavacha",
        "dw",
        "Karna",
        "Karna gives up his armour",
        "Mahabharata, Vana Parva, Kundala-harana",
        "Surya warns Karna before Indra comes as a Brahmin. The visitor refuses other wealth and asks for the armour and earrings protecting Karna. Karna keeps his vow of giving and secures the single-use Vasavi Shakti in exchange. End with the contrast between lifelong protection and one chance. Show a symbolic handover, never wounds.",
    ),
    (
        "rv.jatayu",
        "tr",
        "Jatayu",
        "Jatayu stops Ravana's chariot",
        "Valmiki Ramayana, Aranya Kanda 50–52",
        "Aged eagle Jatayu challenges Ravana carrying Sita. He breaks the bow and wrecks the chariot. Ravana strikes him down and flees with Sita. End on the cost of standing up alone, without gore or inventing a rescue.",
    ),
    (
        "sb6.12",
        "pu",
        "Indra",
        "Vritra tells Indra to pick up his weapon",
        "Bhagavata Purana 6.12",
        "Indra drops his thunderbolt in combat. His opponent Vritra urges him to take it up. Indra admires his detachment. Vritra swallows Indra, who survives and emerges victorious. Use silhouettes and no gore.",
    ),
    (
        "mb.wheel",
        "dw",
        "Abhimanyu",
        "Abhimanyu fights with a chariot wheel",
        "Mahabharata, Drona Parva, Abhimanyu-vadha",
        "Abhimanyu enters the formation, Jayadratha blocks the others. Surrounded, he loses bow and chariot, then sword and shield. He lifts a wheel to fight on. The wheel breaks. He falls in the final mace duel. No invented last words or age.",
    ),
    (
        "rv.vaali",
        "tr",
        "Sugriva",
        "The garland that distinguished Sugriva",
        "Valmiki Ramayana, Kishkindha Kanda 12–16",
        "Rama holds his fire when the brothers look alike. Sugriva retreats. Lakshmana marks him with a flowering vine. During the second duel Rama recognises Sugriva and strikes Vali. Explain the identification problem.",
    ),
    (
        "sb8.9",
        "pu",
        "Vishnu",
        "The hidden drinker of nectar",
        "Bhagavata Purana 8.9",
        "Vishnu as Mohini distributes nectar. Rahu slips among the gods. The Sun and Moon alert Vishnu. The discus strikes but nectar has reached Rahu's head. Explain the eclipse tradition as mythology, without gore.",
    ),
    (
        "mb.gandiva",
        "dw",
        "Arjuna",
        "The weapons in the Shami tree",
        "Mahabharata, Virata Parva, Go-harana",
        "Uttara loses courage at the army. Brihannala leads him to the Shami tree. The hidden weapons reveal Arjuna's identity. Uttara takes the reins, Arjuna takes Gandiva and recovers the cattle.",
    ),
    (
        "rv.indrajit",
        "tr",
        "Lakshmana",
        "Lakshmana faces Indrajit",
        "Valmiki Ramayana, Yuddha Kanda 85–90",
        "Vibhishana guides Lakshmana to Nikumbhila. Indrajit emerges for battle. The two archers counter each other. Lakshmana invokes Rama's righteousness and the Aindra weapon ends the duel.",
    ),
    (
        "sb4.17",
        "pu",
        "Prithu",
        "A king pursues the earth",
        "Bhagavata Purana 4.17–18",
        "The hungry people plead with Prithu. Earth flees as a cow. At bow point she explains why seeds were withheld. They arrange a calf and vessel and recover food. End on hunger relieved.",
    ),
    (
        "mb.jara",
        "dw",
        "Bhima",
        "Bhima wrestles Jarasandha",
        "Mahabharata, Sabha Parva, Jarasandha-vadha",
        "Krishna, Bhima and Arjuna enter Magadha. Jarasandha chooses Bhima. Days of wrestling exhaust the king. Bhima lifts and defeats him. The captive kings are freed. Keep violence off camera.",
    ),
    (
        "rv.vibhishana",
        "tr",
        "Vibhishana",
        "An enemy at Rama's camp",
        "Valmiki Ramayana, Yuddha Kanda 17–18",
        "Ravana's brother arrives seeking shelter. Sugriva suspects a spy. Hanuman weighs his conduct. Rama vows protection and accepts Vibhishana. Do not portray him as an actual spy.",
    ),
    (
        "sb5.9",
        "pu",
        "Bharata",
        "The captive before the goddess",
        "Bhagavata Purana 5.9",
        "Robbers capture Jada Bharata for a sacrifice. He stays calm. Bhadrakali intervenes against the attackers and he is spared. Suggest her presence with light. Avoid graphic detail.",
    ),
    (
        "mb.shakti",
        "dw",
        "Ghatotkacha",
        "The weapon Karna could use only once",
        "Mahabharata, Drona Parva, Ghatotkacha-vadha",
        "Ghatotkacha overwhelms the Kaurava army at night. Under pressure Karna spends his single-use weapon. Ghatotkacha falls. Explain why this changed Arjuna's risk, respecting the loss.",
    ),
    (
        "rv.angada",
        "tr",
        "Angada",
        "Angada escapes Ravana's guards",
        "Valmiki Ramayana, Yuddha Kanda 41",
        "Rama sends Angada as envoy. Ravana orders his seizure. Angada leaps carrying the guards, breaks the palace roof and returns. No planted-foot tale from other traditions.",
    ),
    (
        "sb8.17",
        "pu",
        "Aditi",
        "Aditi receives a promise",
        "Bhagavata Purana 8.17",
        "Aditi completes her vow for her displaced sons. Vishnu appears. She struggles to speak and prays. He promises to be born as her son. End before the later encounter with Bali.",
    ),
    (
        "mb.lake",
        "dw",
        "Yudhishthira",
        "Why Yudhishthira chose Nakula",
        "Mahabharata, Vana Parva, Yaksha Prashna",
        "Four brothers lie still beside the lake. Yudhishthira stops to answer the Yaksha. Allowed to restore one, he chooses Nakula so both mothers have a living son. The Yaksha restores all four.",
    ),
]

INDEX = {x[0]: x for x in STORIES}
HEROES = {x[2].lower() for x in STORIES} - {"vishnu"}


def identity(row):
    from devotional import EPISODES

    ref = row.get("episode_id") or ""
    if ref in INDEX:
        return INDEX[ref][1:3]
    lead = row.get("central_deity") or next(
        (e[1] for e in EPISODES if row.get("topic") == e[0]), ""
    )
    if ref.startswith(("v5.", "v6.", "v1.")) or lead in ("Rama", "Hanuman", "Sita"):
        return "tr", lead or ("Hanuman" if ref.startswith("v5.") else "Rama")
    if ref.startswith("sb10.") or lead in ("Krishna", "Balarama"):
        return "dw", lead or "Krishna"
    return "pu", lead or "Vishnu"


def chronological(history):
    return sorted(
        history,
        key=lambda row: (
            (row.get("slot_tag") or "").rsplit("/", 1)[-1][:10],
            str(row.get("slot_tag") or "").endswith("-evening"),
        ),
    )


def pick(history):
    from episode_library import key

    seen = {r.get("episode_id") for r in history}
    titles = {key(r.get("topic")) for r in history}
    rows = chronological(history)
    recent = [identity(r) for r in rows[-4:]]
    choices = [x for x in STORIES if x[0] not in seen and key(x[3]) not in titles]
    if not choices:
        return None
    if (
        not seen.intersection(INDEX)
        and recent
        and recent[-1][0] != "dw"
        and choices[0][0] == "mb.kavacha"
    ):
        choices = choices[:1]

    def penalty(x):
        return (
            bool(recent and x[1] == recent[-1][0]),
            x[2] in [v[1] for v in recent],
            sum(v[0] == x[1] for v in recent[-2:]),
        )

    ref, _, hero, title, source, beats = min(choices, key=penalty)
    return dict(
        episode_id=ref,
        deity=hero,
        title=title,
        source=source,
        beats=beats,
        appearances=0,
    )
