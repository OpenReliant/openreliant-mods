"""Draws the mod's thumbnail, mod.png: python3 thumbnail.py, from this folder."""
from PIL import Image, ImageDraw

W, H, K = 320, 240, 4
im = Image.new("RGB", (W * K, H * K), (7, 10, 20))
d = ImageDraw.Draw(im)
box = lambda *v: [x * K for x in v]
for x, y in ((26, 30), (70, 64), (118, 20), (286, 26), (300, 96), (246, 58), (20, 118), (196, 34)):
    d.ellipse(box(x - 1, y - 1, x + 1, y + 1), fill=(200, 205, 220))
# A white and red flag as a speech panel.
d.rounded_rectangle(box(80, 60, 240, 160), radius=10 * K, fill=(220, 20, 60))
d.rounded_rectangle(box(80, 60, 240, 124), radius=10 * K, fill=(245, 245, 245))
d.rectangle(box(80, 110, 240, 124), fill=(220, 20, 60))
d.rectangle(box(80, 96, 240, 110), fill=(245, 245, 245))
# Two lines of text beneath it.
for y, parts in ((190, ((50, 86), (96, 150), (160, 214), (224, 270))), (210, ((74, 128), (138, 160), (170, 246)))):
    for a, b in parts:
        d.rounded_rectangle(box(a, y - 3, b, y + 3), radius=3 * K, fill=(240, 138, 44))
im.resize((W, H), Image.LANCZOS).save("../../mods/translations/polski/mod.png")
