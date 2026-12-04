"""Removes the stars from the pictures that make.py marks as starless, with StarNet v1.

Run it from this folder: `starless.py <starnet>`, where `<starnet>` is a checkout of StarNet's code
with its TF2 weights, `weights_G_RGB.h5`, in it (see README.md). It reads each picture from
`download/` and writes it to `download/starless/` as a PNG. `starless.py <starnet> heic1118a` does
one picture.

StarNet runs three times on each picture: on the whole picture, then on the result at half and at a
quarter of its size, where the big stars are small enough for it to remove. The smaller passes
change only the places where they removed a star, and never make a pixel brighter.
"""
import argparse
import os
import sys
import types

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import NEBULAE  # noqa: E402

# StarNet's tiles: each is WINDOW pixels across, and the next starts STRIDE pixels on. Only the
# middle STRIDE pixels of each tile are kept.
WINDOW, STRIDE = 512, 256
# How much darker a pixel of a smaller pass must get to count as part of a star.
STAR_DROP = 0.08
# How far the smaller passes' star masks are blurred, in their own pixels.
MASK_BLUR = 1.5


def load(starnet):
    # StarNet's module imports these for its notebooks and plots, which aren't needed here.
    for name in ('matplotlib', 'matplotlib.pyplot', 'IPython', 'IPython.display', 'tifffile'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['matplotlib'].pyplot = sys.modules['matplotlib.pyplot']
    sys.modules['IPython'].display = sys.modules['IPython.display']
    sys.path.insert(0, os.path.abspath(starnet))
    import starnet_v1_TF2
    net = starnet_v1_TF2.StarNet('RGB', window_size=WINDOW, stride=STRIDE)
    generator = net._generator(m=64)
    generator.build(input_shape=(None, WINDOW, WINDOW, 3))
    generator.load_weights(os.path.join(starnet, 'weights_G_RGB.h5'))
    return generator


def remove(generator, image):
    """StarNet on the whole of an RGB image from 0 to 1, tile by tile."""
    offset = (WINDOW - STRIDE) // 2
    h, w = image.shape[:2]
    rows, columns = h // STRIDE + 1, w // STRIDE + 1
    padded = cv2.copyMakeBorder(image, offset, rows * STRIDE - h + offset, offset, columns * STRIDE - w + offset,
                                cv2.BORDER_REFLECT) * 2 - 1
    out = np.zeros((rows * STRIDE, columns * STRIDE, 3), np.float32)
    for i in range(rows):
        tiles = np.stack([padded[i * STRIDE:i * STRIDE + WINDOW, j * STRIDE:j * STRIDE + WINDOW] for j in range(columns)])
        done = (generator(tiles, training=False).numpy() + 1) / 2
        for j in range(columns):
            out[i * STRIDE:(i + 1) * STRIDE, j * STRIDE:(j + 1) * STRIDE] = \
                done[j, offset:offset + STRIDE, offset:offset + STRIDE]
    return np.clip(out[:h, :w], 0, 1)


def smaller_pass(generator, image, shrink):
    """StarNet on the image shrunk `shrink` times, kept only where it removed a star."""
    h, w = image.shape[:2]
    small = cv2.resize(image, (w // shrink, h // shrink), interpolation=cv2.INTER_AREA)
    clean = remove(generator, small)
    star = cv2.GaussianBlur(((small - clean).max(axis=2) > STAR_DROP).astype(np.float32), (0, 0), MASK_BLUR)
    star = np.clip(cv2.resize(star, (w, h)) * 2, 0, 1)[..., None]
    clean = cv2.resize(clean, (w, h), interpolation=cv2.INTER_CUBIC)
    return image * (1 - star) + np.minimum(clean, image) * star


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('starnet', help="StarNet's code, with weights_G_RGB.h5")
    parser.add_argument('pictures', nargs='*', help='only these pictures, such as heic1118a')
    args = parser.parse_args()
    generator = load(args.starnet)
    os.makedirs(os.path.join('download', 'starless'), exist_ok=True)
    for nebula in NEBULAE:
        if not nebula.starless or (args.pictures and nebula.picture not in args.pictures):
            continue
        picture = cv2.imread(os.path.join('download', nebula.picture + '.jpg'))
        if picture is None:
            raise SystemExit(f'download/{nebula.picture}.jpg is missing: run download.sh')
        image = cv2.cvtColor(picture, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        image = remove(generator, image)
        image = smaller_pass(generator, image, 2)
        image = smaller_pass(generator, image, 4)
        out = os.path.join('download', 'starless', nebula.picture + '.png')
        cv2.imwrite(out, cv2.cvtColor((image * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))
        print(nebula.picture, 'to', out, flush=True)


if __name__ == '__main__':
    main()
