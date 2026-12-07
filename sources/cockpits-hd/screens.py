# Builds what the Predator cockpit's side screens draw from: one atlas picture of the game's own HUD
# art (the ships' schematics and pictures, the ship status rings, the target display's bars and
# subtarget icons, and the display's font, blufont.fnt), and the tables that find each piece in it.
#
# usage: py screens.py <extracted game files> <openreliant source tree> <mod folder>
#
# <extracted game files> holds the game's files as `sltool hog extract` writes them: HUDHARD.SPR,
# BLUFONT.FNT and the *SCEM.SPR sets. The source tree gives the ship types' names and schematics
# (gameobj.zig and create/models.zig) and sltool (zig-out/bin/sltool.exe).
#
# Writes into the mod folder:
#   the atlas saved under each side screen tile's texture name (PredHD_lg, PredHD_rg, PredHD_t1 to
#   PredHD_t3) and the status lights' (PredHD_lt), and the radar's atlas under each radar column's (PredHD_r01 to PredHD_r18): each
#   tile's surface reads its atlas from its own texture.
#   predhd_radar_atlas.glsl: the same for the radar's atlas.
#   predhd_atlas.glsl: where each shape and glyph lies in the atlas.
#   predhd_schematics.luau: each ship type's schematic, by the type's script name.
#
# The atlas holds the game's art: keep the mod private, like the HD texture.
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from PIL import Image

ATLAS_WIDTH = 2048
# Shapes of HUDHARD.SPR the screens draw: the rings' arcs and SHIELD BALANCING's reserves, the
# bars' shapes, the status lights' icons (0xC3 to 0xCC) and the readouts' (the afterburner's fuel,
# the countermeasures' coil and the kills' skull), and the subtarget icons.
HUD_SHAPES = (list(range(0x85, 0xB7)) + [0xDB, 0xDC, 0xDE] + list(range(0xC3, 0xCE)) + [0xCF, 0xD0]
              + list(range(0x189, 0x19B)))
# The radar's: the contacts' shapes (other, hostile, speaker, then the target) and the rings, one
# to three of them and the steps between as the range changes.
RADAR_SHAPES = [0xE4, 0xE5, 0xE6, 0x130] + list(range(0x161, 0x16C))
# The radar screen's tiles: columns across its glass (cockpit.luau, radarscreen.glsl).
RADAR_COLUMNS = 18
# The characters the screens' text can show, each sent as its place in this list (0 ends a line).
CHARSET = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
# Glyphs past those the shaders' own text uses: 64 is '%', and so on.
EXTRA = "%-./:'!?()+,#&*"
# The characters the multifunction screen writes (mfdscreen.glsl): code c, from 1, is MFD_CHARSET's
# character c - 1, packed 6 bits each as the other lines are (cockpit.luau's pack_mfd). 0 ends a line.
MFD_CHARSET = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ%-./:'!?()+,#&*"
# HUDHARD.SPR's shapes the multifunction screen draws (mfdscreen.glsl), as the game's windows do:
# the missile ring's shapes, ten for each type; the gunnery window's rounds and gun pairing shapes,
# the wing status window's bars and icons; and the ships' wire frames.
# The power window's bars (0x80 to 0x85) and the damage window's and power window's icons (0xBD,
# 0xBE, 0xC1), the damage window's bars (0xDF, 0xE0) and its rule (0x160) too.
PANEL_RANGES = ((0x1A, 0x73), (0x80, 0x85), (0xBD, 0xC1), (0xDF, 0xE0), (0xEE, 0xF3), (0xFA, 0x121), (0x160, 0x160))
PANEL_SHAPES = [i for first, last in PANEL_RANGES for i in range(first, last + 1)]
# The multifunction screen's tiles: MFD_COLUMNS across by MFD_ROWS down (design.py, cockpit.luau).
MFD_COLUMNS = 2
MFD_ROWS = 5


