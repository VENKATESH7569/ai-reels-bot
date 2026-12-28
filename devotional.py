"""Episode briefs constrain both the narrator and the illustrator."""
STYLE = ("2D Indian devotional illustration, luminous jewel colours, warm golden highlights, "
         "natural skin tones faithful to the named deity, expressive eyes, flowing silk, "
         "soft facial modelling, subtle skin shading, fine textile folds, carved ornament, layered scenery, crisp separated silhouettes")

# Title, central figure, source and the sequence of visible events.
EPISODES = [
    ("Krishna lifts Govardhana", "Krishna", "Bhagavata Purana, Book 10",
     "Rain floods the pasture. Young Krishna lifts Govardhana with one hand. Families and cattle shelter beneath it until the rain ends."),
    ("Shiva drinks the poison", "Shiva", "Bhagavata Purana, Book 8",
     "Poison rises during the churning of the ocean. The beings seek Shiva's help. He drinks the poison to protect creation. His throat turns blue."),
    ("Vishnu frees Gajendra", "Vishnu", "Bhagavata Purana, Book 8",
     "A crocodile grips the elephant Gajendra in a lake. The elephant calls for help and raises a lotus. Vishnu arrives on Garuda and frees him."),
    ("Hanuman crosses the ocean", "Hanuman", "Valmiki Ramayana, Sundara Kanda",
     "Seeking Sita, Hanuman leaps from Mount Mahendra. Mainaka rises to offer rest. Hanuman continues, reaches Lanka and takes a small form to enter."),
    ("Varaha raises the earth", "Varaha", "Bhagavata Purana, Book 3",
     "Earth lies submerged. Vishnu appears as the boar Varaha, dives through the waters and lifts Earth on his tusks. Depict the boar form throughout."),
    ("Krishna subdues Kaliya", "Krishna", "Bhagavata Purana, Book 10",
     "Kaliya poisons the Yamuna. Krishna enters the water, escapes the serpent's coils and dances on its hoods. After the wives plead, Krishna lets Kaliya leave."),
    ("Narasimha appears from the pillar", "Narasimha", "Bhagavata Purana, Book 7",
     "Prahlada trusts Vishnu. Hiranyakashipu strikes a pillar. Narasimha emerges in a lion-headed human form, overcomes the king and protects Prahlada. Show the rescue without gore."),
    ("Vamana asks for three steps", "Vamana", "Bhagavata Purana, Book 8",
     "Vamana approaches Bali as a small brahmin. Bali grants three steps of land. Vamana grows immense and spans earth and heaven. Bali offers his head for the third step."),
    ("Hanuman meets Surasa", "Hanuman", "Valmiki Ramayana, Sundara Kanda 1",
     "Surasa blocks Hanuman on the ocean crossing and demands he enter her mouth. He grows, she opens wider, then he becomes tiny and passes in and out. She blesses his mission. Explain how he fulfilled her condition without losing time."),
    ("Krishna welcomes Sudama", "Krishna", "Bhagavata Purana 10.80–81",
     "Sudama carries a small bundle of flattened rice to Dvaraka. Krishna embraces his old friend and accepts the humble offering. Sudama returns to a transformed home. Contrast the modest gift with the welcome before mentioning wealth."),
    ("Rama lifts the bow at Mithila", "Rama", "Valmiki Ramayana, Bala Kanda 67",
     "Janaka has Shiva's great bow brought before the assembly. With his teacher's permission Rama lifts it. It breaks as he draws it. Janaka recalls his promise about Sita's marriage. Contrast the effort of transport with Rama's ease."),
    ("Matsya guides the boat", "Matsya", "Bhagavata Purana 8.24",
     "Satyavrata shelters a tiny fish which outgrows each refuge. Vishnu as Matsya warns him of the flood. A boat carries sages and seeds. Matsya guides it. Explain the reversal between the protector and the protected."),
    ("Hanuman gives Sita the ring", "Hanuman", "Valmiki Ramayana, Sundara Kanda 36",
     "In Ashoka grove Hanuman presents Rama's signet ring to Sita. She recognizes the familiar token and rejoices. Explain why this small object matters to a stranger trying to establish trust. No rescue or return journey in this episode."),
    ("Krishna shows Yashoda the universe", "Krishna", "Bhagavata Purana 10.8",
     "The children tell Yashoda that Krishna ate earth. She looks inside his mouth and sees the universe, including herself. Then she embraces her child. Use the contrast between the small courtyard and the immense vision."),
    ("Shiva receives the Ganga", "Shiva", "Valmiki Ramayana, Bala Kanda 43",
     "Bhagiratha appeals to Shiva. Ganga descends with enormous force. Shiva catches her in his matted locks, then releases streams after Bhagiratha's further penance. Explain why slowing the river was essential."),
    ("Kurma supports Mount Mandara", "Kurma", "Bhagavata Purana 8.7",
     "As the devas and asuras churn the ocean, Mount Mandara sinks. Vishnu takes the form of a great tortoise and supports the mountain on his back. The churning resumes. Explain why pulling harder could not replace a stable support."),
]


