"""PNG X-cards via Chrome headless. Numbers come from HTML, not an image model."""

from __future__ import annotations

import subprocess
from pathlib import Path

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def render_pngs(run: Path, width: int = 1600, height: int = 900) -> list[Path]:
    chrome = CHROME if CHROME.exists() else None
    if chrome is None:
        return []
    src = run / "card-html"
    dest = run / "cards"
    dest.mkdir(exist_ok=True)
    out = []
    for html_path in sorted(src.glob("card-*.html")):
        png = dest / (html_path.stem + ".png")
        uri = html_path.resolve().as_uri()
        cmd = [
            str(chrome),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={png}",
            uri,
        ]
        subprocess.run(cmd, check=False, capture_output=True, timeout=60)
        if png.exists() and png.stat().st_size > 0:
            out.append(png)
    return out
