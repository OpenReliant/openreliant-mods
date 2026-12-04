# HD Nebulae: sources

The scripts that make the HD Nebulae mod's textures from ESA/Hubble pictures.

## The game's nebulae

The game has seven nebula textures, `neb01` to `neb07`, at 256x256. A mission picks one with
`SetEnvironmentFXNebula(0)` to `SetEnvironmentFXNebula(6)`, and the game adds it to the sky on a
patch 90 degrees across (72 degrees for nebula 5, `neb06`). Each texture is replaced by a Hubble
picture of the same object where the game's source is known, and by a look-alike where it isn't.
Most pictures have their stars removed, so that the sky shows gas clouds without big stars and
their spikes:

| Texture | Nebula | Picture | Source | Stars | Example mission |
|---|---|---|---|---|---|
| `neb01` | Sharpless 2-106 | [heic1118a](https://esahubble.org/images/heic1118a/) | look-alike | removed | 18 |
| `neb02` | the Omega Nebula (M17) | [heic0305a](https://esahubble.org/images/heic0305a/) | look-alike | removed | 83 |
| `neb03` | the Antennae Galaxies | [potw1345a](https://esahubble.org/images/potw1345a/) | same object | kept | 10 |
| `neb04` | the Crab Nebula | [heic0515a](https://esahubble.org/images/heic0515a/) | look-alike | removed | 8 |
| `neb05` | N159 in the Large Magellanic Cloud | [potw1636a](https://esahubble.org/images/potw1636a/) | look-alike | removed | 24 |
| `neb06` | NGC 4414 | [potw2444a](https://esahubble.org/images/potw2444a/) | same object | kept | 23 |
| `neb07` | the Pillars of Creation | [heic1501a](https://esahubble.org/images/heic1501a/) | same object, upside down | removed | 1 |

## What you need

- Python 3 with numpy and OpenCV (`opencv-python-headless`).
- `curl`, to download the pictures.
- To remove the stars: Python 3.11 with TensorFlow 2.15 and numpy 1, and
  [StarNet v1](https://github.com/nekitmm/starnet) (MIT) with its TF2 weights, `weights_G_RGB.h5`
  from [starnet_weights2.zip](https://www.dropbox.com/s/lcgn5gvnxpo27s5/starnet_weights2.zip?dl=0)
  (CC BY-NC-SA 4.0). The weights go in StarNet's folder.

## Making the textures

From this folder:

```bash
./download.sh
git clone https://github.com/nekitmm/starnet download/starnet
uv run --python 3.11 --with 'tensorflow==2.15.*' --with 'numpy<2' --with opencv-python-headless python starless.py download/starnet
uv run --with numpy --with opencv-python-headless python make.py
```

`download.sh` downloads the seven pictures into `download/`. `starless.py` removes the stars from
the pictures that `make.py` marks as starless and writes them to `download/starless/`. `make.py`
writes `neb01.png` to `neb07.png` at 4096x4096 into the mod's folder. `make.py --size 1024 --out preview`
makes a quick preview, and `make.py neb03` makes one texture. The docstring at the top of `make.py`
describes the steps, and its `NEBULAE` table holds each picture's frame: its flip, angle, middle and
size, its sky level, the game's texture's brightness, whether its stars are removed, and how dim,
round and irregular it is made.

## The thumbnail

`mod.png` is 700x280: a 100x280 strip from the middle of each texture, brightened. With ImageMagick 7:

```bash
cd ../../mods/environment/hd-nebulae
for n in 1 2 3 4 5 6 7; do
    magick neb0$n.png -resize 330x330 -gravity center -crop 100x280+0+0 +repage -level 0,45% strip$n.png
done
magick strip1.png strip2.png strip3.png strip4.png strip5.png strip6.png strip7.png +append mod.png
rm strip?.png
```

## Screenshots

`screenshots/neb01.jpg` to `screenshots/neb07.jpg` show each texture in its example mission from
the table, taken with `openreliant`'s headless screenshot at 1600x900:

```bash
openreliant <game> --mission 24 --skip-launch --view 2 --no-sound --watch 6 --watch-from 6,0,0 \
    --screenshot neb05.png --size 1600x900 --screenshot-ticks 30
```

| Texture | Mission | `--watch` | `--watch-from` |
|---|---|---|---|
| `neb01` | 18 | `uk_reliant` | `6,0,0` |
| `neb02` | 83 | `1` | `40,0,0` |
| `neb03` | 10 | `6` | `0,0,6` |
| `neb04` | 8 | `5` | `40,0,0` |
| `neb05` | 24 | `6` | `6,0,0` |
| `neb06` | 23 | `6` | `6,0,0` |
| `neb07` | 1 | `6` | `0,0,6` |
