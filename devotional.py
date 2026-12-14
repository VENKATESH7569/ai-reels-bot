"""Episode briefs constrain both the narrator and the illustrator."""
STYLE = "2D Indian devotional storybook illustration, clean ink outlines, flat painted colours"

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
]


def select_episode(posted):
    last = {p.get("topic"): i for i, p in enumerate(posted)}
    title, deity, source, beats = min(EPISODES, key=lambda e: last.get(e[0], -1))
    appearances = sum(p.get("topic") == title for p in posted)
    return {"title": title, "deity": deity, "source": source, "beats": beats,
            "appearances": appearances}

ART_DIRS = {"Krishna lifts Govardhana": "govardhana", "Shiva drinks the poison": "neelakantha", "Vishnu frees Gajendra": "gajendra", "Hanuman crosses the ocean": "hanuman"}

# Five dramatic episodes in each eight-story rotation. Scene numbers are 1-based.
# For generated artwork the script places the reveal at the specified scene.
REVEALS = {
    "Hanuman crosses the ocean": (4, "Hanuman springs from Mahendra into the sky"),
    "Krishna subdues Kaliya": (7, "Krishna rises to dance on Kaliya's hoods"),
    "Narasimha appears from the pillar": (7, "Narasimha emerges from the pillar to protect Prahlada"),
    "Krishna lifts Govardhana": (8, "Krishna lifts the entire hill with one hand"),
    "Shiva drinks the poison": (10, "Shiva drinks the poison to save creation"),
}
