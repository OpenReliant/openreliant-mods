# Places a cockpit's screens and writes the panels for shp_add_panels.py: five screens, each in a
# metal box, where they show on a 1280 by 960 frame. Tiles make up each screen's glass: each has its
# own texture, so its own surface function and parameters (cockpit.luau), and its texture
# coordinates give where it lies on the glass.
#
# usage: py design.py <ship> <hog folder> <cockpit textures folder> > panels.json
#   <ship>                     a ship the player flies, by its script name (cockpits.py)
#   <hog folder>               resource.hog extracted, with the cockpit's model
#   <cockpit textures folder>  the cockpits' textures as PNG (sltool tcache extract), for the
#                              boxes' metal
#
# The Predator's screens were placed first, by hand, with the eye as the header gives it and a
# measured offset for the hands; they keep those numbers (PREDATOR). The other cockpits are placed
# from their models (cockpits.py): the eye, and where the engine shows each part.
import json
import os
import sys

import cockpits
import placing
import surfaces

F = 818.0                     # the view's focal length in pixels, for a frame 960 pixels high
DEPTH = 30.0
# The screens' boxes' sort bias (shp_add_panels.py): 3 for each unit further back they sort.
BOX_SORT_BIAS = 300.0
# Where the glass lies on the screens' bezel textures: left, top, right, bottom (bezel.py).
GLASS = (0.07, 0.11, 0.93, 0.89)
# The tiles over each screen's glass: texture, then left, top, right and bottom as fractions of the
# glass. The right screen's text rows follow the target display's lines (rightscreen.glsl).
LEFT_TILES = [("PredHD_lg", (0.0, 0.0, 1.0, 1.0))]
# The radar screen's columns (radarscreen.glsl): RADAR_COLUMNS in screens.py.
RADAR_TILES = [("PredHD_r%02d" % (k + 1), (k / 18.0, 0.0, (k + 1) / 18.0, 1.0)) for k in range(18)]
# The power screen, under the radar in the cockpits other than the Predator's (powertile.glsl).
POWER_TILES = [("PredHD_pw", (0.0, 0.0, 1.0, 1.0))]
# Where it shows, as the layouts' screens: in the middle of the console under the radar, at the
# radar's depth, leaning as it does; its glass 1.14 times as wide as high, as on the Predator.
POWER = (640, 914, 96, 92)
# The status lights' two narrow screens either side of the radar, in every cockpit (lightsscreen.glsl):
# their width, and their gap from the radar's sides, in pixels; they stand as tall as the radar,
# at its depth, leaning as it does. The right one's texture coordinates are 2 more across.
LIGHTS_TILES = [("PredHD_lt", (0.0, 0.0, 1.0, 1.0))]
LIGHTS_WIDTH, LIGHTS_GAP = 90, 4
# The comms screen: one tile, over which the radio's face film shows (cockpit.luau draws the game's
# windows into a panel the glass shows). Its glass is 6 by 5, as the films.
COMMS_TILES = [("PredHD_cm", (0.0, 0.0, 1.0, 1.0))]
# The multifunction screen: MFD_COLUMNS by MFD_ROWS tiles (screens.py), each one line of
# mfdscreen.glsl.
MFD_TILES = [("PredHD_m%02d" % (r * 2 + c + 1), (c / 2.0, r / 5.0, (c + 1) / 2.0, (r + 1) / 5.0)) for r in range(5) for c in range(2)]
RIGHT_TILES = [
    ("PredHD_rg", (0.0, 0.0, 0.5182, 1.0)),
    ("PredHD_t1", (0.5182, 0.0, 1.0, 0.41)),
    ("PredHD_t2", (0.5182, 0.41, 1.0, 0.518)),
    ("PredHD_t3", (0.5182, 0.518, 1.0, 1.0)),
]
# The comms screen hangs in front of the frame: it sorts as though nearer, the glass nearer than
# its box, so that the frame never draws over it.
COMMS_SORT_BIAS = (-900.0, -600.0)
# The screens fixed to the frame of the cockpits other than the Predator's: further still, as some
# struts reach from far ahead to beside the eye.
FIXED_SORT_BIAS = (-3000.0, -2700.0)

