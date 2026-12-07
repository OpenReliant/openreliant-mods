# The cockpits the screens go in, and what of each model the placing needs, read from the player's
# own game files: the eye, the centre the engine moves the model's origin to, and where its parts
# stand.
#
# The engine hangs the cockpit's model from the camera with its eye at the camera
# (camera.zig, Cockpit.place), after moving the model's origin to its centre of mass
# (object_recentre). A point v of part i then shows at v + (position_i - centre) - eye in the
# camera's frame, with the ship at rest. design.py works in the eye's frame and moves each panel
# into its part's coordinates with `part_shift`.
import os
import struct

# Each ship the player flies, by its script name (main.zig's player_ships): the cockpit's model,
# and the texture of the model's own that the screens' boxes take their metal from.
COCKPITS = {
    "predator": ("preg_frm.shp", "Pred_cp01"),
    "naginata": ("nagg_frm.shp", "Nag_cpit"),
    "grendel": ("gre2_frm.shp", "cpit0"),
    "crusader": ("cru3_frm.shp", "Crus_cpit"),
    "coyote": ("coyg_frm.shp", "Coyo_cpit"),
    "mirage": ("mirg_frm.shp", "Mira_cpit"),
    "tempest": ("temg_frm.shp", "Temp_cpit"),
    "patriot": ("pat2_frm.shp", "Patr_cpit"),
    "wolverine": ("wolv_frm.shp", "Wolv_cpit"),
    "reaper": ("rea2_frm.shp", "Reap_cpit"),
    "shroud": ("shr2_frm.shp", "Shrd_cp01"),
    "phoenix": ("phe2_frm.shp", "CPIT1"),
}

TAG_HEADER, TAG_PART, TAG_LOD, TAG_FACE, TAG_VERTEX, TAG_END = 0x00, 0x01, 0x02, 0x03, 0x04, 0xFFFF


class Model:
    """What the placing needs of a cockpit's model."""

    def __init__(self, path):
        data = open(path, "rb").read()
        self.eye = None
        self.parts = []
        # Each part's finest level: its vertices, and its faces' three vertices each.
        self.vertices = {}
        self.faces = {}
        lod_part = -1
        pos = 0
        while pos + 2 <= len(data):
            (tag,) = struct.unpack_from("<H", data, pos)
            if tag == TAG_END:
                break
            size, count = struct.unpack_from("<HH", data, pos + 2)
            body = data[pos + 6 : pos + 6 + size * count]
            if tag == TAG_HEADER:
                self.eye = list(struct.unpack_from("<3f", body, 8))
            elif tag == TAG_PART:
                for r in range(count):
                    record = body[r * size : (r + 1) * size]
                    self.parts.append({
                        "position": list(struct.unpack_from("<3f", record, 0x44)),
                        "first_moments": list(struct.unpack_from("<3f", record, 0x80)),
                        "volume": struct.unpack_from("<f", record, 0x8C)[0],
                        "density": struct.unpack_from("<f", record, 0x90)[0],
                    })
            elif tag == TAG_LOD:
                lod_part += 1
            elif tag == TAG_VERTEX and lod_part not in self.vertices:
                self.vertices[lod_part] = [list(struct.unpack_from("<3f", body, i * size)) for i in range(count)]
            elif tag == TAG_FACE and lod_part not in self.faces:
                self.faces[lod_part] = [struct.unpack_from("<3I", body, i * size + 12) for i in range(count)]
            pos += 6 + size * count
        # The centre of mass, as node_mass_add and object_recentre work it out.
        mass = sum(p["density"] * p["volume"] for p in self.parts)
        moment = [sum((p["position"][k] * p["volume"] + p["first_moments"][k]) * p["density"] for p in self.parts) for k in range(3)]
        self.centre = [m / mass for m in moment] if mass else [0.0, 0.0, 0.0]

    def part_shift(self, part):
        """Where part `part`'s own coordinates put a point, from where the eye's frame puts it, with
        the eye's frame moved to the eye: a panel at c (eye's frame plus the eye) goes at c less
        this in the part."""
        position = self.parts[part]["position"]
        return [position[k] - self.centre[k] for k in range(3)]


    def triangles(self, part):
        """Part `part`'s faces, each as its three corners in the eye's frame: X lateral, Y down,
        Z ahead of the eye."""
        shift = self.part_shift(part)
        vertices = self.vertices.get(part, [])
        out = []
        for face in self.faces.get(part, []):
            if max(face) >= len(vertices):
                continue
            out.append([[vertices[i][k] + shift[k] - self.eye[k] for k in range(3)] for i in face])
        return out


def model_path(hog, name):
    files = {f.lower(): f for f in os.listdir(hog)}
    return os.path.join(hog, files[name.lower()])


def metal_patch(texture_png, size=24):
    """The plainest square of `texture_png`, `size` pixels across, of a mid brightness: the
    screens' boxes show it, as u0, v0, u1, v1."""
    from PIL import Image

    image = Image.open(texture_png).convert("L")
    w, h = image.size
    pixels = image.load()
    best = None
    for y in range(0, h - size, 4):
        for x in range(0, w - size, 4):
            values = [pixels[x + i, y + j] for j in range(0, size, 2) for i in range(0, size, 2)]
            mean = sum(values) / len(values)
            if not 50 <= mean <= 110:
                continue
            spread = sum((v - mean) ** 2 for v in values) / len(values)
            if best is None or spread < best[0]:
                best = (spread, x, y)
    if best is None:
        return [0.0, 0.0, size / w, size / h]
    _, x, y = best
    return [x / w, y / h, (x + size) / w, (y + size) / h]
