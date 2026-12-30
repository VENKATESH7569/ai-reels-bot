"""Standalone preview source. Karna Parva 90-91, Ganguli numbering."""
from pathlib import Path
import os,sys
lines=[
"కర్ణుడు చనిపోవడానికి కొన్ని క్షణాల ముందు... అర్జునుడి చేతిలోంచి గాండీవం జారిపోయింది! మరి, గెలుపు అంచుల్లో ఉన్న కర్ణుడు ఎలా ఓడిపోయాడు?",
"కురుక్షేత్ర యుద్ధంలో పదిహేడో రోజు. ఒకవైపు కర్ణుడు. మరోవైపు అర్జునుడు. ఇద్దరి బాణాలతో ఆకాశం నిండిపోయింది.",
"అంతలో కర్ణుడి రథం ఎడమ చక్రం నేలలో కూరుకుపోయింది. ఎంత బలం పెట్టి లాగినా... చక్రం బయటికి రాలేదు.",
"పార్థా! ఒక్క క్షణం ఆగు. నేను చక్రం పైకి తీసేంత వరకు బాణం వేయకు. అదే యుద్ధ ధర్మం కదా?",
"అప్పుడు కృష్ణుడు ఒక్క ప్రశ్న వేశాడు. కర్ణా! ఒంటరిగా పోరాడుతున్న అభిమన్యుడిపై అందరూ కలిసి దాడి చేసినప్పుడు... ఈ ధర్మం ఎక్కడుంది?",
"కర్ణుడు తల వంచాడు. కానీ పోరాటం ఆపలేదు. విల్లందుకుని, అర్జునుడి గుండెలకు గురిపెట్టి ఒక బాణం వదిలాడు.",
"ఆ దెబ్బకి అర్జునుడి పట్టు సడలింది. గాండీవం జారిపోయింది. ఆ క్షణంలో కర్ణుడు మళ్లీ రథచక్రాన్ని పైకి లాగడానికి ప్రయత్నించాడు.",
"అంతలో అర్జునుడు తేరుకున్నాడు. ముందుగా కర్ణుడి రథం మీద జెండాని కూల్చాడు. ఆ తర్వాత గాండీవానికి అంజలికాస్త్రాన్ని సంధించాడు.",
"అర్జునుడు వదిలిన ఆ ఒక్క బాణంతో... కర్ణుడి ప్రాణాలు పోయాయి. అతని దేహం నుంచి ఒక కాంతి పైకి లేచి, సూర్యుడిలో కలిసిపోయింది."]
art=[
"Extreme close up, huge wooden spoked chariot wheel of a royal ancient Indian war chariot half sunk in dark muddy earth. Mud between spokes, bronze hub, sunset with dust and armies far away.",
"Lord Krishna as charioteer, beautiful adult blue skinned Indian man wearing a peacock feather on gold crown, yellow silk, windblown hair. Stern gaze looking to the left, pulling leather reins of white horses on battlefield.",
"Indian warrior Karna, muscular adult Indian man with swept black hair, thin gold headband, red scarf and bronze armor, bending down straining with both hands on the rim of a huge spoked wooden chariot wheel stuck in wet earth.",
"Indian warrior Arjuna wearing indigo scarf, black hair high topknot, gold armour, bending backwards as a golden arrow strikes the breastplate, stunned mouth open, dropping long bow. Non graphic, no blood.",
"Wide aerial view of two opposing golden ancient Indian war chariots on vast dusty orange battlefield, drawn by white horses, volleys of arrows crossing sky, armies on horizon, blazing sunset.",
"Close up of a large ornate golden archer bow lying abandoned on wooden planks on the floor of an ancient Indian chariot with a few arrows. Sun rays through dust.",
"Long tattered red pennant with golden elephant motif on a broken battle flag pole falling through the sky, dramatic orange backlight, shafts of arrows overhead.",
"Overhead view of Karna fallen peacefully on his back in bronze armor, young adult Indian man swept back black hair gold headband and red scarf. Closed eyes. A shaft of golden heavenly light. No wounds, no blood.",
"An immense bright golden sun above the distant horizon of Kurukshetra at dusk, abandoned ancient chariot on the horizon, dust, distant birds, deep violet thunder clouds either side of sun. Empty landscape.",
"Side profile of warrior Karna with sorrowful downcast eyes, jaw clenched, black wavy hair, ornate gold headband, golden earrings, red scarf and bronze armour. Single tear."] 
def main():
    out=Path('fall');out.mkdir(exist_ok=True)
    if sys.argv[1]=='art':
        from portrait_model import PortraitModel
        m=PortraitModel(os.environ['CF_ACCOUNT_ID'],os.environ['CF_API_TOKEN'])
        for i,s in enumerate(art):
            if not m.draw(dict(characters=[]),"Cinematic Mahabharata high budget hand-painted historical action anime film still, rich textured shading, precise intricate ink details, realistic Indian anatomy, dramatic scale, atmospheric sunset. "+s+" Vertical, no text.",str(out/f'{i}.jpg'),8341+i*9):break
    else:
        import voice
        voice.TTS_MODELS=["gemini-3.1-flash-tts-preview","gemini-2.5-flash-preview-tts"]
        for i,s in enumerate(lines):
            if len(sys.argv)>2 and str(i) not in sys.argv[2:]:continue
            os.environ["GEMINI_NARRATOR"]="Charon" if i==3 else "Achird"
            voice.DIRECTION["fall"]=("Native Telugu dramatic actor playing Karna pleading urgently with Arjuna." if i==3 else "Native Telugu epic storyteller, warm resonant male voice. Clear conversational Andhra Telugu.","Cinematic tension, brisk natural delivery, convey grief and awe. Speak just the Telugu words once.")
            print(i,voice.gemini_tts(s,"fall","male",str(out/f'{i}.wav')))
if __name__=='__main__':main()