# The Predator's screens, as they were placed by hand.
PREDATOR = {
    "eye": (-22.6, -401.9, -228.7),
    "metal": [0.21, 0.14, 0.33, 0.27],
    # Where the hands' part's own coordinates put a point, from where the frame's put it, measured
    # from where a test screen showed at two depths.
    "hands_offset": (-78.0, 38.0, 285.0),
    # Where the side screens show on the frame, centre and size in pixels, the wall they stand at,
    # and how far they turn from the wall toward the eye, from 0 to 1.
    "left": (190, 845, 230, 144, -395),
    "right": (1060, 840, 230, 144, 312),
    "turn": 0.7,
}

# Where each screen shows on a 1280 by 960 frame, for the other cockpits: centre and size in
# pixels, then how far ahead of the eye, and how far it leans back (0 upright, 1 lying flat, below 0
# tipped forward, as a screen hung above the eye). Each faces the eye. How far ahead is a number,
# or what the screen fixes to (placing.py): "bottom" stands it on what is under it, "top" hangs it
# from what is over it, "left" and "right" set it against what is beside it, "back" mounts it on
# what is behind it, and "top+left" and the like set it into a corner. The radar screen belongs to
# the model's second part, the hands and the console, and moves with them.
DEFAULT_LAYOUT = {
    "left": (190, 845, 230, 144, 680.0, 0.0),
    "right": (1060, 840, 230, 144, 680.0, 0.0),
    "radar": (640, 805, 236, 124, 700.0, 0.25),
    "comms": (250, 272, 200, 176, 470.0, -0.12),
    "mfd": (880, 278, 262, 164, 480.0, -0.12),
}
# Each cockpit's changes to DEFAULT_LAYOUT, screen by screen, placed on the pieces of its frame
# (surfaces.py draws them): its consoles, the bar over the canopy, the struts. On a wide screen the
# HUD's speed and energy arcs reach further out than on a 4:3 one: on a 16:9 frame they cover from
# about x 355 to 925 and y 355 to 600 of this frame, which the screens keep clear of.
STAND, HANG = 0.2, -0.12
LAYOUTS = {
    "predator": {},
    # The top screens hang from the ends of the short roof, a little smaller, the lower ones stand
    # on the side consoles.
    "naginata": {
        "comms": (500, 112, 170, 150, "top", HANG),
        "mfd": (800, 107, 222, 139, "top", HANG),
        "left": (210, 850, 230, 144, "bottom", STAND),
        "right": (1070, 850, 230, 144, "bottom", STAND),
    },
    # Two struts from the corners to the console, and nothing else: every screen is mounted on one,
    # the lower ones at their feet, beside the console.
    "grendel": {
        "comms": (170, 210, 200, 176, "back", HANG),
        "mfd": (1100, 210, 262, 164, "back", HANG),
        "left": (400, 672, 207, 130, "back", 0.0),
        "right": (880, 672, 207, 130, "back", 0.0),
    },
    # The top screens set into the corners where the bar meets the struts, the lower ones low on the
    # sides, mounted on the struts' feet and the walls.
    "crusader": {
        "comms": (300, 196, 200, 176, "top+left", HANG),
        "mfd": (980, 192, 262, 164, "top+right", HANG),
        "left": (175, 800, 230, 144, "back", 0.0),
        "right": (1105, 800, 230, 144, "back", 0.0),
    },
    "coyote": {
        "comms": (330, 200, 200, 176, "top+left", HANG),
        "mfd": (1019, 196, 262, 164, "top+right", HANG),
        "left": (300, 800, 230, 144, "bottom", STAND),
        "right": (980, 800, 230, 144, "bottom", STAND),
    },
    # The comms screen is mounted on the left slanted bar; the multifunction screen likewise on the
    # right one.
    "mirage": {
        "mfd": (1050, 262, 262, 164, "back", HANG),
    },
    "tempest": {
        "comms": (330, 200, 200, 176, "top", HANG),
        "mfd": (950, 196, 262, 164, "top", HANG),
        "left": (250, 830, 230, 144, "bottom", STAND),
        "right": (1030, 830, 230, 144, "bottom", STAND),
    },
    # No bar over the canopy: every screen is mounted on one of the two struts.
    "patriot": {
        "comms": (130, 430, 200, 176, "back", 0.0),
        "mfd": (1150, 430, 262, 164, "back", 0.0),
        "left": (245, 715, 230, 144, "back", 0.0),
        "right": (1035, 715, 230, 144, "back", 0.0),
    },
    "wolverine": {
        "comms": (285, 185, 200, 176, "back", HANG),
        "mfd": (995, 180, 262, 164, "back", HANG),
    },
    "reaper": {
        "comms": (260, 251, 200, 176, "top+left", HANG),
        "mfd": (999, 245, 262, 164, "top+right", HANG),
        "left": (300, 690, 230, 144, "back", 0.0),
        "right": (980, 690, 230, 144, "back", 0.0),
    },
    "shroud": {
        "comms": (260, 231, 200, 176, "top+left", HANG),
        "mfd": (999, 225, 262, 164, "top+right", HANG),
    },
    # No bar over the canopy: every screen is mounted on the struts.
    "phoenix": {
        "comms": (120, 440, 200, 176, "back", 0.0),
        "mfd": (1160, 430, 262, 164, "back", 0.0),
        "left": (205, 700, 230, 144, "back", 0.0),
        "right": (1075, 700, 230, 144, "back", 0.0),
    },
}


