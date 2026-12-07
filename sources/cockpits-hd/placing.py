# Finds where a screen can hang on a cockpit's model so that it looks fixed to it: one of its edges
# against a piece of the cockpit (a console it stands on, a bar it hangs from, a strut beside it),
# and nothing of the cockpit in front of it.
#
# A screen is (sx, sy, w, h) in pixels of a 1280 by 960 frame, and an anchor: "bottom" stands it
# on what is under its bottom edge, "top" hangs it from what is over its top edge, "left" and
# "right" set it against what is beside that edge, "back" sets it against what is behind it all.
# `depth` gives how far ahead of the eye it then stands.
import numpy as np

F = 818.0

# How far in front of the piece it fixes to the screen's anchored edge stands, in model units.
GAP = 8.0
# The anchored edge is sampled this far into the screen, as a share of its size, and over the middle
# 80 per cent of its length.
INSET = 0.04


def _samples(view, xs, ys, parts):
    """The depths the view sees at frame pixels (xs, ys), inf where nothing of `parts` is."""
    s = view.scale
    xi = np.clip((np.asarray(xs) * s).astype(int), 0, view.depth.shape[1] - 1)
    yi = np.clip((np.asarray(ys) * s).astype(int), 0, view.depth.shape[0] - 1)
    inside = (np.asarray(xs) >= 0) & (np.asarray(xs) < 1280) & (np.asarray(ys) >= 0) & (np.asarray(ys) < 960)
    d = view.depth[yi, xi].copy()
    p = view.part[yi, xi]
    d[~np.isin(p, parts) | ~inside] = np.inf
    return d


def edge_points(sx, sy, w, h, anchor, n=24):
    """Frame pixels just inside the screen's `anchor` edge, or edges joined by "+", such as
    "top+left" for a screen set into a corner."""
    if "+" in anchor:
        points = [edge_points(sx, sy, w, h, a, n) for a in anchor.split("+")]
        return np.concatenate([p[0] for p in points]), np.concatenate([p[1] for p in points])
    t = np.linspace(-0.4, 0.4, n)
    if anchor == "bottom":
        return sx + t * w, np.full(n, sy + h * (0.5 - INSET))
    if anchor == "top":
        return sx + t * w, np.full(n, sy - h * (0.5 - INSET))
    if anchor == "left":
        return np.full(n, sx - w * (0.5 - INSET)), sy + t * h
    if anchor == "right":
        return np.full(n, sx + w * (0.5 - INSET)), sy + t * h
    gx, gy = np.meshgrid(np.linspace(-0.45, 0.45, 8), np.linspace(-0.45, 0.45, 8))
    return (sx + gx * w).ravel(), (sy + gy * h).ravel()


def rect_points(sx, sy, w, h, n=12):
    gx, gy = np.meshgrid(np.linspace(-0.5, 0.5, n), np.linspace(-0.5, 0.5, n))
    return (sx + gx * w).ravel(), (sy + gy * h).ravel()


def assess(view, sx, sy, w, h, anchor, parts=(0,)):
    """How well the screen fixes to the model: a dict with its depth (how far ahead of the eye, as
    design.py's `d`), the share of its anchored edge with something behind it, how evenly
    deep that is, the share of the screen something of the model is in front of, and the share of
    the screen with the model behind it. None if the edge meets nothing."""
    ex, ey = edge_points(sx, sy, w, h, anchor)
    d = _samples(view, ex, ey, parts)
    hit = np.isfinite(d)
    cover = hit.mean()
    if cover == 0:
        return None
    dd = d[hit]
    depth = float(np.median(dd)) - GAP if anchor != "back" else float(dd.min()) - GAP
    spread = float(np.std(dd) / max(np.median(dd), 1.0))
    rx, ry = rect_points(sx, sy, w, h)
    every = _samples(view, rx, ry, tuple(range(8)))
    # Something of the model nearer than the screen, other than at the anchored edge itself.
    front = float((every < depth - 25.0).mean())
    behind = float(np.isfinite(every).mean())
    return {"depth": depth, "cover": float(cover), "spread": spread, "front": front, "behind": behind}
