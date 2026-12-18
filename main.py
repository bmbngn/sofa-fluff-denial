#!/usr/bin/env python3
"""IT WAS LIKE THIS. -- a golden retriever sitting proudly in the
exploded remains of a sofa cushion, denying everything.

Design notes (v3, auto-resubmit after v1 0.452 / v2 0.446):
  v2 staged a forensic crime scene (caution tape, evidence markers,
  fleeing cat, speech bubble). It did not move the score: too many
  small props competing with the dog at thumbnail size. This version
  strips the set to ONE huge saturated subject and one joke, per the
  top-games presentation findings (subject fills the frame, saturated
  colour, moment readable in two seconds, near-black only outlines):

  An enormous retriever sits bolt-upright and proud in the middle of
  a sofa torn in two, chin high, eyes slid sideways in innocence, one
  paw raised in a solemn oath -- while cushion fluff explodes around
  him, worn as a wig, stuck to his nose, and piled to his chest. The
  caption delivers the denial: IT WAS LIKE THIS.

Everything is drawn procedurally with a small supersampling rasterizer
(scanline polygons, ellipses, capsules, thick strokes, a hand-coded
bitmap font), downsampled to 1024x1024 and PNG-encoded with
zlib/struct. Standard library only, deterministic, well under 1 MiB.
"""
import math, os, struct, sys, zlib

SS = 2
W = H = 1024

def hx(s):
    return tuple(int(s[i:i+2], 16) for i in (1, 3, 5))

INK    = hx("#2a2140")   # outline (only near-dark in frame)
CORAL  = hx("#ff6b4a")   # saturated wall
CORAL_D= hx("#e8502f")
TEAL   = hx("#0e8a96")   # sofa
TEAL_D = hx("#0a6672")
TEAL_L = hx("#17a8b5")
GOLD   = hx("#f5a83d")   # retriever coat
GOLD_D = hx("#cf7d22")   # ears / shading
GOLD_L = hx("#ffc46b")
CREAM  = hx("#fff1d6")   # muzzle, chest, fluff shadow side
WHITE  = hx("#ffffff")   # cushion fluff
PINK   = hx("#ff9d9d")
NOSE   = hx("#3a2b33")

class Canvas:
    def __init__(self):
        self.w = W * SS
        self.px = bytearray(self.w * self.w * 3)
    def fill(self, c):
        self.px[:] = bytes(c) * (self.w * self.w)
    def span(self, y, x0, x1, c):
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)
    def poly(self, pts, c):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.w - 1, int(max(ys))) + 1):
            nodes = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.span(y, int(math.ceil(a)), int(math.floor(b)), c)
    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry)
        for yy in range(int((cy - R) * SS), int((cy + R) * SS) + 1):
            y = yy / SS - cy
            A = (ca / rx) ** 2 + (sa / ry) ** 2
            B = 2 * y * ca * sa * (1 / rx**2 - 1 / ry**2)
            Cc = (y * sa / rx) ** 2 + (y * ca / ry) ** 2 - 1
            disc = B * B - 4 * A * Cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            x0 = cx + (-B - sq) / (2 * A); x1 = cx + (-B + sq) / (2 * A)
            self.span(yy, int(math.ceil(x0 * SS)), int(math.floor(x1 * SS)), c)
    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)
    def capsule(self, x0, y0, x1, y1, r, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)
    def stroke(self, pts, r, c, close=False):
        seq = pts + [pts[0]] if close else pts
        for a, b in zip(seq, seq[1:]):
            self.capsule(a[0], a[1], b[0], b[1], r, c)
    def arc(self, cx, cy, rx, ry, a0, a1, r, c):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.capsule(prev[0], prev[1], p[0], p[1], r, c)
            prev = p
    def rrect(self, x, y, w, h, r, c):
        self.poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
                   (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], c)
        for cx, cy in [(x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)]:
            self.circle(cx, cy, r, c)
        self.poly([(x + r, y), (x + w - r, y), (x + w - r, y + h), (x + r, y + h)], c)
        self.poly([(x, y + r), (x + w, y + r), (x + w, y + h - r), (x, y + h - r)], c)
    def blob(self, cx, cy, rx, ry, c, wob=0.10, seed=1, rot=0.0):
        pts = []
        for i in range(48):
            a = 2 * math.pi * i / 48
            k = 1 + wob * math.sin(3 * a + seed) + wob * 0.7 * math.sin(6 * a + seed * 2)
            x, y = rx * k * math.cos(a), ry * k * math.sin(a)
            ca, sa = math.cos(rot), math.sin(rot)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        self.poly(pts, c)
        return pts
    def outlined_blob(self, cx, cy, rx, ry, c, ow=7, **kw):
        self.blob(cx, cy, rx + ow, ry + ow, INK, **kw)
        return self.blob(cx, cy, rx, ry, c, **kw)
    def outlined_ellipse(self, cx, cy, rx, ry, c, ow=7, rot=0.0):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
        self.ellipse(cx, cy, rx, ry, c, rot)

