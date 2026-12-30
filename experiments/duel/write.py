"""A constrained Telugu dialogue composer for the duel. No social inputs."""
import json,random
from pathlib import Path
def compose(seed=17):
    choose=random.Random(seed).choice
    # Compose matching question/response pairs from the same motif.
    name=choose(["పార్థా","అర్జునా"])
    bow=choose(["నీ గాండీవం","నీ విల్లు"])
    sound=choose(["ఆ శబ్దం","ఆ ధ్వని"])
    child=choose(["నా కొడుకు","నా బిడ్డ"])
    alone=choose(["ఒక్కడే","ఒంటరిగా"])
    duel=choose(["ఇక్కడ","ఈ రణరంగంలో"])
    arrow=choose(["ఈ బాణాన్ని","నా బాణాన్ని"])
    return [f"{name}! {bow} ఎందుకు వణుకుతోంది?",
            f"కర్ణా! {sound} విన్నావా? అది అభిమన్యుడి చివరి శ్వాస!",
            f"ఇప్పుడెందుకు పార్థా... నీ కొడుకు ప్రస్తావన?",
            f"{child} {alone} పోరాడినప్పుడు, మీరెంతమంది కర్ణా?",
            f"ఇప్పుడు {duel} నువ్వూ నేనూ మాత్రమే ఉన్నాం!",
            f"అయితే రా కర్ణా! {arrow} ఆపు!"]
if __name__=="__main__": print(json.dumps(compose(),ensure_ascii=False))

