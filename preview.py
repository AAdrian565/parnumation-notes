"""Render Parnumation text to a PNG on Linux, macOS, Windows or a cloud sandbox. Python 3.8+, no packages needed.

  python3 -I preview.py --out notes.png 'j3j 5 j56 6 . . |' ['second line' ...]
  python3 -I preview.py --out notes.png --in lines.txt      (UTF-8, one line of Parnumation text per line; - = stdin)
Options: --size 100 (font size in px)   --font "/path/to/Parnumation 3.ttf"   --light (black on white)

The font is not part of this skill. It is looked for in: --font, $PARNUMATION_FONT, this folder, the current
folder, then the usual font folders of the system. It reads the outlines itself because Pillow crashes on this font.
"""
import argparse, os, re, struct, sys, zlib

# ---------------------------------------------------------------- find the font
def find_font(given=None):
    for p in (given, os.environ.get('PARNUMATION_FONT')):
        if p:
            if os.path.isfile(p): return p
            raise SystemExit(f'font file not found: {p}')
    def match(f): return re.sub(r'[^a-z0-9.]', '', f.lower()) == 'parnumation3.ttf'
    for d in (os.path.dirname(os.path.abspath(__file__)), os.getcwd()):
        for f in sorted(os.listdir(d)):
            if match(f): return os.path.join(d, f)
    home = os.path.expanduser('~'); env = os.environ.get
    dirs = [os.path.join(home, '.local', 'share', 'fonts'), os.path.join(home, '.fonts'),
            '/usr/local/share/fonts', '/usr/share/fonts', os.path.join(home, 'Library', 'Fonts'), '/Library/Fonts']
    if env('LOCALAPPDATA'): dirs.insert(0, os.path.join(env('LOCALAPPDATA'), 'Microsoft', 'Windows', 'Fonts'))
    if env('WINDIR'): dirs.append(os.path.join(env('WINDIR'), 'Fonts'))
    for root in dirs:
        for d, _, fs in os.walk(root):
            for f in fs:
                if match(f): return os.path.join(d, f)
    raise SystemExit('Parnumation 3.ttf not found: install it, put it beside preview.py, '
                     'or give --font / PARNUMATION_FONT')

# ---------------------------------------------------------------- read the TrueType file
class Font:
    def __init__(self, path):
        with open(path, 'rb') as fh: b = self.b = fh.read()
        self.t = {}
        for i in range(self.u('>H', 4)):
            tag, _, off, _ = struct.unpack_from('>4sIII', b, 12 + 16 * i); self.t[tag.decode('latin-1')] = off
        if 'glyf' not in self.t: raise SystemExit(f'{path}: not a TrueType font')
        self.upm = self.u('>H', self.t['head'] + 18)
        self.long_loca = self.u('>h', self.t['head'] + 50)
        self.n_hm = self.u('>H', self.t['hhea'] + 34)
        self.ascent = self.u('>h', self.t['hhea'] + 4)            # where preview.ps1 (Windows) puts the baseline too
        self.cmap = self._cmap(); self._cache = {}

    def u(self, fmt, off): return struct.unpack_from(fmt, self.b, off)[0]

    def _cmap(self):
        base = self.t['cmap']; sub = None
        for i in range(self.u('>H', base + 2)):
            pid, _, off = struct.unpack_from('>HHI', self.b, base + 4 + 8 * i)
            if pid in (0, 3) and self.u('>H', base + off) == 4: sub = base + off
        if sub is None: raise SystemExit('the font has no Unicode character map')
        n = self.u('>H', sub + 6) // 2; out = {}
        ends, starts = sub + 14, sub + 16 + 2 * n; deltas, ranges = starts + 2 * n, starts + 4 * n
        for s in range(n):
            a, z = self.u('>H', starts + 2 * s), self.u('>H', ends + 2 * s)
            delta, ro = self.u('>H', deltas + 2 * s), self.u('>H', ranges + 2 * s)
            for c in range(a, z + 1):
                if c == 0xFFFF: continue
                g = c if ro == 0 else self.u('>H', ranges + 2 * s + ro + 2 * (c - a))
                if g or ro == 0: g = (g + delta) & 0xFFFF
                if g: out[c] = g
        return out

    def advance(self, g): return self.u('>H', self.t['hmtx'] + 4 * min(g, self.n_hm - 1))

    def outline(self, g):
        """Contours of a glyph as lists of (x, y, on-curve) in font units."""
        if g not in self._cache: self._cache[g] = self._outline(g)
        return self._cache[g]

    def _outline(self, g, level=0):
        lo = self.t['loca']
        a, z = ((self.u('>I', lo + 4 * g), self.u('>I', lo + 4 * g + 4)) if self.long_loca
                else (2 * self.u('>H', lo + 2 * g), 2 * self.u('>H', lo + 2 * g + 2)))
        if a == z or level > 8: return []
        b = self.b; p = self.t['glyf'] + a; nc = self.u('>h', p); p += 10
        if nc < 0: return self._composite(p, level)
        ends = struct.unpack_from(f'>{nc}H', b, p); p += 2 * nc
        p += 2 + self.u('>H', p)                                 # skip the hinting instructions
        n = ends[-1] + 1 if ends else 0; flags = []
        while len(flags) < n:
            f = b[p]; p += 1; flags.append(f)
            if f & 8: flags += [f] * b[p]; p += 1
        axes = []
        for short, same in ((2, 16), (4, 32)):
            v = 0; vals = []
            for f in flags[:n]:
                if f & short: v += b[p] if f & same else -b[p]; p += 1
                elif not f & same: v += self.u('>h', p); p += 2
                vals.append(v)
            axes.append(vals)
        pts = [(x, y, f & 1) for x, y, f in zip(axes[0], axes[1], flags)]
        out = []; s = 0
        for e in ends: out.append(pts[s:e + 1]); s = e + 1
        return out

    def _composite(self, p, level):
        out = []
        while True:
            fl, g = struct.unpack_from('>HH', self.b, p); p += 4
            dx, dy = struct.unpack_from('>hh' if fl & 1 else '>bb', self.b, p); p += 4 if fl & 1 else 2
            if not fl & 2: dx = dy = 0                           # placed by matching points: rare, not supported
            m = [1.0, 0.0, 0.0, 1.0]; k = 1 if fl & 8 else 2 if fl & 0x40 else 4 if fl & 0x80 else 0
            if k:
                v = [x / 16384 for x in struct.unpack_from(f'>{k}h', self.b, p)]; p += 2 * k
                m = [v[0], 0, 0, v[-1]] if k < 4 else v
            for c in self._outline(g, level + 1):
                out.append([(x * m[0] + y * m[2] + dx, x * m[1] + y * m[3] + dy, on) for x, y, on in c])
            if not fl & 0x20: return out