FONT = {
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'I': ["01110","00100","00100","00100","00100","00100","01110"],
 'K': ["10001","10010","10100","11000","10100","10010","10001"],
 'L': ["10000","10000","10000","10000","10000","10000","11111"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'W': ["10001","10001","10001","10101","10101","11011","10001"],
 '.': ["00000","00000","00000","00000","00000","00000","00100"],
 ' ': ["00000"] * 7,
}
def text(cv, s, cx, cy, scale, c, shadow=None):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2; y = cy - 3.5 * scale
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    if shadow:
                        cv.rrect(x + gx * scale + scale * 0.35, y + gy * scale + scale * 0.35,
                                 scale, scale, scale * 0.3, shadow)
                    cv.rrect(x + gx * scale, y + gy * scale, scale, scale, scale * 0.3, c)
        x += 6 * scale
    return w

def fluff(cv, cx, cy, r, seed=1):
    """One cloud of cushion stuffing: white lobes, cream underside."""
    cv.blob(cx, cy + r * 0.22, r, r * 0.62, CREAM, wob=0.16, seed=seed)
    for dx, dy, k in [(-0.55, 0.05, 0.55), (0, -0.28, 0.68), (0.55, 0.02, 0.55),
                      (-0.25, -0.12, 0.6), (0.28, -0.14, 0.6)]:
        cv.circle(cx + dx * r, cy + dy * r, r * k, WHITE)
    cv.blob(cx, cy + r * 0.3, r * 0.8, r * 0.4, WHITE, wob=0.14, seed=seed + 3)

def sofa_half(cv, side):
    """One torn half of the teal sofa, tilted away from the dog.
    side=-1 left, +1 right. Back, armrest, seat, ripped inner edge."""
    s = side
    cx = 512 + s * 330
    # backrest
    cv.rrect(cx - 215, 300 + (18 if s < 0 else 0), 430, 330, 70, INK)
    cv.rrect(cx - 206, 309 + (18 if s < 0 else 0), 412, 312, 62, TEAL)
    cv.rrect(cx - 206, 309 + (18 if s < 0 else 0), 412, 90, 62, TEAL_L)
    # back cushion seam + button
    cv.capsule(cx - s * 40, 350 + (18 if s < 0 else 0), cx - s * 40, 590 + (18 if s < 0 else 0), 5, TEAL_D)
    cv.circle(cx + s * 90, 470 + (18 if s < 0 else 0), 13, TEAL_D)
    # armrest on the outer side
    ax = cx + s * 185
    cv.rrect(ax - 78, 470, 156, 300, 60, INK)
    cv.rrect(ax - 69, 479, 138, 282, 52, TEAL_D)
    cv.rrect(ax - 69, 479, 138, 70, 52, TEAL)
    # seat base
    cv.rrect(cx - 225, 640, 450, 190, 45, INK)
    cv.rrect(cx - 216, 649, 432, 172, 38, TEAL)
    cv.rrect(cx - 216, 649, 432, 62, 38, TEAL_L)
    # ripped inner edge: jagged white tear + escaping stuffing
    ex = 512 + s * 128
    jag = [(ex, 330), (ex + s * 34, 400), (ex - s * 6, 470), (ex + s * 38, 545),
           (ex - s * 4, 620), (ex + s * 30, 700), (ex, 790)]
    cv.stroke(jag, 13, WHITE)
    cv.stroke(jag, 5, CREAM)
    fluff(cv, ex + s * 46, 430, 62, seed=11 + s)
    fluff(cv, ex + s * 30, 640, 74, seed=17 + s)

def scene(cv):
    # --- saturated coral wall, simple floor ---
    cv.fill(CORAL)
    for i in range(9):  # soft rays behind the dog
        a0 = math.radians(180 + i * 20); a1 = math.radians(180 + (i + 1) * 20)
        if i % 2 == 0:
            cv.poly([(512, 560),
                     (512 + 950 * math.cos(a0), 560 + 950 * math.sin(a0)),
                     (512 + 950 * math.cos(a1), 560 + 950 * math.sin(a1))], CORAL_D)
    cv.poly([(0, 1024), (0, 830), (1024, 830), (1024, 1024)], hx("#f2b879"))
    cv.poly([(0, 830), (1024, 830), (1024, 846), (0, 846)], hx("#d98e4a"))
    # crooked picture frame, one quiet storytelling cue
    cv.poly([(72, 92), (268, 66), (292, 238), (96, 264)], INK)
    cv.poly([(88, 104), (254, 82), (276, 226), (110, 248)], CREAM)
    cv.ellipse(182, 150, 42, 42, GOLD)
    cv.poly([(104, 240), (170, 168), (224, 240)], TEAL)
    cv.poly([(180, 240), (238, 182), (272, 234)], TEAL_D)

    # --- sofa torn in two behind him ---
    sofa_half(cv, -1)
    sofa_half(cv, +1)
    # escaped spring bouncing out of the right seat
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((838 + 46 * math.sin(t * math.pi * 7), 660 - 150 * t))
    cv.stroke(pts, 7, INK)
    cv.stroke(pts, 3.5, hx("#c7d2e0"))

    # --- THE DOG: enormous, bolt-upright, proud ---
    # tail thumping behind, innocent wag
    cv.capsule(700, 830, 880, 760, 44, INK)
    cv.capsule(700, 830, 880, 760, 35, GOLD)
    cv.blob(892, 752, 52, 40, CREAM, wob=0.18, seed=5, rot=-0.4)
    # sitting haunches
    cv.outlined_ellipse(340, 800, 150, 130, GOLD, ow=8, rot=0.35)
    cv.outlined_ellipse(684, 800, 150, 130, GOLD, ow=8, rot=-0.35)
    # torso
    cv.outlined_blob(512, 720, 205, 215, GOLD, ow=8, wob=0.03, seed=2)
    cv.blob(512, 760, 128, 165, CREAM, wob=0.05, seed=4)   # chest
    # front leg planted proudly in the fluff (left)
    cv.capsule(420, 760, 405, 905, 46, INK)
    cv.capsule(420, 760, 405, 905, 37, GOLD_L)
    cv.outlined_ellipse(400, 918, 66, 34, GOLD_L, ow=7)
    for tx in (368, 400, 432):
        cv.capsule(tx, 900, tx, 928, 5, INK)
    # (raised oath paw is drawn after the head so it stays visible)

    # ears: long floppy retriever ears framing the face
    cv.outlined_blob(300, 470, 88, 185, GOLD_D, ow=8, wob=0.06, seed=6, rot=0.16)
    cv.outlined_blob(724, 470, 88, 185, GOLD_D, ow=8, wob=0.06, seed=9, rot=-0.16)
    cv.blob(306, 500, 52, 130, GOLD, wob=0.06, seed=6, rot=0.16)
    cv.blob(718, 500, 52, 130, GOLD, wob=0.06, seed=9, rot=-0.16)

    # head: huge, chin high
    cv.outlined_blob(512, 425, 232, 205, GOLD, ow=8, wob=0.025, seed=3)
    cv.blob(512, 330, 170, 105, GOLD_L, wob=0.04, seed=8)   # forehead light
    # muzzle
    cv.outlined_ellipse(512, 540, 138, 98, CREAM, ow=7)
    cv.outlined_ellipse(512, 492, 56, 40, NOSE, ow=6)
    cv.ellipse(492, 478, 18, 11, WHITE)
    cv.capsule(512, 528, 512, 568, 6, INK)
    # smug little closed smile, utterly unbothered
    cv.arc(478, 562, 36, 26, math.radians(25), math.radians(150), 7, INK)
    cv.arc(546, 562, 36, 26, math.radians(30), math.radians(155), 7, INK)
    # eyes slid sideways in innocence, brows raised
    for ex in (425, 600):
        cv.ellipse(ex, 420, 44, 50, WHITE)
        cv.circle(ex - 20, 412, 23, INK)                    # pupils hard left
        cv.circle(ex - 28, 402, 8, WHITE)
        cv.arc(ex, 372, 52, 30, math.radians(195), math.radians(330), 9, GOLD_D)
    # rosy cheek + fluff stuck to nose and chin (the evidence)
    cv.ellipse(372, 520, 34, 22, PINK)
    cv.ellipse(652, 520, 34, 22, PINK)
    fluff(cv, 566, 478, 34, seed=29)
    fluff(cv, 452, 622, 46, seed=31)
    # fluff wig worn like a powdered judge
    fluff(cv, 400, 238, 92, seed=37)
    fluff(cv, 545, 205, 105, seed=41)
    fluff(cv, 665, 252, 80, seed=43)

    # raised oath paw (right), solemn as a witness, clear of the ear
    cv.capsule(640, 750, 815, 575, 48, INK)
    cv.capsule(640, 750, 815, 575, 39, GOLD_L)
    cv.outlined_ellipse(838, 535, 70, 84, GOLD_L, ow=8, rot=0.22)
    cv.ellipse(838, 560, 33, 30, PINK)                      # main pad
    for dx, dy in [(-40, -40), (-13, -56), (16, -56), (41, -38)]:
        cv.ellipse(838 + dx, 535 + dy, 15, 19, PINK, rot=dx / 90)
    fluff(cv, 790, 462, 38, seed=23)                        # fluff on the oath paw

    # --- fluff explosion: airborne + piled to his chest ---
    for x, y, r, sd in [(120, 360, 58, 51), (905, 300, 64, 53), (95, 560, 70, 57),
                        (935, 540, 66, 59), (205, 180, 46, 61), (845, 140, 50, 67)]:
        fluff(cv, x, y, r, seed=sd)
    for x, y, r, sd in [(150, 905, 120, 71), (330, 935, 130, 73), (545, 945, 140, 79),
                        (760, 930, 130, 83), (925, 900, 115, 89), (255, 865, 95, 97),
                        (680, 870, 100, 101)]:
        fluff(cv, x, y, r, seed=sd)
    # torn cushion shell in front, stuffing bursting out
    cv.outlined_blob(512, 905, 150, 62, TEAL, ow=7, wob=0.05, seed=12)
    cv.blob(512, 888, 118, 42, TEAL_D, wob=0.05, seed=12)
    fluff(cv, 512, 862, 88, seed=103)
    # two ripped cushion halves flanking him, zigzag tears facing in
    for s, cx in [(-1, 128), (1, 896)]:
        cv.rrect(cx - 105, 745, 210, 150, 42, INK)
        cv.rrect(cx - 97, 753, 194, 134, 36, TEAL)
        cv.rrect(cx - 97, 753, 194, 48, 36, TEAL_L)
        ex = cx - s * 97
        jag = [(ex, 760), (ex + s * 30, 800), (ex, 838), (ex + s * 30, 876), (ex, 888)]
        cv.stroke(jag, 12, WHITE)
        fluff(cv, ex + s * 38, 822, 52, seed=107 + s)
    for x, y, r in [(180, 700, 10), (855, 690, 11), (130, 760, 8), (905, 780, 9),
                    (300, 120, 8), (740, 90, 9)]:
        cv.circle(x, y, r, WHITE)

    # --- caption banner: the denial ---
    cv.poly([(0, 1024), (0, 958), (1024, 958), (1024, 1024)], INK)
    cv.poly([(0, 958), (1024, 958), (1024, 966), (0, 966)], hx("#ffd23f"))
    text(cv, "IT WAS LIKE THIS.", 512, 994, 5.0, WHITE, shadow=CORAL_D)

def write_png(cv, path):
    n = W
    raw = bytearray()
    px = cv.px; w2 = cv.w
    for y in range(n):
        raw.append(0)
        row0 = (2 * y) * w2 * 3; row1 = (2 * y + 1) * w2 * 3
        for x in range(n):
            i0 = row0 + 6 * x; i1 = row1 + 6 * x
            for ch in range(3):
                raw.append((px[i0+ch] + px[i0+3+ch] + px[i1+ch] + px[i1+3+ch] + 2) // 4)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    cv = Canvas()
    scene(cv)
    size = write_png(cv, out)
    print(f"wrote {out}: {W}x{W}, {size} bytes")

if __name__ == "__main__":
    main()
