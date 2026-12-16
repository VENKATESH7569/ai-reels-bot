"""Restore the owner’s encrypted action layers on a trusted runner."""
import base64
import io
import os
from pathlib import Path
import zipfile

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from PIL import Image

REV = "13cc0d0c9172658f039476e201ed31ad900cb350"


def restore(key):
    response = requests.get(
        f"https://raw.githubusercontent.com/VENKATESH7569/ai-reels-bot/{REV}/plates.enc",
        timeout=(12, 60),
    )
    response.raise_for_status()
    blob = response.content
    data = AESGCM(base64.b64decode(key)).decrypt(blob[:12], blob[12:], b"KALIYA-V1")
    layers = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for i in range(8):
            for name in (f"{i}.png", f"b{i}.png"):
                layers[name] = archive.read(name)
                with Image.open(io.BytesIO(layers[name])) as image:
                    if image.size != (333, 591):
                        raise ValueError("Unexpected layer dimensions")
                    image.verify()
    folder = Path("private-art/kaliya")
    folder.mkdir(parents=True, exist_ok=True)
    for name, layer in layers.items():
        (folder / name).write_bytes(layer)
    print("Authenticated 16 animation layers")


if __name__ == "__main__":
    key = os.environ.pop("KALIYA_RIG_KEY", "")
    if key:
        restore(key)
    else:
        print("No custom layers configured. Using automatic pose detection.")
