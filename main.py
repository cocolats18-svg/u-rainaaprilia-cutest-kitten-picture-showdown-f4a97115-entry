#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — make.fun entry (program/v1).

Pure-stdlib Python: draws an original kitten picture (a tiny cream-and-ginger
kitten asleep, curled in a sunlit knitted basket, with a butterfly) with its
own rasterizer and PNG encoder, and writes it to /output/entry.png.

No third-party modules, no network, no files read at runtime.
"""

import math
import os
import random
import struct
import zlib

W, H = 800, 800

# ---------------------------------------------------------------- palette
CREAM = (250, 236, 205)
CREAM_D = (238, 214, 172)
GINGER = (232, 158, 86)
GINGER_D = (214, 132, 58)
GINGER_L = (245, 190, 128)
PINK = (244, 164, 168)
PINK_D = (226, 120, 130)
BROWN = (122, 84, 52)
DARK = (74, 52, 38)
WHITE = (255, 252, 246)
AMBER = (176, 110, 40)
BASKET = (196, 148, 92)
BASKET_D = (168, 120, 66)
BASKET_L = (216, 172, 118)

# ---------------------------------------------------------------- framebuffer
buf = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def blend_px(x, y, color, a):
    """Alpha-blend color over pixel (x, y); a in 0..1."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            buf[i] = int(buf[i] * (1 - a) + color[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def lerp(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, soft=1.5):
    """Filled ellipse with a soft edge."""
    x0 = max(0, int(cx - rx - soft - 1))
    x1 = min(W - 1, int(cx + rx + soft + 1))
    y0 = max(0, int(cy - ry - soft - 1))
    y1 = min(H - 1, int(cy + ry + soft + 1))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            d = dx * dx + dy * dy
            if d <= 1.0:
                blend_px(x, y, color, alpha)
            elif d <= (1.0 + soft / min(rx, ry)) ** 2:
                t = 1.0 - (math.sqrt(d) - 1.0) / (soft / min(rx, ry))
                blend_px(x, y, color, alpha * max(0.0, min(1.0, t)))


def circle(cx, cy, r, color, alpha=1.0, soft=1.5):
    ellipse(cx, cy, r, r, color, alpha, soft)


def disc(cx, cy, r, color, alpha=1.0):
    """Hard-edged filled circle (for small details)."""
    ellipse(cx, cy, r, r, color, alpha, soft=0.6)


def line(x0, y0, x1, y1, color, width=1, alpha=1.0):
    """Bresenham line with round caps, thickness in px."""
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy), 1))
    r = width / 2.0
    for s in range(steps + 1):
        t = s / steps
        x = x0 + dx * t
        y = y0 + dy * t
        ellipse(x, y, r, r, color, alpha, soft=0.7)


def arc(cx, cy, rx, ry, a0, a1, color, width=2, alpha=1.0, n=48):
    """Elliptical arc, angles in radians."""
    prev = None
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x = cx + rx * math.cos(a)
        y = cy + ry * math.sin(a)
        if prev is not None:
            line(prev[0], prev[1], x, y, color, width, alpha)
        prev = (x, y)


