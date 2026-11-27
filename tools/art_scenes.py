"""Cutscene pictures (80x80, 4 shades, procedural): keyhole, hook corridor, dinner.
Each returns a pixel grid; make_assets turns them into 100 tiles each."""
import math, random

BAY = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
S = 80


class Img:
    def __init__(self, fill=3):
        self.p = [[fill] * S for _ in range(S)]

    def set(self, x, y, v):
        if 0 <= x < S and 0 <= y < S: self.p[y][x] = v

    @staticmethod
    def dv(x, y, v):
        v = max(0.0, min(3.0, v)); b = int(v)
        return min(3, b + (1 if (v - b) * 16 > BAY[y % 4][x % 4] + 0.5 else 0))

    def ell(self, cx, cy, rx, ry, v):
        for y in range(max(0, int(cy - ry) - 1), min(S, int(cy + ry) + 2)):
            for x in range(max(0, int(cx - rx) - 1), min(S, int(cx + rx) + 2)):
                r = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if r <= 1: self.p[y][x] = v(x, y, r) if callable(v) else v

    def rect(self, x0, y0, x1, y1, v):
        for y in range(max(0, y0), min(S, y1 + 1)):
            for x in range(max(0, x0), min(S, x1 + 1)):
                self.p[y][x] = v(x, y) if callable(v) else v

    def line(self, x0, y0, x1, y1, v, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * i / n
            for d in range(w):
                self.set(int(round(x)) + d, int(round(y)), v)


def keyhole():
    rnd = random.Random(7)
    im = Img(3)
    inside = lambda x, y: ((x - 40) ** 2 + (y - 26) ** 2 <= 15 ** 2) or (34 <= y <= 74 and abs(x - 40) <= 5 + (y - 34) * 0.33)
    scene = Img(1)
    for y in range(S):                     # room lit by a bare bulb
        for x in range(S):
            d = math.hypot(x - 40, y - 6) / 60.0
            scene.p[y][x] = Img.dv(x, y, 0.1 + d * 1.5)
    scene.ell(40, 6, 3, 3, 0)
    scene.line(40, 0, 40, 4, 3)
    scene.rect(10, 56, 70, 59, 2); scene.line(14, 60, 14, 79, 3, 2); scene.line(64, 60, 64, 79, 3, 2)
    scene.ell(32, 53, 15, 3.5, lambda x, y, r: Img.dv(x, y, 0.8 + r))     # body on the table
    scene.ell(16, 52, 4, 4, lambda x, y, r: Img.dv(x, y, 0.6 + r))
    for x in range(22, 46, 3): scene.line(x, 56, x + rnd.randint(-1, 1), 60 + rnd.randint(2, 16), 3)
    scene.ell(54, 42, 8, 15, 3)                                           # him
    scene.ell(54, 23, 6, 6, 3)
    for sx in (-1, 1):
        scene.line(54 + sx * 3, 18, 54 + sx * 7, 14, 3, 2)
    scene.set(52, 23, 0); scene.set(56, 23, 0)                            # eye glints
    scene.line(49, 32, 42, 14, 3, 3)                                      # raised arm
    scene.rect(36, 8, 44, 14, lambda x, y: 0 if y < 10 else 1)            # cleaver
    scene.line(36, 8, 44, 8, 3)
    for y in range(S):
        for x in range(S):
            if inside(x, y): im.p[y][x] = scene.p[y][x]
            elif any(inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): im.p[y][x] = 2
            elif (x * 7 + y * 3) % 23 == 0 or (y % 9 == 0 and x % 5): im.p[y][x] = Img.dv(x, y, 2.6)
    return im.p


def hooks():
    rnd = random.Random(21)
    im = Img(3)
    for y in range(S):                     # fog towards the far end
        for x in range(S):
            d = math.hypot(x - 40, (y - 34) * 1.4) / 45.0
            im.p[y][x] = Img.dv(x, y, 0.1 + d * 1.9)
    for k in range(-5, 6):                 # floor tiles converging
        im.line(40, 34, 40 + k * 14, 79, 3)
    im.line(0, 6, 80, 6, 2, 1); im.line(0, 7, 80, 7, 3, 1)
    for (x, sc, human) in ((10, 1.25, False), (27, 0.8, True), (53, 0.8, False), (70, 1.25, True)):
        top = 7; hook = int(8 * sc); ln = int(46 * sc)
        im.line(x, top, x, top + hook, 3)
        cy = top + hook + ln // 2
        im.ell(x, cy, 7 * sc, ln / 2, lambda xx, yy, r: Img.dv(xx, yy, 2.3 + r) if r < 0.75 else 3)
        for l in (-1, 1):                  # legs tied up, arms hanging down
            im.line(x + l * 2, top + hook, x + l * int(5 * sc), top + hook + int(8 * sc), 3, 2)
        if human:                          # head hanging upside down
            hy = cy + ln // 2 + int(4 * sc)
            im.ell(x, hy, 5 * sc, 5 * sc, lambda xx, yy, r: Img.dv(xx, yy, 1.0 + r * 1.5))
            im.set(x - 2, hy + 1, 3); im.set(x + 2, hy + 1, 3)          # eyes
            im.line(x - 2, hy - 3, x + 2, hy - 3, 3)                       # open mouth (upside down)
            for d in (-1, 0, 1):
                im.line(x + d * 2, hy + int(5 * sc), x + d * 2, min(79, hy + int(5 * sc) + rnd.randint(4, 14)), 3)
        im.ell(x, min(76, cy + ln // 2 + int(20 * sc)), 8 * sc, 2 * sc, 3)  # pool of blood
    return im.p


def dinner():
    im = Img(3)
    for y in range(S):                     # only the candle lights the room
        for x in range(S):
            d = math.hypot(x - 40, y - 44) / 34.0
            if d < 1.3: im.p[y][x] = Img.dv(x, y, 0.5 + d * 2.0)
    im.ell(40, 46, 22, 13, 3)              # him, sitting
    im.ell(40, 25, 10, 10, 3)
    for sx in (-1, 1):
        im.line(40 + sx * 6, 18, 40 + sx * 11, 12, 3, 2)
    im.ell(40, 30, 4, 3, 2); im.set(38, 30, 3); im.set(42, 30, 3)       # snout
    im.set(36, 23, 0); im.set(44, 23, 0)                                  # eyes catching the light
    im.rect(0, 54, 79, 79, lambda x, y: Img.dv(x, y, 1.4 + (y - 54) / 18.0))
    im.line(0, 54, 79, 54, 1)
    im.rect(39, 47, 41, 53, 1); im.ell(40, 44, 1.5, 3, 0)                # candle + flame
    im.ell(40, 63, 15, 5, lambda x, y, r: 0 if r > 0.7 else 1)           # plate
    im.ell(38, 63, 5, 2.5, 2)                                             # a hand on the plate
    for i, fx in enumerate((42, 44, 45, 46)):
        im.line(fx - 1, 62 + (i == 0), fx + 4, 60 + i, 2)
    im.line(33, 63, 30, 66, 3, 2)                                         # cut wrist
    im.set(30, 67, 3); im.set(31, 68, 3)
    im.line(22, 58, 22, 70, 1); im.line(20, 58, 20, 61, 1); im.line(24, 58, 24, 61, 1)   # fork
    im.line(58, 58, 58, 70, 1); im.line(59, 58, 59, 63, 1)                              # knife
    return im.p