def anchored(view, layout, parts=(0,)):
    """`layout`'s screen with its depth worked out from what it fixes to, if it gives an anchor,
    and the assessment (placing.assess) or None."""
    sx, sy, w, h, d, lean = layout
    if not isinstance(d, str):
        return layout, None
    a = placing.assess(view, sx, sy, w, h, d, parts)
    if a is None:
        raise SystemExit("the screen at (%d, %d) meets nothing to fix to (%s)" % (sx, sy, d))
    return (sx, sy, w, h, max(a["depth"], NEAREST), lean), a


# How far in front of the nearest face of the model a screen stands, and how near the eye it may
# come, for the cockpits placed from their models.
CLEARANCE = 50.0
NEAREST = 260.0


def nearest_ahead(model, sx, sy, w_px, h_px):
    """How far ahead of the eye the model's nearest face stands within the screen's rectangle on the
    frame, grown by a tenth, or None: faces are sampled at points over them."""
    x0, x1 = sx - w_px * 0.55, sx + w_px * 0.55
    y0, y1 = sy - h_px * 0.55, sy + h_px * 0.55
    nearest = None
    steps = 8
    for part in range(len(model.parts)):
        for a, b, c in model.triangles(part):
            for i in range(steps + 1):
                for j in range(steps + 1 - i):
                    u, v = i / steps, j / steps
                    p = [a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v for k in range(3)]
                    if p[2] < 40.0:
                        continue
                    px = 640.0 + F * p[0] / p[2]
                    py = 480.0 + F * p[1] / p[2]
                    if x0 <= px <= x1 and y0 <= py <= y1 and (nearest is None or p[2] < nearest):
                        nearest = p[2]
    return nearest


def fitted(model, layout):
    """`layout`'s screen (sx, sy, w, h, d, lean) brought nearer the eye if the model's faces stand
    in front of it, so that none cuts into it."""
    sx, sy, w_px, h_px, d, lean = layout
    nearest = nearest_ahead(model, sx, sy, w_px, h_px)
    if nearest is not None:
        # A leaning screen comes nearer the eye at its bottom edge by about half its height times
        # the lean.
        reach = abs(lean) * h_px * d / F / 2.0
        d = min(d, nearest - CLEARANCE - reach)
    return (sx, sy, w_px, h_px, max(d, NEAREST), lean)


