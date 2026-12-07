# Draws the screens' frames: PredHD_left.png, PredHD_right.png, PredHD_radar.png, PredHD_comms.png,
# PredHD_mfd.png and PredHD_pw.png, 512 by 320, dark
# metal with a bevel and four screws round a black glass from (0.07, 0.11) to (0.93, 0.89). screens.py
# puts them in the atlases, and the tiles' surface functions draw them round the glass.
# usage: py bezel.py <folder>
import random
import sys
from PIL import Image, ImageDraw, ImageFilter

W, H = 512, 320
GLASS = (int(0.07 * W), int(0.11 * H), int(0.93 * W), int(0.89 * H))

def frame(seed, accent):
    random.seed(seed)
    im = Image.new("RGB", (W, H), (58, 60, 62))
    px = im.load()
    for y in range(H):
        for x in range(W):
            n = random.randint(-7, 7) + (3 if (y // 2) % 2 else 0)
            r, g, b = px[x, y]
            px[x, y] = (r + n, g + n, b + n)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(im)
    # Bevel: light top and left, dark bottom and right.
    for i in range(6):
        d.line([(i, i), (W - 1 - i, i)], fill=(95 - i * 5,) * 3)
        d.line([(i, i), (i, H - 1 - i)], fill=(90 - i * 5,) * 3)
        d.line([(i, H - 1 - i), (W - 1 - i, H - 1 - i)], fill=(25 + i * 3,) * 3)
        d.line([(W - 1 - i, i), (W - 1 - i, H - 1 - i)], fill=(28 + i * 3,) * 3)
    # Recess round the glass.
    x0, y0, x1, y1 = GLASS
    d.rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 8], fill=(34, 35, 37))
    d.line([(x0 - 8, y1 + 8), (x1 + 8, y1 + 8)], fill=(92, 94, 96), width=2)
    d.line([(x1 + 8, y0 - 8), (x1 + 8, y1 + 8)], fill=(85, 87, 89), width=2)
    d.rectangle(GLASS, fill=(4, 6, 6))
    # Screws.
    for cx, cy in ((16, 16), (W - 17, 16), (16, H - 17), (W - 17, H - 17)):
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(40, 41, 43), outline=(110, 112, 114))
        d.line([(cx - 4, cy - 4), (cx + 4, cy + 4)], fill=(20, 20, 22), width=2)
    # A small status light under the glass.
    d.rectangle([W // 2 - 20, H - 14, W // 2 + 20, H - 9], fill=accent)
    return im

frame(1, (60, 140, 200)).save(sys.argv[1] + "/PredHD_left.png")
frame(2, (200, 120, 40)).save(sys.argv[1] + "/PredHD_right.png")
frame(3, (90, 190, 80)).save(sys.argv[1] + "/PredHD_radar.png")
frame(4, (60, 180, 190)).save(sys.argv[1] + "/PredHD_comms.png")
frame(5, (210, 170, 50)).save(sys.argv[1] + "/PredHD_mfd.png")
# The power screen's frame is its tile's own texture (powertile.glsl), not in an atlas.
frame(6, (90, 190, 80)).save(sys.argv[1] + "/PredHD_pw.png")
