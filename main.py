#!/usr/bin/env python3
"""A tiny flour-dusted robot proudly holding a hilariously lopsided loaf.

Pure-stdlib procedural illustration. The scene is drawn with scanline-filled
shapes on a 2x supersampled canvas, box-downsampled for smooth edges, and
written as a 1024x1024 PNG to /output/entry.png (override: ENTRY_OUTPUT).
"""
import math
import os
import random
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024 * S      # internal canvas
OUT = 1024

# palette (warm bakery, teal robot for contrast against golden bread)
CREAM_TOP = (255, 238, 205)
CREAM_BOT = (255, 205, 155)
SUN = (255, 214, 130)
SUN_RING = (255, 190, 105)
WALL_LINE = (244, 190, 135)
COUNTER = (166, 102, 62)
COUNTER_D = (132, 76, 44)
COUNTER_L = (196, 132, 84)
INK = (74, 44, 34)            # warm dark brown outlines
TEAL = (64, 178, 170)
TEAL_D = (38, 132, 132)
TEAL_L = (140, 222, 210)
ENAMEL = (250, 248, 240)
FACE = (255, 251, 242)
CHEEK = (255, 150, 140)
EYE = (45, 38, 48)
ORANGE = (245, 124, 60)
ORANGE_D = (214, 92, 40)
APRON = (255, 252, 245)
APRON_SH = (232, 222, 200)
CRUST = (216, 138, 62)
CRUST_D = (176, 96, 38)
CRUST_L = (244, 184, 96)
CRUMB = (255, 232, 180)
FLOUR = (255, 255, 252)
STEAM = (255, 255, 255)
RED = (226, 84, 76)
YELLOW = (250, 196, 74)
GREEN = (110, 178, 104)

canvas = bytearray(W * H * 3)


def _span(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        _span(y, x0 * S, x1 * S, col)


def ellipse(cx, cy, rx, ry, col):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for y in range(y0, y1 + 1):
        t = ((y / S - cy) / ry) ** 2
        if t >= 1:
            continue
        dx = rx * math.sqrt(1 - t)
        _span(y, (cx - dx) * S, (cx + dx) * S, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def rrect(x0, y0, x1, y1, r, col):
    """Rounded rectangle via per-row spans."""
    for yy in range(int(y0 * S), int(y1 * S) + 1):
        y = yy / S
        if y < y0 + r:
            dy = (y0 + r) - y
        elif y > y1 - r:
            dy = y - (y1 - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        _span(yy, (x0 + inset) * S, (x1 - inset) * S, col)


def polygon(pts, col):
    """Scanline polygon fill; pts in design coordinates."""
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * S, xs[i + 1] * S, col)


def thick_line(pts, r, col):
    """Polyline with round joints: stamp circles along each segment."""
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(2.0, r * 0.45)))
        for i in range(steps + 1):
            t = i / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col)


