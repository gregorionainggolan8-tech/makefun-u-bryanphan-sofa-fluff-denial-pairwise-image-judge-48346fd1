#!/usr/bin/env python3
"""Sofa Fluff Denial — a golden retriever, innocent, amid the evidence.

Pure-stdlib procedural cartoon. Drawn at 2x with scanline fills, box
downscaled for antialiasing, written as a 1024x1024 PNG.
Deterministic: no randomness, no clock, no network.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = W * SS


def C(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


INK     = C('#40260f')
WALL_T  = C('#fde8c4')
WALL_B  = C('#f6c98f')
FLOOR   = C('#b06a35')
FLOOR_D = C('#8d5227')
RUG     = C('#c2432f')
RUG_D   = C('#9c3222')
SOFA    = C('#177e7a')
SOFA_L  = C('#239b94')
SOFA_D  = C('#0e5c59')
SOFA_XD = C('#093f3d')
FLUFF   = C('#ffffff')
FLUFF_S = C('#d9e4ee')
FLUFF_D = C('#b9c9da')
GOLD    = C('#e9a33b')
GOLD_L  = C('#f7c15c')
GOLD_XL = C('#ffdf9e')
GOLD_D  = C('#c67c22')
EAR     = C('#b96f1e')
CREAM   = C('#fff0d2')
NOSE    = C('#33231a')
PINK    = C('#f29a83')
RED     = C('#d93a2b')
HALO    = C('#ffd94d')


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= CW:
            return
        x0 = max(0, x0); x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        x0, x1 = int(x * SS), int((x + w) * SS) - 1
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x0, x1, col)

    def vgrad(self, y0, y1, top, bot):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, y1 - y0)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self._span(yy, 0, CW - 1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)

    def polygon(self, pts, col):
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, col)

    def capsule(self, x1, y1, x2, y2, r, col):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * r, dx / ln * r
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.ellipse(x1, y1, r, r, col)
        self.ellipse(x2, y2, r, r, col)

    def curve(self, pts, r, col):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col)

    # --- outlined variants (bold cartoon ink) ---
    def ell_o(self, cx, cy, rx, ry, col, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, col)

    def rrect_o(self, x, y, w, h, r, col, ow=7):
        self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
        self.rrect(x, y, w, h, r, col)

    def poly_o(self, pts, col, ow=6):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for x, y in pts:
            dx, dy = x - cx, y - cy
            ln = math.hypot(dx, dy) or 1.0
            big.append((x + dx / ln * ow, y + dy / ln * ow))
        self.polygon(big, INK)
        self.polygon(pts, col)

    def cap_o(self, x1, y1, x2, y2, r, col, ow=6):
        self.capsule(x1, y1, x2, y2, r + ow, INK)
        self.capsule(x1, y1, x2, y2, r, col)

    def curve_o(self, pts, r, col, ow=5):
        self.curve(pts, r + ow, INK)
        self.curve(pts, r, col)


def bez(p0, p1, p2, p3, steps=26):
    out = []
    for i in range(steps):
        t = i / steps
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def blob(segs):
    pts = []
    for s in segs:
        pts.extend(bez(*s))
    return pts


def cloud(cv, cx, cy, s, outline=True):
    """A puff of cushion fluff: overlapping circles, shadowed underside."""
    puffs = [(-0.62, 0.10, 0.42), (-0.30, -0.22, 0.50), (0.08, -0.34, 0.56),
             (0.44, -0.16, 0.48), (0.70, 0.12, 0.38), (0.30, 0.18, 0.46),
             (-0.12, 0.20, 0.48)]
    if outline:
        for dx, dy, r in puffs:
            cv.ellipse(cx + dx * s, cy + dy * s + 5, r * s + 5, r * s * 0.82 + 5, INK)
    for dx, dy, r in puffs:
        cv.ellipse(cx + dx * s, cy + dy * s + 7, r * s, r * s * 0.82, FLUFF_S)
    for dx, dy, r in puffs:
        cv.ellipse(cx + dx * s, cy + dy * s - 4, r * s * 0.94, r * s * 0.76, FLUFF)
    # little inner curls so it reads as stuffing, not smoke
    cv.curve(bez((cx - 0.34 * s, cy + 0.02 * s), (cx - 0.16 * s, cy - 0.16 * s),
                 (cx + 0.02 * s, cy + 0.10 * s), (cx + 0.20 * s, cy - 0.02 * s)), 3.2, FLUFF_D)
    cv.curve(bez((cx + 0.18 * s, cy + 0.20 * s), (cx + 0.34 * s, cy + 0.06 * s),
                 (cx + 0.46 * s, cy + 0.24 * s), (cx + 0.60 * s, cy + 0.14 * s)), 3.0, FLUFF_D)


def burst(cv, cx, cy, r, col, spikes=11, inner=0.55, phase=0.0):
    pts = []
    for i in range(spikes * 2):
        a = phase + math.pi * i / spikes
        rad = r if i % 2 == 0 else r * inner
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a) * 0.82))
    cv.polygon(pts, col)
    return pts


def draw(cv):
    # ---------- room ----------
    cv.vgrad(0, 745, WALL_T, WALL_B)
    cv.rect(0, 745, 1024, 279, FLOOR)
    for i, y in enumerate(range(782, 1024, 44)):
        cv.rect(0, y, 1024, 5, FLOOR_D)
    for x in (140, 420, 700, 930):
        cv.rect(x, 745, 5, 279, FLOOR_D)
    cv.rect(0, 738, 1024, 9, INK)
    # crooked picture frame, knocked askew by the explosion
    frame = [(96, 84), (268, 58), (288, 196), (116, 222)]
    cv.poly_o(frame, C('#fff7e6'), 9)
    cv.polygon([(124, 104), (246, 84), (260, 182), (138, 200)], C('#a8d8e8'))
    cv.ellipse(196, 128, 30, 30, HALO)
    cv.polygon([(132, 198), (196, 138), (252, 180), (256, 196)], C('#5da85f'))
    # small wall clock, also crooked, right side
    cv.ell_o(856, 140, 62, 62, C('#fff7e6'), 8)
    cv.capsule(856, 140, 856, 102, 6, INK)
    cv.capsule(856, 140, 886, 156, 6, INK)
    cv.ellipse(856, 140, 9, 9, RED)
    # rug
    cv.ellipse(512, 912, 470, 108, INK)
    cv.ellipse(512, 908, 462, 102, RUG)
    cv.ellipse(512, 908, 392, 78, RUG_D)
    cv.ellipse(512, 908, 330, 60, RUG)

    # ---------- sofa (the victim) ----------
    # back
    cv.rrect_o(86, 292, 852, 356, 64, SOFA, 9)
    cv.rrect(112, 318, 800, 120, 48, SOFA_L)
    # back cushion seams
    for x in (368, 656):
        cv.capsule(x, 322, x, 600, 6, SOFA_D)
    # buttons
    for x in (228, 512, 796):
        for y in (392, 500):
            cv.ellipse(x, y, 11, 11, SOFA_XD)
    # seat cushions
    cv.rrect_o(128, 592, 356, 118, 34, SOFA_L, 8)
    cv.rrect_o(540, 592, 356, 118, 34, SOFA_L, 8)
    # base + legs
    cv.rrect_o(104, 690, 816, 74, 24, SOFA_D, 8)
    for x in (150, 842):
        cv.rrect_o(x, 756, 34, 52, 8, C('#6e3f1d'), 6)
    # arms
    cv.rrect_o(52, 452, 128, 292, 52, SOFA, 9)
    cv.rrect_o(844, 452, 128, 292, 52, SOFA, 9)
    cv.ellipse(116, 486, 52, 34, SOFA_L)
    cv.ellipse(908, 486, 52, 34, SOFA_L)

    # torn-open cushion holes with fabric flaps (left + right of the dog)
    for cx, cy, r, ph in ((262, 512, 118, 0.3), (764, 500, 104, 1.1)):
        burst(cv, cx, cy, r + 14, INK, spikes=10, inner=0.62, phase=ph)
        burst(cv, cx, cy, r, C('#fdf6e3'), spikes=10, inner=0.62, phase=ph)
        # ripped fabric flaps folded outward
        cv.poly_o([(cx - r * 0.9, cy - 30), (cx - r * 0.25, cy - 6),
                   (cx - r * 1.15, cy + 58)], SOFA_XD, 5)
        cv.poly_o([(cx + r * 0.85, cy - 44), (cx + r * 0.2, cy - 10),
                   (cx + r * 1.1, cy + 40)], SOFA_D, 5)
        cv.poly_o([(cx - 20, cy + r * 0.62), (cx + 44, cy + r * 0.5),
                   (cx + 6, cy + r * 1.05)], SOFA_XD, 5)
    # stuffing spilling from the holes
    cloud(cv, 262, 512, 92)
    cloud(cv, 764, 500, 82)
    cloud(cv, 168, 620, 84)
    cloud(cv, 862, 612, 80)

    # airborne fluff from the explosion
    for cx, cy, s in ((150, 300, 56), (330, 218, 44), (700, 206, 48),
                      (888, 300, 58), (96, 470, 40), (936, 452, 42),
                      (452, 150, 34), (596, 132, 30)):
        cloud(cv, cx, cy, s)
    # loose bits
    for x, y, r in ((238, 372, 16), (800, 366, 18), (392, 268, 13),
                    (648, 262, 14), (120, 660, 15), (916, 676, 16)):
        cv.ell_o(x, y, r, r * 0.8, FLUFF, 4)

    # ---------- the dog (front and centre, blameless) ----------
    # tail sweeping out to the right, tip in the fluff
    tail = blob([((668, 800), (806, 820), (884, 748), (872, 664)),
                 ((872, 664), (864, 604), (800, 612), (756, 676)),
                 ((756, 676), (706, 748), (668, 772), (668, 800))])
    cv.poly_o(tail, GOLD_D, 7)
    cv.curve(bez((716, 776), (800, 772), (848, 716), (838, 656)), 7, GOLD_L)

    # seated body: wide haunches, proud upright chest
    body = blob([((512, 486), (648, 486), (726, 606), (722, 758)),
                 ((722, 758), (720, 884), (636, 928), (512, 928)),
                 ((512, 928), (388, 928), (304, 884), (302, 758)),
                 ((302, 758), (298, 606), (376, 486), (512, 486))])
    cv.poly_o(body, GOLD, 8)
    # haunch shading + hind paws splayed at the base
    cv.ellipse(368, 812, 76, 104, GOLD_D)
    cv.ellipse(656, 812, 76, 104, GOLD_D)
    cv.ell_o(330, 918, 82, 40, GOLD_L, 7)
    cv.ell_o(694, 918, 82, 40, GOLD_L, 7)
    for x in (300, 340, 664, 704):
        cv.capsule(x, 898, x, 928, 4, INK)
    # cream chest bib with a zigzag fur edge
    chest = [(512, 540), (596, 600), (612, 720), (576, 700), (592, 800),
             (548, 776), (540, 872), (512, 820), (484, 872), (476, 776),
             (432, 800), (448, 700), (412, 720), (428, 600)]
    cv.polygon(chest, CREAM)
    # front legs: left planted straight, right paw resting ON the fluff pile
    cv.cap_o(448, 700, 440, 896, 42, GOLD_L, 7)
    cv.ell_o(438, 908, 58, 34, GOLD_XL, 7)
    for x in (416, 448):
        cv.capsule(x, 890, x, 920, 4, INK)
    cv.cap_o(584, 700, 648, 852, 42, GOLD_L, 7)

    # collar
    cv.curve(bez((404, 540), (470, 596), (556, 596), (622, 540)), 17, INK)
    cv.curve(bez((404, 540), (470, 596), (556, 596), (622, 540)), 11, RED)
    cv.ell_o(512, 600, 24, 24, HALO, 5)
    cv.ellipse(512, 600, 10, 10, C('#e8a81c'))

    # floppy ears behind the head
    ear_l = blob([((392, 268), (306, 292), (282, 430), (316, 540)),
                  ((316, 540), (340, 612), (414, 606), (430, 520)),
                  ((430, 520), (446, 420), (448, 300), (392, 268))])
    ear_r = blob([((632, 268), (718, 292), (742, 430), (708, 540)),
                  ((708, 540), (684, 612), (610, 606), (594, 520)),
                  ((594, 520), (578, 420), (576, 300), (632, 268))])
    cv.poly_o(ear_l, EAR, 8)
    cv.poly_o(ear_r, EAR, 8)
    cv.curve(bez((356, 330), (330, 430), (344, 520), (382, 566)), 8, GOLD_D)
    cv.curve(bez((668, 330), (694, 430), (680, 520), (642, 566)), 8, GOLD_D)

    # head, chin up
    cv.ell_o(512, 382, 186, 168, GOLD_L, 8)
    cv.ellipse(512, 300, 150, 92, GOLD_XL)          # forehead light
    # muzzle
    cv.ell_o(512, 462, 122, 88, CREAM, 7)
    cv.ellipse(512, 430, 84, 52, C('#fff8ea'))
    # nose, held high
    nose = blob([((512, 396), (556, 396), (572, 420), (556, 448)),
                 ((556, 448), (540, 468), (484, 468), (468, 448)),
                 ((468, 448), (452, 420), (468, 396), (512, 396))])
    cv.poly_o(nose, NOSE, 5)
    cv.ellipse(490, 416, 17, 10, C('#7a5c48'))
    # smug little mouth, off to one side: "wasn't me"
    cv.capsule(512, 466, 512, 488, 5, INK)
    cv.curve(bez((512, 488), (484, 500), (458, 498), (444, 488)), 5.5, INK)
    cv.curve(bez((512, 488), (540, 510), (578, 504), (590, 480)), 5.5, INK)
    # blush of innocence
    cv.ellipse(372, 470, 34, 20, PINK)
    cv.ellipse(652, 470, 34, 20, PINK)

    # eyes: big, glossy, glancing sideways away from the wreckage
    for cx in (424, 600):
        cv.ell_o(cx, 368, 34, 40, C('#ffffff'), 6)
        cv.ellipse(cx - 16, 360, 18, 24, C('#3a2410'))   # pupil shifted left
        cv.ellipse(cx - 19, 350, 7, 9, C('#ffffff'))
        cv.ellipse(cx - 6, 376, 4, 5, C('#ffffff'))
        # heavy innocent eyelid line over the top
        cv.curve(bez((cx - 38, 352), (cx - 12, 322), (cx + 22, 322), (cx + 38, 350)), 7, INK)
    # raised brows: who, me?
    cv.curve(bez((382, 300), (420, 276), (462, 278), (486, 298)), 9, GOLD_D)
    cv.curve(bez((538, 298), (562, 278), (604, 276), (642, 300)), 9, GOLD_D)

    # halo of innocence, tilted, above the fluff crown
    halo_pts = []
    for i in range(41):
        a = 2 * math.pi * i / 40
        x = 512 + 96 * math.cos(a)
        y = 176 + 26 * math.sin(a) - 14 * math.cos(a)
        halo_pts.append((x, y))
    cv.curve(halo_pts, 13, INK)
    cv.curve(halo_pts, 8, HALO)

    # ---------- evidence on the dog ----------
    cloud(cv, 512, 224, 74)          # fluff crown on the head
    cloud(cv, 330, 560, 52)          # stuck to the left ear
    cloud(cv, 700, 330, 44)          # stuck to the right ear
    cv.ell_o(560, 428, 22, 17, FLUFF, 4)   # bit on the nose
    cloud(cv, 452, 640, 46)          # on the chest

    # ---------- fluff sea at the base ----------
    cloud(cv, 180, 900, 120)
    cloud(cv, 856, 896, 124)
    cloud(cv, 512, 956, 130)
    cloud(cv, 300, 838, 72)
    cloud(cv, 724, 838, 72)
    # the pile the right paw rests on, drawn last so the paw sits in it
    cloud(cv, 664, 890, 88)
    cv.ell_o(656, 864, 56, 36, GOLD_XL, 7)
    for x in (632, 664):
        cv.capsule(x, 846, x, 878, 4, INK)
    cloud(cv, 596, 922, 52)
    # stray bits across the rug
    for x, y, r in ((128, 806, 20), (906, 800, 22), (398, 962, 18),
                    (640, 970, 16), (238, 968, 15), (812, 962, 17)):
        cv.ell_o(x, y, r, r * 0.78, FLUFF, 4)
    # sparkle of pride
    for cx, cy, r in ((286, 176, 20), (742, 168, 24), (820, 420, 16), (204, 424, 16)):
        burst(cv, cx, cy, r, HALO, spikes=4, inner=0.30)


def write_png(cv, path):
    raw = bytearray()
    px = cv.px
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            for k in range(3):
                raw.append((px[i0 + k] + px[i0 + 3 + k] +
                            px[i1 + k] + px[i1 + 3 + k] + 2) // 4)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


def main():
    cv = Canvas()
    draw(cv)
    out = '/output/entry.png'
    try:
        os.makedirs('/output', exist_ok=True)
        write_png(cv, out)
    except OSError:
        os.makedirs('output', exist_ok=True)
        write_png(cv, os.path.join('output', 'entry.png'))


if __name__ == '__main__':
    main()
