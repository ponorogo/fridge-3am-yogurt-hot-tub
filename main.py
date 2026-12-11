"""The Fridge at 3 A.M. -- a tiny campsite inside the crisper drawer.

Pure standard library: a hand-written PNG encoder (zlib + struct) and a
small alpha-blending rasterizer draw one deterministic 960x960 image.
No text anywhere; the story is told by the tent, the fire and the clock.
"""
import math, os, struct, zlib

W = H = 960
PIXELS = bytearray(W * H * 3)  # packed RGB, row by row

# ---------------------------------------------------------------- rasterizer
def blend(x, y, color, alpha=255):
    """Alpha-blend one pixel; silently ignores anything off-canvas."""
    if 0 <= x < W and 0 <= y < H and alpha > 0:
        i = (y * W + x) * 3
        if alpha >= 255:
            PIXELS[i:i + 3] = bytes(color)
        else:
            inv = 255 - alpha
            PIXELS[i] = (color[0] * alpha + PIXELS[i] * inv) // 255
            PIXELS[i + 1] = (color[1] * alpha + PIXELS[i + 1] * inv) // 255
            PIXELS[i + 2] = (color[2] * alpha + PIXELS[i + 2] * inv) // 255

def _bbox(x0, y0, x1, y1):
    return (max(0, int(x0)), max(0, int(y0)),
            min(W - 1, int(x1)), min(H - 1, int(y1)))

def rect(x0, y0, x1, y1, color, alpha=255):
    x0, y0, x1, y1 = _bbox(x0, y0, x1, y1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            blend(x, y, color, alpha)

def ellipse(cx, cy, rx, ry, color, alpha=255):
    x0, y0, x1, y1 = _bbox(cx - rx, cy - ry, cx + rx, cy + ry)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            if dx * dx + dy * dy <= 1.0:
                blend(x, y, color, alpha)

def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)

def polygon(points, color, alpha=255):
    """Even-odd scan fill over the polygon's bounding box."""
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    x0, y0, x1, y1 = _bbox(min(xs), min(ys), max(xs), max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            inside, j = False, n - 1
            for i in range(n):
                xi, yi = points[i]; xj, yj = points[j]
                if (yi > y) != (yj > y) and \
                        x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, color, alpha)

def line(x0, y0, x1, y1, width, color, alpha=255):
    """Thick segment: every pixel near the segment gets painted."""
    bx0, by0, bx1, by1 = _bbox(min(x0, x1) - width, min(y0, y1) - width,
                               max(x0, x1) + width, max(y0, y1) + width)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= width / 2:
                blend(x, y, color, alpha)

def rounded_rect(x0, y0, x1, y1, r, color, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)

def glow(cx, cy, radius, color, strength):
    """Soft radial light with a quadratic falloff."""
    x0, y0, x1, y1 = _bbox(cx - radius, cy - radius, cx + radius, cy + radius)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, y - cy) / radius
            if d < 1.0:
                blend(x, y, color, int(strength * (1.0 - d) ** 2))

def arc(cx, cy, r, start_deg, end_deg, width, color, alpha=255):
    """A smile is just a short polyline hugging a circle."""
    prev = None
    for i in range(25):
        a = math.radians(start_deg + (end_deg - start_deg) * i / 24)
        point = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], point[0], point[1], width, color, alpha)
        prev = point

# ------------------------------------------------------------------- palette
DEEP, WALL = (10, 24, 52), (22, 48, 92)          # fridge-night blues
ICE, PALE = (150, 205, 235), (215, 240, 252)
BROCCOLI_DARK, BROCCOLI_MID = (24, 92, 52), (38, 128, 70)
BROCCOLI_LITE, STEM = (96, 180, 96), (168, 214, 140)
TENT_LITE, TENT_DARK = (248, 150, 48), (224, 104, 28)
CARROT, CARROT_DARK = (246, 128, 36), (214, 96, 22)
CREAM, INK, PINK = (255, 246, 226), (26, 22, 34), (250, 150, 160)

