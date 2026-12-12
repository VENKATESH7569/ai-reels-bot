"""Removes characters the Telugu/Hindi font cannot draw (they show up as empty boxes in captions)."""
from config import FONT

_cmap = None
def _get_cmap():
    global _cmap
    if _cmap is None:
        try:
            from fontTools.ttLib import TTFont
            _cmap = set(TTFont(FONT, fontNumber=0).getBestCmap().keys())
        except Exception as e:
            print("[warn] could not read font glyph table:", e)
            _cmap = set()
    return _cmap

def clean_text(text):
    cm = _get_cmap()
    if not cm:
        return text
    keep = {0x20, 0x200C, 0x200D}
    out = "".join(ch for ch in text if ord(ch) in cm or ord(ch) in keep or ch in "\n")
    return " ".join(out.split())
