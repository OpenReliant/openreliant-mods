# What of a cockpit's model the eye sees at each pixel of a 1280 by 960 frame: how far, which face,
# and the face's plane, so that design.py can stand each screen flat on a piece of the cockpit.
#
# usage: py surfaces.py <ship> <hog folder> [<reference capture.png> <out.png>]
#   with a capture of the cockpit (without the mod), draws the faces' shading over it, to check that
#   the projection matches the game's.
import sys

import numpy as np

import cockpits

F = 818.0
W, H = 1280, 960


class View:
    """The model as the eye sees it at `scale` of the frame's pixels."""

    def __init__(self, model, scale=0.5, parts=None):
        self.scale = scale
        w, h = int(W * scale), int(H * scale)
        self.depth = np.full((h, w), np.inf)
        self.face = np.full((h, w), -1, dtype=np.int32)
        self.part = np.full((h, w), -1, dtype=np.int32)
        # Each face: its three corners and its unit normal, toward the eye, in the eye's frame.
        self.corners = []
        self.normals = []
        ys, xs = np.mgrid[0:h, 0:w]
        # The ray through each pixel's centre: (rx, ry, 1).
        rx = ((xs + 0.5) / scale - 640.0) / F
        ry = ((ys + 0.5) / scale - 480.0) / F
        for part in range(len(model.parts)) if parts is None else parts:
            for tri in model.triangles(part):
                a, b, c = (np.array(p, dtype=float) for p in tri)
                n = np.cross(b - a, c - a)
                length = np.linalg.norm(n)
                if length == 0:
                    continue
                n /= length
                if np.dot(n, a) > 0:  # face it toward the eye, at the origin
                    n = -n
                index = len(self.corners)
                self.corners.append((a, b, c))
                self.normals.append(n)
                if min(a[2], b[2], c[2]) < 20:
                    continue
                pts = [(640 + F * p[0] / p[2], 480 + F * p[1] / p[2]) for p in (a, b, c)]
                x0 = max(int(min(p[0] for p in pts) * scale) - 1, 0)
                x1 = min(int(max(p[0] for p in pts) * scale) + 2, w)
                y0 = max(int(min(p[1] for p in pts) * scale) - 1, 0)
                y1 = min(int(max(p[1] for p in pts) * scale) + 2, h)
                if x0 >= x1 or y0 >= y1:
                    continue
                # Ray against the triangle's plane, then inside test by barycentrics.
                sx, sy = rx[y0:y1, x0:x1], ry[y0:y1, x0:x1]
                denom = n[0] * sx + n[1] * sy + n[2]
                with np.errstate(divide="ignore", invalid="ignore"):
                    t = np.dot(n, a) / denom
                px, py, pz = sx * t, sy * t, t
                v0, v1 = b - a, c - a
                d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
                qx, qy, qz = px - a[0], py - a[1], pz - a[2]
                d20 = qx * v0[0] + qy * v0[1] + qz * v0[2]
                d21 = qx * v1[0] + qy * v1[1] + qz * v1[2]
                den = d00 * d11 - d01 * d01
                if den == 0:
                    continue
                v = (d11 * d20 - d01 * d21) / den
                u = (d00 * d21 - d01 * d20) / den
                inside = (v >= -1e-4) & (u >= -1e-4) & (u + v <= 1 + 1e-4) & (t > 20)
                nearer = inside & (t < self.depth[y0:y1, x0:x1])
                self.depth[y0:y1, x0:x1][nearer] = t[nearer]
                self.face[y0:y1, x0:x1][nearer] = index
                self.part[y0:y1, x0:x1][nearer] = part
        self.normals = np.array(self.normals)

    def point(self, sx, sy):
        """The model's point seen at frame pixel (sx, sy), its face and its normal, or None."""
        x, y = int(sx * self.scale), int(sy * self.scale)
        if not (0 <= y < self.depth.shape[0] and 0 <= x < self.depth.shape[1]):
            return None
        z = self.depth[y, x]
        if not np.isfinite(z):
            return None
        f = self.face[y, x]
        p = np.array([(sx - 640.0) / F * z, (sy - 480.0) / F * z, z])
        return p, f, self.normals[f], int(self.part[y, x])

    def shading(self):
        """An RGB picture: each face coloured by its normal, black where nothing is."""
        out = np.zeros(self.depth.shape + (3,), dtype=np.uint8)
        hit = self.face >= 0
        n = self.normals[self.face[hit]]
        out[hit] = ((n * 0.5 + 0.5) * 255).astype(np.uint8)
        return out


def main():
    ship, hog = sys.argv[1], sys.argv[2]
    model = cockpits.Model(cockpits.model_path(hog, cockpits.COCKPITS[ship][0]))
    view = View(model)
    if len(sys.argv) > 4:
        from PIL import Image

        ref = Image.open(sys.argv[3]).convert("RGB").resize((int(W * view.scale), int(H * view.scale)))
        shade = Image.fromarray(view.shading())
        Image.blend(ref, shade, 0.45).save(sys.argv[4])


if __name__ == "__main__":
    main()
