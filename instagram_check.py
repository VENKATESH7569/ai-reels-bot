"""Exercise the production preparation path without invoking media_publish."""
import tempfile
from pathlib import Path

import requests

from uploaders import prepare_instagram


def main():
    repo = "VENKATESH7569/ai-reels-bot"
    revision = "032e67912be9ce82e9f66546d98fa4db281be9b3"
    url = f"https://raw.githubusercontent.com/{repo}/{revision}/Govardhana-corrected.mp4"
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "sample.mp4"
        with requests.get(url, stream=True, timeout=60) as response:
            response.raise_for_status()
            with path.open("wb") as dest:
                for chunk in response.iter_content(1024 * 1024):
                    dest.write(chunk)
        prepare_instagram(str(path), {"display_title": "తెలుగు పురాణ కథ", "description": "గోవర్ధన గిరి కథ"}, media_url=url)
    print("The configured account processed the unpublished test reel.")


if __name__ == "__main__":
    main()
