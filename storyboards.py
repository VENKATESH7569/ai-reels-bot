"""Shared ten-shot blocking for the writer and the offline animation stage."""

BOARDS = {
    "Krishna lifts Govardhana": "Rain lashes Vraja|Families run|The pasture floods|Cattle gather|Villagers ask Krishna|Krishna turns to the hill|Krishna reaches up|Krishna lifts Govardhana|Everyone shelters beneath it|Rain stops and Krishna lowers the hill",
    "Shiva drinks the poison": "Poison rises|The ocean darkens|Poison spreads|Sages retreat|They appeal to Shiva|Shiva listens|He gathers the poison|Shiva drinks|His throat turns blue|The air clears",
    "Vishnu frees Gajendra": "Crocodile seizes elephant|Gajendra struggles|The grip tightens|His strength fades|He prays|He lifts a lotus|Vishnu flies on Garuda|The discus descends|The grip releases|Gajendra offers the lotus",
    "Hanuman crosses the ocean": "Waves crash|Hanuman faces the sea|He gathers strength|He leaps from Mahendra|He flies|Mainaka rises|Mainaka offers rest|Hanuman honors him and flies on|Lanka appears|He shrinks before entering",
    "Varaha raises the earth": "Earth sinks|Water covers Earth|A tiny boar appears|Varaha rises|Varaha grows and roars|He dives|He finds Earth|He lifts it on his tusks|He breaks the surface|Earth is safe",
    "Krishna subdues Kaliya": "Yamuna turns dark|Kaliya rises|Krishna leaps|The snake coils around him|Krishna expands|He escapes|Krishna dances on the hoods|Kaliya yields|The wives plead|Krishna lets Kaliya leave",
    "Narasimha appears from the pillar": "King challenges Prahlada|Prahlada prays|King points to pillar|He strikes it|Pillar cracks|Light pours out|Narasimha emerges|He subdues the king|Prahlada bows|Narasimha blesses the child",
    "Vamana asks for three steps": "Small Vamana approaches|Bali welcomes him|He requests three steps|Bali promises|Vamana grows|He spans Earth|He spans heaven|Bali bows|He offers his head|The third step",
    "Hanuman meets Surasa": "Surasa rises|Hanuman brakes|Surasa demands entry|Hanuman grows|Her jaws widen|He thinks|He shrinks and enters and exits|He bows|Surasa blesses him|He resumes flight",
    "Krishna welcomes Sudama": "Sudama has little food|His wife urges a visit|She gathers rice|He takes the bundle|He reaches Dvaraka|Krishna embraces him|Krishna washes his feet|Krishna eats the rice|Sudama returns|His home is transformed",
    "Rama lifts the bow at Mithila": "Men pull the cart|How can Rama lift it|The bow arrives|Janaka explains his promise|Rama asks permission|He raises the bow|The bow breaks|The court reels|Janaka rejoices|Sita and Rama's wedding is now possible",
    "Matsya guides the boat": "Fish wriggles in cupped hands|Satyavrata protects it|The fish outgrows a vessel|It grows in a lake|Matsya warns of flood|Sages and seeds board|The waters rise|A rope joins boat and horn|Matsya guides the boat|The protected fish now protects them",
    "Hanuman gives Sita the ring": "Hanuman holds Rama's ring|Sita grieves|Hanuman bows|Sita listens|He raises the ring|She takes it|She recognizes it|Hope returns|Hanuman reassures her|Sita holds the ring close",
    "Krishna shows Yashoda the universe": "Children point to earth|Yashoda hears their complaint|She asks Krishna|He denies eating earth|Krishna opens his mouth|Yashoda sees the universe within|Worlds turn|She sees herself with Krishna|The vision fades|She embraces her son",
    "Shiva receives the Ganga": "Ganga rushes down|The land is at risk|Bhagiratha prays|Shiva responds|Ganga falls|Shiva catches Ganga in his locks|Water circles in the locks|Bhagiratha prays again|Shiva releases gentle streams|The river flows",
    "Kurma supports Mount Mandara": "The ocean churns|Mandara tilts|Both sides pull|The mountain sinks|The churning stalls|Kurma swims below|Kurma raises Mandara|The mountain steadies|The churning resumes|Kurma supports the turning peak",
}


def shot_order(title):
    if title not in BOARDS:
        return ""
    beats = BOARDS[title].split("|")
    return (
        "\nMatch each narration and image prompt to this exact shot order. Keep the opening question within these actions. "
        + " ".join(f"{i}. {beat}." for i, beat in enumerate(beats, 1))
    )
