#!/usr/bin/env python3
"""Draw the Cutest Puppy -- an original puppy portrait drawn entirely with
code (pure Python standard library: no assets, no network, no third-party
packages, so it runs in any python3.13 sandbox).

Writes exactly one file: /output/entry.png (1024x1024 PNG).
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for smooth edges
WS, HS = W * SS, H * SS

buf = bytearray(WS * HS * 3)


def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def fill_row(y, x0, x1, color):
    """Fill supersampled row y over [x0, x1) with an opaque RGB color."""
    if y < 0 or y >= HS:
        return
    x0 = _clip(x0, 0, WS)
    x1 = _clip(x1, 0, WS)
    if x1 <= x0:
        return
    n = x1 - x0
    off = (y * WS + x0) * 3
    buf[off:off + n * 3] = bytes(color) * n


def blend_row(y, x0, x1, color, alpha):
    """Alpha-blend supersampled row y over [x0, x1) (alpha 0..1)."""
    if y < 0 or y >= HS or alpha <= 0:
        return
    x0 = _clip(x0, 0, WS)
    x1 = _clip(x1, 0, WS)
    if x1 <= x0:
        return
    if alpha >= 1:
        fill_row(y, x0, x1, color)
        return
    r, g, b = color
    ia = 1.0 - alpha
    for x in range(x0, x1):
        o = (y * WS + x) * 3
        buf[o] = int(buf[o] * ia + r * alpha)
        buf[o + 1] = int(buf[o + 1] * ia + g * alpha)
        buf[o + 2] = int(buf[o + 2] * ia + b * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    """Filled ellipse in final-image coordinates (rot in radians)."""
    if rot:
        pts = []
        for i in range(64):
            a = 2.0 * math.pi * i / 64.0
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            px = cx + ex * math.cos(rot) - ey * math.sin(rot)
            py = cy + ex * math.sin(rot) + ey * math.cos(rot)
            pts.append((px, py))
        polygon(pts, color, alpha)
        return
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(max(0, y0), min(HS, y1 + 1)):
        dy = (y + 0.5 - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        if alpha >= 1:
            fill_row(y, int(cx - dx), int(cx + dx) + 1, color)
        else:
            blend_row(y, int(cx - dx), int(cx + dx) + 1, color, alpha)


def polygon(pts, color, alpha=1.0):
    """Filled polygon in final-image coordinates (scanline fill)."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(p)
    for y in range(max(0, y0), min(HS, y1 + 1)):
        xs = []
        for i in range(n):
            x0, yy0 = p[i]
            x1, yy1 = p[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y + 0.5 - yy0) / (yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            if alpha >= 1:
                fill_row(y, int(xs[k]), int(xs[k + 1]) + 1, color)
            else:
                blend_row(y, int(xs[k]), int(xs[k + 1]) + 1, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=1.0):
    """Thick line with round caps, drawn as stamped circles."""
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    steps = max(1, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + dx * t, y0 + dy * t, width / 2.0, width / 2.0,
                color, alpha)


def heart(cx, cy, s, color, alpha=1.0):
    """Small heart of overall size ~s, centred near (cx, cy)."""
    ellipse(cx - s * 0.32, cy - s * 0.22, s * 0.36, s * 0.36, color, alpha)
    ellipse(cx + s * 0.32, cy - s * 0.22, s * 0.36, s * 0.36, color, alpha)
    polygon([(cx - s * 0.62, cy - s * 0.02),
             (cx + s * 0.62, cy - s * 0.02),
             (cx, cy + s * 0.78)], color, alpha)


def paw(cx, cy, s, color, alpha=1.0):
    """Small paw print of overall size ~s, centred near (cx, cy)."""
    ellipse(cx, cy + s * 0.30, s * 0.42, s * 0.34, color, alpha)
    for dx, dy in ((-0.45, -0.26), (-0.15, -0.42),
                   (0.15, -0.42), (0.45, -0.26)):
        ellipse(cx + dx * s, cy + dy * s, s * 0.16, s * 0.20, color, alpha)


def downsample():
    """Box-downsample the 2x buffer to the final 1024x1024 image."""
    out = bytearray(W * H * 3)
    for y in range(H):
        top = (2 * y) * WS * 3
        bot = top + WS * 3
        orow = y * W * 3
        for x in range(W):
            i = top + x * 6
            j = bot + x * 6
            o = orow + x * 3
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2
    return out


def write_png(path, w, h, data):
    raw = b"".join(b"\x00" + bytes(data[y * w * 3:(y + 1) * w * 3])
                   for y in range(h))
    comp = zlib.compress(raw, 6)

    def chunk(typ, payload):
        c = struct.pack(">I", len(payload)) + typ + payload
        return c + struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- palette
BG_TOP = (255, 241, 222)
BG_BOT = (255, 214, 184)
WHITE = (255, 255, 255)
BLACK = (30, 18, 12)
FUR = (242, 178, 92)        # golden puppy fur
FUR_DARK = (216, 142, 50)   # floppy ears
FUR_LIGHT = (247, 200, 115)
CREAM = (253, 235, 207)     # face patch
MUZZLE = (255, 246, 232)
NOSE = (122, 59, 46)
EYE = (46, 27, 18)
TONGUE = (242, 140, 160)
TONGUE_DARK = (214, 110, 130)
BLUSH = (255, 158, 158)
BOW = (232, 93, 117)
BOW_DARK = (199, 67, 92)
LINE_DARK = (90, 46, 34)
TOE = (176, 122, 58)
DECOR = (247, 168, 184)


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_scene():
    # 1. Warm peach background, soft vertical gradient.
    for y in range(HS):
        t = y / max(1, HS - 1)
        fill_row(y, 0, WS, _lerp(BG_TOP, BG_BOT, t))

    # 2. Soft glow behind the puppy.
    ellipse(512, 500, 430, 410, WHITE, alpha=0.35)

    # 3. Faint floating hearts and paw prints.
    heart(120, 180, 46, DECOR, alpha=0.20)
    heart(905, 150, 40, DECOR, alpha=0.18)
    heart(880, 830, 52, DECOR, alpha=0.16)
    heart(140, 810, 44, DECOR, alpha=0.15)
    paw(95, 470, 52, DECOR, alpha=0.14)
    paw(935, 480, 48, DECOR, alpha=0.14)
    paw(300, 105, 40, DECOR, alpha=0.13)
    paw(705, 100, 42, DECOR, alpha=0.13)
    # Two brighter little hearts, like the puppy just earned them.
    heart(855, 205, 34, BOW, alpha=0.85)
    heart(150, 235, 26, BOW, alpha=0.70)

    # 4. Soft shadow under the puppy.
    ellipse(512, 908, 300, 52, BLACK, alpha=0.13)

    # 5. Body, peeking out below the big head.
    ellipse(512, 895, 245, 115, FUR)

    # 6. Floppy ears (drawn before the head so the head overlaps their roots).
    ellipse(215, 600, 85, 190, FUR_DARK, rot=0.45)
    ellipse(809, 600, 85, 190, FUR_DARK, rot=-0.45)
    ellipse(238, 600, 52, 140, FUR_LIGHT, rot=0.45, alpha=0.9)
    ellipse(786, 600, 52, 140, FUR_LIGHT, rot=-0.45, alpha=0.9)

    # 7. The big round head.
    ellipse(512, 520, 330, 300, FUR)

    # 8. Forehead tuft: three little spikes of fur on top.
    polygon([(468, 238), (486, 196), (500, 234)], FUR)
    polygon([(498, 230), (514, 186), (530, 230)], FUR)
    polygon([(528, 234), (544, 196), (560, 238)], FUR)

    # 9. Cream face patch.
    ellipse(512, 565, 262, 232, CREAM)

    # 10. Soft sheen on the forehead.
    ellipse(512, 330, 180, 60, WHITE, alpha=0.18)

    # 11. Eyebrows: two sleepy little tufts.
    ellipse(395, 372, 46, 13, FUR_DARK, rot=-0.28)
    ellipse(629, 372, 46, 13, FUR_DARK, rot=0.28)

    # 12. Big glossy eyes with sparkles.
    for cx in (395, 629):
        ellipse(cx, 470, 66, 66, EYE)
        ellipse(cx - 22, 446, 21, 21, WHITE)
        ellipse(cx + 22, 494, 8, 8, WHITE)
    # Eyelashes on the outer top corners.
    line(338, 424, 316, 402, 5, LINE_DARK)
    line(346, 412, 330, 388, 5, LINE_DARK)
    line(686, 424, 708, 402, 5, LINE_DARK)
    line(678, 412, 694, 388, 5, LINE_DARK)

    # 13. Muzzle: two round cheeks and a chin.
    ellipse(452, 645, 108, 88, MUZZLE)
    ellipse(572, 645, 108, 88, MUZZLE)
    ellipse(512, 700, 88, 52, MUZZLE)

    # 14. Little pink tongue sticking out.
    ellipse(512, 712, 54, 48, TONGUE)
    line(512, 676, 512, 748, 4, TONGUE_DARK)

    # 15. Nose: soft rounded triangle with a shiny highlight.
    polygon([(468, 578), (556, 578), (512, 628)], NOSE)
    ellipse(512, 610, 26, 24, NOSE)
    ellipse(494, 588, 16, 10, WHITE, alpha=0.55)

    # 16. Philtrum + mouth.
    line(512, 626, 512, 656, 5, LINE_DARK)
    line(512, 656, 490, 672, 6, LINE_DARK)
    line(490, 672, 466, 676, 6, LINE_DARK)
    line(512, 656, 534, 672, 6, LINE_DARK)
    line(534, 672, 558, 676, 6, LINE_DARK)

    # 17. Blush cheeks.
    ellipse(322, 602, 56, 30, BLUSH, alpha=0.50)
    ellipse(702, 602, 56, 30, BLUSH, alpha=0.50)

    # 18. Whisker dots on the muzzle.
    for cx, cy in ((398, 628), (414, 652), (398, 672),
                   (626, 628), (610, 652), (626, 672)):
        ellipse(cx, cy, 4.5, 4.5, LINE_DARK, alpha=0.45)

    # 19. A tiny pink bow on the right ear.
    polygon([(782, 372), (738, 338), (738, 402)], BOW)
    polygon([(782, 372), (826, 338), (826, 402)], BOW)
    ellipse(782, 372, 15, 15, BOW_DARK)

    # 20. Two front paws at the bottom, with toe lines.
    for cx in (400, 624):
        ellipse(cx, 935, 98, 68, MUZZLE)
        for dx in (-32, 0, 32):
            line(cx + dx, 906, cx + dx, 930, 4, TOE)


def main():
    draw_scene()
    data = downsample()
    os.makedirs("/output", exist_ok=True)
    n = write_png("/output/entry.png", W, H, data)
    print("wrote /output/entry.png (%d bytes)" % n)


if __name__ == "__main__":
    main()