def bez(p0, p1, p2, p3, n=36):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((
            u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def outline(pts, r, col, close=True):
    thick_line(pts + [pts[0]] if close else pts, r, col)


# ---------------------------------------------------------------- scene
def background():
    for yy in range(H):
        t = yy / H
        col = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                    for i in range(3))
        _span(yy, 0, W - 1, col)
    # big warm halo behind the hero
    circle(512, 430, 405, SUN)
    circle(512, 430, 405, SUN)  # (kept solid; ring drawn as arc dots below)
    for a in range(0, 360, 3):
        rad = math.radians(a)
        circle(512 + 405 * math.cos(rad), 430 + 405 * math.sin(rad), 5, SUN_RING)
    # faint wall tiles, low contrast
    for x in range(64, 1024, 128):
        rect(x, 0, x + 3, 812, WALL_LINE)
    for y in range(96, 812, 128):
        rect(0, y, 1024, y + 3, WALL_LINE)
    circle(512, 430, 398, SUN)  # repaint inside tiles for a clean halo
    # bunting across the top corners
    cols = [RED, YELLOW, TEAL, ORANGE, GREEN]
    for side, (x0, x1) in enumerate([(28, 430), (594, 996)]):
        pts = bez((x0, 26), (x0 + (x1 - x0) * 0.35, 108),
                  (x0 + (x1 - x0) * 0.65, 108), (x1, 26), 40)
        thick_line(pts, 3, INK)
        for i in range(5):
            t = 0.12 + i * 0.19
            idx = int(t * (len(pts) - 1))
            x, y = pts[idx]
            polygon([(x - 26, y), (x + 26, y), (x, y + 52)], cols[(i + side * 2) % 5])
    # counter
    rect(0, 824, 1024, 1024, COUNTER)
    rect(0, 824, 1024, 848, COUNTER_L)
    rect(0, 848, 1024, 856, COUNTER_D)
    for x in range(120, 1024, 256):
        rect(x, 884, x + 5, 1024, COUNTER_D)
    # soft contact shadow under robot
    ellipse(512, 852, 270, 30, COUNTER_D)
    ellipse(512, 848, 235, 24, (150, 88, 52))


def loaf_outline_pts():
    # A round sourdough gone wrong: one side ballooned into a giant dome,
    # the other sagging down into a sad droopy tip, whole loaf tilting.
    pts = []
    # Left end gave up: a narrow, deflated tip drooping down past the hand.
    pts += bez((216, 396), (178, 382), (186, 306), (244, 272))       # droopy tip
    pts += bez((244, 272), (300, 240), (356, 268), (430, 238))       # pinched waist
    pts += bez((430, 238), (492, 214), (520, 150), (600, 112))       # sudden swell
    pts += bez((600, 112), (700, 66), (824, 96), (864, 190))         # giant dome
    pts += bez((864, 190), (898, 272), (866, 362), (768, 392))       # bulging right
    pts += bez((768, 392), (600, 424), (420, 418), (322, 396))       # underside
    pts += bez((322, 396), (268, 406), (234, 404), (216, 396))
    return pts


def loaf():
    """The hilariously lopsided sourdough: huge dome right, droopy tip left."""
    pts = loaf_outline_pts()
    polygon(pts, CRUST)
    # golden gradient feel: light dome, toasted belly (kept inside by eye)
    ellipse(692, 188, 152, 84, CRUST_L)
    ellipse(368, 300, 82, 42, (236, 164, 82))
    band = bez((300, 388), (500, 412), (690, 404), (832, 322), 40)
    thick_line(band, 19, CRUST_D)
    # a pale torn patch where the droopy side split open, with a crumb
    # tongue lolling out of the split like the loaf is exhausted too
    flap = bez((238, 336), (268, 306), (318, 304), (338, 326)) + \
        bez((338, 326), (306, 354), (262, 356), (238, 336))
    polygon(flap, CRUMB)
    outline(flap, 4, CRUST_D)
    tongue = bez((272, 348), (292, 382), (322, 388), (330, 360), 18) + \
        bez((330, 360), (310, 344), (288, 340), (272, 348), 18)
    polygon(tongue, CRUMB)
    outline(tongue, 4, CRUST_D)
    # scoring slashes: curved leaf cuts, pale crumb, leaning with the loaf;
    # the leftmost one slid downhill toward the droopy end
    for (x, y, dx, dy) in [(398, 300, 78, -22), (566, 216, 104, -40),
                           (706, 196, 96, -30)]:
        leaf = bez((x, y), (x + dx * 0.4, y + dy - 20),
                   (x + dx * 0.75, y + dy - 14), (x + dx, y + dy), 20) + \
            bez((x + dx, y + dy), (x + dx * 0.6, y + dy + 16),
                (x + dx * 0.3, y + 14), (x, y), 20)
        polygon(leaf, CRUST_D)
        inner = [(x + (px - x) * 0.86 + 6, y + (py - y) * 0.72 - 3)
                 for (px, py) in leaf]
        polygon(inner, CRUMB)
    # baked speckles + a light dusting of flour on top
    rng = random.Random(7)
    for _ in range(55):
        x = rng.uniform(300, 830); y = rng.uniform(150, 380)
        if ((x - 560) / 300) ** 2 + ((y - 268) / 130) ** 2 < 0.9:
            circle(x, y, rng.uniform(2, 4), CRUST_D)
    for _ in range(22):
        x = rng.uniform(420, 790); y = rng.uniform(118, 200)
        if ((x - 620) / 220) ** 2 + ((y - 180) / 70) ** 2 < 0.9:
            circle(x, y, rng.uniform(3, 6), FLOUR)
    outline(pts, 7, INK)
    # steam curls escaping sideways off both ends, clear of the bunting:
    # a big proud curl off the dome, a small tired one off the droopy tip
    for (x, y, h, lean) in [(884, 236, 86, 34), (176, 318, 56, -30)]:
        curl = bez((x, y), (x + lean, y - h * 0.38), (x - lean * 0.7, y - h * 0.66),
                   (x + lean * 0.5, y - h), 30)
        thick_line(curl, 11, (244, 196, 150))
        thick_line(curl, 7, STEAM)
    # short strain ticks at the loaf's ends: it is teetering on tiny hands
    for (x, y, flip) in [(158, 402, -1), (888, 398, 1)]:
        for dy in (-34, 0, 34):
            thick_line([(x, y + dy), (x + flip * 30, y + dy * 1.35)],
                       6, ORANGE_D)


def arm(shoulder, elbow, hand):
    thick_line([shoulder, elbow, hand], 31, INK)
    thick_line([shoulder, elbow, hand], 24, TEAL)
    circle(elbow[0], elbow[1], 27, TEAL_D)          # elbow joint
    circle(elbow[0], elbow[1], 12, TEAL_L)
    circle(shoulder[0], shoulder[1], 34, TEAL_D)    # shoulder joint
    circle(shoulder[0] - 8, shoulder[1] - 8, 12, TEAL_L)


def hand(x, y, flip):
    """Cream mitten gripping the loaf underside, fingers curled over it."""
    ellipse(x, y, 40, 32, INK)
    ellipse(x, y, 34, 26, ENAMEL)
    for i in range(3):
        fx = x + flip * (i - 1) * 22
        thick_line([(fx, y - 8), (fx + flip * 4, y - 34)], 11, INK)
        thick_line([(fx, y - 8), (fx + flip * 4, y - 34)], 8, ENAMEL)


def robot():
    # legs first (behind body): left planted, right kicked up with effort
    thick_line([(462, 776), (452, 828)], 30, INK)
    thick_line([(462, 776), (452, 828)], 23, TEAL_D)
    thick_line([(566, 776), (626, 800), (660, 786)], 30, INK)
    thick_line([(566, 776), (626, 800), (660, 786)], 23, TEAL_D)
    # shoes
    ellipse(446, 842, 58, 26, INK); ellipse(446, 838, 52, 21, ORANGE)
    ellipse(430, 830, 26, 9, (255, 170, 110))
    ellipse(678, 792, 54, 25, INK); ellipse(678, 788, 48, 20, ORANGE)
    ellipse(662, 780, 24, 8, (255, 170, 110))

    # arms reaching up (loaf + hands drawn over them later)
    arm((404, 656), (302, 552), (336, 392))
    arm((622, 656), (736, 536), (706, 386))

    # body: teal enamel, leaning into the lift
    rrect(392, 596, 634, 800, 84, INK)
    rrect(400, 604, 626, 792, 78, TEAL)
    ellipse(462, 656, 42, 66, TEAL_L)               # enamel shine
    # apron
    apron = [(448, 630), (580, 630), (606, 786), (422, 786)]
    polygon(apron, APRON)
    outline(apron, 5, APRON_SH)
    thick_line([(448, 630), (514, 596), (580, 630)], 9, APRON)   # bib straps
    rrect(472, 716, 556, 772, 14, APRON_SH)          # pocket
    rrect(478, 722, 550, 766, 11, APRON)
    # wheat emblem on the pocket: angled grains on a stalk
    thick_line([(514, 762), (514, 726)], 4, ORANGE_D)
    for dy in (0, 11, 22):
        for flip in (-1, 1):
            gx, gy = 514 + flip * 11, 754 - dy
            polygon([(514, gy + 6), (gx, gy - 8), (gx + flip * 5, gy + 4),
                     (514, gy + 10)], YELLOW)
    polygon([(514, 716), (520, 730), (514, 738), (508, 730)], YELLOW)
    # floury handprint on the apron (tan shadow so it shows on white)
    circle(468, 696, 16, (226, 204, 168))
    for dx in (-17, -6, 5, 16):
        thick_line([(468 + dx, 688), (468 + dx * 1.25, 662)], 6, (226, 204, 168))
    # control buttons peeking out either side of the apron
    for (x, y, c) in [(424, 690, RED), (424, 726, YELLOW), (604, 690, GREEN)]:
        circle(x, y, 11, INK); circle(x, y, 8, c)
    # red neckerchief
    polygon([(452, 606), (576, 606), (514, 668)], RED)
    circle(514, 612, 17, (198, 62, 56))

    # ear knobs
    for x in (332, 694):
        circle(x, 512, 34, INK); circle(x, 512, 27, ORANGE)
        circle(x, 512, 12, ORANGE_D)
    # head
    rrect(338, 404, 688, 624, 104, INK)
    rrect(346, 412, 680, 616, 98, ENAMEL)
    ellipse(424, 466, 52, 34, (255, 255, 255))        # head shine
    # a puff of flour landed on one corner of the head like a tiny hat
    for (x, y, r) in [(372, 428, 24), (404, 414, 30), (438, 424, 22)]:
        circle(x, y, r, FLOUR)
    ellipse(404, 440, 52, 13, FLOUR)
    # rivets so the head reads as a robot, not a plush
    for x in (382, 646):
        circle(x, 452, 7, TEAL_D); circle(x - 2, 450, 3, TEAL_L)
    # antenna squashed flat by the loaf: only its lit ball tip peeks out
    # above the right ear knob, on a stub of bent stem
    thick_line([(694, 492), (694, 472)], 8, INK)
    thick_line([(694, 492), (694, 472)], 5, TEAL_D)
    circle(694, 460, 17, INK); circle(694, 460, 13, YELLOW)
    circle(689, 455, 5, (255, 240, 190))
    # panel seams + screws so the head reads as tin, not plush
    thick_line(bez((372, 596), (470, 618), (562, 618), (654, 596), 24),
               4, (222, 214, 198))
    for (x, y) in [(374, 574), (652, 574)]:
        circle(x, y, 8, TEAL_D)
        thick_line([(x - 5, y), (x + 5, y)], 3, TEAL_L)

    # face: eyes rolled up at the loaf, proud open smile
    for cx in (446, 580):
        ellipse(cx, 508, 47, 58, INK)
        ellipse(cx, 508, 41, 52, (255, 255, 255))
        circle(cx + 8, 482, 27, EYE)                  # pupil high = looking up
        circle(cx - 1, 472, 10, (255, 255, 255))
        circle(cx + 17, 492, 5, (255, 255, 255))
    thick_line(bez((404, 440), (434, 422), (466, 422), (490, 438), 16), 8, INK)
    thick_line(bez((538, 438), (564, 420), (598, 420), (622, 436), 16), 8, INK)
    ellipse(398, 562, 34, 20, CHEEK)
    ellipse(630, 562, 34, 20, CHEEK)
    mouth = bez((468, 556), (492, 606), (538, 606), (560, 556), 24) + \
        bez((560, 556), (532, 576), (496, 576), (468, 556), 24)
    polygon(mouth, (122, 52, 48))
    ellipse(514, 586, 26, 13, (244, 130, 130))         # tongue
    rrect(492, 562, 512, 580, 5, (255, 255, 255))      # one proud front tooth
    outline(mouth, 5, INK)
    circle(514, 540, 9, ORANGE)                       # button nose
    # effort droplets flying off: this loaf weighs more than the robot
    for (x, y, flip) in [(258, 462, -1), (232, 548, -1), (786, 566, 1)]:
        drop = bez((x, y - 22), (x + flip * 15, y + 2), (x + flip * 12, y + 20),
                   (x, y + 22), 16) + \
            bez((x, y + 22), (x - flip * 12, y + 20), (x - flip * 15, y + 2),
                (x, y - 22), 16)
        polygon(drop, (110, 196, 232))
        outline(drop, 4, INK)
        circle(x - flip * 4, y + 8, 4, (255, 255, 255))


def props():
    # mixing bowl, left, with the next dough already rising out of it —
    # pale crumb-coloured, flour-dusted on top, one bubble about to pop
    ellipse(152, 778, 62, 34, INK)
    ellipse(152, 776, 58, 31, CRUMB)
    circle(124, 752, 28, INK); circle(170, 746, 32, INK)
    circle(148, 730, 22, INK)
    circle(124, 752, 24, CRUMB); circle(170, 746, 28, CRUMB)
    circle(148, 730, 18, CRUMB)
    ellipse(150, 724, 30, 10, FLOUR)
    circle(182, 728, 7, (255, 244, 214))   # a dough bubble, mid-pop
    bowl = bez((74, 792), (86, 852), (218, 852), (232, 792), 28) + [(74, 792)]
    polygon(bowl, RED); outline(bowl, 6, INK)
    ellipse(153, 792, 79, 17, INK); ellipse(153, 790, 72, 13, CRUMB)
    thick_line([(196, 782), (246, 716)], 11, INK)     # spoon handle
    thick_line([(196, 782), (246, 716)], 7, COUNTER_L)
    ellipse(252, 708, 17, 23, INK); ellipse(252, 708, 12, 18, COUNTER_L)
    # flour sack, right
    sack = [(826, 852), (834, 756), (866, 730), (922, 730), (946, 756), (952, 852)]
    polygon(sack, (240, 220, 188)); outline(sack, 6, INK)
    ellipse(889, 738, 34, 15, FLOUR)
    rrect(852, 782, 928, 826, 10, APRON)
    thick_line([(890, 820), (890, 792)], 4, YELLOW)
    for dy in (0, 9):
        ellipse(881, 814 - dy, 7, 5, YELLOW)
        ellipse(899, 814 - dy, 7, 5, YELLOW)
    # rolling pin resting front-right
    thick_line([(700, 886), (884, 858)], 25, INK)
    thick_line([(700, 886), (884, 858)], 19, COUNTER_L)
    thick_line([(884, 858), (928, 852)], 12, INK)
    thick_line([(884, 858), (928, 852)], 8, COUNTER_D)
    thick_line([(700, 886), (656, 892)], 12, INK)
    thick_line([(700, 886), (656, 892)], 8, COUNTER_D)
    # crumbs scattered across the countertop from the struggle
    rng = random.Random(23)
    for _ in range(30):
        x = rng.uniform(90, 940); y = rng.uniform(832, 862)
        if 380 < x < 650:
            continue
        ellipse(x, y, rng.uniform(3, 6), rng.uniform(2, 3.5), CRUST_L)


def flour_dust():
    rng = random.Random(11)
    # puffs floating around the robot
    for _ in range(70):
        x = rng.uniform(180, 860); y = rng.uniform(330, 820)
        if 350 < x < 680 and 420 < y < 620:
            continue
        circle(x, y, rng.uniform(2.5, 7), FLOUR)
    # dusting on head, shoulders, counter
    for (x, y, r) in [(392, 452, 20), (650, 446, 16), (620, 596, 18),
                      (404, 612, 14), (300, 846, 30), (724, 846, 26),
                      (512, 856, 34)]:
        ellipse(x, y, r, r * 0.45, FLOUR)
    # flour smudge across one cheek
    ellipse(634, 532, 20, 10, FLOUR)
    # sparkles of pride
    for (x, y, r) in [(168, 420, 20), (884, 452, 24), (806, 612, 16),
                      (214, 620, 15)]:
        polygon([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y),
                 (x + r * 0.28, y + r * 0.28), (x, y + r),
                 (x - r * 0.28, y + r * 0.28), (x - r, y),
                 (x - r * 0.28, y - r * 0.28)], YELLOW)


def draw():
    background()
    props()
    robot()
    loaf()
    hand(336, 398, -1)
    hand(706, 392, 1)
    flour_dust()


def encode_png():
    raw = bytearray()
    # box downsample 2x
    for y in range(OUT):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        row = bytearray(OUT * 3)
        for x in range(OUT):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            for c in range(3):
                row[3 * x + c] = (canvas[i0 + c] + canvas[i0 + 3 + c] +
                                  canvas[i1 + c] + canvas[i1 + 3 + c]) // 4
        raw += row

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    draw()
    path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(encode_png())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