def sltool_ls(sltool, path):
    out = subprocess.run([sltool, "spr", "ls", path], capture_output=True, text=True, check=True).stdout
    blocks = {}
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+([0-9a-f]+)\s+(\w+)\s+(.*)", line)
        if m:
            blocks[int(m.group(1))] = (int(m.group(2), 16), m.group(3), m.group(4))
    return blocks


def extract(sltool, path, into):
    os.makedirs(into, exist_ok=True)
    subprocess.run([sltool, "spr", "extract", path, into], capture_output=True, check=True)


def six_to_eight(levels):
    return [((v & 63) << 2) | ((v & 63) >> 4) for v in levels]


def shape_image(png, palette):
    """An extracted indexed shape as RGBA, index 0 clear."""
    im = Image.open(png)
    w, h = im.size
    src = im.load()
    out = Image.new("RGBA", (w, h))
    px = out.load()
    for y in range(h):
        for x in range(w):
            i = src[x, y]
            if i:
                px[x, y] = (palette[i * 3], palette[i * 3 + 1], palette[i * 3 + 2], 255)
    return out


def read_font(path):
    data = open(path, "rb").read()
    count, height = struct.unpack_from("<II", data, 4)
    offsets = struct.unpack_from("<%dI" % count, data, 16)
    end = 16 + 4 * count
    glyphs = {}
    for code, off in enumerate(offsets):
        if not off:
            continue
        (width,) = struct.unpack_from("<I", data, off)
        glyphs[code] = (width, data[off + 4: off + 4 + width * height])
        end = max(end, off + 4 + width * height)
    palette = six_to_eight(data[end:end + 768]) if len(data) - end == 768 else None
    return height, glyphs, palette


def ship_types(source):
    g = open(os.path.join(source, "src/engine/game/gameobj.zig")).read()
    block = g[g.index("pub const GameType = enum(u32) {"):]
    block = block[:block.index("\n};")]
    names = {int(v, 16): n for n, v in re.findall(r"^\s+(\w+) = (0x[0-9A-Fa-f]+),", block, re.M)}
    m = open(os.path.join(source, "src/engine/game/create/models.zig")).read()
    m = m[m.index("pub const ship_types"):]
    m = m[:m.index("\n};")]
    found = {}
    for index, body in re.findall(r"// 0x([0-9A-Fa-f]+)\n\s+(\.\{.*?\}),?\n", m):
        schematic = re.search(r'\.schematic = "([^"]+)"', body)
        if schematic and int(index, 16) in names:
            found[names[int(index, 16)]] = schematic.group(1).upper()
    return found


def lua_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_atlas(pieces, mod, tiles):
    """Packs the pieces into an atlas and saves it under each tile's texture name."""
    # Shelf packing, every piece on 4-pixel boundaries and a 4-pixel gutter, so that no 4 by 4 block
    # of the GPU's BC7 compression mixes two pieces.
    order = sorted(range(len(pieces)), key=lambda i: -pieces[i][1].size[1])
    rects = {}
    x = y = shelf = 0
    width = ATLAS_WIDTH if sum(p[1].size[0] * p[1].size[1] for p in pieces) > 400000 else 1024
    for i in order:
        w, h = pieces[i][1].size
        w4, h4 = (w + 7) // 4 * 4, (h + 7) // 4 * 4
        if x + w4 > width:
            x, y, shelf = 0, y + shelf, 0
        rects[i] = (x, y, w, h)
        x += w4
        shelf = max(shelf, h4)
    height = (y + shelf + 3) // 4 * 4
    atlas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for i, rect in rects.items():
        atlas.paste(pieces[i][1], rect[:2])
    # Saved opaque, the clear parts black: a texture with an alpha channel is drawn as see-through.
    # The shaders take black for clear (predHdTexel).
    opaque = Image.new("RGBA", atlas.size, (0, 0, 0, 255))
    opaque.alpha_composite(atlas)
    opaque = opaque.convert("RGB")
    for tile in tiles:
        opaque.save(os.path.join(mod, tile + ".png"))
    return rects, height


