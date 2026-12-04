# HD Nebulae: sources

The scripts that make the HD Nebulae mod's textures from ESA/Hubble pictures.

## The game's nebulae

The game has seven nebula textures, `neb01` to `neb07`, at 256x256. A mission picks one with
`SetEnvironmentFXNebula(0)` to `SetEnvironmentFXNebula(6)`, and the game adds it to the sky on a
patch 90 degrees across (72 degrees for nebula 5, `neb06`). Each texture is replaced by a Hubble
picture of the same object where the game's source is known, and by a look-alike where it isn't:

| Texture | Nebula | Picture | Source | Example mission |
|---|---|---|---|---|
| `neb01` | Sharpless 2-106 | [heic1118a](https://esahubble.org/images/heic1118a/) | look-alike | 18 |
| `neb02` | the Omega Nebula (M17) | [heic0305a](https://esahubble.org/images/heic0305a/) | look-alike | 83 |
| `neb03` | the Antennae Galaxies | [potw1345a](https://esahubble.org/images/potw1345a/) | same object | 10 |
| `neb04` | the Crab Nebula | [heic0515a](https://esahubble.org/images/heic0515a/) | look-alike | 4 |
| `neb05` | NGC 602 | [heic0702a](https://esahubble.org/images/heic0702a/) | look-alike | 24 |
| `neb06` | NGC 4414 | [potw2444a](https://esahubble.org/images/potw2444a/) | same object | 23 |
| `neb07` | the Pillars of Creation | [heic1501a](https://esahubble.org/images/heic1501a/) | same object, upside down | 1 |

## What you need

- Python 3 with numpy and OpenCV (`opencv-python-headless`).
- `curl`, to download the pictures.

## Making the textures

From this folder:

```bash
./download.sh
uv run --with numpy --with opencv-python-headless python make.py
```

`download.sh` downloads the seven pictures, about 60 MB, into `download/`. `make.py` writes
`neb01.png` to `neb07.png` at 4096x4096 into the mod's folder. `make.py --size 1024 --out preview`
makes a quick preview, and `make.py neb03` makes one texture. The docstring at the top of `make.py`
describes the steps, and its `NEBULAE` table holds each picture's frame: its flip, angle, middle and
size, its sky level and the game's texture's brightness.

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
