"""Adds flat textured panels (screens) to the first level of detail of one part of a StarLancer
.SHP model, and keeps everything else in the file as it is: the header and its eye point, the other
parts, the lights, the animation clips.

usage: py shp_add_panels.py <in.shp> <out.shp> <panels.json>

panels.json is a list of panels, each:
    {"texture": "PredHD_left",          new material name (a PNG of that name in the mod)
     "centre": [x, y, z],               in the part's own coordinates (sltool shp info: model space)
     "right": [x, y, z],                direction of the texture's u axis
     "up": [x, y, z],                   direction of the texture's top (v = 0)
     "width": w, "height": h,           in model units
     "part": 0,                         optional, the part to add to (0 = the cockpit frame)
     "two_sided": true,                 optional
     "uv": [u0, v0, u1, v1],            optional, the part of the texture it shows (default all)
     "sort_bias": 0.0}                  optional, the face's sort bias: a third of it is added to its
                                        depth when blended faces are sorted, so a larger one draws
                                        earlier, under nearer faces

A texture the part already uses, such as Pred_cp01, is shared rather than added again.

Coordinates: X lateral, Y down, Z forward, as the file stores them.
"""

import json
import struct
import sys

TAG_PART, TAG_LOD, TAG_FACE, TAG_VERTEX, TAG_MATERIAL, TAG_END = 0x01, 0x02, 0x03, 0x04, 0x06, 0xFFFF
SHADING_LIT = 0x06
FLAG_TWO_SIDED = 0x02


def read_chunks(data):
    chunks, pos = [], 0
    while pos + 2 <= len(data):
        (tag,) = struct.unpack_from("<H", data, pos)
        if tag == TAG_END:
            chunks.append([tag, 0, 0, b""])
            break
        size, count = struct.unpack_from("<HH", data, pos + 2)
        body = data[pos + 6 : pos + 6 + size * count]
        chunks.append([tag, size, count, body])
        pos += 6 + size * count
    return chunks


def write_chunks(chunks):
    out = bytearray()
    for tag, size, count, body in chunks:
        if tag == TAG_END:
            out += struct.pack("<HHH", TAG_END, 0, 0)
            break
        out += struct.pack("<HHH", tag, size, count) + body
    return bytes(out)


def sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def add(a, b):
    return [a[i] + b[i] for i in range(3)]


def scale(a, s):
    return [x * s for x in a]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    length = sum(x * x for x in a) ** 0.5
    return [x / length for x in a]


def part_chunks(chunks, part):
    """The indices of the vertex, face and material chunks of `part`'s first level."""
    found = {}
    seen_parts = -1
    for i, (tag, _, _, _) in enumerate(chunks):
        if tag == TAG_LOD:
            seen_parts += 1
        if seen_parts != part:
            continue
        if tag in (TAG_VERTEX, TAG_FACE, TAG_MATERIAL) and tag not in found:
            found[tag] = i
    if len(found) != 3:
        raise SystemExit("part %d has no vertex, face and material chunks" % part)
    return found[TAG_VERTEX], found[TAG_FACE], found[TAG_MATERIAL]


def add_panel(chunks, panel):
    v_index, f_index, m_index = part_chunks(chunks, panel.get("part", 0))
    vertex, face, material = chunks[v_index], chunks[f_index], chunks[m_index]

    # The material: the part's own if it has one of that name, else a new one.
    name = panel["texture"].encode("ascii")
    if len(name) >= 64:
        raise SystemExit("texture name too long: %s" % panel["texture"])
    size = material[1]
    names = [material[3][i * size : (i + 1) * size].split(b"\0")[0].lower() for i in range(material[2])]
    if name.lower() in names:
        material_number = names.index(name.lower())
    else:
        material_number = material[2]
        material[3] += name.ljust(size, b"\0")
        material[2] += 1

    # Four corners: top left, top right, bottom right, bottom left.
    right = unit(panel["right"])
    up = unit(panel["up"])
    # The panel faces the viewer who sees `right` to the right and `up` upward: right x up, in this
    # right-handed frame where Y points down.
    normal = unit(cross(right, up))
    centre = panel["centre"]
    half_w, half_h = panel["width"] / 2.0, panel["height"] / 2.0
    corners = [
        add(add(centre, scale(right, -half_w)), scale(up, half_h)),
        add(add(centre, scale(right, half_w)), scale(up, half_h)),
        add(add(centre, scale(right, half_w)), scale(up, -half_h)),
        add(add(centre, scale(right, -half_w)), scale(up, -half_h)),
    ]
    u0, v0, u1, v1 = panel.get("uv", [0.0, 0.0, 1.0, 1.0])
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

    first = vertex[2]
    # Each vertex record copies the bytes past the normal from the part's first vertex.
    tail = vertex[3][24 : vertex[1]] if vertex[2] else b"\x01\0\0\0\0\0\0\0"
    for corner in corners:
        vertex[3] += struct.pack("<3f3f", *corner, *normal) + tail[: vertex[1] - 24]
    vertex[2] += 4

    # Two triangles, wound so that their front faces along `normal`.
    flags = FLAG_TWO_SIDED if panel.get("two_sided", False) else 0
    for a, b, c in ((0, 1, 2), (0, 2, 3)):
        p = [corners[a], corners[b], corners[c]]
        if sum(x * y for x, y in zip(cross(sub(p[1], p[0]), sub(p[2], p[0])), normal)) < 0:
            b, c = c, b
        record = struct.pack(
            "<6I3f3f3fIfIII",
            material_number, SHADING_LIT, flags,
            first + a, first + b, first + c,
            uvs[a][0], uvs[b][0], uvs[c][0],
            uvs[a][1], uvs[b][1], uvs[c][1],
            *normal, 0, float(panel.get("sort_bias", 0.0)), 0, 0, 0,
        )
        face[3] += record[: face[1]].ljust(face[1], b"\0")
        face[2] += 1


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    data = open(sys.argv[1], "rb").read()
    panels = json.load(open(sys.argv[3]))
    chunks = read_chunks(data)
    for panel in panels:
        add_panel(chunks, panel)
    open(sys.argv[2], "wb").write(write_chunks(chunks))
    print("wrote %s with %d panels" % (sys.argv[2], len(panels)))


if __name__ == "__main__":
    main()