def select_episode(posted):
    from episode_library import key, extend
    seen = {key(r.get("topic")) for r in posted}
    available = [e for e in EPISODES if key(e[0]) not in seen]
    if not available:
        return extend(posted)
    dramatic = (len(EPISODES)-len(available))%3 != 2
    prior = next((e[1] for e in EPISODES if posted and e[0]==posted[-1].get("topic")),None)
    title, deity, source, beats = min(available, key=lambda e: (
        (e[0] in REVEALS) != dramatic, e[1]==prior))
    return dict(title=title,deity=deity,source=source,beats=beats,appearances=0)

ART_DIRS = {"Krishna lifts Govardhana": "govardhana", "Shiva drinks the poison": "neelakantha", "Vishnu frees Gajendra": "gajendra", "Hanuman crosses the ocean": "hanuman", "Varaha raises the earth": "varaha"}

# Eleven dramatic episodes per sixteen-story rotation. Scene numbers are 1-based.
# For generated artwork the script places the reveal at the specified scene.
REVEALS = {
    "Varaha raises the earth": (5, "The tiny boar grows enormous and roars"),
    "Hanuman meets Surasa": (7, "Hanuman suddenly shrinks and passes through Surasa's mouth"),
    "Rama lifts the bow at Mithila": (7, "The bow breaks as Rama draws it"),
    "Krishna shows Yashoda the universe": (6, "Yashoda sees the universe inside Krishna's mouth"),
    "Shiva receives the Ganga": (6, "Shiva catches the descending Ganga in his hair"),
    "Kurma supports Mount Mandara": (7, "Kurma lifts the sinking mountain on his back"),
    "Hanuman crosses the ocean": (4, "Hanuman springs from Mahendra into the sky"),
    "Krishna subdues Kaliya": (7, "Krishna rises to dance on Kaliya's hoods"),
    "Narasimha appears from the pillar": (7, "Narasimha emerges from the pillar to protect Prahlada"),
    "Krishna lifts Govardhana": (8, "Krishna lifts the entire hill with one hand"),
    "Shiva drinks the poison": (8, "Shiva drinks the poison to save creation"),
}


def slot_episode(posted, tag):
    """Allocate morning then evening consistently even after a failed first build."""
    if not tag or not tag.endswith(("-morning","-evening")):
        return select_episode(posted)
    prefix,slot=tag.rsplit("-",1)
    before=[r for r in posted if not (r.get("slot_tag") or "").startswith(prefix+"-")]
    from festival_stories import special
    occasion = special(prefix.rsplit("/",1)[-1],before)
    morning=next((r for r in posted if r.get("slot_tag")==prefix+"-morning"),None)
    if slot=="morning":
        plan=occasion or select_episode(before)
        evening=next((r for r in posted if r.get("slot_tag")==prefix+"-evening"),None)
        if not evening or (evening.get("topic")!=plan["title"] and
                (not plan.get("episode_id") or evening.get("episode_id")!=plan["episode_id"])):
            return plan
        return select_episode([r for r in posted if r.get("slot_tag")!=tag])
    if not morning:
        plan=occasion or select_episode(before)
        morning={"slot_tag":prefix+"-morning","central_deity":plan["deity"],"topic":plan["title"],"episode_id":plan.get("episode_id")}
    return select_episode(before+[morning])
