"""SCHLACHTHAUS asset build: BG tiles (font, room tiles, HUD, pig mask face), sprites, levels.
Writes src/assets.c + src/assets.h and build/preview_*.png. Lints the levels (reachability)."""
import os, sys, random
sys.path.insert(0, os.path.dirname(__file__))
from gbgfx import parse, tile_bytes, tile8, write_png, c_array, CMAP
import font

ROOT = os.path.join(os.path.dirname(__file__), '..')


def fit(art, w, h, fill='.'):
    rows = [r.strip() for r in art.strip('\n').split('\n') if r.strip()]
    rows = [(r + fill * w)[:w] for r in rows][:h]
    while len(rows) < h: rows.append(fill * w)
    return [[CMAP[c] for c in r] for r in rows]

# ---------------------------------------------------------------- BG tiles
bg = []          # list of 16-byte tiles
names = {}


def add(name, px_or_art):
    px = fit(px_or_art, 8, 8, '#') if isinstance(px_or_art, str) else px_or_art
    names[name] = len(bg)
    bg.append(tile_bytes(px))

# font: light glyphs on black. space = tile 0 = darkness
ascii_tile = [0] * 64
for ch in font.CHARS:
    rows = font.F[ch].split()
    art = '\n'.join(['#' + r.replace('0', '#').replace('1', '.') + '##' for r in rows] + ['########'])
    if ch in "'x*": continue
    if ch == ' ':
        add('SPACE', '\n'.join(['########'] * 8))
    else:
        add('F_' + ch, art)
    if 32 <= ord(ch) < 96: ascii_tile[ord(ch) - 32] = len(bg) - 1

WALKABLE = dict(
FLOOR="""
-------+
-------+
-------+
-------+
-------+
-------+
-------+
++++++++""",
FLOOR2="""
-------+
---+---+
-------+
-+--#--+
------++
--+----+
-------+
++++++++""",
BLOOD1="""
-------+
--#----+
-###-#-+
#####--+
-####--+
--##-#-+
---#---+
++++++++""",
BLOOD2="""
-------+
-------+
##-----+
#####--+
--######
------#+
-------+
++++++++""",
DRAIN="""
-------+
-#####-+
-#+#+#-+
-#####-+
-#+#+#-+
-#####-+
--#----+
+##+++++""",
GUTS="""
-------+
--##---+
-#++#--+
-#+#+#-+
--#++#-+
---##-#+
-----#-+
++++++++""",
REMAINS="""
-------+
-#.##--+
#.#++#-+
-##+.##+
#+##.#-+
-#.#+#-+
--#-##-+
++++++++""",
DOOR_OPEN="""
#++++++#
#......#
#......#
#.-..-.#
#......#
#..--..#
#......#
#++++++#""",
)
SOLID = dict(
WALL="""
++++#+++
++++#+++
########
#+++++++
#+++++++
########
++++#+++
++++#+++""",
WALLH="""
++++#+++
+#+#+#++
+#####++
#######+
#+###+++
#+###+++
+++##+++
++++#+++""",
HOOK="""
---#---+
---#---+
--###--+
-#+-+#-+
-#++-#-+
-#+-+#-+
--#+#--+
++###+++""",
CORPSE="""
-------+
-##----+
#..#####
#.#....#
#..#..##
-##.##.#
--#-#-#+
++#+#+++""",
CORPSE_OPEN="""
-------+
-##-#-#+
#..##+##
#.##+#+#
#..#+###
-##.##.#
--#-#-##
++#+#+++""",
LOCKER="""
########
#++++++#
#+####+#
#++++++#
#+####+#
#++++++#
#+++-++#
########""",
DOOR="""
########
#++++++#
#+####+#
#+#--#+#
#+####+#
#++++#+#
#++++++#
########""",
SKULL="""
--....-+
-......+
-.##.##+
-.##.##+
-......+
--.#.#-+
--....-+
++++++++""",
TABLE="""
########
#......#
#..##..#
#.####.#
#..##..#
#......#
########
-#----#-""",
CAGE="""
#-#-#-#-
#-#-#-#-
########
#-#+#-#-
#-#.#-#-
#-#+#-#-
#-#-#-#-
########""",
)
for k, v in WALKABLE.items(): add(k, v)
add('WHITE', '\n'.join(['........'] * 8))
add('DRIP', """
########
########
####.###
#.##.##.
#.#...#.
..#...#.
......#.
........""")
add('HEART', """
########
#..##..#
........
........
#......#
##....##
###..###
########""")
add('HEART2', """
########
########
##.#.###
##...###
###.####
########
########
########""")
add('KEYI', """
########
#..#####
.##.....
.##..#.#
#..##.##
########
########
########""")
add('BARF', """
########
........
........
........
........
........
........
########""")
add('BARE', """
########
........
########
########
########
########
........
########""")
FIRST_SOLID = len(bg)
for k, v in SOLID.items(): add(k, v)

