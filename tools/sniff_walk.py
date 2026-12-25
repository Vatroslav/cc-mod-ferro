"""Trial: the nose-down walk drawn as a puppet instead of frame by frame (not in the mod).

ChatGPT redraws every frame from scratch, so it never kept the legs apart: in its walk the same
front leg goes forward twice (sniff-1 to 4, rejected). Here the head, the trunk and the tail are
the pixels of ONE of its frames (sniff-1) in every frame, and only the legs are drawn in code: each
leg is a chain of joints, the paw follows a computed step (on the ground it moves back exactly as
fast as the grass) and the joints above follow the paw. The legs are drawn straight on the 76x44
canvas in the frozen palette, so nothing is downsampled.

Writes preview/sniff-walk/*.png and preview/sniff-walk.html (only for viewing, not committed).
Run (from the repo root, after tools/build.py): python tools/sniff_walk.py
"""

import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PX = ROOT / "assets" / "px"
OUT = ROOT / "preview" / "sniff-walk"

W, H = 76, 44
BASE = "sniff-1.png"

PALETTE = json.loads((ROOT / "assets" / "palette.json").read_text(encoding="utf-8"))
RGB = [tuple(int(c[i : i + 2], 16) for i in (1, 3, 5)) for c in PALETTE["fur"]]
OUTLINE = len(RGB) - 1  # the darkest fur colour is the outline
DARK = [OUTLINE - 1, OUTLINE]  # both colours the edge of the drawings is made of
CLEAR = -1

# The step. A walk is four beats: hind, front of the same side, the other hind, the other front,
# a quarter of the loop apart, each paw on the ground for more than half of it.
FRAMES = 8
FRAME_S = 0.1
STEP_PX = 2  # how far a paw on the ground moves back per frame, and the grass with it
STANCE = 5  # of the 8 frames a paw is on the ground between landing and lifting off
SPEED = STEP_PX / FRAME_S
PHASE = {"near-hind": 0, "near-front": 2, "far-hind": 4, "far-front": 6}  # frames ahead
LIFT = [0.9, 2.4, 1.8]  # height of the paw in the frames after lifting off
SWING = [0.0, 0.3, 0.75]  # how far forward it has come in them

# Rest positions on the canvas: (x, y) of the joint in the trunk and the x of the paw under it.
LEGS = {
    "near-front": {"joint": (36.0, 30.0), "paw": 36.5, "ground": 40.7},
    "far-front": {"joint": (38.5, 30.0), "paw": 38.5, "ground": 39.7},
    "near-hind": {"joint": (14.5, 27.5), "paw": 13.5, "ground": 40.7},
    "far-hind": {"joint": (18.0, 27.5), "paw": 17.5, "ground": 39.7},
}
# fur from the light to the shaded side of a leg, as indexes into the palette
NEAR_RAMP = [0, 1, 1, 2, 2, 3, 3, 4]
FAR_RAMP = [8, 8, 9, 9, 9, 11, 11]

# The lowest row of the trunk by column, without the legs: (x, y) points, linear between them.
BELLY = [(9, 29), (10, 30), (12, 31), (17, 31), (21, 30), (24, 31), (29, 32), (33, 33), (40, 33)]
# The head from sniff-1, drawn over the legs: its left edge by row, from the row where the front
# leg starts to cover the neck.
HEAD_LEFT = {31: 41, 32: 41, 33: 40, 34: 41, 35: 42, 36: 43, 37: 43, 38: 45, 39: 46, 40: 47, 41: 51}
# The trunk keeps its own thigh and shoulder down to row 28, and lower outside these columns, so
# the top of a leg that swings out over the saddle is slanted and not cut flat.
KEEP_ROW = 28
KEEP = {"near-hind": (10, 18), "near-front": (34, 40)}
# The chest between the front leg and the head, where sniff-1 has the leg: colour by column.
CHEST = {37: 8, 38: 8, 39: 11, 40: 16}
CHEST_ROWS = range(30, 34)


def load(name: str) -> np.ndarray:
    """A built frame as palette indexes, CLEAR where it is transparent."""
    rgba = np.array(Image.open(PX / name).convert("RGBA"))
    out = np.full(rgba.shape[:2], CLEAR)
    for i, c in enumerate(RGB):
        out[(rgba[..., :3] == c).all(axis=2) & (rgba[..., 3] > 0)] = i
    return out


