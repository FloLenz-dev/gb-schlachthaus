"""Tiny shape canvas for pixel art: fill ellipses/rects/pixels with a colour char, then auto-outline.
Chars: '.' transparent, '-' light, '+' dark, '#' black."""


class Canvas:
    def __init__(self, w=16, h=16):
        self.w, self.h = w, h
        self.g = [['.'] * w for _ in range(h)]

    def px(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch
        return self

    def ellipse(self, cx, cy, rx, ry, ch, only=None):
        for y in range(self.h):
            for x in range(self.w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    if only is None or self.g[y][x] in only:
                        self.g[y][x] = ch
        return self

    def rect(self, x0, y0, x1, y1, ch, only=None):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < self.w and 0 <= y < self.h and (only is None or self.g[y][x] in only):
                    self.g[y][x] = ch
        return self

    def pixels(self, pts, ch):
        for x, y in pts:
            self.px(x, y, ch)
        return self

    def shade_below(self, y0, ch='+', src='-'):
        """recolour src pixels at rows >= y0 (simple bottom shading)"""
        for y in range(y0, self.h):
            for x in range(self.w):
                if self.g[y][x] == src:
                    self.g[y][x] = ch
        return self

    def outline(self, ch='#'):
        """black outline around every filled region (4-neighbourhood, drawn on transparent pixels)"""
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.g[y][x] != '.':
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < self.w and 0 <= yy < self.h and self.g[yy][xx] not in '.#':
                        add.append((x, y)); break
        for x, y in add:
            self.g[y][x] = ch
        return self

    def text(self):
        return '\n' + '\n'.join(''.join(r) for r in self.g) + '\n'