# ---------------------------------------------------------------- pig mask face (80x80)


def face_pixels():
    rnd = random.Random(666)
    S = 80
    img = [[3] * S for _ in range(S)]
    bay = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

    def dith(x, y, v):
        v = max(0.0, min(3.0, v)); b = int(v)
        return min(3, b + (1 if (v - b) * 16 > bay[y % 4][x % 4] + 0.5 else 0))

    def ell(x, y, cx, cy, rx, ry):
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2

    def tri(x, y, a, b, c):
        def s(p, q, r): return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])
        d1, d2, d3 = s((x, y), a, b), s((x, y), b, c), s((x, y), c, a)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
    for y in range(S):
        for x in range(S):
            if tri(x, y, (4, 2), (28, 14), (8, 32)) or tri(x, y, (75, 2), (51, 14), (71, 32)):
                inner = tri(x, y, (8, 7), (24, 15), (10, 27)) or tri(x, y, (71, 7), (55, 15), (69, 27))
                img[y][x] = dith(x, y, 2.3 if inner else 1.1)
            r = ell(x, y, 40, 45, 35, 36)
            if r <= 1:
                img[y][x] = dith(x, y, 0.35 + 1.9 * r ** 2 + (0.5 if y > 66 else 0))
    for (cx, cy) in ((27, 36), (53, 36)):        # hollow eye holes
        for y in range(S):
            for x in range(S):
                e = ell(x, y, cx, cy, 8, 6.5)
                if e <= 1: img[y][x] = 3
                elif e <= 1.6: img[y][x] = max(img[y][x], 2)
    for x in range(17, 36):                       # angry brow lines
        y = 26 + (x - 17) // 4
        img[y][x] = img[y + 1][x] = 3
        img[y][79 - x] = img[y + 1][79 - x] = 3
    img[37][29] = img[37][30] = 0                 # pinpoint pupils (asymmetric)
    img[35][55] = 0
    for y in range(S):                            # snout
        for x in range(S):
            e = ell(x, y, 40, 56, 15, 10)
            if e <= 1: img[y][x] = dith(x, y, 0.9 + 1.2 * e) if e < 0.78 else 3
            for nx in (34, 46):
                if ell(x, y, nx, 56, 3, 5) <= 1: img[y][x] = 3
    for x in range(20, 61):                       # stitched grin
        y = 71 - int(4 * (1 - ((x - 40) / 20.0) ** 2))
        img[y][x] = img[y + 1][x] = 3
        if x % 4 == 0:
            for d in (-2, -1, 2, 3): img[y + d][x] = 3
        if x % 5 == 2 and 26 < x < 56: img[y + 2][x] = 0
    for y in range(4, 22):                        # seam with cross stitches
        img[y][40] = 3
        if y % 4 == 0:
            img[y][38] = img[y][39] = img[y][41] = img[y][42] = 3
    for cx in (22, 25, 28, 31, 50, 54, 57):       # blood running from the eyes
        y0, ln = 41, rnd.randint(8, 34)
        for y in range(y0, min(S, y0 + ln)): img[y][cx] = 3
        img[min(S - 1, y0 + ln)][cx] = 3
        if y0 + ln + 1 < S: img[y0 + ln][cx - 1] = img[y0 + ln][cx + 1] = 3
    for x in range(24, 58, 3):                    # and from the mouth
        ln = rnd.randint(2, 12)
        for y in range(73, min(S, 73 + ln)): img[y][x] = 3
    for _ in range(70):                           # spatter
        x, y = rnd.randint(8, 72), rnd.randint(10, 78)
        if ell(x, y, 40, 45, 35, 36) < 1:
            img[y][x] = 3
            if rnd.random() < 0.4 and x < 79: img[y][x + 1] = 3
    return img