def table_lines(pieces, rects, what, height, hud_ranges):
    """The GLSL tables of an atlas: its shapes, predHdHud for HUDHARD.SPR's shapes, and the font."""
    key_index = {p[0]: i for i, p in enumerate(pieces)}
    shape_keys = [p[0] for p in pieces if p[0][0] != "glyph"]
    shape_id = {k: n for n, k in enumerate(shape_keys)}
    lines = [
        "// Generated by outils/predator-cockpit-hd/screens.py: where the game's %s lies in the" % what,
        "// atlas each tile's texture holds.",
        "",
        "// Each shape: its rectangle in the atlas (x, y, width, height) and where its top left corner",
        "// stands from the point it is drawn at, in the game's pixels.",
        "const int predHdShapeCount = %d;" % len(shape_keys),
        "const ivec4 predHdShapeRect[%d] = ivec4[](" % len(shape_keys),
        ",\n".join("    ivec4(%d, %d, %d, %d)" % rects[key_index[k]] for k in shape_keys),
        ");",
        "const ivec2 predHdShapeOrigin[%d] = ivec2[](" % len(shape_keys),
        ",\n".join("    ivec2(%d, %d)" % pieces[key_index[k]][2] for k in shape_keys),
        ");",
        "",
        "// HUDHARD.SPR's shapes: the id of shape `index` is predHdHud(index).",
        "int predHdHud(int index) {",
    ]
    for first, last in hud_ranges:
        lines.append("    if (index >= %d && index <= %d) return %d + index - %d;" % (first, last, shape_id[("hud", first)], first))
    lines += ["    return -1;", "}", ""]
    lines.append("// The font, blufont.fnt: %d rows tall. Glyph c (1 for a space, CHARSET then EXTRA in" % height)
    lines.append("// screens.py) is at predHdGlyph[c]: x, y, width in the atlas.")
    lines.append("const float predHdFontHeight = %d.0;" % height)
    lines.append("const ivec3 predHdGlyph[%d] = ivec3[](" % (len(CHARSET + EXTRA) + 1))
    rows = ["    ivec3(0, 0, 0)"]
    for place in range(1, len(CHARSET + EXTRA) + 1):
        i = key_index[("glyph", place)]
        rows.append("    ivec3(%d, %d, %d)" % (rects[i][0], rects[i][1], pieces[i][3]))
    lines.append(",\n".join(rows))
    lines += [");", ""]
    return lines, shape_id