def poly(points, color, alpha=1.0):
    """Filled polygon (scanline fill)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)) + 1)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[i])))
            xb = min(W - 1, int(math.floor(xs[i + 1])))
            for x in range(xa, xb + 1):
                blend_px(x, y, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            dx = max(x0 + r - x, 0, x - (x1 - r))
            dy = max(y0 + r - y, 0, y - (y1 - r))
            if dx * dx + dy * dy <= r * r:
                blend_px(x, y, color, alpha)


def speckle(cx, cy, rx, ry, color, count, rng, alpha=0.5, size=1.6):
    """Deterministic fur speckle inside an ellipse."""
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x = cx + rx * rr * math.cos(a)
        y = cy + ry * rr * math.sin(a)
        ellipse(x, y, size, size * 0.7, color, alpha, soft=0.8)


# ---------------------------------------------------------------- scene
def draw():
    rng = random.Random(20261202)

    # --- background: warm golden-hour gradient
    top = (255, 226, 178)
    mid = (252, 205, 150)
    bot = (244, 178, 120)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            c = lerp(top, mid, t / 0.55)
        else:
            c = lerp(mid, bot, (t - 0.55) / 0.45)
        i = y * W * 3
        buf[i:i + W * 3] = bytes(c) * W

    # --- sun glow, upper right
    for yy in range(0, 320):
        for xx in range(480, 800):
            d = math.hypot(xx - 660, yy - 110) / 260.0
            if d < 1.0:
                a = (1.0 - d) * 0.35
                blend_px(xx, yy, (255, 244, 200), a)

    # --- soft bokeh dots
    bokeh = [(120, 150, 46, (255, 214, 160)), (210, 90, 26, (255, 236, 200)),
             (700, 260, 34, (255, 220, 170)), (90, 330, 30, (255, 226, 180)),
             (640, 420, 22, (255, 240, 210)), (150, 470, 20, (255, 228, 190)),
             (740, 120, 18, (255, 244, 214))]
    for (bx, by, br, bc) in bokeh:
        ellipse(bx, by, br, br, bc, alpha=0.30, soft=br * 0.55)

    # --- ground shadow under basket
    ellipse(400, 700, 260, 42, (190, 120, 70), alpha=0.28, soft=26)

    # --- basket back rim (behind kitten)
    ellipse(400, 525, 235, 62, BASKET_D, alpha=1.0, soft=3)
    ellipse(400, 518, 218, 52, (146, 102, 54), alpha=1.0, soft=3)

    # --- kitten body: curled ball, mostly hidden in basket
    ellipse(400, 545, 178, 118, CREAM, alpha=1.0, soft=4)
    # ginger patches on the curled back
    ellipse(330, 488, 62, 42, GINGER_L, alpha=0.85, soft=10)
    ellipse(470, 508, 54, 36, GINGER_L, alpha=0.8, soft=10)
    ellipse(400, 605, 90, 40, GINGER_L, alpha=0.55, soft=12)
    # stripes on the back
    for (sx, sy, sw) in [(300, 505, 10), (340, 478, 9), (455, 482, 9), (495, 515, 10)]:
        arc(sx, sy, sw, 26, math.pi * 1.05, math.pi * 1.95, GINGER, width=7, alpha=0.75)
    speckle(400, 545, 168, 108, CREAM_D, 260, rng, alpha=0.35)
    speckle(400, 545, 168, 108, GINGER_L, 120, rng, alpha=0.3)

    # --- head
    ellipse(400, 455, 126, 108, CREAM, alpha=1.0, soft=4)
    # ginger cap + cheek patches
    ellipse(400, 392, 102, 54, GINGER_L, alpha=0.8, soft=20)
    ellipse(308, 490, 44, 30, GINGER_L, alpha=0.65, soft=12)
    ellipse(494, 488, 42, 28, GINGER_L, alpha=0.65, soft=12)
    # forehead stripes: three soft short strokes
    arc(372, 392, 9, 22, math.pi * 1.15, math.pi * 1.85, GINGER, width=5, alpha=0.5)
    arc(400, 388, 9, 24, math.pi * 1.15, math.pi * 1.85, GINGER, width=5, alpha=0.5)
    arc(428, 392, 9, 22, math.pi * 1.15, math.pi * 1.85, GINGER, width=5, alpha=0.5)
    speckle(400, 455, 118, 100, CREAM_D, 200, rng, alpha=0.3)
    speckle(400, 394, 98, 48, GINGER, 60, rng, alpha=0.22)

    # --- ears
    poly([(296, 408), (316, 322), (372, 384)], GINGER, alpha=1.0)
    poly([(504, 408), (484, 322), (428, 384)], GINGER, alpha=1.0)
    poly([(312, 392), (324, 348), (354, 378)], PINK, alpha=1.0)
    poly([(488, 392), (476, 348), (446, 378)], PINK, alpha=1.0)
    # ear tufts
    line(316, 322, 310, 304, CREAM, width=3, alpha=0.9)
    line(484, 322, 490, 304, CREAM, width=3, alpha=0.9)

    # --- eyes: big, soft, half-closed (sleepy-happy)
    # left eye
    ellipse(350, 466, 36, 40, WHITE, alpha=1.0, soft=3)
    ellipse(350, 472, 27, 31, (214, 142, 62), alpha=1.0, soft=3)   # iris
    disc(350, 474, 14, DARK, alpha=1.0)                            # pupil
    disc(342, 462, 6, WHITE, alpha=0.95)                           # sparkle
    disc(358, 480, 3, WHITE, alpha=0.8)
    # lid covering top third
    ellipse(350, 434, 38, 27, CREAM, alpha=1.0, soft=4)
    arc(350, 466, 36, 40, math.pi * 1.08, math.pi * 1.92, BROWN, width=3, alpha=0.9)
    # right eye
    ellipse(450, 466, 36, 40, WHITE, alpha=1.0, soft=3)
    ellipse(450, 472, 27, 31, (214, 142, 62), alpha=1.0, soft=3)
    disc(450, 474, 14, DARK, alpha=1.0)
    disc(442, 462, 6, WHITE, alpha=0.95)
    disc(458, 480, 3, WHITE, alpha=0.8)
    ellipse(450, 434, 38, 27, CREAM, alpha=1.0, soft=4)
    arc(450, 466, 36, 40, math.pi * 1.08, math.pi * 1.92, BROWN, width=3, alpha=0.9)

    # --- muzzle, nose, mouth
    ellipse(400, 516, 54, 31, (252, 244, 222), alpha=0.9, soft=6)
    poly([(388, 510), (412, 510), (400, 524)], PINK_D, alpha=1.0)  # nose
    disc(400, 512, 2, (200, 90, 100), alpha=0.6)
    arc(400, 522, 12, 9, 0.15 * math.pi, 0.85 * math.pi, BROWN, width=2, alpha=0.8)
    # blush
    ellipse(320, 510, 17, 10, PINK, alpha=0.45, soft=5)
    ellipse(480, 510, 17, 10, PINK, alpha=0.45, soft=5)

    # --- whiskers
    for (wx0, wy0, wx1, wy1) in [(328, 516, 256, 500), (328, 524, 258, 524),
                                 (330, 532, 262, 548), (472, 516, 544, 500),
                                 (472, 524, 542, 524), (470, 532, 538, 548)]:
        line(wx0, wy0, wx1, wy1, (255, 250, 240), width=2, alpha=0.85)

    # --- basket front
    rounded_rect(178, 540, 622, 688, 26, BASKET, alpha=1.0)
    # weave: horizontal bands
    for yb in range(556, 688, 24):
        ellipse(400, yb, 222, 7, BASKET_L if (yb // 24) % 2 == 0 else BASKET_D,
                alpha=0.35, soft=2)
    # vertical weave strands
    for xv in range(200, 622, 34):
        line(xv, 546, xv, 682, BASKET_D, width=5, alpha=0.45)
        line(xv + 6, 546, xv + 6, 682, BASKET_L, width=2, alpha=0.4)
    # rim highlight
    arc(400, 546, 222, 40, math.pi * 0.05, math.pi * 0.95, BASKET_L, width=6, alpha=0.7)
    # basket bottom shadow
    ellipse(400, 682, 220, 16, BASKET_D, alpha=0.5, soft=8)

    # --- paws draped over the basket front rim (drawn AFTER the basket)
    ellipse(322, 566, 36, 25, CREAM, alpha=1.0, soft=3)
    ellipse(478, 566, 36, 25, CREAM, alpha=1.0, soft=3)
    speckle(322, 566, 30, 20, CREAM_D, 26, rng, alpha=0.35)
    speckle(478, 566, 30, 20, CREAM_D, 26, rng, alpha=0.35)
    for (px, py) in [(310, 584), (322, 588), (334, 584), (466, 584), (478, 588), (490, 584)]:
        line(px, py - 6, px, py + 4, CREAM_D, width=2, alpha=0.9)
    # tiny pink toe beans peeking
    disc(322, 592, 4, PINK, alpha=0.7)
    disc(478, 592, 4, PINK, alpha=0.7)

    # --- little paper heart pinned on the basket
    def heart(cx, cy, s, color, alpha=1.0):
        poly([(cx, cy + s * 0.9), (cx - s, cy - s * 0.1), (cx, cy - s * 0.7),
              (cx + s, cy - s * 0.1)], color, alpha)
        disc(cx - s * 0.45, cy - s * 0.25, s * 0.55, color, alpha)
        disc(cx + s * 0.45, cy - s * 0.25, s * 0.55, color, alpha)

    heart(400, 628, 22, PINK_D, alpha=0.95)
    heart(400, 626, 14, (250, 190, 196), alpha=0.95)

    # --- butterfly above the kitten's nose (tilted wings, clearly a butterfly)
    bx, by = 566, 296
    # upper wings, tilted outward
    ellipse(bx - 30, by - 14, 30, 18, (255, 170, 90), alpha=0.95, soft=3)
    ellipse(bx + 30, by - 14, 30, 18, (255, 170, 90), alpha=0.95, soft=3)
    # lower wings
    ellipse(bx - 20, by + 16, 17, 11, (255, 205, 140), alpha=0.95, soft=3)
    ellipse(bx + 20, by + 16, 17, 11, (255, 205, 140), alpha=0.95, soft=3)
    # wing spots
    disc(bx - 32, by - 14, 8, (255, 240, 200), alpha=0.9)
    disc(bx + 32, by - 14, 8, (255, 240, 200), alpha=0.9)
    disc(bx - 18, by + 16, 4, (255, 240, 200), alpha=0.85)
    disc(bx + 18, by + 16, 4, (255, 240, 200), alpha=0.85)
    # body + antennae
    line(bx, by - 20, bx, by + 22, DARK, width=4, alpha=0.95)
    arc(bx - 4, by - 22, 12, 14, math.pi * 1.2, math.pi * 1.7, DARK, width=2, alpha=0.9)
    arc(bx + 4, by - 22, 12, 14, math.pi * 1.3, math.pi * 1.8, DARK, width=2, alpha=0.9)

    # --- gentle vignette
    for yy in range(H):
        for xx in range(W):
            d = math.hypot((xx - 400) / 400.0, (yy - 400) / 400.0)
            if d > 0.92:
                blend_px(xx, yy, (150, 90, 50), (d - 0.92) * 0.55)


# ---------------------------------------------------------------- PNG encode
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    idat = zlib.compress(bytes(raw), 6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    draw()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