face = face_pixels()
FACE_FIRST = len(bg)
for ty in range(10):
    for tx in range(10):
        bg.append(tile_bytes(face, tx * 8, ty * 8))
write_png(os.path.join(ROOT, 'build', 'preview_face.png'), face, 3)
assert len(bg) <= 200, len(bg)

def head_pixels():
    rnd = random.Random(1313)
    S = 80
    img = [[3] * S for _ in range(S)]
    bay = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

    def dith(x, y, v):
        v = max(0.0, min(3.0, v)); b = int(v)
        return min(3, b + (1 if (v - b) * 16 > bay[y % 4][x % 4] + 0.5 else 0))

    def ell(x, y, cx, cy, rx, ry):
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    for y in range(0, 16):                        # chain
        for x in range(36, 45):
            e = ell(x, y, 40, (y // 5) * 5 + 2, 2.5 if (y // 5) % 2 else 1.2, 2.6)
            if 0.45 < e <= 1: img[y][x] = 1
    for y in range(S):                            # head
        for x in range(S):
            r = ell(x, y, 40, 48, 19, 22)
            if r <= 1: img[y][x] = dith(x, y, 0.45 + 1.7 * r ** 2 + (0.6 if y > 60 else 0))
    for k in range(40):                           # wet stringy hair
        x = rnd.randint(22, 58); y0 = rnd.randint(26, 32); ln = rnd.randint(6, 22)
        for y in range(y0, y0 + ln):
            xx = x + (y - y0) // 7 * (1 if x > 40 else -1)
            if 0 <= xx < S and ell(xx, y, 40, 48, 19, 22) <= 1.05 and (abs(xx - 40) > 12 or y < 34): img[y][xx] = 3
    for (cx, cy) in ((32, 46), (48, 46)):         # rolled-back eyes in dark sockets
        for y in range(S):
            for x in range(S):
                e = ell(x, y, cx, cy, 7, 5)
                if e <= 1: img[y][x] = 2 if e > 0.5 else 0
        for x in range(cx - 2, cx + 3): img[cy - 2][x] = 3
    for y in range(S):                            # screaming mouth
        for x in range(S):
            e = ell(x, y, 40, 61, 6, 8)
            if e <= 1: img[y][x] = 3
            elif e <= 1.5 and img[y][x] < 2: img[y][x] = 2
    for x in (37, 39, 42): img[54][x] = img[55][x] = 0
    for t in range(0, 181, 3):                    # the hook: shaft + curve through the skull
        import math
        a = math.radians(t)
        for rr in (9, 10, 11):
            x = int(round(31 + rr * math.cos(a))); y = int(round(24 + rr * math.sin(a) * 1.25))
            if 0 <= x < S and 0 <= y < S: img[y][x] = 1 if rr == 10 else 3
    for y in range(14, 26):
        for x in (40, 41, 42): img[y][x] = 1 if x == 41 else 3
    for y in range(16, 26):                       # tip coming out of the forehead
        img[y][21] = 1; img[y][20] = img[y][22] = 3
    for x in range(18, 26):                       # blood around the wound
        for y in range(25, 31):
            if rnd.random() < 0.6: img[y][x] = 3
    for cx in (20, 21, 23, 26, 30, 47, 52):       # blood runs down the face
        y0 = 28 if cx < 30 else 52; ln = rnd.randint(10, 30)
        for y in range(y0, min(S, y0 + ln)): img[y][cx] = 3
    for y in range(66, 72):                       # ragged neck stump
        for x in range(26, 55):
            if ell(x, y, 40, 69, 13, 3.5) <= 1: img[y][x] = 3 if rnd.random() < 0.8 else 2
    img[69][40] = img[69][41] = img[70][40] = 0   # spine
    for x in range(28, 54, 2):                    # dripping
        ln = rnd.randint(2, 11)
        for y in range(71, min(S, 71 + ln)): img[y][x] = 3 if x % 4 else 2
    return img


head = head_pixels()
write_png(os.path.join(ROOT, 'build', 'preview_head.png'), head, 3)
head_tiles = []
for ty in range(10):
    for tx in range(10):
        head_tiles += tile_bytes(head, tx * 8, ty * 8)


# ---------------------------------------------------------------- sprites (8x16 mode, base 200)
SPR_BASE = 200
spr = []
sprn = {}


def add8x16(name, art):
    px = fit(art, 8, 16)
    sprn[name] = SPR_BASE + len(spr) // 16
    spr.extend(tile_bytes(px, 0, 0) + tile_bytes(px, 0, 8))


def add16(name, art):
    px = fit(art, 16, 16)
    sprn[name] = SPR_BASE + len(spr) // 16
    spr.extend(tile_bytes(px, 0, 0) + tile_bytes(px, 0, 8) + tile_bytes(px, 8, 0) + tile_bytes(px, 8, 8))

LEGS1 = "..#..#..\n..#..#..\n.##..#..\n.....##.\n"
LEGS2 = "..#..#..\n..#..#..\n..#..##.\n.##.....\n"
P_DOWN = """
..####..
.#++++#.
.#----#.
.#+--+#.
..#--#..
.######.
#-#++#-#
#-#++#-#
#-#++#-#
..####..
..#++#..
"""
P_UP = """
..####..
.#++++#.
.#++++#.
.#++++#.
..#++#..
.######.
#-#++#-#
#-#++#-#
#-#++#-#
..####..
..#++#..
"""
P_SIDE = """
..####..
.#++++#.
.#++---#
.#++-#-#
..#---#.
..####..
..#+#...
..#+-#..
..#++#..
..####..
..#++#..
"""
for nm, a in (('P_DOWN', P_DOWN), ('P_UP', P_UP), ('P_SIDE', P_SIDE)):
    add8x16(nm + '1', a.strip() + '\n' + LEGS1)
    add8x16(nm + '2', a.strip() + '\n' + LEGS2)

B_TOP = """
....########....
...#--------#...
..#-##----##-#..
..#-#.#--#.#-#..
..#-##----##-#..
..#--#++++#--#..
..#--#+##+#--#..
...#--#++#--#...
....##-#-##.....
"""
B_WALK1 = B_TOP.strip() + """
.##############.
#++#--------#++#
#++#-#--#---#++#
#++#--##----#+#.
.##.#--#-#--###.
....###..###.##.
...####..####...
"""
B_WALK2 = B_TOP.strip() + """
.##############.
#++#--------#++#
#++#---#--#-#++#
.#+#-#----#-#++#
.###--#-##--#.#.
....###..###....
....###..####...
"""
B_CHOP = """
............###.
....########-##.
...#--------##..
..#-##----##-##.
..#-#.#--#.#-##.
..#-##----##-#..
..#--#++++#--#..
..#--#+##+#--#..
...#--#++#--#...
.#############..
#++#--------#...
#++#-#--#-#-#...
#+##--##----#...
.##.#--#-#--#...
....###..###....
...####..####...
"""
add16('B_WALK1', B_WALK1)
add16('B_WALK2', B_WALK2)
add16('B_CHOP', B_CHOP)
add8x16('CHUNK', """
..##....
.#++#...
#+-++#..
#++-+#..
.#+++#..
..###...
""")
add8x16("EYES", """
........
........
........
##....##
#......#
""")
assert len(spr) // 16 <= 56

# ---------------------------------------------------------------- levels
CH = {'#': 'WALL', 'H': 'WALLH', '.': 'FLOOR', ':': 'FLOOR2', ',': 'BLOOD1', ';': 'BLOOD2', 'o': 'DRAIN',
      'g': 'GUTS', 'h': 'HOOK', 'c': 'CORPSE', 'C': 'CORPSE', 'L': 'LOCKER', 'D': 'DOOR', 'x': 'SKULL',
      't': 'TABLE', 'k': 'CAGE', 'P': 'FLOOR', 'B': 'FLOOR'}
LEVELS = [
("""
####################
#P..#....,....#....#
#...#.###.###.#.c..#
#.L.#.#C....#.#....#
#...#.#.###.#.###.##
#.....#.#...#......#
###.###.#.#####.##.#
#.......#.......#..#
#.###.#####.###.#.L#
#.#.......#...#.#..#
#.#.#####.###.#.##.#
#...#..B#.....#....#
#.###.#.#####.####.#
#..h#.#......,..#..#
#C..L.#.###.#.....D#
####################
""", [(2, 7, 'LAUF'), (7, 13, 'HILFE')]),
("""
####################
#P.....#.....h.h.h.#
#.h.h..#.c.........#
#......#.h.h.h.h.h.#
#.h.h..#...........#
#......####.####.###
#.h.h.........,....#
#........h.h.h.h.L.#
###.####...........#
#C..#..#.h.h.h.h.h.#
#.L.#..#.........C.#
#...#..###.####.####
#.h....,...#..B....#
#.h.h.h.h..#.h.h.h.#
#C.....L...D......c#
####################
""", [(5, 6, 'ER HOERT')]),
("""
####################
#P..#..t.t...#....c#
#...#........#.tt..#
#.L.#..t.t...#.....#
#...####.#####.##.##
#..,...........#...#
#.###.#.tt.#.#.#.C.#
#.#C..#....#.#.#...#
#.#####.o..#.#.###.#
#.......,..#.#.....#
###.#######.##.###.#
#...#.....g.....#..#
#.x.#.t.t.t.###.#.L#
#.C.#...B.......#..#
#L....o.##.....g#.D#
####################
""", [(1, 9, 'FINGER'), (3, 5, 'NICHT RENNEN')]),
("""
####################
#k.k.k.#P..#.......#
#......#...#.x.x.C.#
#.k.k..#.L.#.......#
#..C...#...###.#####
###.####.......,...#
#.......#.###.###..#
#.x.x.....#.h.h.#..#
#.........#.....#..#
#.x.x.....#.h.h.#..#
#####.#####...,.#..#
#c..#.#.....#####.##
#B......t.t.#..L...#
#.x.#.#.....#.####.#
#.L.#..C....#..x..D#
####################
""", [(9, 5, 'MAMA')]),
("""
####################
#..C#.....#..x....D#
#.#.#.###.#.#####..#
#.#...#...#.....#..#
#.##.##.#####.#.#.L#
#.....#.....#.#.#..#
#####.#.###.#.#.##.#
#L..#.#.#C#...#....#
#...#...#.#####.##.#
#.#.#####.....#..#.#
#.#.....#.###.##.#.#
#.#####.#.#B.......#
#.........#.###.####
#.###.#####........#
#P..L.....,...#.C.C#
####################
""", [(13, 11, 'BLEIB'), (15, 13, 'HIER')]),
]
rnd = random.Random(13)
maps, infos = [], []
for li, (art, texts) in enumerate(LEVELS):
    rows = [r for r in art.strip('\n').split('\n')]
    assert len(rows) == 16 and all(len(r) == 20 for r in rows), (li, [len(r) for r in rows])
    m = []
    P = B = D = None
    keys = 0
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            t = names[CH[c]]
            if c == '.' and rnd.random() < 0.18: t = names['FLOOR2']
            if c == '.' and rnd.random() < 0.05: t = names['BLOOD2']
            if c == 'C': t = 255; keys += 1
            if c == 'P': P = (x, y)
            if c == 'B': B = (x, y)
            if c == 'D': D = (x, y)
            if (x in (0, 19) or y in (0, 15)): assert c in '#H', ('border', li, x, y)
            m.append(t)
    for (tx, ty, s) in texts:
        for i, ch in enumerate(s):
            assert rows[ty][tx + i] in '.,;:', ('text on non-floor', li, tx + i, ty)
            m[ty * 20 + tx + i] = ascii_tile[ord(ch) - 32]
    # lint: everything reachable from P (door/corpse/locker via an adjacent walkable cell)
    def walk(i):
        return m[i] != 255 and m[i] < FIRST_SOLID
    seen = {P[1] * 20 + P[0]}; st = list(seen)
    while st:
        i = st.pop()
        for n in (i - 1, i + 1, i - 20, i + 20):
            if n not in seen and walk(n): seen.add(n); st.append(n)
    assert B[1] * 20 + B[0] in seen, ('butcher unreachable', li)
    for i, t in enumerate(m):
        if t == 255 or t in (names['LOCKER'], names['DOOR'], names['CORPSE']):
            assert any(n in seen for n in (i - 1, i + 1, i - 20, i + 20)), ('unreachable', li, i % 20, i // 20)
    assert keys >= 1 and D
    maps.append(m)
    infos.append([P[0], P[1], B[0], B[1], keys])

# ---------------------------------------------------------------- output
allbg = [b for t in bg for b in t]
c = '#pragma bank 1\n/* generated by tools/make_assets.py - do not edit */\n#include <stdint.h>\n#include "assets.h"\n'
c += c_array('bg_tiles', allbg)
c += c_array('spr_tiles', spr)
c += c_array('head_tiles', head_tiles)
import art_scenes
for nm in ('keyhole', 'hooks', 'dinner'):
    px = getattr(art_scenes, nm)()
    write_png(os.path.join(ROOT, 'build', 'preview_%s.png' % nm), px, 2)
    tl = []
    for ty in range(10):
        for tx in range(10): tl += tile_bytes(px, tx * 8, ty * 8)
    c += c_array('scene_' + nm, tl)
c += 'const uint8_t level_maps[NLEVELS][320] = {\n'
for m in maps: c += '  {' + ','.join(str(v) for v in m) + '},\n'
c += '};\nconst uint8_t level_info[NLEVELS][5] = {' + ','.join('{%s}' % ','.join(map(str, i)) for i in infos) + '};\n'
c += 'const uint8_t ascii_tile[64] = {' + ','.join(map(str, ascii_tile)) + '};\n'
open(os.path.join(ROOT, 'src', 'assets.c'), 'w', encoding='utf-8').write(c)
h = '#ifndef ASSETS_H\n#define ASSETS_H\n#include <stdint.h>\n#define NLEVELS %d\n#define BG_COUNT %d\n' % (len(maps), len(bg))
for k, v in names.items():
    if not k.startswith('F_'): h += '#define T_%s %d\n' % (k, v)
h += '#define T_FIRST_SOLID %d\n#define FACE_FIRST %d\n#define TK_KEY 255\n' % (FIRST_SOLID, FACE_FIRST)
h += '#define SPR_BASE %d\n#define SPR_COUNT %d\n' % (SPR_BASE, len(spr) // 16)
for k, v in sprn.items(): h += '#define S_%s %d\n' % (k, v)
h += 'extern const uint8_t bg_tiles[];\nextern const uint8_t spr_tiles[];\n'
h += 'extern const uint8_t head_tiles[];\n'
h += 'extern const uint8_t scene_keyhole[];\nextern const uint8_t scene_hooks[];\nextern const uint8_t scene_dinner[];\n'
h += 'extern const uint8_t level_maps[NLEVELS][320];\nextern const uint8_t level_info[NLEVELS][5];\n'
h += 'extern const uint8_t ascii_tile[64];\n#endif\n'
open(os.path.join(ROOT, 'src', 'assets.h'), 'w', encoding='utf-8').write(h)
# previews: sprites + one level
sp = []
for t in range(len(spr) // 16):
    pass
print('assets: %d bg tiles, %d sprite tiles, %d levels' % (len(bg), len(spr) // 16, len(maps)))
