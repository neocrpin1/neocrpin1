"""Draws the profile picture: half photo, half dots, for GitHub's light and dark themes.

Uses the cut-out photo and the dots from the portfolio.  Run: python portrait.py ../portfolio/public
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SRC, SCALE = Path(sys.argv[1]), 2
photo = Image.open(SRC / "sahil-cutout.png").convert("RGBA")
W, H = photo.size
dots = np.fromfile(SRC / "dots.bin", "<u2").reshape(-1, 3) / 65535
rng = np.random.default_rng(5)
drift = rng.random(len(dots)) ** 5
size = (int(W * 1.12), H + 40)                       # room for the dots that float away

fade = np.clip((.60 - np.linspace(0, 1, W)) / .16, 0, 1)
px = np.asarray(photo).copy(); px[..., 3] = (px[..., 3] * fade).astype(np.uint8)
for theme, bright, soft in (("dark", (255, 255, 255), (167, 156, 255)), ("light", (74, 56, 190), (150, 138, 225))):
    im = Image.new("RGBA", (size[0] * SCALE, size[1] * SCALE), (*soft, 0)); d = ImageDraw.Draw(im)
    for (x, y, v), far in zip(dots, drift):
        seen = min(1, max(0, (x - .44) / .14)) * (.3 + .7 * v)
        if seen < .03: continue
        loose = max(0, x - .5) * far
        cx, cy = (x + loose * .5) * W * SCALE, ((y - loose * .5) * H + 40) * SCALE
        d.rectangle((cx, cy, cx + 5, cy + 5), fill=(*(bright if v > .45 else soft), int(255 * seen)))
    im = im.resize(size, Image.LANCZOS)
    im.alpha_composite(Image.fromarray(px), (0, 40))
    im.resize((size[0] * 720 // size[0], size[1] * 720 // size[0]), Image.LANCZOS).save(f"assets/me-{theme}.png", optimize=True)
