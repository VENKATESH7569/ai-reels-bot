"""Original memory shots. Uses the existing project model and free budget checks."""
from portrait_model import PortraitModel
import os
from pathlib import Path
shots=[
"Very high overhead view of the Chakravyuha formation in the Mahabharata at dusk. A lone slender young noble Indian warrior in blue and intricate gold armour, red scarf, stands with his back to us, holding a large wooden chariot wheel high over his head. Several ranks of warriors carrying long spears and shields all around him, huge cloud of bright golden dust and the silhouettes of an army in rings. Lone warrior clearly seen at center.",
"Abhimanyu in the Mahabharata. Close-up of a young courageous Indian male warrior, athletic slender face, long wavy black hair swept by wind, small gold headband, red tilak. Beautiful large warm eyes, a single tear track through the dust. A fleeting gentle reassuring smile, red scarf trailing in golden morning light, gold and blue ornate armour, hopeful eyes looking at his father. Shallow depth of field.",
"Macro of a single large broken wooden chariot wheel tilted on a deserted field of battle. A vivid scarlet scarf abandoned, caught on the edge of the wheel, rippling in the wind. Dust blowing over the earth. Dark arrow shafts embedded in the background. Sun piercing through wheel spokes, low perspective, golden light. No people.",
"Hyper detailed extreme closeup shot of a golden bronze arrow with a razor sharp metal tip in profile flying horizontally left across a dark background of streaking blurred ochre sunset clouds at high speed, bolt of blue light following it, no people."]
if __name__=="__main__":
    Path("memory").mkdir(exist_ok=True)
    model=PortraitModel(os.environ['CF_ACCOUNT_ID'],os.environ['CF_API_TOKEN'])
    for i,s in enumerate(shots):
        if not model.draw(dict(characters=[]),"Cinematic high budget hand-painted historical action anime film still, rich textured shading, precise intricate ink details, realistic Indian anatomy, dramatic scale, warm atmospheric sunset light. "+s+" Single vertical image, no panels, no text.",f"memory/{i}.jpg",5413+i*19):break
