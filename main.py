#!/usr/bin/env python3
"""Wasn't Me: a golden retriever whistling over an exploded sofa.

One original 1024x1024 editorial-cartoon picture, drawn procedurally with
the Python standard library only and written to /output/entry.png (an
optional first argument overrides the path for local testing).

The joke, readable in two seconds:
  * The retriever fills the frame, sitting proudly in the crater of a
    sofa that has split in two, white cushion fluff still erupting
    behind him like a cartoon explosion cloud.
  * Denial is acted, not captioned: head turned away, eyes slid hard
    sideways, brows up, lips puckered in an innocent whistle (two music
    notes), and one front paw raised toward the viewer in a flat
    "stop -- wasn't me" gesture, pink pads out.
  * The evidence convicts him anyway: his other paw is planted squarely
    on a mound of fluff, a trail of white paw prints leads across the
    rug straight to him, fluff sits on his ear and nose, a torn cushion
    scrap hangs from his collar, and two springs have boinged loose.
  * A crooked wall frame shows the sofa as it was yesterday.

Presentation follows the top-games findings: one huge saturated subject
against a contrasting saturated ground (gold dog and white fluff on deep
plum and teal), no pale wash, no near-black field, every shape carrying
a warm ink outline so the moment survives thumbnail size.

Rendering: an RGB buffer at 2x supersampling, scanline polygon fills,
a box downsample to 1024x1024, and a hand-written PNG encoder
(zlib + struct). Deterministic: identical bytes on every run.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2

# Saturated editorial palette: plum wall, teal sofa, gold dog, white fluff.
INK = (62, 32, 24)
WALL = (122, 44, 96)        # deep plum
WALL_RAY = (150, 58, 112)   # sunburst ray
WALL_D = (96, 32, 76)
FLOOR = (214, 112, 62)
RUG = (64, 44, 140)         # indigo rug, fluff prints pop on it
RUG_RING = (255, 176, 66)
TEAL_D = (8, 96, 104)
TEAL = (10, 140, 146)
TEAL_L = (38, 178, 176)
TEAL_XL = (110, 216, 204)
HOLE = (44, 58, 74)
GOLD = (242, 166, 50)
GOLD_L = (252, 198, 96)
GOLD_D = (202, 118, 30)
GOLD_XD = (168, 92, 24)
CREAM_FUR = (255, 234, 186)
FLUFF = (255, 255, 255)
FLUFF_SH = (205, 226, 242)
CORAL = (244, 84, 70)
RED = (216, 40, 52)
PINK = (255, 158, 148)
PINK_D = (232, 106, 110)
NOSE = (74, 40, 34)
YELLOW = (255, 205, 64)


class Canvas:
    """RGB rows at supersampled resolution; coords in 1024-space."""

    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w * ss, h * ss, ss
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        self.rows[y][x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def polygon(self, pts, color):
        s = self.ss
        pts = [(x * s, y * s) for x, y in pts]
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    nodes.append(x1 + (yc - yy1) / (yy2 - yy1) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(math.ceil(nodes[i] - 0.5)),
                           int(math.floor(nodes[i + 1] - 0.5)), color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        cr, sr = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(80):
            a = 2 * math.pi * i / 80
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
        self.polygon(pts, color)

    def blob(self, cx, cy, rx, ry, color, grow=5.0, rot=0.0):
        """Ellipse with an ink outline (draw grown, then inset)."""
        self.ellipse(cx, cy, rx + grow, ry + grow, INK, rot)
        self.ellipse(cx, cy, rx, ry, color, rot)

    def rrect(self, x, y, w, h, r, color, rot=0.0, cx=None, cy=None):
        pts = []
        for ccx, ccy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                             (x + r, y + h - r, 90), (x + r, y + r, 180)):
            for i in range(13):
                a = math.radians(a0 + 90 * i / 12)
                pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
        if rot:
            cx = x + w / 2 if cx is None else cx
            cy = y + h / 2 if cy is None else cy
            cr, sr = math.cos(rot), math.sin(rot)
            pts = [(cx + (px - cx) * cr - (py - cy) * sr,
                    cy + (px - cx) * sr + (py - cy) * cr) for px, py in pts]
        self.polygon(pts, color)

    def box(self, x, y, w, h, r, color, grow=5.0, rot=0.0):
        self.rrect(x - grow, y - grow, w + 2 * grow, h + 2 * grow,
                   r + grow, INK, rot)
        self.rrect(x, y, w, h, r, color, rot)

    def line(self, pts, width, color):
        """Thick polyline: stamp circles along each segment."""
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
            for i in range(steps + 1):
                t = i / steps
                self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                             width / 2, width / 2, color)

    def ink_line(self, pts, width, color):
        self.line(pts, width + 9, INK)
        self.line(pts, width, color)

    def curve(self, p0, p1, p2, p3, n=40):
        out = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            out.append((u**3 * p0[0] + 3 * u * u * t * p1[0]
                        + 3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1]
                        + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        return out

    def shape(self, pts, color, grow=5.0):
        """Polygon with ink outline via centroid scaling (convex-ish)."""
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for px, py in pts:
            d = math.hypot(px - cx, py - cy) or 1.0
            big.append((px + (px - cx) / d * grow,
                        py + (py - cy) / d * grow))
        self.polygon(big, INK)
        self.polygon(pts, color)

    def fluff(self, cx, cy, r, seed=0):
        """A cloud puff: ink-rimmed overlapping lobes, white, blue shade."""
        lobes = []
        for i in range(7):
            a = 2 * math.pi * i / 7 + seed * 0.7
            lobes.append((cx + 0.52 * r * math.cos(a),
                          cy + 0.44 * r * math.sin(a),
                          r * (0.52 + 0.13 * math.sin(seed * 3 + i * 2.1))))
        lobes.append((cx, cy, r * 0.62))
        for lx, ly, lr in lobes:
            self.ellipse(lx, ly, lr + 5, lr * 0.88 + 5, INK)
        for lx, ly, lr in lobes:
            self.ellipse(lx, ly + lr * 0.16, lr, lr * 0.82, FLUFF_SH)
        for lx, ly, lr in lobes:
            self.ellipse(lx, ly - lr * 0.10, lr * 0.94, lr * 0.76, FLUFF)

    def paw_print(self, cx, cy, s, rot, color=FLUFF):
        cr, sr = math.cos(rot), math.sin(rot)

        def place(dx, dy, rx, ry):
            self.ellipse(cx + dx * cr - dy * sr, cy + dx * sr + dy * cr,
                          rx, ry, color, rot)
        place(0, 6 * s, 17 * s, 13 * s)
        for dx, dy in ((-20, -8), (-7, -16), (7, -16), (20, -8)):
            place(dx * s, dy * s, 6.5 * s, 8.5 * s)

    def spring(self, x, y, height, lean):
        """A boinged sofa spring: ink coil with a pale core line."""
        pts = []
        turns = 5
        for i in range(61):
            t = i / 60
            pts.append((x + lean * t + 26 * math.sin(t * turns * 2 * math.pi),
                        y - height * t))
        self.line(pts, 15, INK)
        self.line(pts, 7, (196, 214, 226))

    def downsample(self):
        ss = self.ss
        out = []
        for y in range(H):
            row = bytearray(W * 3)
            src = [self.rows[y * ss + k] for k in range(ss)]
            for x in range(W):
                for ch in range(3):
                    total = 0
                    for k in range(ss):
                        base = (x * ss) * 3 + ch
                        for j in range(ss):
                            total += src[k][base + j * 3]
                    row[x * 3 + ch] = total // (ss * ss)
            out.append(bytes(row))
        return out


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def draw_room(c):
    """Plum sunburst wall, floor, rug, and the 'before' picture frame."""
    c.polygon([(0, 0), (W, 0), (W, H), (0, H)], WALL)
    cx, cy = 512, 440
    for i in range(16):
        if i % 2:
            continue
        a0 = 2 * math.pi * i / 16
        a1 = 2 * math.pi * (i + 1) / 16
        c.polygon([(cx, cy),
                   (cx + 900 * math.cos(a0), cy + 900 * math.sin(a0)),
                   (cx + 900 * math.cos(a1), cy + 900 * math.sin(a1))],
                  WALL_RAY)
    c.polygon([(0, 828), (W, 828), (W, H), (0, H)], FLOOR)
    c.line([(0, 828), (W, 828)], 8, INK)
    for x in range(60, W, 150):
        c.line([(x, 838), (x - 46, H)], 5, (190, 92, 48))
    c.ellipse(512, 938, 486, 112, INK)
    c.ellipse(512, 934, 478, 106, RUG)
    c.ellipse(512, 934, 408, 82, RUG_RING)
    c.ellipse(512, 934, 392, 76, RUG)
    # (The crooked 'before' frame is drawn after the fluff blast so the
    # explosion cloud cannot swallow it; see draw_frame.)


def draw_explosion(c):
    """Fluff volcano behind the dog: the blast cloud fills the top."""
    for cx, cy, r, seed in ((150, 300, 104, 1), (300, 168, 118, 2),
                            (512, 108, 128, 3), (724, 152, 120, 4),
                            (896, 292, 108, 5), (92, 470, 82, 6),
                            (936, 478, 86, 7)):
        c.fluff(cx, cy, r, seed)
    for cx, cy, r in ((210, 92, 34), (828, 70, 30), (64, 640, 40),
                      (962, 648, 42), (402, 58, 26), (640, 52, 24)):
        c.fluff(cx, cy, r, cx % 7)


def draw_frame(c):
    """Crooked wall frame: the intact sofa, yesterday. Tilted by the blast."""
    c.box(40, 44, 188, 144, 10, YELLOW, rot=-0.14)
    c.rrect(57, 61, 154, 110, 6, CREAM_FUR, rot=-0.14)
    # Tiny intact sofa: back, seat, arms -- corners rotated as one piece
    # around the frame centre so the little sofa stays assembled.
    fcx, fcy, ang = 134, 116, -0.14
    ca, sa = math.cos(ang), math.sin(ang)

    def rect(x, y, w, h, color):
        pts = [(fcx + (px - fcx) * ca - (py - fcy) * sa,
                fcy + (px - fcx) * sa + (py - fcy) * ca)
               for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]
        c.shape(pts, color, grow=4)
    rect(92, 94, 88, 38, TEAL_L)    # backrest
    rect(88, 128, 96, 28, TEAL)     # seat
    rect(80, 112, 20, 46, TEAL_D)   # arms
    rect(172, 112, 20, 46, TEAL_D)
    rect(96, 156, 10, 12, INK)      # feet
    rect(164, 156, 10, 12, INK)
    c.line([(64, 168), (128, 146)], 5, INK)  # crack in the glass
    # Torn fabric scraps still flying inside the fluff cloud.
    for scrap in ([(238, 208), (292, 196), (262, 244), (248, 226)],
                  [(884, 176), (930, 196), (892, 226), (884, 204)],
                  [(606, 76), (652, 70), (626, 108), (612, 94)]):
        c.shape(scrap, TEAL, grow=4)


def draw_sofa(c):
    """The sofa, split in two around the crater the dog sits in."""
    # Left half, tipped away from the blast.
    c.box(28, 486, 392, 306, 46, TEAL, rot=-0.09)
    c.box(66, 522, 316, 168, 38, TEAL_L, rot=-0.09)
    c.box(70, 700, 330, 92, 30, TEAL_D, rot=-0.09)
    c.blob(88, 636, 58, 128, TEAL_D, rot=0.10)      # rolled arm
    c.blob(92, 540, 52, 44, TEAL_XL)
    for bx, by in ((150, 580), (250, 566), (340, 556)):
        c.ellipse(bx, by, 10, 10, TEAL_D)           # buttons
    # Right half, tipped the other way, a little higher.
    c.box(606, 466, 392, 316, 46, TEAL, rot=0.10)
    c.box(644, 502, 316, 168, 38, TEAL_L, rot=0.10)
    c.box(628, 688, 330, 92, 30, TEAL_D, rot=0.10)
    c.blob(938, 622, 58, 128, TEAL_D, rot=-0.10)
    c.blob(934, 526, 52, 44, TEAL_XL)
    for bx, by in ((700, 552), (800, 566), (892, 584)):
        c.ellipse(bx, by, 10, 10, TEAL_D)
    # Torn crater between the halves: dark jagged hole, peeled flaps.
    crater = [(372, 640), (430, 596), (486, 636), (540, 592), (596, 640),
              (652, 606), (668, 700), (620, 780), (512, 812), (404, 780),
              (356, 706)]
    c.shape(crater, HOLE, grow=6)
    for flap in ([(372, 640), (430, 596), (446, 676), (388, 700)],
                 [(596, 640), (652, 606), (640, 700), (584, 684)],
                 [(470, 800), (512, 812), (540, 742), (492, 736)]):
        c.shape(flap, TEAL_XL, grow=5)
    c.spring(262, 756, 208, -52)
    c.spring(782, 748, 226, 58)
    for x, y, a in ((196, 512, -0.7), (856, 486, 0.7)):
        for k in range(3):  # boing motion ticks
            c.line([(x + 26 * k * math.cos(a), y + 30 * k),
                    (x + 26 * k * math.cos(a) + 34 * math.sin(a),
                     y + 30 * k - 22)], 7, YELLOW)
    c.fluff(214, 792, 84, 11)
    c.fluff(822, 800, 88, 12)
    c.fluff(512, 842, 96, 13)


def draw_dog_body(c):
    """Haunches, belly, planted paw on the evidence, raised 'stop' paw."""
    tail = c.curve((668, 800), (806, 836), (862, 742), (818, 668))
    c.line(tail, 58, INK)
    c.line(tail, 44, GOLD_D)
    c.line(tail[26:], 30, CREAM_FUR)
    c.blob(322, 788, 152, 136, GOLD, rot=0.24)      # haunches
    c.blob(702, 788, 152, 136, GOLD, rot=-0.24)
    c.blob(512, 676, 212, 246, GOLD)                # torso
    c.blob(512, 716, 132, 182, CREAM_FUR)           # belly
    # Hind paws splayed forward, toes inked.
    for px, rot in ((248, 0.16), (776, -0.16)):
        c.blob(px, 912, 100, 44, GOLD_L, rot=rot)
        for k in (-1, 0, 1):
            c.line([(px + 44 * k, 892), (px + 47 * k, 916)], 6, INK)
    # Viewer-left front leg: planted squarely on a mound of fluff.
    c.fluff(382, 902, 82, 21)
    c.ink_line([(418, 628), (398, 760), (388, 856)], 76, GOLD)
    c.blob(384, 878, 74, 42, GOLD_L)
    for k in (-1, 0, 1):
        c.line([(384 + 38 * k, 860), (384 + 40 * k, 886)], 6, INK)
    c.fluff(318, 930, 44, 22)
    c.fluff(452, 934, 40, 23)
    # Viewer-right front leg raised: flat paw to the viewer, pads out.
    c.ink_line([(618, 606), (752, 668), (832, 548)], 74, GOLD)
    c.blob(856, 452, 82, 98, GOLD_L, rot=0.14)
    for bx, by in ((798, 388), (838, 368), (882, 370), (918, 394)):
        c.blob(bx, by, 20, 25, PINK_D, grow=4, rot=0.14)   # toe beans
    c.blob(858, 484, 40, 33, PINK_D, grow=4, rot=0.14)     # main pad
    c.line([(810, 436), (802, 498)], 6, INK)
    c.line([(906, 436), (914, 498)], 6, INK)


def draw_dog_head(c):
    """The denial face: turned away, eyes slid sideways, whistling."""
    c.blob(336, 402, 74, 170, GOLD_D, rot=0.20)     # floppy ears
    c.blob(690, 398, 74, 164, GOLD_D, rot=-0.22)
    c.ellipse(344, 430, 40, 122, GOLD_XD, rot=0.20)
    c.ellipse(682, 426, 40, 118, GOLD_XD, rot=-0.22)
    c.blob(512, 362, 188, 172, GOLD)                # skull
    c.ellipse(392, 452, 78, 62, GOLD_L, rot=0.3)    # cheeks
    c.ellipse(630, 448, 72, 58, GOLD_L, rot=-0.3)
    # Muzzle shifted toward the look-away side; nose up, proud.
    c.blob(452, 448, 116, 80, CREAM_FUR, rot=-0.06)
    c.blob(404, 408, 48, 35, NOSE, rot=-0.12)
    c.ellipse(388, 396, 15, 9, (255, 214, 196), rot=-0.4)
    c.fluff(404, 372, 26, 31)                       # fluff on the nose
    # Whistling mouth: puckered ring, puffed cheek.
    c.ellipse(520, 486, 44, 34, GOLD_L)
    c.ellipse(494, 490, 24, 24, INK)
    c.ellipse(494, 490, 16, 16, PINK_D)
    c.ellipse(494, 490, 7, 7, NOSE)
    c.line([(452, 478), (472, 488)], 6, INK)
    # Eyes: whites showing, pupils slid hard away from the wreckage.
    for ex, ey, brow_y in ((458, 330, 272), (590, 324, 258)):
        c.blob(ex, ey, 37, 29, FLUFF, grow=5)
        c.ellipse(ex - 16, ey + 3, 15, 18, NOSE)
        c.ellipse(ex - 21, ey - 4, 5, 6, FLUFF)
        lid = c.curve((ex - 38, ey - 12), (ex - 10, ey - 34),
                      (ex + 20, ey - 32), (ex + 38, ey - 10))
        c.line(lid, 9, GOLD_D)                      # smug half-lid
        brow = c.curve((ex - 40, brow_y + 14), (ex - 8, brow_y - 12),
                       (ex + 26, brow_y - 8), (ex + 42, brow_y + 10))
        c.line(brow, 11, GOLD_XD)                   # brows up: who, me?
    c.ellipse(368, 500, 30, 17, PINK, rot=0.2)      # blush
    c.ellipse(648, 494, 28, 16, PINK, rot=-0.2)
    # Collar with tag -- and a torn cushion scrap still hanging from it.
    band = [(400, 524), (512, 550), (626, 520), (630, 550),
            (512, 580), (396, 554)]
    c.shape(band, RED, grow=5)
    c.blob(512, 578, 24, 24, YELLOW, grow=4)
    c.ellipse(512, 578, 9, 9, CORAL)
    scrap = [(600, 532), (644, 520), (664, 584), (632, 560), (618, 596)]
    c.shape(scrap, TEAL_L, grow=5)
    c.fluff(642, 600, 28, 32)
    c.fluff(330, 262, 40, 33)                       # fluff on the ear
    # One guilty sweat drop, flying off despite the calm.
    c.shape([(812, 198), (782, 262), (842, 262)], (96, 196, 244), grow=4)
    c.blob(812, 272, 31, 30, (96, 196, 244), grow=4)
    c.ellipse(800, 276, 8, 13, FLUFF, rot=0.3)


def draw_foreground(c):
    """Whistle notes, paw-print trail, airborne and fallen fluff."""
    for nx, ny, s in ((196, 486, 1.0), (128, 382, 0.78)):
        stem = [(nx + 26 * s, ny - 6 * s), (nx + 30 * s, ny - 86 * s)]
        c.line(stem, 13 * s, INK)
        c.line(stem, 7 * s, YELLOW)
        flag = [(nx + 30 * s, ny - 86 * s), (nx + 74 * s, ny - 66 * s),
                (nx + 34 * s, ny - 40 * s)]
        c.shape(flag, YELLOW, grow=4)
        c.blob(nx, ny, 30 * s, 21 * s, YELLOW, grow=4, rot=-0.35)
    # White paw prints march across the rug and stop at the suspect.
    for px, py, rot in ((128, 972, 0.5), (224, 940, 0.35),
                        (316, 966, 0.2), (884, 968, -0.5),
                        (796, 938, -0.3)):
        c.paw_print(px, py, 1.15, rot)
    c.fluff(108, 884, 58, 41)
    c.fluff(922, 888, 62, 42)
    c.fluff(618, 952, 46, 43)
    # A torn cushion cover on the rug, stuffing spilling out.
    cover = [(842, 842), (946, 820), (972, 892), (880, 918), (830, 886)]
    c.shape(cover, TEAL, grow=5)
    c.fluff(904, 862, 42, 44)
    for cx, cy, r in ((128, 214, 20), (884, 168, 18), (700, 84, 16),
                      (318, 96, 15), (52, 748, 22), (978, 756, 20)):
        c.fluff(cx, cy, r, cx % 5)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    c = Canvas(W, H, SS)
    draw_room(c)
    draw_explosion(c)
    draw_frame(c)
    draw_sofa(c)
    draw_dog_body(c)
    draw_dog_head(c)
    draw_foreground(c)
    size = write_png(out, c.downsample())
    print(f"wrote {out}: {W}x{H} PNG, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
