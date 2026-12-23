#!/usr/bin/env python3
"""A cat secretly running a Christmas bakery.

Procedural storybook illustration rendered with the Python standard library
only. The scene is drawn at twice the output size and box-downsampled, which
gives soft edges without any imaging dependency. Deterministic: the same
bytes come out on every run.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def C(r, g, b):
    return (r, g, b)


# palette -----------------------------------------------------------------
WALL_TOP = C(38, 74, 72)
WALL_BOT = C(24, 52, 54)
FLOOR = C(96, 58, 38)
FLOOR_D = C(74, 42, 28)
WOOD = C(140, 88, 50)
WOOD_D = C(104, 62, 36)
WOOD_L = C(178, 120, 70)
CREAM = C(250, 238, 214)
PAPER = C(244, 228, 196)
RED = C(176, 44, 44)
RED_D = C(128, 30, 34)
GREEN = C(46, 110, 62)
GREEN_D = C(30, 78, 46)
GREEN_L = C(78, 150, 88)
GOLD = C(232, 176, 72)
AMBER = C(255, 190, 92)
NIGHT = C(28, 44, 86)
NIGHT_L = C(52, 76, 128)
SNOW = C(238, 244, 252)
CAT = C(238, 146, 62)
CAT_D = C(196, 102, 38)
CAT_L = C(252, 196, 128)
PINK = C(244, 150, 150)
DARK = C(38, 28, 26)
BRICK = C(150, 76, 58)
BRICK_D = C(116, 54, 42)
FIRE = C(255, 138, 42)
FIRE_L = C(255, 208, 96)
DOUGH = C(240, 210, 160)
CRUST = C(196, 128, 62)
CRUST_D = C(150, 90, 40)
CHOC = C(92, 52, 34)
GREY = C(150, 152, 160)
GREY_D = C(104, 106, 116)


def blend(x, y, col, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 255:
            px[i], px[i + 1], px[i + 2] = col
        elif a > 0:
            ia = 255 - a
            px[i] = (col[0] * a + px[i] * ia) // 255
            px[i + 1] = (col[1] * a + px[i + 1] * ia) // 255
            px[i + 2] = (col[2] * a + px[i + 2] * ia) // 255


def rect(x0, y0, x1, y1, col, a=255):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    xa, xb = max(0, x0), min(CW, x1)
    if a >= 255 and xb > xa:
        run = bytes(col) * (xb - xa)
        for y in range(max(0, y0), min(CH, y1)):
            i = (y * CW + xa) * 3
            px[i:i + len(run)] = run
        return
    for y in range(max(0, y0), min(CH, y1)):
        base = y * CW * 3
        for x in range(xa, xb):
            i = base + x * 3
            if False:
                pass
            else:
                ia = 255 - a
                px[i] = (col[0] * a + px[i] * ia) // 255
                px[i + 1] = (col[1] * a + px[i + 1] * ia) // 255
                px[i + 2] = (col[2] * a + px[i + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, col, a=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= CH:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        xa, xb = max(0, int(cx - half)), min(CW, int(cx + half) + 1)
        if a >= 255 and xb > xa:
            i = (y * CW + xa) * 3
            px[i:i + (xb - xa) * 3] = bytes(col) * (xb - xa)
        else:
            for x in range(xa, xb):
                blend(x, y, col, a)


def circle(cx, cy, r, col, a=255):
    ellipse(cx, cy, r, r, col, a)


def ring(cx, cy, r, thick, col, a=255):
    cx, cy, r, thick = cx * SS, cy * SS, r * SS, thick * SS
    for y in range(int(cy - r - thick), int(cy + r + thick) + 1):
        for x in range(int(cx - r - thick), int(cx + r + thick) + 1):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= thick / 2:
                blend(x, y, col, a)


def poly(pts, col, a=255):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, col, a)


def line(x1, y1, x2, y2, thick, col, a=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, col, a)


def arc(cx, cy, r, a0, a1, thick, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * math.sin(t), thick / 2, col, alpha)


def rrect(x0, y0, x1, y1, rad, col, a=255):
    rect(x0 + rad, y0, x1 - rad, y1, col, a)
    rect(x0, y0 + rad, x1, y1 - rad, col, a)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        circle(cx, cy, rad, col, a)


def glow(cx, cy, r, col, strength=90):
    steps = 14
    for i in range(steps, 0, -1):
        ellipse(cx, cy, r * i / steps, r * i / steps, col,
                max(2, strength // steps))


# tiny 5x7 font -----------------------------------------------------------
FONT = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'B': "####./#...#/#...#/####./#...#/#...#/####.",
    'C': ".####/#..../#..../#..../#..../#..../.####",
    'D': "####./#...#/#...#/#...#/#...#/#...#/####.",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': "#####/..#../..#../..#../..#../..#../#####",
    'K': "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    'L': "#..../#..../#..../#..../#..../#..../#####",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    'U': "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    'W': "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    'Y': "#...#/#...#/.#.#./..#../..#../..#../..#..",
    '0': ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    '1': "..#../.##../..#../..#../..#../..#../#####",
    '2': ".###./#...#/....#/...#./..#../.#.../#####",
    '&': ".#.../#.#../.#.../#.#.#/#..#./#...#/.##.#",
    '!': "..#../..#../..#../..#../..#../...../..#..",
    ':': "...../..#../...../...../...../..#../.....",
    '-': "...../...../...../#####/...../...../.....",
    ' ': "...../...../...../...../...../...../.....",
}


def text(s, cx, y, scale, col, a=255):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split('/')
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '#':
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, col, a)
        x += 6 * scale
    return w


# scene pieces ------------------------------------------------------------
def background():
    for y in range(760):
        t = y / 760
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        rect(0, y, W, y + 1, col)
    # subtle wall panels
    for x in range(64, W, 128):
        rect(x, 0, x + 3, 760, C(20, 44, 46), 110)
    glow(512, 430, 470, AMBER, 120)
    # floor
    rect(0, 758, W, H, FLOOR)
    for i, y in enumerate(range(758, H, 44)):
        rect(0, y, W, y + 4, FLOOR_D)
        for x in range((i % 2) * 170, W, 340):
            rect(x, y, x + 4, y + 44, FLOOR_D)
    ellipse(512, 940, 470, 70, C(255, 190, 110), 42)


def string_lights():
    bulbs = [RED, GOLD, C(96, 190, 220), GREEN_L, C(240, 130, 180)]
    for row, (y0, sag) in enumerate(((26, 74), (86, 60))):
        pts = []
        for i in range(81):
            x = i * W / 80
            y = y0 + sag * math.sin(math.pi * (x % 256) / 256)
            pts.append((x, y))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            line(x1, y1, x2, y2, 3, DARK)
        for i in range(16):
            x = 32 + i * 64 + row * 30
            if x > 1000:
                continue
            y = y0 + sag * math.sin(math.pi * (x % 256) / 256)
            col = bulbs[(i + row * 2) % len(bulbs)]
            glow(x, y + 16, 30, col, 80)
            rect(x - 3, y, x + 3, y + 8, DARK)
            ellipse(x, y + 17, 8, 11, col)
            circle(x - 3, y + 13, 3, CREAM, 200)


def window():
    # arched snowy window, upper left; the street outside is asleep
    rrect(52, 128, 268, 470, 26, WOOD_D)
    rrect(66, 142, 254, 456, 20, NIGHT)
    for y in range(142, 456, 4):
        t = (y - 142) / 314
        col = tuple(int(NIGHT[i] + (NIGHT_L[i] - NIGHT[i]) * t)
                    for i in range(3))
        rect(66, y, 254, y + 4, col)
    circle(212, 196, 30, C(250, 240, 200))
    circle(200, 188, 26, NIGHT_L)
    # rooftops + snow
    poly([(66, 400), (120, 356), (176, 400), (176, 456), (66, 456)], C(34, 48, 92))
    poly([(150, 412), (210, 368), (254, 404), (254, 456), (150, 456)], C(42, 58, 104))
    poly([(66, 400), (120, 356), (176, 400), (160, 400), (120, 370), (82, 400)], SNOW)
    poly([(150, 412), (210, 368), (254, 404), (238, 404), (210, 380), (166, 412)], SNOW)
    for x, y in ((96, 420), (132, 428), (196, 424), (228, 432)):
        rect(x, y, x + 14, y + 18, AMBER)
    # falling snow, fixed pattern
    for i in range(90):
        x = 74 + (i * 53 + (i * i) % 29) % 172
        y = 152 + (i * 97) % 292
        circle(x, y, 1.6 + (i % 3) * 0.7, SNOW, 190)
    rect(156, 142, 164, 456, WOOD_D)
    rect(66, 292, 254, 300, WOOD_D)
    ellipse(160, 458, 92, 10, SNOW)
    # CLOSED sign hanging in the window: officially, nobody is here
    line(118, 300, 132, 330, 3, DARK)
    line(202, 300, 188, 330, 3, DARK)
    rrect(104, 330, 216, 384, 8, PAPER)
    rrect(104, 330, 216, 384, 8, RED_D, 0)
    text("CLOSED", 160, 344, 3.4, RED_D)
    # wreath on the frame corner
    ring(258, 150, 34, 17, GREEN)
    ring(258, 150, 34, 9, GREEN_L)
    for i in range(10):
        a = i * math.tau / 10
        circle(258 + 34 * math.cos(a), 150 + 34 * math.sin(a), 5, RED)
    poly([(258, 186), (240, 168), (244, 196)], RED)
    poly([(258, 186), (276, 168), (272, 196)], RED)
    circle(258, 184, 7, RED_D)


def oven():
    # brick oven, left, fire going and loaves inside
    rrect(36, 500, 300, 812, 18, BRICK)
    for y in range(520, 800, 34):
        rect(40, y, 296, y + 4, BRICK_D, 160)
        for x in range(60 + (y // 34 % 2) * 44, 290, 88):
            rect(x, y, x + 4, y + 34, BRICK_D, 130)
    rect(36, 500, 300, 528, WOOD_D)
    # arched mouth
    ellipse(168, 650, 96, 104, DARK)
    rect(72, 650, 264, 760, DARK)
    glow(168, 706, 105, FIRE, 150)
    ellipse(168, 716, 76, 52, C(120, 44, 20))
    for i, (x, h) in enumerate(((118, 66), (148, 92), (180, 78), (210, 58))):
        poly([(x - 20, 742), (x, 742 - h), (x + 20, 742)], FIRE)
        poly([(x - 10, 742), (x, 742 - h * 0.62), (x + 10, 742)], FIRE_L)
    rect(96, 742, 240, 756, CHOC)
    line(104, 736, 232, 750, 13, C(70, 40, 24))
    line(232, 734, 106, 752, 13, C(84, 50, 28))
    # shelf of loaves above the mouth, one tray sliding out
    rect(58, 540, 278, 552, WOOD_D)
    for x in (92, 150, 208):
        loaf(x, 540, 1.0)
    rrect(196, 756, 330, 772, 6, GREY_D)
    for x in (226, 262, 298):
        bun(x, 756, 17)
    # mitt hanging beside it
    line(292, 560, 292, 592, 4, DARK)
    ellipse(292, 622, 24, 34, RED)
    ellipse(314, 630, 13, 20, RED)
    rect(270, 646, 314, 660, CREAM)


def loaf(cx, base, s):
    ellipse(cx, base - 16 * s, 30 * s, 19 * s, CRUST)
    ellipse(cx, base - 22 * s, 26 * s, 14 * s, C(216, 152, 84))
    for dx in (-14, 0, 14):
        line(cx + dx * s - 6 * s, base - 30 * s, cx + dx * s + 6 * s,
             base - 20 * s, 4 * s, DOUGH)


def bun(cx, base, r):
    ellipse(cx, base - r * 0.55, r, r * 0.72, C(222, 160, 92))
    ellipse(cx, base - r * 0.8, r * 0.7, r * 0.42, C(238, 186, 116))
    circle(cx - r * 0.3, base - r * 0.9, 3, CHOC)
    circle(cx + r * 0.25, base - r * 0.75, 3, CHOC)


def gingerbread(cx, cy, s, icing=CREAM):
    circle(cx, cy - 26 * s, 15 * s, C(168, 104, 56))
    rrect(cx - 14 * s, cy - 14 * s, cx + 14 * s, cy + 22 * s, 10 * s,
          C(168, 104, 56))
    line(cx - 12 * s, cy - 6 * s, cx - 34 * s, cy + 8 * s, 13 * s,
         C(168, 104, 56))
    line(cx + 12 * s, cy - 6 * s, cx + 34 * s, cy + 8 * s, 13 * s,
         C(168, 104, 56))
    line(cx - 7 * s, cy + 18 * s, cx - 16 * s, cy + 44 * s, 13 * s,
         C(168, 104, 56))
    line(cx + 7 * s, cy + 18 * s, cx + 16 * s, cy + 44 * s, 13 * s,
         C(168, 104, 56))
    circle(cx - 5 * s, cy - 29 * s, 2.6 * s, icing)
    circle(cx + 5 * s, cy - 29 * s, 2.6 * s, icing)
    arc(cx, cy - 24 * s, 6 * s, 0.3, math.pi - 0.3, 2.6 * s, icing)
    for i, col in enumerate((RED, GREEN_L, GOLD)):
        circle(cx, cy - 4 * s + i * 10 * s, 3.4 * s, col)


def shelves():
    # right wall shelves: jars, cakes, a chalkboard order list
    rrect(742, 150, 986, 332, 10, C(34, 58, 52))
    rrect(752, 160, 976, 322, 8, C(44, 72, 64))
    text("TONIGHT", 864, 176, 4, CREAM)
    text("200 PIES", 864, 216, 4, GOLD)
    text("1 CAT", 864, 256, 4, PINK)
    text("NO HUMANS!", 864, 292, 3.2, CREAM)
    for shelf_y in (392, 512):
        rect(726, shelf_y, 992, shelf_y + 14, WOOD)
        rect(726, shelf_y + 14, 992, shelf_y + 20, WOOD_D)
    # jars
    for i, x in enumerate((762, 818, 874, 930)):
        col = (RED, GOLD, GREEN_L, C(200, 110, 60))[i]
        rrect(x - 20, 330, x + 20, 392, 8, C(220, 232, 230), 150)
        rrect(x - 16, 348, x + 16, 388, 6, col, 220)
        rect(x - 22, 322, x + 22, 334, WOOD_D)
    # cakes and loaves on lower shelf
    loaf(772, 512, 1.05)
    cake(848, 512, 34, PINK)
    cake(928, 512, 30, CREAM)
    # hanging utensils
    for x, kind in ((756, 'spoon'), (796, 'whisk'), (836, 'pin')):
        line(x, 532, x, 560, 3, DARK)
        if kind == 'spoon':
            ellipse(x, 584, 13, 22, GREY)
            rect(x - 3, 556, x + 3, 568, GREY_D)
        elif kind == 'whisk':
            for dx in (-12, -6, 0, 6, 12):
                arc(x + dx * 0.4, 586, 16, -0.4, math.pi + 0.4, 2.5, GREY)
            rect(x - 4, 554, x + 4, 570, WOOD_D)
        else:
            rrect(x - 34, 572, x + 34, 592, 9, DOUGH)
            rect(x - 48, 578, x - 34, 586, WOOD_D)
            rect(x + 34, 578, x + 48, 586, WOOD_D)


def cake(cx, base, r, icing):
    rrect(cx - r, base - r * 0.95, cx + r, base, 7, C(238, 205, 160))
    ellipse(cx, base - r * 0.95, r, r * 0.34, icing)
    for i in range(5):
        x = cx - r + (i + 0.5) * 2 * r / 5
        ellipse(x, base - r * 0.78, r * 0.16, r * 0.24, icing)
    circle(cx, base - r * 1.28, r * 0.2, RED)
    line(cx, base - r * 1.42, cx + r * 0.24, base - r * 1.62, 3, GREEN_D)
    rect(cx - r - 8, base, cx + r + 8, base + 7, GREY)


def tree():
    cx, base = 946, 812
    rect(cx - 16, base - 34, cx + 16, base, CHOC)
    for i, (w, y) in enumerate(((118, base - 30), (94, base - 118),
                                (68, base - 196))):
        poly([(cx - w / 2, y), (cx + w / 2, y), (cx, y - 108)],
             GREEN if i % 2 == 0 else GREEN_D)
    cols = [RED, GOLD, C(96, 190, 220), PINK]
    for i in range(22):
        t = i / 22
        y = base - 52 - t * 216
        spread = 52 * (1 - t * 0.72)
        x = cx + math.sin(i * 2.4) * spread
        glow(x, y, 13, cols[i % 4], 70)
        circle(x, y, 6, cols[i % 4])
    # star
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 24 if i % 2 == 0 else 10
        pts.append((cx + r * math.cos(a), base - 316 + r * math.sin(a)))
    glow(cx, base - 316, 44, GOLD, 90)
    poly(pts, GOLD)


def sign():
    # hanging shop sign above the counter
    line(392, 96, 420, 140, 4, DARK)
    line(632, 96, 604, 140, 4, DARK)
    rrect(356, 138, 668, 232, 16, WOOD_D)
    rrect(366, 148, 658, 222, 12, C(58, 38, 30))
    text("MEOW & CRUMB", 512, 162, 5.2, GOLD)
    text("CHRISTMAS BAKERY", 512, 204, 2.3, CREAM)
    for x in (382, 642):
        circle(x, 160, 6, RED)
        circle(x, 210, 6, GREEN_L)


def garland():
    for i in range(41):
        x = 300 + i * 10.6
        y = 246 + 34 * math.sin(math.pi * i / 40)
        circle(x, y, 10, GREEN if i % 2 else GREEN_D)
        if i % 4 == 0:
            circle(x, y + 8, 6, RED)
        if i % 4 == 2:
            circle(x, y + 8, 5, GOLD)


def counter():
    # display counter across the front
    rrect(196, 716, 856, 952, 14, WOOD_D)
    rrect(210, 730, 842, 938, 10, C(88, 52, 32))
    # glass case
    rrect(226, 742, 826, 884, 10, C(196, 226, 228), 120)
    rect(226, 812, 826, 820, WOOD_D)
    # top shelf of the case: mince pies + gingerbread
    for i, x in enumerate(range(272, 800, 76)):
        if i % 2:
            gingerbread(x, 758, 0.62)
        else:
            ellipse(x, 800, 30, 15, CRUST)
            ellipse(x, 794, 24, 11, C(222, 164, 96))
            line(x - 14, 790, x + 14, 798, 5, CRUST_D)
            line(x - 14, 798, x + 14, 790, 5, CRUST_D)
    # bottom shelf: cakes, croissants, buns
    cake(300, 876, 36, C(250, 240, 230))
    for x in (392, 462, 532):
        arc(x, 858, 27, math.pi * 0.92, math.pi * 2.08, 21, C(222, 156, 80))
        for t in (1.18, 1.42, 1.66, 1.9):
            line(x + 27 * math.cos(math.pi * t), 858 + 27 * math.sin(math.pi * t) - 8,
                 x + 27 * math.cos(math.pi * t), 858 + 27 * math.sin(math.pi * t) + 8,
                 4, CRUST_D)
    cake(636, 876, 34, PINK)
    bun(726, 878, 24)
    bun(782, 878, 21)
    # glass shine
    poly([(300, 742), (392, 742), (300, 884), (238, 884)], SNOW, 42)
    poly([(560, 742), (606, 742), (520, 884), (486, 884)], SNOW, 34)
    # counter top slab
    rrect(182, 692, 870, 724, 10, WOOD_L)
    rect(182, 716, 870, 724, WOOD_D)
    # price tags
    for x in (320, 520, 720):
        rrect(x - 30, 896, x + 30, 924, 5, PAPER)
        text("2", x, 900, 3, RED_D)


def flour_paw(cx, cy, s, a=170):
    ellipse(cx, cy, 13 * s, 10 * s, SNOW, a)
    for dx, dy in ((-15, -11), (-5, -16), (6, -16), (15, -10)):
        ellipse(cx + dx * s, cy + dy * s, 5.5 * s, 7 * s, SNOW, a)


def cat():
    cx = 512
    # tail curling up on the right, holding nothing but confidence
    pts = [(cx + 118, 700), (cx + 196, 668), (cx + 228, 586),
           (cx + 214, 500), (cx + 168, 452)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        line(x1, y1, x2, y2, 34, CAT)
    for x, y in ((cx + 205, 630), (cx + 222, 556), (cx + 196, 486)):
        circle(x, y, 17, CAT_D, 130)
    circle(cx + 168, 452, 19, CAT_L)
    # body behind the counter
    ellipse(cx, 640, 138, 128, CAT)
    ellipse(cx, 676, 96, 92, CAT_L)
    # apron
    poly([(cx - 92, 580), (cx + 92, 580), (cx + 116, 716), (cx - 116, 716)],
         C(250, 246, 236))
    poly([(cx - 92, 580), (cx + 92, 580), (cx + 98, 624), (cx - 98, 624)],
         RED)
    text("BOSS", cx, 648, 4.4, RED_D)
    # apron pocket with a candy cane
    rrect(cx + 52, 686, cx + 100, 716, 6, C(238, 228, 208))
    arc(cx + 82, 674, 11, math.pi, math.tau, 9, RED)
    line(cx + 93, 674, cx + 93, 702, 9, RED)
    line(cx + 89, 686, cx + 97, 680, 5, CREAM)
    # left arm raised, balancing a tray of gingerbread (caught mid-shift)
    line(cx - 112, 606, cx - 196, 512, 52, CAT)
    circle(cx - 202, 504, 30, CAT)
    for dx in (-14, 0, 14):
        line(cx - 202 + dx, 484, cx - 202 + dx, 500, 4, CAT_D)
    ellipse(cx - 202, 470, 96, 17, GREY_D)
    ellipse(cx - 202, 464, 96, 15, GREY)
    gingerbread(cx - 258, 414, 0.78)
    gingerbread(cx - 202, 404, 0.9)
    gingerbread(cx - 146, 414, 0.78)
    # right arm down to the counter, paw on a rolling pin over dough
    line(cx + 112, 610, cx + 188, 682, 52, CAT)
    ellipse(cx + 196, 690, 62, 17, DOUGH)
    rrect(cx + 138, 656, cx + 254, 682, 12, WOOD_L)
    rect(cx + 120, 663, cx + 138, 675, WOOD_D)
    rect(cx + 254, 663, cx + 272, 675, WOOD_D)
    circle(cx + 196, 664, 29, CAT)
    for dx in (-13, 0, 13):
        line(cx + 196 + dx, 644, cx + 196 + dx, 660, 4, CAT_D)
    # head
    # ears
    poly([(cx - 104, 452), (cx - 122, 344), (cx - 30, 404)], CAT)
    poly([(cx + 104, 452), (cx + 122, 344), (cx + 30, 404)], CAT)
    poly([(cx - 96, 430), (cx - 106, 368), (cx - 48, 406)], PINK)
    poly([(cx + 96, 430), (cx + 106, 368), (cx + 48, 406)], PINK)
    ellipse(cx, 478, 132, 112, CAT)
    # tabby stripes
    for dx in (-52, -18, 18, 52):
        line(cx + dx, 382, cx + dx * 0.82, 420, 11, CAT_D, 170)
    for sx in (-1, 1):
        line(cx + sx * 118, 478, cx + sx * 92, 486, 9, CAT_D, 150)
        line(cx + sx * 114, 512, cx + sx * 90, 514, 9, CAT_D, 150)
    # muzzle
    ellipse(cx, 530, 62, 42, CAT_L)
    ellipse(cx - 58, 522, 34, 26, CAT_L, 190)
    ellipse(cx + 58, 522, 34, 26, CAT_L, 190)
    # chef hat, slightly too big, tilted
    ellipse(cx - 8, 356, 96, 30, C(236, 232, 222))
    circle(cx - 72, 330, 46, CREAM)
    circle(cx - 8, 306, 58, CREAM)
    circle(cx + 58, 330, 46, CREAM)
    circle(cx - 40, 316, 40, C(255, 250, 240))
    circle(cx + 26, 312, 42, C(255, 250, 240))
    rrect(cx - 92, 338, cx + 80, 382, 12, C(250, 246, 238))
    rect(cx - 92, 368, cx + 80, 382, C(226, 220, 206))
    # holly on the hat
    circle(cx + 66, 352, 11, GREEN)
    circle(cx + 84, 344, 11, GREEN_L)
    circle(cx + 76, 360, 7, RED)
    circle(cx + 88, 356, 6, RED)
    # eyes: wide, caught in the act, looking straight at the viewer
    for sx in (-1, 1):
        ellipse(cx + sx * 52, 472, 27, 32, CREAM)
        ellipse(cx + sx * 52, 476, 17, 24, C(64, 128, 72))
        ellipse(cx + sx * 52, 476, 8, 19, DARK)
        circle(cx + sx * 45, 464, 6, SNOW)
        arc(cx + sx * 52, 452, 30, math.pi * 1.12, math.pi * 1.88, 6, CAT_D)
    # raised brows
    arc(cx - 52, 432, 30, math.pi * 1.15, math.pi * 1.8, 6, CAT_D)
    arc(cx + 52, 432, 30, math.pi * 1.2, math.pi * 1.85, 6, CAT_D)
    # nose + small o mouth of a cat who has been found out
    poly([(cx - 13, 516), (cx + 13, 516), (cx, 532)], C(214, 96, 104))
    ellipse(cx, 552, 13, 16, C(120, 52, 48))
    ellipse(cx, 558, 8, 8, PINK)
    # flour dusting on one cheek
    ellipse(cx - 88, 510, 26, 17, SNOW, 120)
    ellipse(cx + 92, 496, 18, 12, SNOW, 90)
    # whiskers
    for sx in (-1, 1):
        for dy, tilt in ((-8, -14), (4, 0), (16, 14)):
            line(cx + sx * 58, 528 + dy, cx + sx * 168, 528 + dy + tilt,
                 3.4, CREAM, 220)
    # bow tie at the neck
    poly([(cx, 592), (cx - 46, 574), (cx - 46, 610)], RED)
    poly([(cx, 592), (cx + 46, 574), (cx + 46, 610)], RED)
    circle(cx, 592, 13, RED_D)


def mouse():
    # the one secret customer: a mouse in a scarf, paying with one coin
    cx, base = 284, 692
    line(cx - 34, base - 8, cx - 86, base - 26, 7, PINK)
    ellipse(cx, base - 30, 40, 32, GREY)
    ellipse(cx + 6, base - 20, 26, 20, C(216, 218, 224))
    circle(cx + 38, base - 58, 27, GREY)
    circle(cx + 22, base - 84, 17, GREY)
    circle(cx + 22, base - 84, 10, PINK)
    circle(cx + 52, base - 88, 15, GREY_D)
    circle(cx + 52, base - 88, 9, PINK)
    poly([(cx + 58, base - 66), (cx + 92, base - 48), (cx + 56, base - 38)],
         GREY)
    circle(cx + 88, base - 49, 6, PINK)
    circle(cx + 48, base - 64, 6, DARK)
    circle(cx + 50, base - 66, 2, SNOW)
    for dy in (-4, 4):
        line(cx + 76, base - 52 + dy, cx + 112, base - 56 + dy * 2, 2,
             CREAM, 200)
    # scarf
    rrect(cx + 8, base - 44, cx + 58, base - 26, 8, RED)
    rrect(cx + 14, base - 28, cx + 34, base + 2, 6, RED_D)
    rect(cx + 14, base - 8, cx + 34, base - 2, GOLD)
    # paw holding the coin up toward the boss
    line(cx + 30, base - 30, cx + 66, base - 56, 13, GREY)
    glow(cx + 78, base - 66, 26, GOLD, 90)
    circle(cx + 78, base - 66, 15, GOLD)
    circle(cx + 78, base - 66, 11, C(250, 204, 104))
    text("1", cx + 78, base - 74, 2.2, C(150, 104, 32))
    ellipse(cx - 14, base - 2, 18, 7, GREY_D)
    ellipse(cx + 26, base - 2, 18, 7, GREY_D)


def extras():
    # flour sacks by the oven
    for cx, base, s in ((92, 946, 1.0), (176, 958, 0.82)):
        poly([(cx - 52 * s, base), (cx - 40 * s, base - 104 * s),
              (cx + 40 * s, base - 104 * s), (cx + 52 * s, base)], PAPER)
        ellipse(cx, base - 104 * s, 40 * s, 15 * s, SNOW)
        rrect(cx - 34 * s, base - 78 * s, cx + 34 * s, base - 34 * s, 6, RED)
        text("FLOUR", cx, base - 68 * s, 2.6 * s, CREAM)
    # stool the cat is standing on, just visible at the counter's side
    rect(872, 806, 952, 826, WOOD)
    rect(884, 826, 898, 920, WOOD_D)
    rect(926, 826, 940, 920, WOOD_D)
    bun(912, 806, 26)
    # stockings on the counter front
    for x, col in ((262, RED), (762, GREEN)):
        rrect(x - 17, 884, x + 17, 936, 9, col)
        ellipse(x + 14, 938, 20, 14, col)
        rect(x - 17, 884, x + 17, 898, CREAM)
    # flour paw prints: evidence, leading from oven to counter to door
    flour_paw(356, 966, 1.0)
    flour_paw(452, 990, 1.05)
    flour_paw(560, 964, 0.95)
    flour_paw(664, 992, 1.05)
    flour_paw(238, 708, 0.8, 150)
    flour_paw(806, 706, 0.75, 150)
    # warm vignette
    for i in range(30):
        a = int(3.2 * i)
        rect(0, i * 3, W, i * 3 + 3, DARK, a // 3)
        rect(0, H - i * 3 - 3, W, H - i * 3, DARK, a // 2)


def render():
    background()
    window()
    shelves()
    sign()
    garland()
    oven()
    tree()
    cat()
    counter()
    mouse()
    extras()
    string_lights()


def write_png(path):
    # box downsample SSxSS -> one output pixel
    rows = []
    for y in range(H):
        row = bytearray()
        row.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
            n = SS * SS
            row += bytes((r // n, g // n, b // n))
        rows.append(bytes(row))
    raw = b''.join(rows)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    render()
    out = os.environ.get('ENTRY_OUT', '/output/entry.png')
    size = write_png(out)
    print(f'wrote {out}: {W}x{H}, {size} bytes')


if __name__ == '__main__':
    main()
