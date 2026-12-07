# Builds the Cockpits HD mod into a game's mods folder, from the sources in mod/ and the
# player's own game files: nothing of the game's art is kept in this repository.
#
# usage: py build.py <game folder> <openreliant source> [<mod folder>]
#   <game folder>        the game's StarLancer folder, with resource.hog
#   <openreliant source> an OpenReliant source tree with sltool built (zig-out/bin/sltool.exe)
#   <mod folder>         where the mod goes; by default <game folder>/mods/cockpits-hd
#
# Steps: extract resource.hog and the cockpits' textures, draw the screens' frames (bezel.py), make
# the atlases and their tables (screens.py), place the screens in each cockpit's model (design.py,
# shp_add_panels.py), then copy the scripts and shaders. The cockpits' textures upscaled four
# times, Pred_cp01.png, Nag_cpit.png and the others by their materials' names, are made from the
# game's (build/cockpit-textures) with Real-ESRGAN (outils/realesrgan, realesrgan-x4plus) and read
# from inputs/.
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cockpits  # noqa: E402


def run(*args, **kwargs):
    print(">", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], check=True, **kwargs)


def main():
    if len(sys.argv) < 3:
        print(__doc__ or "usage: py build.py <game folder> <openreliant source> [<mod folder>]")
        sys.exit(2)
    game = os.path.abspath(sys.argv[1])
    source = os.path.abspath(sys.argv[2])
    mod = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else os.path.join(game, "mods", "cockpits-hd")
    sltool = os.path.join(source, "zig-out", "bin", "sltool.exe")
    build = os.path.join(HERE, "build")
    hog = os.path.join(build, "hog")
    os.makedirs(mod, exist_ok=True)

    if not os.path.exists(os.path.join(hog, "HUDHARD.SPR")):
        run(sltool, "hog", "extract", os.path.join(game, "resource.hog"), hog)

    textures = os.path.join(build, "cockpit-textures")
    if not os.path.exists(textures):
        names = [texture.lower() for _, texture in cockpits.COCKPITS.values()]
        run(sltool, "tcache", "extract", os.path.join(game, "tcachehw.dat"), os.path.join(hog, "palette.tga"), textures, *names)

    run(sys.executable, os.path.join(HERE, "bezel.py"), HERE)
    run(sys.executable, os.path.join(HERE, "screens.py"), hog, source, mod)
    for ship, (model, _) in sorted(cockpits.COCKPITS.items()):
        panels = os.path.join(build, "panels-%s.json" % ship)
        with open(panels, "w") as out:
            run(sys.executable, os.path.join(HERE, "design.py"), ship, hog, textures, stdout=out)
        path = cockpits.model_path(hog, model)
        run(sys.executable, os.path.join(HERE, "shp_add_panels.py"), path, os.path.join(mod, os.path.basename(path)), panels)

    shutil.copy2(os.path.join(HERE, "PredHD_pw.png"), os.path.join(mod, "PredHD_pw.png"))
    # The scripts and shaders, unless the mod's folder is where they're kept.
    scripts = os.path.join(HERE, "mod")
    if os.path.isdir(scripts):
        for name in sorted(os.listdir(scripts)):
            shutil.copy2(os.path.join(scripts, name), os.path.join(mod, name))
    # The cockpits' textures upscaled four times, by the material's name.
    for _, texture in sorted(cockpits.COCKPITS.values()):
        upscaled = os.path.join(HERE, "inputs", texture + ".png")
        if os.path.exists(upscaled):
            shutil.copy2(upscaled, os.path.join(mod, texture + ".png"))
        else:
            print("warning: inputs/%s.png is missing, the cockpit keeps the game's texture" % texture)
    print("built", mod)


if __name__ == "__main__":
    main()