def norm(v):
    l = sum(a * a for a in v) ** 0.5
    return [a / l for a in v]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def along(c, v, s):
    return [c[i] + v[i] * s for i in range(3)]


def quad(texture, centre, right, up, width, height, uv=None):
    q = {"texture": texture, "centre": centre, "right": right, "up": up, "width": width, "height": height}
    if uv:
        q["uv"] = uv
    return q


class Designer:
    def __init__(self, eye, metal_texture, metal):
        self.E = eye
        self.metal_texture = metal_texture
        self.metal = metal

    def on_wall(self, tiles, sx, sy, w_px, h_px, wall_x, inward, turn):
        """A screen centred on pixel (sx, sy), at lateral `wall_x`, turned `turn` of the way from
        facing `inward` to facing the eye."""
        E = self.E
        d = F * (wall_x - E[0]) / (sx - 640.0)
        c = [wall_x, E[1] + (sy - 480.0) * d / F, E[2] + d]
        to_eye = norm([E[i] - c[i] for i in range(3)])
        n = norm([turn * to_eye[i] + (1 - turn) * inward[i] for i in range(3)])
        return self.box(c, n, w_px * d / F, h_px * d / F, tiles)

    def ahead(self, tiles, sx, sy, w_px, h_px, d, lean):
        """A screen centred on pixel (sx, sy), `d` ahead of the eye, facing the eye and leaning
        back by `lean`."""
        E = self.E
        c = [E[0] + (sx - 640.0) * d / F, E[1] + (sy - 480.0) * d / F, E[2] + d]
        to_eye = norm([E[i] - c[i] for i in range(3)])
        n = norm([(1 - lean) * to_eye[i] + lean * [0.0, -1.0, 0.0][i] for i in range(3)])
        return self.box(c, n, w_px * d / F, h_px * d / F, tiles)

    def box(self, c, n, w, h, tiles):
        """A screen's face centred on `c` facing along `n`, w by h, its glass made of `tiles`, in a
        metal box behind it."""
        r = norm(cross([0, -1, 0], n))
        u = norm(cross(n, r))
        back = along(c, n, -DEPTH)
        mid = along(c, n, -DEPTH / 2)
        neg = lambda v: [-a for a in v]
        # The tiles cover the whole face, bezel and glass: no face lies over another, as the
        # cockpit's faces are drawn sorted by depth rather than depth tested. A tile's texture
        # coordinates are fractions of the glass, below 0 or above 1 over the bezel, which its
        # surface function draws (predHdBezel).
        g = GLASS
        gw, gh = g[2] - g[0], g[3] - g[1]

        def face_x(x):
            return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else g[0] + x * gw)

        def face_y(y):
            return 0.0 if y <= 0.0 else (1.0 if y >= 1.0 else g[1] + y * gh)

        faces = []
        for name, (x0, y0, x1, y1) in tiles:
            fx0, fy0, fx1, fy1 = face_x(x0), face_y(y0), face_x(x1), face_y(y1)
            centre = along(along(c, r, ((fx0 + fx1) / 2 - 0.5) * w), u, (0.5 - (fy0 + fy1) / 2) * h)
            uv = [(fx0 - g[0]) / gw, (fy0 - g[1]) / gh, (fx1 - g[0]) / gw, (fy1 - g[1]) / gh]
            faces.append(quad(name, centre, r, u, (fx1 - fx0) * w, (fy1 - fy0) * h, uv))
        M, metal = self.metal_texture, self.metal
        sides = [
            quad(M, back, neg(r), u, w, h, metal),
            quad(M, along(mid, u, h / 2), r, neg(n), w, DEPTH, metal),
            quad(M, along(mid, u, -h / 2), r, n, w, DEPTH, metal),
            quad(M, along(mid, r, -w / 2), n, u, DEPTH, h, metal),
            quad(M, along(mid, r, w / 2), neg(n), u, DEPTH, h, metal),
        ]
        # The box sorts as though it stood further back, so that a side seen almost edge on never
        # draws over the glass in front of it.
        for face in sides:
            face["sort_bias"] = BOX_SORT_BIAS
            face["box"] = True
        return faces + sides


