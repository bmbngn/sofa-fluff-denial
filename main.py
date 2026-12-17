#!/usr/bin/env python3
"""Sofa Fluff Denial: one 1024x1024 PNG, drawn programmatically (stdlib only).

Design notes (v2, auto-resubmit after v1 scored 0.452, rank 4215/6286):

Why v1 lost: a generic whistling retriever sitting in fluff is exactly what
thousands of neighbours submitted -- the moment does not separate, and at
thumbnail size it reads as "dog + white blobs", not as a joke.

The new moment is a forensic crime scene that tells the denial story in
under two seconds, with one huge saturated subject filling the frame
(top-games presentation rule: large central subject, saturated colour,
readable distinctive moment, not pale-bright alone):

  * The retriever is enormous and central, one paw raised in a solemn oath,
    fluff worn like a wig, side-eyeing the real suspect.
  * The exploded teal sofa behind him is cordoned with yellow caution tape,
    its torn cushion still bursting fluff and springs.
  * Numbered yellow evidence markers (1, 2, 3) stand by the fluff pile, a
    pawprint trail, and the torn cushion -- props that narrate.
  * A small grey cat is fleeing over the armrest with fluff on its paw:
    the dog's whole defence, visible at a glance.
  * A speech bubble delivers the denial verbatim: "I HAVE NEVER SEEN
    THIS SOFA." -- absurd, since he is sitting in its remains.

Rendering: everything is drawn with a tiny supersampling rasterizer written
here (scanline polygons, row-span ellipses, capsules, a hand-coded 5x7
bitmap font) at 2x and box-downsampled to 1024x1024 for clean edges, then
PNG-encoded with zlib/struct. No third-party imports, deterministic output,
small file. Coordinates below are in final 1024-space; the canvas scales.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# Saturated editorial palette: coral wall, teal sofa, golden dog, yellow tape.
INK = (38, 32, 48)
WALL_TOP = (255, 110, 84)
WALL_BOT = (255, 166, 88)
FLOOR = (146, 82, 44)
FLOOR_LINE = (116, 62, 32)
RUG = (196, 52, 96)
RUG_RING = (255, 209, 102)
SOFA = (13, 128, 140)
SOFA_DARK = (9, 92, 104)
SOFA_LIGHT = (24, 158, 170)
CUSHION = (18, 142, 152)
HOLE = (30, 44, 54)
FLUFF = (255, 248, 231)
FLUFF_SHADE = (238, 220, 188)
DOG = (242, 169, 59)
DOG_LIGHT = (250, 196, 96)
DOG_DARK = (201, 122, 36)
CREAM = (255, 238, 205)
NOSE = (52, 36, 44)
TONGUE = (244, 114, 140)
TAPE = (255, 210, 63)
MARKER = (255, 205, 40)
CAT = (108, 104, 142)
CAT_DARK = (82, 78, 114)
WHITE = (255, 255, 255)
RED = (220, 48, 64)


class Canvas:
    """RGB rasterizer: shapes take 1024-space coordinates, drawn at SSx."""

    def __init__(self):
        self.w = SIZE * SS
        self.buf = bytearray(self.w * self.w * 3)

    def _set_span(self, y, x0, x1, color):
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        self.buf[base:base + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._set_span(yy, int(x * SS), int((x + w) * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        if rot == 0.0:
            for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
                dy = (yy / SS - cy) / ry
                if abs(dy) >= 1:
                    continue
                dx = rx * math.sqrt(1 - dy * dy)
                self._set_span(yy, int((cx - dx) * SS), int((cx + dx) * SS), color)
            return
        # Rotated ellipse: inverse-rotate each pixel in the bounding box.
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        ext = math.hypot(rx, ry)
        for yy in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
            py = yy / SS - cy
            run_start = None
            for xx in range(int((cx - ext) * SS), int((cx + ext) * SS) + 1):
                px = xx / SS - cx
                lx = (px * cos_r + py * sin_r) / rx
                ly = (-px * sin_r + py * cos_r) / ry
                inside = lx * lx + ly * ly <= 1.0
                if inside and run_start is None:
                    run_start = xx
                elif not inside and run_start is not None:
                    self._set_span(yy, run_start, xx - 1, color)
                    run_start = None
            if run_start is not None:
                self._set_span(yy, run_start, int((cx + ext) * SS), color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._set_span(yy, int(nodes[i] * SS), int(nodes[i + 1] * SS), color)

    def capsule(self, x1, y1, x2, y2, r, color):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * r, dx / length * r
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.ellipse(x1, y1, r, r, color)
        self.ellipse(x2, y2, r, r, color)

    def polyline(self, pts, r, color):
        for a, b in zip(pts, pts[1:]):
            self.capsule(a[0], a[1], b[0], b[1], r, color)

    def rounded_rect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, color)

    def cloud(self, cx, cy, r, color=FLUFF, shade=FLUFF_SHADE):
        """A fluff puff: shaded base cluster with a bright top cluster."""
        blobs = [(-0.62, 0.18, 0.55), (0.0, 0.30, 0.66), (0.62, 0.18, 0.55),
                 (-0.34, -0.22, 0.52), (0.34, -0.22, 0.52), (0.0, -0.42, 0.48)]
        for ox, oy, s in blobs:
            self.ellipse(cx + ox * r, cy + oy * r + r * 0.10, r * s, r * s * 0.82, shade)
        for ox, oy, s in blobs:
            self.ellipse(cx + ox * r, cy + oy * r, r * s, r * s * 0.82, color)


# Hand-coded 5x7 bitmap font, only the glyphs the picture actually uses.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}


def text(c, cx, y, s, scale, color=INK):
    """Draw centred bitmap text; (cx, y) is the centre-top of the string."""
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + col_i * scale, y + row_i * scale, scale, scale, color)
        x += 6 * scale


def outlined_ellipse(c, cx, cy, rx, ry, color, rot=0.0, outline=6):
    c.ellipse(cx, cy, rx + outline, ry + outline, INK, rot)
    c.ellipse(cx, cy, rx, ry, color, rot)


def evidence_marker(c, cx, cy, number):
    """Yellow forensic tent marker with its number, base at (cx, cy)."""
    c.polygon([(cx - 34, cy), (cx, cy - 58), (cx + 34, cy)], INK)
    c.polygon([(cx - 28, cy - 3), (cx, cy - 51), (cx + 28, cy - 3)], MARKER)
    c.polygon([(cx, cy - 51), (cx + 28, cy - 3), (cx + 8, cy - 3)], (240, 178, 32))
    text(c, cx - 4, cy - 40, number, 3.4, INK)


def draw_room_and_sofa(c):
    # Coral wall gradient, then floorboards.
    for i in range(38):
        t = i / 37
        col = tuple(int(WALL_TOP[k] + (WALL_BOT[k] - WALL_TOP[k]) * t) for k in range(3))
        c.rect(0, i * 20, SIZE, 20, col)
    c.rect(0, 752, SIZE, 14, (255, 232, 200))
    c.rect(0, 766, SIZE, SIZE - 766, FLOOR)
    for x in range(64, SIZE, 128):
        c.capsule(x, 766, x - 46, SIZE, 3, FLOOR_LINE)
    c.capsule(0, 856, SIZE, 856, 3, FLOOR_LINE)
    c.capsule(0, 946, SIZE, 946, 3, FLOOR_LINE)

    # Crooked picture frame: even the wall art did not survive.
    c.polygon([(742, 66), (962, 96), (946, 252), (726, 222)], INK)
    c.polygon([(756, 82), (946, 108), (934, 236), (742, 210)], (255, 243, 214))
    c.ellipse(846, 140, 34, 34, (255, 196, 64))          # sun in the picture
    c.polygon([(748, 208), (824, 140), (884, 208)], (46, 160, 140))
    c.polygon([(828, 208), (892, 152), (932, 208)], (24, 128, 120))

    # Rug under the crime scene.
    c.ellipse(512, 918, 468, 104, INK)
    c.ellipse(512, 914, 460, 100, RUG)
    c.ellipse(512, 914, 392, 78, RUG_RING)
    c.ellipse(512, 914, 368, 70, RUG)

    # The exploded sofa: ink outline, teal body, cushion seams.
    c.rounded_rect(64, 324, 896, 386, 64, INK)
    c.rounded_rect(72, 332, 880, 370, 58, SOFA)
    c.rounded_rect(96, 352, 828, 210, 48, CUSHION)
    for x in (372, 652):
        c.capsule(x, 362, x, 552, 5, SOFA_DARK)
    c.rounded_rect(96, 548, 828, 118, 40, SOFA_LIGHT)
    for x in (372, 652):
        c.capsule(x, 556, x, 656, 5, SOFA_DARK)
    # Armrests.
    for x in (52, 806):
        c.rounded_rect(x - 6, 452, 172, 262, 58, INK)
        c.rounded_rect(x, 458, 160, 250, 52, SOFA_DARK)
        c.ellipse(x + 80, 486, 66, 30, SOFA_LIGHT)

    # Left cushion: torn open, dark hole, springs escaping, fluff bursting.
    c.ellipse(232, 472, 118, 84, HOLE, rot=-0.25)
    c.ellipse(232, 472, 96, 64, (16, 28, 36), rot=-0.25)
    for sx, sy in ((176, 430), (232, 414), (288, 438)):
        zig = [(sx + (14 if i % 2 else -14), sy - i * 13) for i in range(6)]
        c.polyline(zig, 5, (196, 204, 214))
    c.polygon([(150, 520), (238, 548), (206, 606), (128, 566)], SOFA_DARK)  # torn flap
    c.cloud(238, 452, 92)
    c.cloud(150, 540, 62)
    c.cloud(330, 536, 58)
    # Right cushion merely dented, with one incriminating tuft.
    c.cloud(776, 548, 44)

    # Caution tape stretched across the sofa front, behind the suspect.
    c.polygon([(30, 668), (994, 632), (994, 682), (30, 718)], INK)
    c.polygon([(30, 674), (994, 638), (994, 676), (30, 712)], TAPE)
    for i in range(13):
        x = 52 + i * 76
        y = 712 - (x - 30) * 36 / 964
        c.polygon([(x, y), (x + 30, y - 1), (x + 52, y - 38), (x + 22, y - 37)], INK)

    # Fluff drifts and a pawprint trail leading away to the right.
    c.cloud(150, 852, 104)
    c.cloud(862, 866, 92)
    c.cloud(300, 930, 66)
    c.cloud(724, 940, 60)
    for px, py, s in ((612, 884, 15), (676, 908, 15), (740, 884, 15), (802, 910, 15)):
        c.ellipse(px, py, s, s * 0.8, FLUFF_SHADE)
        for ox, oy in ((-16, -14), (0, -20), (16, -14)):
            c.ellipse(px + ox, py + oy, 7, 9, FLUFF_SHADE)
    # Airborne puffs still settling.
    for px, py, r in ((120, 300, 34), (300, 238, 26), (660, 262, 30),
                      (920, 330, 38), (452, 196, 22), (96, 640, 30)):
        c.cloud(px, py, r)


def draw_cat(c):
    """The real suspect, fleeing over the right armrest, fluff on its paw."""
    # Tail up in alarm, body stretched mid-escape, head turned back at us.
    c.polyline([(918, 430), (958, 372), (946, 308)], 17, INK)
    c.polyline([(918, 430), (958, 372), (946, 308)], 11, CAT)
    outlined_ellipse(c, 884, 442, 62, 44, CAT, rot=-0.35, outline=5)
    for lx, ly in ((838, 486), (884, 494), (928, 478)):
        c.capsule(lx, ly - 26, lx - 8, ly + 14, 13, INK)
        c.capsule(lx, ly - 26, lx - 8, ly + 14, 8, CAT)
    c.cloud(822, 500, 26)  # fluff stuck to the fleeing paw
    outlined_ellipse(c, 824, 398, 42, 40, CAT, outline=5)
    c.polygon([(792, 372), (786, 330), (816, 356)], INK)
    c.polygon([(796, 366), (792, 342), (812, 358)], CAT_DARK)
    c.polygon([(836, 358), (852, 322), (862, 362)], INK)
    c.polygon([(842, 356), (852, 334), (858, 358)], CAT_DARK)
    for ex in (808, 838):  # wide guilty eyes
        c.ellipse(ex, 396, 10, 12, WHITE)
        c.ellipse(ex - 3, 398, 5, 7, INK)
    c.ellipse(823, 416, 7, 5, TONGUE)
    c.polyline([(812, 428), (823, 422), (834, 428)], 3, INK)


def draw_dog(c):
    """The enormous, proud, totally innocent retriever."""
    # Tail thumping innocently at his side.
    c.polyline([(676, 856), (792, 884), (856, 842)], 34, INK)
    c.polyline([(676, 856), (792, 884), (856, 842)], 26, DOG)
    c.ellipse(858, 840, 34, 26, CREAM, rot=-0.5)

    # Sitting body, cream chest, haunches spread wide.
    outlined_ellipse(c, 512, 772, 224, 206, DOG)
    outlined_ellipse(c, 330, 856, 96, 108, DOG, rot=0.3)
    outlined_ellipse(c, 694, 856, 96, 108, DOG, rot=-0.3)
    c.ellipse(512, 800, 126, 152, CREAM)
    c.ellipse(512, 742, 96, 104, (255, 246, 224))
    # One front leg planted on the rug, paw forward.
    c.capsule(428, 760, 420, 928, 46, INK)
    c.capsule(428, 760, 420, 928, 39, DOG)
    outlined_ellipse(c, 420, 948, 58, 34, DOG_LIGHT)
    for tx in (392, 420, 448):
        c.capsule(tx, 930, tx, 958, 4, DOG_DARK)
    outlined_ellipse(c, 316, 962, 62, 30, DOG_LIGHT)   # hind paws
    outlined_ellipse(c, 708, 962, 62, 30, DOG_LIGHT)

    # Head: huge, ears flopped, fluff worn as a wig.
    outlined_ellipse(c, 342, 470, 64, 152, DOG_DARK, rot=0.32)
    outlined_ellipse(c, 682, 470, 64, 152, DOG_DARK, rot=-0.32)
    outlined_ellipse(c, 512, 452, 188, 172, DOG)
    c.ellipse(512, 372, 138, 84, DOG_LIGHT)
    c.cloud(512, 282, 98)          # the wig
    c.cloud(664, 330, 40)          # tuft on one ear
    # Muzzle, nose, smug smile, tongue tip.
    c.ellipse(512, 548, 108, 74, CREAM)
    outlined_ellipse(c, 512, 516, 40, 28, NOSE, outline=4)
    c.ellipse(498, 506, 13, 8, (140, 116, 128))
    c.capsule(512, 542, 512, 562, 5, INK)
    smile = [(512 + 62 * math.sin(t), 562 + 26 * math.cos(t) - 8)
             for t in [i / 10 * math.pi for i in range(-10, 11)]]
    c.polyline(smile, 6, INK)
    outlined_ellipse(c, 566, 596, 24, 34, TONGUE, rot=-0.3, outline=4)
    c.capsule(566, 574, 566, 612, 3, (214, 84, 112))
    c.cloud(430, 566, 30)          # fluff stuck to his cheek
    # Side-eye toward the fleeing cat, brows raised in wounded innocence.
    for ex in (442, 582):
        outlined_ellipse(c, ex, 448, 36, 40, WHITE, outline=5)
        c.ellipse(ex + 17, 452, 15, 18, INK)
        c.ellipse(ex + 22, 444, 5, 6, WHITE)
    c.polyline([(402, 392), (442, 376), (482, 390)], 9, DOG_DARK)
    c.polyline([(542, 390), (582, 376), (622, 392)], 9, DOG_DARK)
    # Blush of pure innocence.
    c.ellipse(382, 528, 30, 17, (250, 150, 120))
    c.ellipse(642, 528, 30, 17, (250, 150, 120))

    # The other paw raised in a solemn oath, toe beans to camera. Drawn
    # last, clear of the ear, so the oath reads at thumbnail size.
    c.capsule(636, 738, 786, 548, 48, INK)
    c.capsule(636, 738, 786, 548, 41, DOG)
    outlined_ellipse(c, 802, 500, 58, 70, DOG_LIGHT, rot=0.25)
    c.ellipse(802, 524, 28, 22, TONGUE)
    for bx, by in ((764, 472), (794, 458), (826, 466), (846, 490)):
        c.ellipse(bx, by, 11, 14, TONGUE)


def draw_bubble_and_markers(c):
    # The denial, verbatim, in a big speech bubble.
    c.polygon([(392, 196), (486, 296), (330, 208)], INK)
    c.polygon([(388, 188), (472, 278), (338, 200)], WHITE)
    c.rounded_rect(40, 34, 448, 178, 42, INK)
    c.rounded_rect(48, 42, 432, 162, 36, WHITE)
    text(c, 264, 62, "I HAVE NEVER", 5, INK)
    text(c, 264, 112, "SEEN THIS", 5, INK)
    text(c, 264, 162, "SOFA.", 5, RED)
    # Forensic markers by the pile, the pawprints, and the torn cushion.
    evidence_marker(c, 168, 928, "1")
    evidence_marker(c, 816, 952, "2")
    evidence_marker(c, 252, 734, "3")


def render():
    c = Canvas()
    draw_room_and_sofa(c)
    draw_cat(c)
    draw_dog(c)
    draw_bubble_and_markers(c)
    # Box-downsample SSx -> 1024 for clean anti-aliased edges.
    out = bytearray(SIZE * SIZE * 3)
    w = c.w
    for y in range(SIZE):
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * w + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += c.buf[i]
                    acc[1] += c.buf[i + 1]
                    acc[2] += c.buf[i + 2]
            o = (y * SIZE + x) * 3
            n = SS * SS
            out[o], out[o + 1], out[o + 2] = acc[0] // n, acc[1] // n, acc[2] // n
    return bytes(out)


def encode_png(rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * SIZE * 3:(y + 1) * SIZE * 3]
                   for y in range(SIZE))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main(argv):
    png = encode_png(render())
    assert len(png) <= 1024 * 1024, f"PNG is {len(png)} bytes, cap 1 MiB"
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
