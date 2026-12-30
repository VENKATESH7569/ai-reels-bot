"""Reverse shots for the cloud portrait study."""
from pathlib import Path
from portrait_model import PortraitModel
import os
def paint():
    Path('cast').mkdir(exist_ok=True)
    model=PortraitModel(os.environ['CF_ACCOUNT_ID'],os.environ['CF_API_TOKEN'])
    for i,action in enumerate([
        "Extreme macro close-up detail of a single male Indian archer's right hand pulling the bowstring back, index and middle fingers curled around the taut bowstring at the nock of one arrow, bronze bracer, deep blue sleeve. Side view horizontal dark wooden arrow pointing LEFT. Only fingers, arrow fletching and taut string visible. Large hand centered. Indigo and orange dusk sky in background.",
        "A distant panoramic empty ancient Indian battlefield in the Kurukshetra plain, ribbons of dust on the ground, armies only as tiny silhouettes far on the low horizon, a few dark saffron banners at the extreme edges. Huge glowing golden sun setting on the horizon, fiery orange clouds and indigo gradient sky filling two thirds of image. Empty open sky at center. No close up figures or weapons.",
        "Macro close up side view a heavy pointed antique bronze arrowhead with engraved central ridge pointing RIGHT attached to a single long horizontal dark wooden arrow shaft in flight. Full side view. Against golden sunset clouds with horizontal streaks of motion. No people."
    ]):
        if not model.draw(dict(characters=[]),"Cinematic historical seinen anime film still, painterly textured surfaces, sharp refined ink detail, realistic anatomy, hand painted by master artist, intense rim lighting, Mahabharata. "+action+" No writing. Full vertical composition.",f'cast/{i+2}.jpg',79180+i):break
if __name__=="__main__":paint()
