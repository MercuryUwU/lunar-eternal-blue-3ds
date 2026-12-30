#!/usr/bin/env python3
"""Menu art. make_art.py COVER TITLE_FRAME OUT_DIR

COVER: the US box, 512 px wide (libretro-thumbnails, Sega CD, "Lunar - Eternal Blue (USA)").
TITLE_FRAME: a 320x224 shot of the title screen from the PC test build.
Writes icon.png (48x48, the cover's logo above Lucia) and banner.png (256x128,
the title screen's logo cut out, with an outline, depth and a shadow)."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

cover, frame, out = sys.argv[1:4]

# Icon: the middle of the cover, the logo above Lucia, a little brighter.
c = Image.open(cover).convert("RGB").crop((110, 20, 500, 410)).point(lambda v: int(255 * (v / 255) ** 0.75))
c.resize((48, 48), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.7, 80, 0)).save(f"{out}/icon.png")

# Logo: everything that is not black above the menu lines, without the (TM).
a = np.asarray(Image.open(frame).convert("RGB")).copy()[:180]
a[134:150, 250:272] = 0
mask = a.max(2) > 24
lab, n = nd.label(mask, np.ones((3, 3)))
size = np.bincount(lab.ravel()); mask &= size[lab] > 12
mask = nd.binary_fill_holes(nd.binary_closing(np.pad(mask, 4), iterations=2))[4:-4, 4:-4]
ys, xs = np.nonzero(mask); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
face = Image.fromarray(a).crop(box); solid = Image.fromarray((mask * 255).astype("uint8")).crop(box)

# Drawn at 4x: an outline, a side running down and right, the face, a shadow.
S, W, H = 4, 1024, 512
k = min(118 * S / face.height, 240 * S / face.width)
size = (round(face.width * k), round(face.height * k))
face = face.resize(size, Image.LANCZOS).convert("RGBA")
solid = solid.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: max(0, min(255, (v - 95) * 4)))
face.putalpha(solid)
x, y, depth = (W - size[0]) // 2 - 6, (H - size[1]) // 2 - 6, 12
canvas = Image.new("RGBA", (W, H))
shadow = Image.new("L", (W, H)); shadow.paste(solid.point(lambda v: v * 170 // 255), (x + depth + 6, y + depth + 6))
canvas.putalpha(shadow.filter(ImageFilter.GaussianBlur(8)))
fat = Image.new("L", (size[0] + 16, size[1] + 16)); fat.paste(solid, (8, 8)); fat = fat.filter(ImageFilter.MaxFilter(9))
for d in range(depth, -1, -1):
    canvas.paste(Image.new("RGBA", fat.size, (24, 26, 46, 255)), (x + d - 8, y + d - 8), fat)
for d in range(depth, 0, -1):
    t = 1 - d / depth
    canvas.paste(Image.new("RGBA", size, (int(40 + 40 * t), int(60 + 50 * t), int(130 + 70 * t), 255)), (x + d, y + d), solid)
canvas.alpha_composite(face, (x, y))
canvas.resize((256, 128), Image.LANCZOS).save(f"{out}/banner.png")
