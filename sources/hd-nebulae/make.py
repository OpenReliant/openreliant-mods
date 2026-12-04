"""Makes the mod's nebula textures from the ESA/Hubble pictures that download.sh fetches.

Run it from this folder with Python 3, numpy and OpenCV (opencv-python-headless), for example with
uv: `uv run --with numpy --with opencv-python-headless python make.py`. `--size 1024` and `--out`
give a quick preview. The pictures marked `starless` are read from `download/starless/`, where
starless.py writes them with their stars removed.

Each texture is made in these steps:

1. Frame the picture: flip it if needed, turn it, and take a square around the nebula, so that the
   nebula lies in the texture as the game's does. The frames come from lining up the game's
   textures with the pictures, by eye and by a search over flips, angles, sizes and places.
2. Set the picture's sky to black, since the game adds the texture to the sky.
3. Feather it: fade it to black over the outer part of a rounded square, made rounder or
   irregular for some nebulae, and before the edges of the picture's own data where the frame
   reaches past them, so that the patch it is drawn on has no visible edge. A nebula on dark sky
   keeps its own shape whole.
4. Scale its brightness so that its brightest parts are as bright as the game's texture's, or a
   share of that for a nebula that looks too bright in the game: the game adds the texture to the
   sky, and the nebulae were made faint.
"""
import argparse
import os
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Nebula:
    texture: str
    picture: str  # the ESA/Hubble picture's id
    flip: bool  # mirror the picture left to right first
    angle: float  # how far the picture turns clockwise, in degrees
    x: float  # the middle of the frame, in the picture's pixels before it is flipped
    y: float
    side: float  # how many of the picture's pixels the frame spans
    sky: float  # the level of the picture's sky, from 0 to 1, which becomes black
    peak: float  # the game's texture's 99.5th percentile of its brightest channel
    starless: bool  # made from the picture with its stars removed (starless.py)
    dim: float = 1.0  # a share of the peak to scale to, for a picture that looks too bright in the game
    roundness: float = 4  # the fade's superellipse power: 2 is a circle, higher is closer to a square
    wobble: float = 0  # how far the fade's edge wanders in and out, as a share of its radius


NEBULAE = [
    Nebula('neb01', 'heic1118a', False, 45, 2290, 1600, 3700, 0.30, 0.290, True, 0.8),
    Nebula('neb02', 'heic0305a', False, 90, 1080, 878, 1750, 0.25, 0.192, True),
    Nebula('neb03', 'potw1345a', False, 260, 2300, 2050, 3900, 0.12, 0.161, False),
    Nebula('neb04', 'heic0515a', True, 260, 1828, 1959, 4894, 0.04, 0.141, True),
    Nebula('neb05', 'potw1636a', False, 0, 2700, 1740, 3450, 0.10, 0.420, True, 0.65, 2.5, 0.22),
    Nebula('neb06', 'potw2444a', True, 175, 1880, 2100, 4600, 0.12, 0.259, False),
    Nebula('neb07', 'heic1501a', False, 180, 3390, 3600, 6600, 0.20, 0.161, True),
]

# The rounded square's fade, as a share of the half width from the middle: 1 inside the first,
# falling smoothly to 0 at the second, measured as a superellipse (each nebula's `roundness`), so
# that the fade keeps the square's corners without showing its sides.
FADE_START, FADE_END = 0.70, 0.97
# The noise that makes a fade's edge irregular: how many cells it has across, and its seed.
WOBBLE_CELLS, WOBBLE_SEED = 5, 5
# How far the fade before the edges of a picture's data reaches in, as a share of the texture.
DATA_FADE = 0.05
# The share of pixels brighter than the peak.
PEAK_SHARE = 99.5


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def rounded(size, power, wobble):
    c = (np.arange(size) + 0.5) / size * 2 - 1
    r = (np.abs(c)[None, :] ** power + np.abs(c)[:, None] ** power) ** (1 / power)
    if wobble:
        # Smooth noise, the same on every run, that moves the edge in and out a few times around it.
        noise = np.random.default_rng(WOBBLE_SEED).standard_normal((WOBBLE_CELLS, WOBBLE_CELLS)).astype(np.float32)
        noise = cv2.resize(noise, (size, size), interpolation=cv2.INTER_CUBIC)
        noise = np.clip(noise / max(noise.std(), 1e-6), -2, 2) / 2
        r = r / (1 + wobble * noise)
    return smoothstep((FADE_END - r) / (FADE_END - FADE_START))


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def frame(nebula, size):
    """The picture, framed into a square texture of `size`, in linear light, and where its data is."""
    path = os.path.join('download', 'starless', nebula.picture + '.png') if nebula.starless else \
        os.path.join('download', nebula.picture + '.jpg')
    picture = cv2.imread(path)
    if picture is None:
        raise SystemExit(f'{path} is missing: run download.sh, and starless.py for the starless pictures')
    picture = cv2.cvtColor(picture, cv2.COLOR_BGR2RGB)
    h, w = picture.shape[:2]
    x = w - 1 - nebula.x if nebula.flip else nebula.x
    if nebula.flip:
        picture = picture[:, ::-1]
    scale = size / nebula.side
    # Shrink first, averaging, so that turning it samples it at about its own size.
    shrink = min(1.0, scale * 1.5)
    small = cv2.resize(to_linear(picture.astype(np.float32) / 255), None, fx=shrink, fy=shrink,
                       interpolation=cv2.INTER_AREA)
    m = cv2.getRotationMatrix2D((x * shrink, nebula.y * shrink), -nebula.angle, scale / shrink)
    m[:, 2] += (size / 2 - x * shrink, size / 2 - nebula.y * shrink)
    image = cv2.warpAffine(small, m, (size, size), flags=cv2.INTER_LANCZOS4,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    data = cv2.warpAffine(np.ones(small.shape[:2], np.float32), m, (size, size), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return image, data


def make(nebula, size):
    image, data = frame(nebula, size)
    srgb = to_srgb(image)
    srgb = np.clip((srgb - nebula.sky) / (1 - nebula.sky), 0, 1)
    # Inside the data, by DATA_FADE of the texture's side, as a smooth ramp.
    inside = cv2.distanceTransform((data > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / size
    fade = rounded(size, nebula.roundness, nebula.wobble) * smoothstep(inside / DATA_FADE)
    srgb *= fade[..., None]
    peak = np.percentile(srgb.max(axis=2), PEAK_SHARE)
    srgb = np.clip(srgb * nebula.peak * nebula.dim / peak, 0, 1)
    return (srgb * 255 + 0.5).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--size', type=int, default=4096)
    parser.add_argument('--out', default='../../mods/environment/hd-nebulae')
    parser.add_argument('textures', nargs='*', help='only these textures, such as neb01')
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for nebula in NEBULAE:
        if args.textures and nebula.texture not in args.textures:
            continue
        texture = make(nebula, args.size)
        cv2.imwrite(os.path.join(args.out, nebula.texture + '.png'), cv2.cvtColor(texture, cv2.COLOR_RGB2BGR))
        print(nebula.texture, 'from', nebula.picture, flush=True)


if __name__ == '__main__':
    main()
