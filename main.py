#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A strawberry runs a yogurt hot tub inside the dark fridge at 3 a.m.,
cucumber slices on its eyes, while an egg and a carrot queue in towels.
Pure Python standard library: hand-written PNG encoder (zlib + struct)
and a small shape rasterizer. No PIL, no dependencies. Deterministic.
"""
import math
import os
import struct
import zlib

W = H = 960
px = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        elif alpha > 0:
            a = alpha
            px[i] = int(px[i] * (1 - a) + color[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + color[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            blend(x, y, color, alpha)


def ring(cx, cy, rx, ry, thick, color, alpha=1.0):
    for y in range(max(0, int(cy - ry - thick)), min(H, int(cy + ry + thick) + 1)):
        for x in range(max(0, int(cx - rx - thick)), min(W, int(cx + rx + thick) + 1)):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= thick / 2:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def line(x1, y1, x2, y2, thick, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for s in range(steps + 1):
        t = s / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                thick / 2, thick / 2, color, alpha)


def curve(points, thick, color, alpha=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], thick, color, alpha)


def steam(cx, cy, height, color):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((cx + 26 * math.sin(t * math.pi * 2.2), cy - height * t))
    curve(pts, 15, color, 0.55)
    curve(pts, 7, (255, 255, 255), 0.65)


# ---- palette -------------------------------------------------------------
INK = (10, 22, 46)
CREAM = (255, 246, 224)
WHITE = (255, 255, 255)
PINK = (255, 150, 190)
PINK_LT = (255, 205, 226)
RED = (232, 38, 62)
RED_DK = (176, 18, 44)
GREEN = (46, 176, 92)
GREEN_DK = (24, 128, 64)
CYAN = (140, 220, 255)
YELLOW = (255, 205, 60)

# ---- fridge interior: dark-blue gradient --------------------------------
for y in range(H):
    t = y / H
    c = (int(9 + 14 * t), int(26 + 30 * t), int(58 + 42 * t))
    rect(0, y, W, y + 1, c)
# glowing inner walls
rect(34, 34, 926, 926, CYAN, 0.16)
rect(52, 52, 908, 908, (13, 36, 74))
rect(52, 52, 908, 66, CYAN, 0.55)
rect(52, 52, 66, 908, CYAN, 0.35)
rect(894, 52, 908, 908, CYAN, 0.35)
# cold light pool behind the tub
ellipse(480, 470, 360, 330, (70, 140, 220), 0.30)
ellipse(480, 470, 270, 250, (120, 190, 255), 0.22)

# top shelf with dim jars
rect(80, 218, 880, 232, (170, 220, 255), 0.75)
rect(80, 232, 880, 240, INK, 0.45)
for jx, jw, jh, jc in [(105, 62, 96, (90, 170, 120)), (182, 48, 74, (200, 90, 90)),
                       (700, 54, 88, (230, 170, 60)), (768, 66, 104, (120, 130, 220))]:
    rect(jx, 218 - jh, jx + jw, 218, jc, 0.62)
    rect(jx - 3, 218 - jh - 14, jx + jw + 3, 218 - jh, CREAM, 0.75)
    rect(jx + 8, 218 - jh + 16, jx + 18, 206, WHITE, 0.35)

# ---- clock showing 3:00 --------------------------------------------------
ellipse(480, 142, 70, 70, INK, 0.45)      # soft drop shadow for contrast
ring(480, 138, 68, 68, 7, CYAN, 0.85)     # glowing rim so 3:00 pops at a glance
ellipse(480, 138, 66, 66, INK)
ellipse(480, 138, 58, 58, CREAM)
for k in range(12):
    a = k * math.pi / 6
    big = k % 3 == 0                       # bolder 12/3/6/9 markers
    ellipse(480 + 47 * math.sin(a), 138 - 47 * math.cos(a),
            6 if big else 4, 6 if big else 4, RED_DK if k == 3 else INK)
line(480, 138, 480, 98, 10, INK)         # minute hand up (12)
line(480, 138, 514, 138, 12, RED)         # hour hand right (3)
ellipse(480, 138, 8, 8, INK)
ellipse(480, 138, 3, 3, WHITE)

# ---- steam (behind strawberry, above tub) --------------------------------
steam(268, 470, 190, CYAN)
steam(692, 470, 190, CYAN)

# ---- yogurt tub body ------------------------------------------------------
ellipse(480, 848, 300, 34, INK, 0.55)                       # shadow
polygon([(228, 512), (732, 512), (688, 824), (272, 824)], CREAM)
polygon([(228, 512), (732, 512), (722, 600), (238, 600)], (255, 225, 238))
polygon([(252, 668), (708, 668), (692, 796), (268, 796)], PINK)
ellipse(480, 732, 118, 46, WHITE)
ellipse(480, 732, 118, 46, PINK_LT, 0.0)
# label strawberry icon
ellipse(480, 738, 30, 34, RED)
polygon([(462, 712), (498, 712), (480, 690)], GREEN)
for sx, sy in [(468, 728), (492, 728), (480, 748)]:
    ellipse(sx, sy, 4, 6, CREAM)

# ---- strawberry soaking (drawn before foam so it looks submerged) ---------
# body: rounded top tapering down into the yogurt
ellipse(480, 382, 140, 146, RED)
polygon([(352, 420), (608, 420), (512, 584), (448, 584)], RED)
ellipse(480, 382, 140, 146, RED_DK, 0.0)
ellipse(480, 360, 96, 118, (244, 74, 96), 0.55)             # highlight mass
ellipse(428, 330, 34, 62, WHITE, 0.28)                      # gloss
# seeds
for sx, sy in [(392, 330), (568, 330), (382, 410), (578, 410),
               (420, 478), (540, 478), (480, 300)]:
    ellipse(sx, sy, 7, 11, (255, 232, 170))
# leafy crown
for pts in [[(480, 262), (392, 196), (452, 268)],
            [(480, 262), (480, 178), (516, 262)],
            [(480, 262), (568, 196), (508, 268)],
            [(480, 268), (356, 250), (440, 292)],
            [(480, 268), (604, 250), (520, 292)]]:
    polygon(pts, GREEN)
polygon([(480, 262), (480, 178), (516, 262)], GREEN_DK, 0.45)
line(480, 232, 496, 176, 13, GREEN_DK)                      # stem
# cucumber slices over the eyes
for ex in (426, 534):
    ellipse(ex, 358, 46, 46, GREEN_DK)
    ellipse(ex, 358, 38, 38, (196, 240, 190))
    ellipse(ex, 358, 24, 24, (226, 250, 214))
    for k in range(6):
        a = k * math.pi / 3
        ellipse(ex + 14 * math.cos(a), 358 + 14 * math.sin(a), 4, 6, (160, 215, 150))
# relaxed smile + cheeks (clear of the foam)
curve([(446, 424), (458, 438), (472, 446), (488, 446), (502, 438), (514, 424)],
      10, (110, 10, 32))
ellipse(388, 420, 26, 15, PINK, 0.85)
ellipse(572, 420, 26, 15, PINK, 0.85)

# ---- yogurt surface + foam over the strawberry's base ---------------------
ellipse(480, 516, 262, 66, PINK)
ellipse(480, 508, 238, 54, PINK_LT)
for bx, by, br in [(300, 500, 30), (362, 528, 24), (620, 528, 26), (668, 498, 30),
                   (430, 540, 28), (532, 540, 28), (480, 552, 32), (262, 528, 20),
                   (700, 528, 20)]:
    ellipse(bx, by, br, br * 0.72, WHITE)
    ellipse(bx - br * 0.3, by - br * 0.25, br * 0.32, br * 0.22, PINK_LT)
# extra fine foam flecks scattered between the big foam mounds
for bx, by, br in [(330, 516, 11), (398, 522, 9), (566, 522, 10), (640, 514, 11),
                   (462, 528, 8), (502, 526, 9), (286, 544, 9), (682, 544, 9)]:
    ellipse(bx, by, br, br * 0.68, WHITE, 0.95)
    ellipse(bx - br * 0.3, by - br * 0.25, br * 0.3, br * 0.2, PINK_LT)
# floating bubbles (two sizes, so the soak reads fizzy, not flat)
for bx, by, br in [(238, 392, 17), (722, 372, 21), (668, 292, 13),
                   (292, 292, 12), (770, 470, 14), (190, 478, 13),
                   (262, 448, 8), (700, 428, 9), (356, 300, 8), (612, 318, 7)]:
    ring(bx, by, br, br, 5, WHITE, 0.8)
    ellipse(bx - br * 0.35, by - br * 0.35, 4, 4, WHITE, 0.9)
# tub rim front lip
curve([(226, 520), (340, 574), (620, 574), (734, 520)], 16, WHITE, 0.9)
# arms draped over the front rim
curve([(362, 492), (326, 526), (306, 560)], 26, RED)
curve([(598, 492), (634, 526), (654, 560)], 26, RED)
ellipse(304, 566, 20, 17, RED_DK)
ellipse(656, 566, 20, 17, RED_DK)

# ---- queue: egg in a towel (left) -----------------------------------------
ellipse(140, 850, 74, 16, INK, 0.5)
ellipse(140, 716, 62, 84, CREAM)
ellipse(140, 700, 50, 70, WHITE)
rect(82, 736, 198, 806, (70, 170, 255))                     # towel
rect(82, 736, 198, 754, (40, 130, 230))
rect(82, 782, 198, 794, WHITE, 0.8)
ellipse(118, 676, 8, 11, INK)                               # eyes looking right
ellipse(160, 676, 8, 11, INK)
ellipse(121, 672, 3, 4, WHITE)
ellipse(163, 672, 3, 4, WHITE)
curve([(128, 706), (140, 714), (152, 706)], 6, INK)
ellipse(102, 700, 13, 8, PINK, 0.8)
line(112, 806, 108, 838, 10, YELLOW)                        # legs/feet
line(168, 806, 172, 838, 10, YELLOW)
ellipse(106, 842, 16, 8, YELLOW)
ellipse(176, 842, 16, 8, YELLOW)

# ---- queue: carrot in a towel (right) --------------------------------------
ellipse(822, 850, 70, 16, INK, 0.5)
polygon([(772, 636), (872, 636), (822, 836)], (245, 128, 32))
polygon([(772, 636), (822, 636), (822, 836)], (255, 158, 64))
for gx in (790, 822, 854):                                  # green tops
    line(822, 640, gx, 566, 15, GREEN)
    ellipse(gx, 562, 13, 20, GREEN)
rect(764, 720, 880, 792, (32, 196, 178))                    # towel
rect(764, 720, 880, 738, (20, 160, 146))
rect(764, 766, 880, 778, WHITE, 0.8)
ellipse(800, 678, 8, 11, INK)                               # eyes looking left
ellipse(842, 678, 8, 11, INK)
ellipse(797, 674, 3, 4, WHITE)
ellipse(839, 674, 3, 4, WHITE)
curve([(810, 706), (822, 714), (834, 706)], 6, INK)
ellipse(782, 702, 13, 8, PINK, 0.85)
ellipse(862, 702, 13, 8, PINK, 0.85)

# ---- shelf floor + cold mist ----------------------------------------------
rect(80, 856, 880, 868, (170, 220, 255), 0.8)
rect(80, 868, 880, 876, INK, 0.4)
for mx, my, mr in [(220, 884, 120), (480, 896, 160), (740, 884, 120)]:
    ellipse(mx, my, mr, 26, CYAN, 0.20)
# tiny stars / cold sparkles
for sx, sy in [(120, 300), (848, 300), (150, 520), (820, 540), (330, 120), (636, 118)]:
    line(sx - 12, sy, sx + 12, sy, 5, WHITE, 0.75)
    line(sx, sy - 12, sx, sy + 12, 5, WHITE, 0.75)


def write_png(path):
    assert (W, H) == (960, 960), f"expected 960x960, got {W}x{H}"
    assert len(px) == W * H * 3, "pixel buffer size mismatch"
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    assert len(png) <= 1024 * 1024, "PNG exceeds 1 MiB"
    # strict self-check: signature + IHDR dimensions must round-trip
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    ihdr_w, ihdr_h = struct.unpack(">II", png[16:24])
    assert (ihdr_w, ihdr_h) == (W, H), f"IHDR says {ihdr_w}x{ihdr_h}"
    with open(path, "wb") as f:
        f.write(png)
    assert os.path.getsize(path) == len(png), "written size mismatch"
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
