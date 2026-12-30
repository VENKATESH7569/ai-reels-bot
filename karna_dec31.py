"""One reviewed upload, bound to the owner's repository and exact IST slot."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile

TAG = 'reels-slots/2026-12-31-morning'
DIGEST = '6b0e681144d597a66a4c90327179c9a92e69560ea28da5ad1d54b67499b604c0'
BLOB = '0b213a69afc680b1c8308b1f63753843073077c2'


def reserved():
    return (os.getenv("GITHUB_REPOSITORY", "").lower() == "venkatesh7569/ai-reels-bot"
            and os.getenv("PUBLISH_TAG") == TAG)


def restore(posted):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not reserved() or any(r.get('slot_tag') == TAG or r.get('video_sha256') == DIGEST for r in posted):
        raise RuntimeError("Wrong slot or existing receipt for Karna")
    payload = subprocess.check_output([
        'gh', 'api', '-H', 'Accept: application/vnd.github.raw+json',
        'repos/' + os.environ['GITHUB_REPOSITORY'] + '/git/blobs/' + BLOB], timeout=180)
    key = base64.b64decode(os.environ.pop('KARNA_1231_KEY'), validate=True)
    plain = AESGCM(key).decrypt(payload[:12], payload[12:], TAG.encode())
    with zipfile.ZipFile(io.BytesIO(plain)) as src:
        script = json.loads(src.read('script.json'))
        data = src.read('reel.mp4')
    if script['review_slot'] != TAG or hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Karna review mismatch")
    dest = Path('output')
    dest.mkdir(exist_ok=True)
    path = dest / 'reel.mp4'
    path.write_bytes(data)
    (dest / 'script.json').write_text(json.dumps(script, ensure_ascii=False), encoding='utf8')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.4', '-i', str(path),
                    '-frames:v', '1', '-q:v', '2', str(dest / 'cover.jpg')], check=True)
    print("Verified Karna", TAG, DIGEST)
    return script, str(path)