def design(ship, hog, textures):
    model_name, metal_texture = cockpits.COCKPITS[ship]
    model = cockpits.Model(cockpits.model_path(hog, model_name))
    layout = dict(DEFAULT_LAYOUT)
    layout.update(LAYOUTS.get(ship, {}))
    if ship == "predator":
        p = PREDATOR
        designer = Designer(p["eye"], metal_texture, p["metal"])
        shifts = {0: [0.0, 0.0, 0.0], 1: list(p["hands_offset"])}
        left = designer.on_wall(LEFT_TILES, *p["left"][:4], p["left"][4], [1, 0, 0], p["turn"])
        right = designer.on_wall(RIGHT_TILES, *p["right"][:4], p["right"][4], [-1, 0, 0], p["turn"])
    else:
        metal = cockpits.metal_patch(os.path.join(textures, metal_texture.lower() + ".png"))
        designer = Designer(model.eye, metal_texture, metal)
        shifts = {0: model.part_shift(0), 1: model.part_shift(1)}
        view = surfaces.View(model, scale=0.5)
        for name, place in layout.items():
            if isinstance(place[4], str):
                layout[name], _ = anchored(view, place)
            else:
                layout[name] = fitted(model, place)
        left = designer.ahead(LEFT_TILES, *layout["left"])
        right = designer.ahead(RIGHT_TILES, *layout["right"])
    radar = designer.ahead(RADAR_TILES, *layout["radar"])
    rx, ry, rw, rh, rd, rlean = layout["radar"]
    for side in (-1, 1):
        sx = rx + side * (rw / 2 + LIGHTS_GAP + LIGHTS_WIDTH / 2)
        lights = designer.ahead(LIGHTS_TILES, sx, ry, LIGHTS_WIDTH, rh, rd, rlean)
        if side == 1:
            for face in lights:
                if face["texture"] == "PredHD_lt":
                    face["uv"] = [face["uv"][0] + 2.0, face["uv"][1], face["uv"][2] + 2.0, face["uv"][3]]
        radar += lights
    if ship != "predator":
        radar += designer.ahead(POWER_TILES, *POWER, layout["radar"][4], layout["radar"][5])
    for face in radar:
        face["part"] = 1
    comms = designer.ahead(COMMS_TILES, *layout["comms"])
    for face in comms:
        face["sort_bias"] = COMMS_SORT_BIAS[1] if face.get("box") else COMMS_SORT_BIAS[0]
    mfd = designer.ahead(MFD_TILES, *layout["mfd"])
    if ship != "predator":
        # Fixed to the frame, the screens stand just in front of a strut or a bar, whose long faces
        # sort nearer than they are: the screens sort nearer still.
        for face in left + right + mfd:
            face["sort_bias"] = FIXED_SORT_BIAS[1] if face.get("box") else FIXED_SORT_BIAS[0]
    panels = left + right + radar + comms + mfd
    for panel in panels:
        panel.pop("box", None)
        shift = shifts[panel.get("part", 0)]
        panel["centre"] = [panel["centre"][i] - shift[i] for i in range(3)]
    # Faces of one texture next to each other, so that each texture makes one surface of the mesh.
    panels.sort(key=lambda panel: (panel.get("part", 0), panel["texture"]))
    return panels


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__ or "usage: py design.py <ship> <hog folder> <cockpit textures folder>")
    print(json.dumps(design(sys.argv[1], sys.argv[2], sys.argv[3]), indent=1))