def main():
    game, source, mod = sys.argv[1:4]
    sltool = os.path.join(source, "zig-out/bin/sltool.exe")
    work = tempfile.mkdtemp()

    # The palette every shape of the display is drawn with: block 0x77 of HUDHARD.SPR.
    hudhard = os.path.join(game, "HUDHARD.SPR")
    offset, kind, _ = sltool_ls(sltool, hudhard)[0x77]
    assert kind == "palette"
    palette = six_to_eight(open(hudhard, "rb").read()[offset:offset + 768])
    extract(sltool, hudhard, os.path.join(work, "hud"))

    pieces = []  # (key, image, origin)

    def shape_piece(key, set_path, folder, index):
        blocks = sltool_ls(sltool, set_path)
        _, kind, detail = blocks[index]
        assert kind == "shape", (set_path, index, kind)
        m = re.match(r"(\d+)x(\d+) at \((-?\d+),(-?\d+)\)", detail)
        stem = os.path.splitext(os.path.basename(set_path))[0]
        image = shape_image(os.path.join(folder, "%s_%03d.png" % (stem, index)), palette)
        pieces.append((key, image, (int(m.group(3)), int(m.group(4)))))

    hud_blocks = sltool_ls(sltool, hudhard)
    for index in dict.fromkeys(HUD_SHAPES + RADAR_SHAPES + PANEL_SHAPES):
        _, kind, detail = hud_blocks[index]
        m = re.match(r"(\d+)x(\d+) at \((-?\d+),(-?\d+)\)", detail)
        image = shape_image(os.path.join(work, "hud", "HUDHARD_%03d.png" % index), palette)
        pieces.append((("hud", index), image, (int(m.group(3)), int(m.group(4)))))

    # The screens' frames (bezel.py), drawn round the glass by the tiles that cover them.
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("left", "right", "radar", "comms", "mfd"):
        image = Image.open(os.path.join(here, "PredHD_%s.png" % name)).convert("RGBA")
        pieces.append((("bezel", name), image, (0, 0)))
    hud_pieces = list(pieces)
    pieces = [p for p in pieces if p[0][1] in HUD_SHAPES or p[0] in (("bezel", "left"), ("bezel", "right"))]
    types = ship_types(source)
    files = sorted(set(types.values()))
    schematics = []  # (file, shape count)
    for name in files:
        path = os.path.join(game, name)
        if not os.path.exists(path):
            print("missing", name, file=sys.stderr)
            continue
        folder = os.path.join(work, name)
        extract(sltool, path, folder)
        shapes = [i for i, (_, kind, _) in sorted(sltool_ls(sltool, path).items()) if kind == "shape"][:5]
        for i in shapes:
            shape_piece(("scem", name, i), path, folder, i)
        schematics.append((name, len(shapes)))

    height, glyphs, font_palette = read_font(os.path.join(game, "BLUFONT.FNT"))
    for place, ch in enumerate(CHARSET + EXTRA):
        width, pixels = glyphs.get(ord(ch), (0, b""))
        image = Image.new("RGBA", (max(width, 1), height))
        px = image.load()
        for y in range(height):
            for x in range(width):
                i = pixels[y * width + x]
                if i:
                    px[x, y] = (font_palette[i * 3], font_palette[i * 3 + 1], font_palette[i * 3 + 2], 255)
        pieces.append((("glyph", place + 1), image, (0, 0), width))
    glyph_pieces = [p for p in pieces if p[0][0] == "glyph"]

    rects, atlas_height = write_atlas(pieces, mod, ("PredHD_lg", "PredHD_rg", "PredHD_t1", "PredHD_t2", "PredHD_t3", "PredHD_lt"))
    lines, shape_id = table_lines(pieces, rects, "HUD art", height, ((0x85, 0xB6), (0xDB, 0xDB), (0xDC, 0xDC), (0xDE, 0xDE), (0xC3, 0xCD), (0xCF, 0xD0), (0x189, 0x19A)))
    shape_keys = shape_id
    lines.append("// The side screens' frames.")
    lines.append("const int predHdBezelLeft = %d;" % shape_id[("bezel", "left")])
    lines.append("const int predHdBezelRight = %d;" % shape_id[("bezel", "right")])
    lines.append("")
    lines.append("// Each schematic's first shape id; shapes 1 to 4 after it, where it has them, are the hits.")
    lines.append("const int predHdSchematicCount = %d;" % len(schematics))
    lines.append("const ivec2 predHdSchematic[%d] = ivec2[](" % len(schematics))
    lines.append(",\n".join("    ivec2(%d, %d)" % (shape_id[("scem", name, 0)], count) for name, count in schematics))
    lines += [");", ""]
    open(os.path.join(mod, "predhd_atlas.glsl"), "w", newline="\n").write("\n".join(lines))

    # The radar screen's atlas: the rings, the contacts' shapes and the font, with the lines' colours.
    radar = [p for p in hud_pieces if p[0][1] in RADAR_SHAPES or p[0] == ("bezel", "radar")] + glyph_pieces
    radar_rects, radar_height = write_atlas(radar, mod, tuple("PredHD_r%02d" % n for n in range(1, RADAR_COLUMNS + 1)))
    radar_lines, radar_id = table_lines(radar, radar_rects, "radar art", height, ((0xE4, 0xE6), (0x130, 0x130), (0x161, 0x16B)))
    def colour(index):
        return "vec3(%.4f, %.4f, %.4f)" % tuple(palette[index * 3 + k] / 255.0 for k in range(3))
    whitest = max(range(1, 256), key=lambda i: sum(palette[i * 3: i * 3 + 3]))
    radar_lines += [
        "// The radar screen's frame.",
        "const int predHdBezelRadar = %d;" % radar_id[("bezel", "radar")],
        "",
        "// The contacts' lines, by look (other, hostile, speaker, target), and the nav point's cross,",
        "// in the display's palette.",
        "const vec3 predHdRadarLine[4] = vec3[](%s, %s, %s, %s);" % (colour(0x62), colour(0x26), colour(0xFD), colour(0xFF)),
        "const vec3 predHdRadarWhite = %s;" % colour(whitest),
        "",
    ]
    open(os.path.join(mod, "predhd_radar_atlas.glsl"), "w", newline="\n").write("\n".join(radar_lines))
    print("radar atlas %dx%d" % (ATLAS_WIDTH, radar_height))

    # The top screens' atlas: the comms screen's and the multifunction screen's frames, and the font.
    # The shapes in PANEL_SHAPES' order, so that each range's ids follow on (table_lines), then the
    # power ball's picture, grey, which mfdscreen.glsl maps onto the ball as the game does.
    by_key = {p[0]: p for p in hud_pieces}
    ball = Image.open(os.path.join(game, "powerball.TGA")).convert("RGBA")
    panel = ([by_key[("hud", i)] for i in PANEL_SHAPES] + [by_key[("bezel", "comms")], by_key[("bezel", "mfd")], (("ball",), ball, (0, 0))]
             + glyph_pieces)
    panel_tiles = ("PredHD_cm",) + tuple("PredHD_m%02d" % n for n in range(1, MFD_COLUMNS * MFD_ROWS + 1))
    panel_rects, panel_height = write_atlas(panel, mod, panel_tiles)
    panel_lines, panel_id = table_lines(panel, panel_rects, "top screens' art", height, PANEL_RANGES)
    glyph_of = {ch: n + 1 for n, ch in enumerate(CHARSET + EXTRA)}
    panel_lines += [
        "// The top screens' frames.",
        "const int predHdBezelComms = %d;" % panel_id[("bezel", "comms")],
        "const int predHdBezelMfd = %d;" % panel_id[("bezel", "mfd")],
        "// powerball.tga, 256 by 256, grey.",
        "const int predHdPowerBall = %d;" % panel_id[("ball",)],
        "",
        "// The glyph (predHdGlyph) of each code of the multifunction screen's lines (MFD_CHARSET).",
        "const int predHdMfdGlyph[64] = int[](",
        ",\n".join("    %d" % (glyph_of[MFD_CHARSET[c - 1]] if 1 <= c <= len(MFD_CHARSET) else 0) for c in range(64)),
        ");",
        "",
    ]
    open(os.path.join(mod, "predhd_panel_atlas.glsl"), "w", newline="\n").write("\n".join(panel_lines))
    open(os.path.join(mod, "predhd_charset.luau"), "w", newline="\n").write(
        "-- Generated by outils/predator-cockpit-hd/screens.py: the characters the screens' lines pack.\n"
        "return {\n    names = %s,\n    mfd = %s,\n}\n" % (lua_string(CHARSET), lua_string(MFD_CHARSET)))
    print("top screens' atlas %dx%d" % (ATLAS_WIDTH, panel_height))

    index_of = {name: n for n, (name, _) in enumerate(schematics)}
    lua = [
        "-- Generated by outils/predator-cockpit-hd/screens.py: each ship type's schematic in the",
        "-- screens' atlas (predhd_atlas.glsl), by the type's script name.",
        "return {",
    ]
    for t in sorted(types):
        if types[t] in index_of:
            lua.append("    %s = %d," % (t, index_of[types[t]]))
    lua += ["}", ""]
    open(os.path.join(mod, "predhd_schematics.luau"), "w", newline="\n").write("\n".join(lua))
    lua_chars = CHARSET
    print("atlas %dx%d, %d shapes, %d schematics, charset %d" % (ATLAS_WIDTH, atlas_height, len(shape_keys), len(schematics), len(lua_chars)))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
