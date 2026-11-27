"""Helpers: ASCII pixel art -> Game Boy 2bpp, PNG preview writer."""
import zlib, struct

# '.' = colour 0 (white / transparent for sprites), '-' = 1, '+' = 2, '#' = 3
CMAP = {'.': 0, '-': 1, '+': 2, '#': 3, ' ': 0}


def parse(art):
    rows = [r for r in art.strip('\n').split('\n')]
    rows = [r.strip() for r in rows if r.strip() != '']
    return [[CMAP[c] for c in r] for r in rows]


def tile_bytes(px, ox=0, oy=0):
    out = []
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            v = px[oy + y][ox + x]
            lo |= (v & 1) << (7 - x)
            hi |= ((v >> 1) & 1) << (7 - x)
        out += [lo, hi]
    return out


def tile8(art):
    px = parse(art)
    assert len(px) == 8 and all(len(r) == 8 for r in px), art
    return tile_bytes(px)


def sprite16(art):
    """16x16 art -> 4 tiles in 8x16 sprite order: TL, BL, TR, BR."""
    px = parse(art)
    assert len(px) == 16 and all(len(r) == 16 for r in px), ("bad sprite", art)
    return tile_bytes(px, 0, 0) + tile_bytes(px, 0, 8) + tile_bytes(px, 8, 0) + tile_bytes(px, 8, 8)


def sprite_grid(art, w, h):
    """w x h (multiples of 16 wide, 16 tall) -> tiles column-major in 8x16 pairs."""
    px = parse(art)
    assert len(px) == h and all(len(r) == w for r in px), "bad grid"
    out = []
    for ty in range(0, h, 16):
        for tx in range(0, w, 8):
            out += tile_bytes(px, tx, ty) + tile_bytes(px, tx, ty + 8)
    return out


def decode_tiles(data):
    """bytes -> list of 8x8 pixel tiles."""
    tiles = []
    for t in range(len(data) // 16):
        px = []
        for y in range(8):
            lo, hi = data[t * 16 + y * 2], data[t * 16 + y * 2 + 1]
            px.append([((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)])
        tiles.append(px)
    return tiles


SHADES = [(224, 248, 208), (136, 192, 112), (52, 104, 86), (8, 24, 32)]


def write_png(path, pix, scale=2):
    h = len(pix); w = len(pix[0])
    raw = bytearray()
    for y in range(h * scale):
        raw.append(0)
        row = pix[y // scale]
        for x in range(w * scale):
            raw += bytes(SHADES[row[x // scale]])
    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w * scale, h * scale, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)


def c_array(name, data, per_line=16):
    s = 'const uint8_t %s[%d] = {\n' % (name, len(data))
    for i in range(0, len(data), per_line):
        s += '  ' + ','.join('0x%02X' % b for b in data[i:i + per_line]) + ',\n'
    return s + '};\n'