def save(a: np.ndarray, path: Path) -> None:
    rgba = np.zeros((*a.shape, 4), np.uint8)
    for i, c in enumerate(RGB):
        rgba[a == i] = (*c, 255)
    Image.fromarray(rgba).save(path)


def belly(x: int) -> float:
    xs, ys = zip(*BELLY)
    return float(np.interp(x, xs, ys))


def parts() -> tuple[np.ndarray, np.ndarray]:
    """sniff-1 cut in two: the trunk with the tail and without legs, and the head."""
    base = load(BASE)
    trunk = np.full((H, W), CLEAR)
    head = np.full((H, W), CLEAR)
    for y in range(H):
        for x in range(W):
            if y in HEAD_LEFT and x >= HEAD_LEFT[y]:
                head[y, x] = base[y, x]
            elif y <= (30 if x > 40 else belly(x)):
                trunk[y, x] = base[y, x]
    for x, colour in CHEST.items():
        for y in CHEST_ROWS:
            trunk[y, x] = colour
    return trunk, head


def bend(a: tuple, b: tuple, upper: float, lower: float, side: int) -> tuple[float, float]:
    """The middle joint between a and b for bones of these lengths; side 1 bends it forward."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-6, min(math.hypot(dx, dy), upper + lower - 1e-3))
    along = (upper**2 - lower**2 + d**2) / (2 * d)
    off = math.sqrt(max(0.0, upper**2 - along**2))
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    return a[0] + ux * along + side * uy * off, a[1] + uy * along - side * ux * off


def paw_at(leg: str, frame: int) -> tuple[float, float, float]:
    """x offset, height above the ground and place in the step (0-1 on the ground, 1-2 in the air)."""
    k = (frame + PHASE[leg]) % FRAMES
    reach = STANCE * STEP_PX / 2
    if k < STANCE:
        return reach - k * STEP_PX, 0.0, k / STANCE
    s = k - STANCE
    return -reach + 2 * reach * SWING[s], LIFT[s], 1 + s / (FRAMES - STANCE)


def bones(leg: str, frame: int, bob: int) -> list[tuple]:
    """The leg as tapered bones (x0, y0, radius0, x1, y1, radius1), from the trunk to the paw."""
    spec = LEGS[leg]
    dx, lift, place = paw_at(leg, frame)
    jx, jy = spec["joint"][0], spec["joint"][1] - bob
    px, py = spec["paw"] + dx, spec["ground"] - lift
    if leg.endswith("front"):
        jx += dx * 0.12  # the shoulder rolls with the leg and rises with it
        jy -= lift * 0.5
        # the wrist: over the paw on the ground, ahead of it while the paw hangs in the air
        lean = 0.6 if place < 1 else 1.6
        wx, wy = px - 0.3 + (lean if place >= 1 else 0), py - 3.4
        ex, ey = bend((jx, jy), (wx, wy), 3.6, 5.4, -1)
        toe = (1.5, 0.0) if place < 1 else (0.9, 1.0)
        return [(jx, jy, 3.3, ex, ey, 2.6), (ex, ey, 2.6, wx, wy, 1.9), (wx, wy, 1.9, px, py, 1.7),
                (px, py, 1.7, px + toe[0], py + toe[1], 1.5)]
    jx += dx * 0.1
    # the hock: behind the paw when it lands, over it when it pushes off
    tilt = math.radians(-32 + 50 * min(place, 1.0)) if place < 1 else math.radians(30 - 50 * (place - 1))
    hx, hy = px + 4.4 * math.sin(tilt), py - 4.4 * math.cos(tilt)
    kx, ky = bend((jx, jy), (hx, hy), 5.6, 5.8, 1)
    toe = (1.5, 0.0) if place < 1 else (0.9, 1.0)
    return [(jx, jy, 4.4, kx, ky, 3.2), (kx, ky, 3.2, hx, hy, 1.8), (hx, hy, 1.8, px, py, 1.6),
            (px, py, 1.6, px + toe[0], py + toe[1], 1.5)]


def speckle(a: int, b: int) -> float:
    """A fixed value from -0.5 to 0.5 for a spot on the leg, so the fur moves with it."""
    n = (a * 73856093 ^ b * 19349663) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n >> 8) & 0xFFFF) / 0xFFFF - 0.5


def draw_leg(leg: str, frame: int, bob: int) -> np.ndarray:
    out = np.full((H, W), CLEAR)
    ramp = NEAR_RAMP if leg.startswith("near") else FAR_RAMP
    chain = bones(leg, frame, bob)
    for y in range(H):
        for x in range(W):
            best = None
            walked = 0.0
            for x0, y0, r0, x1, y1, r1 in chain:
                vx, vy = x1 - x0, y1 - y0
                length = math.hypot(vx, vy)
                t = 0.0 if length == 0 else min(1.0, max(0.0, ((x - x0) * vx + (y - y0) * vy) / length**2))
                cx, cy, r = x0 + t * vx, y0 + t * vy, r0 + t * (r1 - r0)
                d = math.hypot(x - cx, y - cy) - r
                if best is None or d < best[0]:
                    best = (d, (x - cx) / r, (y - cy) / r, walked + t * length)
                walked += length
            d, nx, ny, along = best
            if d > 0:
                continue
            shade = 0.45 + 0.4 * nx + 0.15 * ny + 0.45 * speckle(round(along), round(nx * 2))
            out[y, x] = ramp[min(len(ramp) - 1, max(0, int(shade * len(ramp))))]
    return out


def outlined(fill: np.ndarray) -> np.ndarray:
    """The figure with an outline of one pixel around its fur. Where the drawing already has its
    outline, nothing is added."""
    fur = (fill != CLEAR) & ~np.isin(fill, DARK)
    near = np.zeros_like(fur)
    near[1:] |= fur[:-1]
    near[:-1] |= fur[1:]
    near[:, 1:] |= fur[:, :-1]
    near[:, :-1] |= fur[:, 1:]
    out = fill.copy()
    out[near & (fill == CLEAR)] = OUTLINE
    return out


def over(*layers: np.ndarray) -> np.ndarray:
    out = np.full((H, W), CLEAR)
    for a in layers:
        out = np.where(a != CLEAR, a, out)
    return out


def moved(a: np.ndarray, dy: int) -> np.ndarray:
    out = np.full((H, W), CLEAR)
    if dy:
        out[:-dy] = a[dy:]
        return out
    return a


def frame(i: int, trunk: np.ndarray, head: np.ndarray) -> np.ndarray:
    # she is highest when a front leg stands straight under her, twice per loop
    bob = 1 if i % 4 in (1, 2) else 0
    near = moved(trunk, bob)
    xs = np.arange(W)
    for leg, (left, right) in KEEP.items():
        drawn = draw_leg(leg, i, bob)
        outside = np.maximum(0, np.maximum(left - xs, xs - right))
        rows = np.arange(H)[:, None] > KEEP_ROW - bob + 0.7 * outside
        near = np.where((drawn != CLEAR) & (rows | (near == CLEAR)), drawn, near)
    return over(
        outlined(draw_leg("far-hind", i, bob)),
        outlined(draw_leg("far-front", i, bob)),
        outlined(near),
        moved(head, bob),
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    trunk, head = parts()
    save(trunk, OUT / "part-trunk.png")
    save(head, OUT / "part-head.png")
    for i in range(FRAMES):
        save(frame(i, trunk, head), OUT / f"new-{i}.png")
    for i in range(1, 5):
        shutil.copy(PX / f"sniff-{i}.png", OUT / f"old-{i - 1}.png")
    for layer in ("back", "clouds", "ground"):
        shutil.copy(PX / f"meadow-{layer}.png", OUT / f"meadow-{layer}.png")
    page = (ROOT / "tools" / "sniff_walk.html").read_text(encoding="utf-8")
    values = {"frames": FRAMES, "frame_s": FRAME_S, "speed": SPEED}
    (ROOT / "preview" / "sniff-walk.html").write_text(page.replace("/*NEW*/null", json.dumps(values)), encoding="utf-8")
    print(f"{FRAMES} frames, {FRAME_S} s each, {SPEED:g} px/s")


if __name__ == "__main__":
    main()