# ---------------------------------------------------------------- draw
def flatten(contour, steps=8):
    """A TrueType contour (quadratic curves) -> polygon points."""
    if len(contour) < 2: return []
    pts = []                                                     # add the implied on-curve points
    for i, (x, y, on) in enumerate(contour):
        px, py, pon = contour[i - 1]
        if not on and not pon: pts.append(((x + px) / 2, (y + py) / 2, 1))
        pts.append((x, y, on))
    k = next(i for i, q in enumerate(pts) if q[2]); pts = pts[k:] + pts[:k + 1]
    out = [pts[0][:2]]; i = 1
    while i < len(pts):
        x, y, on = pts[i]
        if on: out.append((x, y)); i += 1; continue
        (x0, y0), (x2, y2, _) = out[-1], pts[i + 1]
        for s in range(1, steps + 1):
            t = s / steps; q = 1 - t
            out.append((q * q * x0 + 2 * q * t * x + t * t * x2, q * q * y0 + 2 * q * t * y + t * t * y2))
        i += 2
    return out

SUB = 4                                                          # sample rows per pixel row
def fill(img, w, h, polys):
    """Fill polygons (non-zero winding, anti-aliased) in white on a grey image."""
    rows = {}
    for poly in polys:
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if y0 == y1: continue
            d = 1
            if y0 > y1: x0, y0, x1, y1, d = x1, y1, x0, y0, -1
            r = max(0, int(-(-(y0 * SUB - .5) // 1)))
            while (r + .5) / SUB < y1 and r < h * SUB:
                rows.setdefault(r, []).append((x0 + ((r + .5) / SUB - y0) * (x1 - x0) / (y1 - y0), d)); r += 1
    cover = {}
    for r, xs in rows.items():
        xs.sort(); wind = 0; line = r // SUB * w
        for x, d in xs:
            if wind == 0: start = x
            wind += d
            if wind == 0:
                a, z = max(0.0, start), min(float(w), x)
                for px in range(int(a), min(w, int(z) + 1)):
                    c = min(z, px + 1) - max(a, px)
                    if c > 0: cover[line + px] = cover.get(line + px, 0) + c / SUB
    for i, c in cover.items(): img[i] = max(img[i], min(255, round(255 * c)))

def render(lines, font, size=100):
    """Lines of Parnumation text -> (width, height, grey pixels, characters the font lacks)."""
    k = size / font.upm; row_h = int(size * 1.9); missing = set(); widths = []
    for t in lines:
        widths.append(sum(font.advance(font.cmap[ord(c)]) for c in t if ord(c) in font.cmap) * k)
    w = max(200, int(max(widths)) + 80); h = row_h * len(lines) + 20 + int(size * .3); img = bytearray(w * h)
    for n, t in enumerate(lines):
        x = 40.0; base = 10 + n * row_h + size * 0.2 + font.ascent * k
        for c in t:
            g = font.cmap.get(ord(c))
            if g is None: missing.add(c); continue
            polys = [[(x + px * k, base - py * k) for px, py in flatten(ct)] for ct in font.outline(g)]
            fill(img, w, h, [p for p in polys if p]); x += font.advance(g) * k
    return w, h, img, missing

def write_png(path, w, h, img):
    def chunk(tag, d): return struct.pack('>I', len(d)) + tag + d + struct.pack('>I', zlib.crc32(tag + d))
    raw = b''.join(b'\0' + bytes(img[y * w:(y + 1) * w]) for y in range(h))
    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0))
                 + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('text', nargs='*'); ap.add_argument('--in', dest='infile'); ap.add_argument('--out', required=True)
    ap.add_argument('--size', type=int, default=100); ap.add_argument('--font')
    ap.add_argument('--light', action='store_true', help='black on white (default: white on black)')
    a = ap.parse_args(); lines = list(a.text)
    if a.infile:
        if a.infile == '-': data = sys.stdin.buffer.read()
        else:
            with open(a.infile, 'rb') as fh: data = fh.read()
        lines += data.decode('utf-8-sig').splitlines()
    lines = [t for t in lines if t.strip()]
    if not lines: ap.error('give one or more lines of text, or --in FILE')
    if a.size < 8: ap.error('--size must be 8 or more')
    w, h, img, missing = render(lines, Font(find_font(a.font)), a.size)
    if a.light: img = bytes(255 - v for v in img)
    write_png(a.out, w, h, img)
    if missing: print('not in the font, left out: ' + ' '.join(ascii(c) for c in sorted(missing)), file=sys.stderr)
    print(f'wrote {a.out} ({w}x{h}, {len(lines)} line(s))')

if __name__ == '__main__': main()
