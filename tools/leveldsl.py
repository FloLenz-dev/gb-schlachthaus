"""Tiny level-building DSL. Coordinates: x = column, y = row (0 = top)."""


class Lv:
    def __init__(self, w, h=18, fill=' '):
        self.w, self.h = w, h
        self.g = [[fill] * w for _ in range(h)]

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch
        return self

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, ch)
        return self

    def ground(self, x0, x1, top, surf='G', body='D'):
        """Solid ground from row `top` down to the bottom."""
        self.rect(x0, top, x1, top, surf)
        self.rect(x0, top + 1, x1, self.h - 1, body)
        return self

    def text(self, x, y, s):
        for i, ch in enumerate(s):
            if ch != '_':           # '_' = leave unchanged
                self.put(x + i, y, ch)
        return self

    def plat(self, x, y, n, ch='='):
        return self.rect(x, y, x + n - 1, y, ch)

    def gems(self, x, y, n, step=1):
        for i in range(n):
            self.put(x + i * step, y, 'o')
        return self

    def arc(self, x, y, n=5):
        """Gem arc (for jump guidance)."""
        for i in range(n):
            d = abs(i - n // 2)
            self.put(x + i, y - (n // 2 - d), 'o')
        return self

    def col(self, x, y0, y1, ch):
        return self.rect(x, y0, x, y1, ch)

    def hill_cells(self, x, base, hgt, top=2):
        for i in range(hgt):
            y = base - i
            l = x + i; r = x + 2 * hgt + top - 1 - i
            for cx in range(l, r + 1):
                yield cx, y

    def hill_fits(self, x, base, hgt, top=2):
        """a hill is only drawn if its whole area is empty sky: a tile with transparent pixels inside
        a hill (flower, gem, enemy, platform...) would show a sky-coloured box"""
        free = all(0 <= cx < self.w and 0 <= y < self.h and self.g[y][cx] in ' b'
                   for cx, y in self.hill_cells(x, base, hgt, top))
        # and it must stand on flat ground over its whole width (no overhang, not on top of a wall)
        return free and all(self.surface(cx) == base + 1 for cx in range(x, x + 2 * hgt + top))

    def hill(self, x, base, hgt, top=2):
        """Light background hill (only drawn over empty sky)."""
        for i in range(hgt):
            y = base - i
            l = x + i; r = x + 2 * hgt + top - 1 - i
            for cx in range(l, r + 1):
                ch = '/' if cx == l else '\\' if cx == r else ('n' if i == hgt - 1 else 'H')
                if 0 <= cx < self.w and 0 <= y < self.h and self.g[y][cx] in ' b':
                    self.g[y][cx] = ch
        return self

    def backdrop(self, every=13, seed=1):
        """Scatter hills along the ground line (call after terrain is built)."""
        solid = set('GgDSBKRCAOVäöüXπστυχ')
        x = 2; k = seed
        while x < self.w - 4:
            k = (k * 1103515245 + 12345) & 0x7fffffff
            hgt = 2 + (k >> 8) % 3
            col = [self.g[y][x + hgt] for y in range(self.h)]
            gy = None
            for y in range(self.h - 1, -1, -1):      # top of the bottom-most solid run
                if col[y] in solid: gy = y
                elif gy is not None: break
            span = range(x, min(self.w, x + 2 * hgt + 4))
            trunk = any(self.g[y][cx] == 't' for cx in span for y in range(self.h))
            top = 1 + (k >> 4) % 3
            if gy is not None and gy > 4 and not trunk:
                for dx in (0, 2, -2, 4, -4, 6):         # nudge sideways until the area is free
                    hx = x + dx
                    if hx >= 0 and self.surface_at(hx + hgt) == gy and self.hill_fits(hx, gy - 1, hgt, top):
                        self.hill(hx, gy - 1, hgt, top); break
            x += every + (k >> 12) % 7
        return self

    # ---------- decorations: only ever drawn into empty sky cells ----------
    def surface(self, x):
        """row of the top of the bottom-most solid run in column x (None = pit)"""
        solid = set('GgDSBKRCAOVäöüXπστυχ'); gy = None
        for y in range(self.h - 1, -1, -1):
            if self.g[y][x] in solid: gy = y
            elif gy is not None: break
        return gy

    def deco(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h and self.g[y][x] == ' ':
            self.g[y][x] = ch
        return self

    def fence(self, x0, x1):
        for x in range(x0, x1 + 1):
            gy = self.surface(x)
            if gy: self.deco(x, gy - 1, 'z')
        return self

    def sprinkle(self, chars, every=5, seed=3, x0=0, x1=None):
        """single decoration tiles standing on the ground"""
        k = seed; x = x0 + 1
        while x < (x1 or self.w - 1):
            k = (k * 1103515245 + 12345) & 0x7fffffff
            gy = self.surface(x)
            if gy: self.deco(x, gy - 1, chars[(k >> 9) % len(chars)])
            x += every + (k >> 13) % every
        return self

    def sun(self, x, y):
        return self.deco(x, y, 'q').deco(x + 1, y, 'u').deco(x, y + 1, 'x').deco(x + 1, y + 1, 'y')

    def canopy(self, rows=2, seed=5):
        """leaf ceiling with hanging vines"""
        for x in range(self.w):
            for y in range(rows): self.deco(x, y, 'm')
            self.deco(x, rows, 'j')
        k = seed; x = 2
        while x < self.w:
            k = (k * 1103515245 + 12345) & 0x7fffffff
            n = 1 + (k >> 10) % 4; y = rows + 1
            for i in range(n):
                if self.g[y + i][x] != ' ': break
                self.g[y + i][x] = 'a' if i == n - 1 else 'i'
            x += 3 + (k >> 14) % 5
        return self

    def far_trunks(self, top, every=11, seed=7):
        k = seed; x = 4
        while x < self.w:
            k = (k * 1103515245 + 12345) & 0x7fffffff
            for y in range(top, self.h):
                if self.g[y][x] == ' ': self.g[y][x] = ':'
            x += every + (k >> 12) % 6
        return self

    def drips(self, every=3, seed=9):
        """slime drips hanging under platforms / ledges"""
        k = seed
        for y in range(self.h - 1):
            for x in range(self.w):
                if self.g[y][x] in '=G' and self.g[y + 1][x] == ' ':
                    k = (k * 1103515245 + 12345) & 0x7fffffff
                    if (k >> 11) % every == 0: self.g[y + 1][x] = '!'
        return self

    def surface_at(self, x):
        return self.surface(x) if 0 <= x < self.w else None

    def stamp(self, x, y, rows):
        """multi-tile decoration, top-left at x,y ('.' = leave cell alone); all or nothing"""
        cells = [(x + dx, y + dy) for dy, r in enumerate(rows) for dx, ch in enumerate(r) if ch != '.']
        if not all(0 <= cx < self.w and 0 <= cy < self.h and self.g[cy][cx] == ' ' for cx, cy in cells):
            return self
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch != '.': self.deco(x + dx, y + dy, ch)
        return self

    def on_ground(self, x, rows):
        """stamp a decoration so that its bottom row stands on the ground at column x"""
        gy = self.surface(x)
        return self.stamp(x, gy - len(rows), rows) if gy else self

    def sunflowers(self, xs):
        for x in xs: self.on_ground(x, ['Y', 'I'])
        return self

    def windmill(self, x):
        return self.on_ground(x, ['56', '78', '90'])

    def sign(self, x):
        return self.on_ground(x, ['J'])

    def house(self, x, y):
        """tree house standing on the platform row y"""
        return self.stamp(x, y - 2, ['[]', '{}'])

    def moon(self, x, y):
        return self.stamp(x, y, ['<>', '()'])

    def stars(self, every=7, seed=4, rows=(1, 6)):
        k = seed; x = 2
        while x < self.w:
            k = (k * 1103515245 + 12345) & 0x7fffffff
            self.deco(x, rows[0] + (k >> 10) % (rows[1] - rows[0]), '*')
            x += every // 2 + (k >> 14) % every
        return self

    def wolfrock(self, x):
        return self.on_ground(x, ['&$?', ';"\'', '@+-'])

    def ceiling(self, x0, x1, bottom, body='ä', under='ü'):
        """cave ceiling: solid rock from the top down to row `bottom` (jagged underside)"""
        self.rect(x0, 0, x1, bottom - 1, body)
        return self.rect(x0, bottom, x1, bottom, under)

    def stalactites(self, every=4, seed=13):
        """hang stalactites under the cave ceiling"""
        k = seed
        for x in range(self.w):
            for y in range(self.h - 1):
                if self.g[y][x] in 'üυ' and self.g[y + 1][x] == ' ':
                    k = (k * 1103515245 + 12345) & 0x7fffffff
                    if (k >> 11) % every == 0: self.g[y + 1][x] = 'λ'
        return self

    def bigcrystal(self, x):
        return self.on_ground(x, ['αβ', 'γδ'])

    def ledge(self, x0, x1, y):
        """rock ledge: walkable top row and a jagged underside (stalactites can hang below)"""
        self.rect(x0, y, x1, y, 'ö')
        return self.rect(x0, y + 1, x1, y + 1, 'ü')

    def farwall(self, x0, x1, top, seed=3):
        """far gorge wall behind everything (fills empty cells below a jagged top line)"""
        k = seed
        for x in range(x0, x1 + 1):
            k = (k * 1103515245 + 12345) & 0x7fffffff
            for y in range(top + (k >> 12) % 3, self.h):
                if self.g[y][x] == ' ': self.g[y][x] = 'θ'
        return self

    def scaffold(self, x, y, n):
        """wooden scaffold: walkable beam (one-way) on two posts down to the ground"""
        self.plat(x, y, n, 'π')
        for px in (x, x + n - 1):
            yy = y + 1
            while yy < self.h and self.g[yy][px] in ' ι':
                self.g[yy][px] = 'ι'; yy += 1
        return self

    def supports(self, x0, x1, every=9):
        """mine supports: a crossbeam under the ceiling on two posts, a lantern hanging between"""
        for x in range(x0, x1 - 3, every):
            cy = None
            for y in range(self.h):
                if self.g[y][x] in 'äü' and y + 1 < self.h and self.g[y + 1][x] == ' ': cy = y; break
            gy = self.surface(x)
            if cy is None or gy is None or gy - cy < 6: continue
            cells = [(x + d, cy + 1) for d in range(4)] + [(px, yy) for px in (x, x + 3) for yy in range(cy + 2, gy)]
            if not all(self.g[yy][xx] == ' ' and self.surface(xx) == gy for xx, yy in cells): continue
            for xx, yy in cells: self.g[yy][xx] = 'π' if yy == cy + 1 else 'ι'
            self.deco(x + 1, cy + 2, 'ξ')
        return self

    def rails(self, x0, x1):
        for x in range(x0, x1 + 1):
            gy = self.surface(x)
            if gy: self.deco(x, gy - 1, 'ρ')
        return self

    def crop_top(self, n):
        """Remove the top n rows (lets a level be designed in a taller frame)."""
        self.g = self.g[n:]; self.h -= n
        return self

    def map(self):
        return '\n'.join(''.join(r) for r in self.g)