# --------------------------------------------------------------------- scene
def background():
    """Vertical gradient, cold bulb cone, and the fridge's inner frame."""
    for y in range(H):
        t = y / H
        row = bytes((int(DEEP[0] + 26 * t), int(DEEP[1] + 40 * t),
                     int(DEEP[2] + 52 * t))) * W
        PIXELS[y * W * 3:(y + 1) * W * 3] = row
    glow(480, 40, 430, (170, 220, 255), 90)          # bulb spill from above
    polygon([(430, 0), (530, 0), (760, 620), (200, 620)], ICE, 16)
    rounded_rect(46, 36, 914, 924, 42, WALL, 70)     # back wall panel
    rect(46, 36, 66, 924, (8, 18, 40), 120)          # side shadows
    rect(894, 36, 914, 924, (8, 18, 40), 120)
    circle(480, 30, 26, PALE, 55)                    # bulb halo
    circle(480, 30, 15, PALE)                        # the little bulb itself

def shelf_and_jars():
    """A glass shelf up top with sleepy, half-seen jars behind the cold."""
    for cx, w, h, tint in ((150, 74, 108, (90, 140, 170)),
                           (248, 58, 82, (120, 110, 150)),
                           (712, 58, 88, (110, 150, 130)),
                           (812, 78, 116, (150, 120, 110))):
        rounded_rect(cx - w // 2, 222 - h, cx + w // 2, 222, 14, tint, 105)
        rect(cx - w // 2 + 8, 222 - h + 26, cx + w // 2 - 8, 214, PALE, 34)
        rect(cx - w // 2 + 4, 222 - h - 12, cx + w // 2 - 4, 222 - h + 2,
             (70, 90, 120), 160)                     # lid
    rect(72, 222, 888, 234, ICE, 120)                # glass shelf
    rect(72, 234, 888, 240, PALE, 55)
    glow(480, 300, 300, (150, 205, 255), 36)

def clock():
    """Small wall clock, hands parked exactly on three in the morning."""
    cx, cy, r = 480, 128, 54
    glow(cx, cy, 110, ICE, 50)
    circle(cx, cy, r + 7, (52, 84, 128)); circle(cx, cy, r, CREAM)
    for hour in range(12):
        a = math.radians(hour * 30 - 90)
        circle(cx + (r - 11) * math.cos(a), cy + (r - 11) * math.sin(a),
               4 if hour % 3 == 0 else 2, INK)
    line(cx, cy, cx, cy - 36, 7, INK)                # minute hand: straight up
    line(cx, cy, cx + 28, cy, 9, INK)                # hour hand: pointing at 3
    circle(cx, cy, 6, TENT_DARK)

def sparkles():
    """Cold glints drifting in the fridge air -- stars, but make it frost."""
    spots = [(120, 300, 13), (205, 420, 9), (330, 262, 10), (640, 268, 12),
             (770, 330, 9), (856, 452, 12), (108, 540, 8), (660, 170, 8),
             (300, 168, 8), (560, 330, 7), (410, 210, 7), (868, 600, 8)]
    for cx, cy, s in spots:
        polygon([(cx, cy - s), (cx + s // 4, cy - s // 4), (cx + s, cy),
                 (cx + s // 4, cy + s // 4), (cx, cy + s),
                 (cx - s // 4, cy + s // 4), (cx - s, cy),
                 (cx - s // 4, cy - s // 4)], PALE, 190)
        circle(cx, cy, 2, (255, 255, 255))

def crisper():
    """The open vegetable drawer: campsite floor plus translucent front."""
    polygon([(150, 612), (810, 612), (884, 806), (76, 806)], (44, 104, 96))
    ellipse(480, 700, 360, 108, (58, 128, 104))      # mossy drawer floor
    ellipse(480, 692, 300, 84, (72, 146, 112), 160)
    for cx, cy in ((250, 742), (700, 736), (360, 782), (610, 786),
                   (480, 800), (180, 690), (790, 684)):
        ellipse(cx, cy, 34, 10, (96, 176, 124), 90)  # soft ground patches
    polygon([(76, 806), (884, 806), (884, 900), (76, 900)], ICE, 66)
    rect(76, 806, 884, 818, PALE, 130)               # drawer lip catching light
    rounded_rect(398, 838, 562, 862, 12, PALE, 110)  # handle
    line(76, 806, 150, 612, 7, ICE, 90)              # drawer side rails
    line(884, 806, 810, 612, 7, ICE, 90)

def broccoli_tree(cx, base_y, flip):
    """One broccoli, promoted to a pine tree for the night."""
    polygon([(cx - 26, base_y), (cx + 26, base_y), (cx + 13, base_y - 150),
             (cx - 13, base_y - 150)], STEM)
    line(cx, base_y - 110, cx - 58 * flip, base_y - 196, 17, STEM)
    line(cx, base_y - 124, cx + 54 * flip, base_y - 210, 17, STEM)
    line(cx, base_y - 140, cx + 4 * flip, base_y - 238, 19, STEM)
    canopy = [(0, -268, 92), (-78, -218, 68), (78, -222, 70),
              (-44, -300, 64), (48, -302, 66), (0, -196, 62),
              (-104, -262, 48), (106, -266, 50)]
    for dx, dy, r in canopy:                         # dark florets first...
        circle(cx + dx * flip, base_y + dy, r, BROCCOLI_DARK)
    for dx, dy, r in canopy:                         # ...then lit crowns
        circle(cx + dx * flip - 12, base_y + dy - 16, r * 0.62, BROCCOLI_MID)
        circle(cx + dx * flip - 24, base_y + dy - 30, r * 0.3,
               BROCCOLI_LITE, 200)
    for dx, dy in ((-60, -300), (30, -330), (84, -250), (-96, -230),
                   (8, -238), (-24, -282)):
        circle(cx + dx * flip, base_y + dy, 7, (150, 220, 140), 190)

def tent():
    """A wedge of cheese / carrot slice, pitched as tonight's tent."""
    apex, left, right, ground = (480, 318), (292, 628), (668, 628), 628
    ellipse(480, ground + 12, 212, 30, (20, 60, 60), 130)   # ground shadow
    polygon([apex, left, (480, ground)], TENT_LITE)         # sunlit face
    polygon([apex, (480, ground), right], TENT_DARK)        # shaded face
    for t in (0.28, 0.52, 0.76):                            # rind stripes
        y, half = apex[1] + (ground - apex[1]) * t, 188 * t
        line(480 - half, y, 480, y + 8, 7, (255, 190, 90), 120)
        line(480, y + 8, 480 + half, y, 7, (190, 78, 20), 130)
    line(apex[0], apex[1], left[0], left[1], 9, (255, 205, 120))
    line(apex[0], apex[1], right[0], right[1], 9, (176, 70, 18))
    glow(480, 560, 150, (255, 170, 70), 95)                 # warmth inside
    polygon([(480, 452), (414, ground), (546, ground)], (52, 26, 30))
    polygon([(480, 492), (440, ground), (520, ground)], (255, 176, 74))
    polygon([(480, 532), (458, ground), (502, ground)], (255, 222, 140))
    line(480, 452, 414, ground, 8, (140, 52, 16))           # door flaps
    line(480, 452, 546, ground, 8, (140, 52, 16))
    line(480, 318, 480, 282, 6, (120, 76, 44))              # flag pole
    polygon([(480, 282), (522, 294), (480, 308)], (64, 170, 140))
    for x in (300, 660):                                    # guy ropes + pegs
        line(x + (26 if x < 480 else -26), 566, x, 642, 4, CREAM, 170)
        circle(x, 644, 6, (120, 76, 44))

def string_lights():
    """Festoon lights arched between the broccoli canopies, over the tent.

    A quadratic Bezier from the left canopy (232, 330) to the right
    (728, 330) with control point (480, 150): its midpoint sits at
    y=240, threading the gap between the clock (bottom edge y=189)
    and the tent flag (top edge y=282), so neither is covered --
    even the centre bulb's glow (centre y=251, radius 20) stays
    clear of both.
    """
    p0, ctrl, p2 = (232, 330), (480, 150), (728, 330)
    def point(t):
        u = 1.0 - t
        return (u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p2[0],
                u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p2[1])
    prev = point(0.0)
    for i in range(1, 65):                           # thin dark wire
        cur = point(i / 64)
        line(prev[0], prev[1], cur[0], cur[1], 3, (18, 26, 40), 235)
        prev = cur
    for knot in (p0, p2):                            # tied into the florets
        circle(knot[0], knot[1], 5, (18, 26, 40))
    bulb_colors = ((255, 214, 80),                   # yellow
                   (255, 130, 170),                  # pink
                   (90, 220, 235),                   # cyan
                   (130, 235, 140))                  # green
    for i in range(13):
        wx, wy = point(0.06 + 0.88 * i / 12)
        color = bulb_colors[i % 4]
        bx, by = wx, wy + 11                         # bulb hangs below wire
        glow(bx, by, 20, color, 70)                  # soft halo
        line(wx, wy, bx, by - 6, 3, (18, 26, 40))    # drop stem
        rect(bx - 3, by - 9, bx + 3, by - 5, (40, 44, 56))  # socket
        ellipse(bx, by, 6, 8, color)                 # the bulb itself
        circle(bx - 2, by - 3, 2, (255, 255, 255), 220)     # glint

def face(cx, cy, scale=1.0):
    """Dot eyes, a small smile, pink cheeks. Works on carrots and candy."""
    eye = max(2, int(5 * scale))
    circle(cx - 17 * scale, cy, eye, INK); circle(cx + 17 * scale, cy, eye, INK)
    arc(cx, cy + 4 * scale, 13 * scale, 25, 155, max(3, int(4 * scale)), INK)
    ellipse(cx - 30 * scale, cy + 12 * scale, 10 * scale, 6 * scale, PINK, 210)
    ellipse(cx + 30 * scale, cy + 12 * scale, 10 * scale, 6 * scale, PINK, 210)

def marshmallow(cx, cy):
    """Toasted on the outside, still smiling about it."""
    rounded_rect(cx - 27, cy - 30, cx + 27, cy + 30, 16, (255, 250, 238))
    ellipse(cx, cy + 22, 24, 10, (240, 196, 140), 170)  # golden toasted base
    ellipse(cx - 12, cy - 16, 10, 7, (255, 255, 255))
    face(cx, cy - 4, 0.62)

def baby_carrot(cx, ground_y, facing, scarf):
    """A small carrot camper, seated, roasting a marshmallow over the fire.

    facing=+1 sits left of the fire and reaches right; -1 mirrors it.
    """
    ellipse(cx, ground_y + 8, 62, 15, (20, 60, 60), 130)
    polygon([(cx - 42, ground_y - 118), (cx + 42, ground_y - 118),
             (cx + 30, ground_y - 34), (cx + 6 * facing, ground_y + 4),
             (cx - 34, ground_y - 30)], CARROT)         # tapering seated body
    ellipse(cx, ground_y - 112, 43, 30, CARROT)
    ellipse(cx - 16, ground_y - 84, 15, 44, (255, 170, 84), 150)  # highlight
    for dy, w in ((-64, 30), (-40, 24)):                # carrot ridge marks
        line(cx - w, ground_y + dy, cx + w - 8, ground_y + dy + 5, 5,
             CARROT_DARK, 170)
    ellipse(cx - 34, ground_y + 2, 20, 10, CARROT_DARK)  # little feet
    ellipse(cx + 36, ground_y + 2, 20, 10, CARROT_DARK)
    for dx, tilt in ((-22, -26), (0, -4), (22, 24)):    # leafy sprout hair
        line(cx + dx // 2, ground_y - 136, cx + dx + tilt // 2,
             ground_y - 178, 11, BROCCOLI_MID)
        circle(cx + dx + tilt // 2, ground_y - 182, 13, BROCCOLI_LITE)
    face(cx, ground_y - 104, 0.95)
    rounded_rect(cx - 46, ground_y - 84, cx + 46, ground_y - 60, 12, scarf)
    for i in range(-2, 3):                              # scarf stripes
        line(cx + i * 18, ground_y - 84, cx + i * 18, ground_y - 60, 5,
             CREAM, 120)
    polygon([(cx - 40 * facing, ground_y - 66), (cx - 14 * facing, ground_y - 62),
             (cx - 30 * facing, ground_y - 6), (cx - 56 * facing, ground_y - 14)],
            scarf)                                      # scarf tail, away from fire
    hand = (cx + 52 * facing, ground_y - 66)            # arm + roasting stick
    tip = (cx + 102 * facing, ground_y - 92)
    line(cx + 34 * facing, ground_y - 74, hand[0], hand[1], 13, CARROT)
    circle(hand[0], hand[1], 10, CARROT)
    line(hand[0], hand[1], tip[0], tip[1], 6, (120, 76, 44))
    marshmallow(tip[0] + 14 * facing, tip[1] - 4)

def campfire(cx, cy):
    """Crossed logs and three nested flames inside a pool of warm light."""
    glow(cx, cy - 30, 268, (255, 150, 54), 120)
    glow(cx, cy - 24, 150, (255, 196, 92), 130)
    ellipse(cx, cy + 34, 104, 26, (30, 34, 44), 150)     # ash bed
    for dx in (-78, -40, 0, 42, 80):                     # ring of pebbles
        ellipse(cx + dx, cy + 40 - abs(dx) // 6, 17, 11, (110, 128, 148))
    line(cx - 78, cy + 30, cx + 62, cy - 2, 24, (96, 56, 30))
    line(cx + 78, cy + 30, cx - 62, cy - 2, 24, (122, 72, 38))
    for dx in (-78, 78):                                 # cut log ends
        circle(cx + dx, cy + 30, 13, (196, 150, 96))
        circle(cx + dx, cy + 30, 6, (150, 104, 60))
    for w, h, sway, color in ((58, 132, 6, (232, 84, 24)),    # layered flames
                              (42, 104, -6, (248, 140, 32)),
                              (27, 76, 4, (255, 196, 64)),
                              (14, 46, 0, (255, 240, 176))):
        polygon([(cx - w, cy + 8), (cx - w // 2, cy - h // 2),
                 (cx + sway, cy - h), (cx + w // 2, cy - h // 2),
                 (cx + w, cy + 8)], color)
        ellipse(cx, cy + 2, w, 18, color)
    for dx, dy, r in ((-52, -118, 5), (38, -142, 4), (66, -92, 4),
                      (-24, -168, 3), (12, -196, 3)):   # rising sparks
        circle(cx + dx, cy + dy, r, (255, 214, 120), 220)

def fog_and_finish():
    """Thin cold fog over the drawer front, then a gentle vignette."""
    for cx, cy, rx, a in ((260, 826, 170, 40), (560, 856, 220, 34),
                          (770, 818, 150, 38), (440, 792, 160, 24)):
        ellipse(cx, cy, rx, 24, PALE, a)
    for i in range(46):                                  # darken the corners
        a = int(120 * (1 - i / 46))
        rect(0, i, W - 1, i, (4, 10, 26), a // 2)
        rect(0, H - 1 - i, W - 1, H - 1 - i, (4, 10, 26), a)
        rect(i, 0, i, H - 1, (4, 10, 26), a // 2)
        rect(W - 1 - i, 0, W - 1 - i, H - 1, (4, 10, 26), a // 2)
    glow(480, 700, 330, (255, 160, 70), 26)              # firelight, final kiss

def draw():
    background(); shelf_and_jars(); clock(); sparkles(); crisper()
    broccoli_tree(178, 668, 1)       # left pine, framing the tent
    broccoli_tree(782, 668, -1)      # right pine, mirrored
    tent(); string_lights(); campfire(480, 706)
    baby_carrot(308, 752, 1, (206, 62, 74))    # red scarf, left of the fire
    baby_carrot(652, 752, -1, (38, 150, 156))  # teal scarf, right of the fire
    fog_and_finish()

# ---------------------------------------------------------------- PNG output
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

def encode_png():
    raw = b"".join(b"\x00" + bytes(PIXELS[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit truecolor
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(raw, 9)) + _chunk(b"IEND", b""))

def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png())
    print(path)

if __name__ == "__main__":
    main()
