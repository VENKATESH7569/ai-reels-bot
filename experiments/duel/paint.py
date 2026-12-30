"""Produce original cast designs using the project's existing portrait service."""
import os
from pathlib import Path
from portrait_model import PortraitModel

roles=[
"Adult Indian prince Karna aged 34, strong wide square jaw, warm dark copper skin, sculpted cheekbones, keen amber brown eyes, long wavy dark chestnut hair backlit copper, light beard stubble. A small gold sun medallion on an engraved gold brow band. Dark red sash and exquisite embossed bronze sun armor. Looking slightly to the right. Low molten orange sunlight behind him.",
"Adult Indian archer Arjuna aged 29, long lean face, deep tan brown skin, dark intense almond-shaped eyes, graceful aquiline nose, clean shaven. Black long hair tied up in high small topknot, free loose strands, narrow white vertical forehead tilak. Deep royal blue draped fabric and engraved antique gold armor. Looking slightly to the left. Indigo blue twilight and orange rim light."]
def paint():
    path=Path('cast')
    path.mkdir(exist_ok=True)
    model=PortraitModel(os.environ['CF_ACCOUNT_ID'],os.environ['CF_API_TOKEN'])
    for n,role in enumerate(roles):
        prompt="""Masterpiece hand-painted cinematic historical seinen anime still, Mahabharata in ancient India, realistic mature adult South Asian male anatomy, subtly inked angular facial planes with textured painterly skin, dramatic shadows under brow, fine hair strands, natural adult eye size, symmetrical focused pupils with reflected fire, small gold ear ornaments. Single close-up portrait from upper chest up, mouth closed, intense restrained challenging expression, face near frontal, both eyes and lips clearly visible, head fills 70 percent of frame width. """+role+""" Strong golden edge lighting, wind and dust on distant hazy sunset battlefield. Vertical frame. No text, no hands, no typography, no other people."""
        if not model.draw(dict(characters=[str(n)]),prompt,str(path/f'{n}.jpg'),20501+n*73):
            raise RuntimeError('Free project portrait generation unavailable')
if __name__=='__main__':paint()
