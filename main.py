#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Pure-stdlib cartoon renderer (struct + zlib PNG, 2x supersampling).
No words, letters, captions or signage anywhere in the picture:
a proud, dopey guard dog happily holds the cookie jar open while a
sneaky raccoon stuffs the loot into a bulging sack on the counter.
Deterministic, no network, writes /output/entry.png (1024x1024).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor for anti-aliasing
CW, CH = W * SS, H * SS

# ---------------------------------------------------------------- palette
INK      = (43, 32, 48)
WALL     = (250, 214, 160)
WALL_D   = (244, 192, 128)
TILE     = (94, 178, 170)
TILE_D   = (72, 152, 146)
CABINET  = (38, 102, 110)
CABINET_D= (28, 80, 88)
COUNTER  = (255, 240, 214)
COUNTER_D= (222, 190, 150)
FLOOR    = (176, 116, 72)
FLOOR_D  = (150, 94, 56)
RUG      = (198, 70, 80)
RUG_D    = (168, 52, 64)
DOG      = (238, 170, 84)
DOG_D    = (206, 132, 58)
DOG_L    = (255, 224, 168)
EAR      = (146, 84, 44)
NOSE     = (52, 36, 44)
TONGUE   = (244, 114, 140)
COLLAR   = (210, 52, 62)
GOLD     = (250, 196, 64)
RAC      = (138, 146, 162)
RAC_D    = (96, 104, 124)
RAC_L    = (232, 236, 242)
MASK     = (52, 54, 72)
COOKIE   = (206, 140, 74)
COOKIE_D = (160, 100, 48)
CHIP     = (92, 52, 34)
GLASS    = (196, 230, 238)
GLASS_D  = (140, 196, 212)
SACK     = (120, 92, 58)
SACK_D   = (94, 70, 42)
RED      = (222, 70, 70)
WHITE    = (255, 252, 246)
CHEEK    = (248, 150, 130)
MOON     = (255, 238, 170)
NIGHT    = (44, 58, 102)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0); x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self.span(yy, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(y0, y1 + 1):
            t = (yy - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - t * t))
            self.span(yy, int(cx - dx), int(cx + dx), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def oellipse(self, cx, cy, rx, ry, col, ow=5):
        """Ellipse with ink outline."""
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, col)

    def ocircle(self, cx, cy, r, col, ow=5):
        self.oellipse(cx, cy, r, r, col, ow)

    def poly(self, pts, col):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(p)
            for i in range(n):
                x1, y1 = p[i]; x2, y2 = p[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, int(xs[i]), int(xs[i + 1]), col)

    def opoly(self, pts, col, ow=5):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for x, y in pts:
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) or 1
            big.append((x + dx / d * ow, y + dy / d * ow))
        self.poly(big, INK)
        self.poly(pts, col)

    def line(self, p1, p2, width, col):
        x1, y1 = p1; x2, y2 = p2
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col)

    def oline(self, p1, p2, width, col, ow=5):
        self.line(p1, p2, width + ow * 2, INK)
        self.line(p1, p2, width, col)

    def curve(self, pts, width, col):
        """Quadratic/cubic-ish smooth thick curve through control points."""
        if len(pts) == 3:
            (x0, y0), (x1, y1), (x2, y2) = pts
            samples = []
            for i in range(41):
                t = i / 40
                samples.append(((1-t)**2*x0 + 2*(1-t)*t*x1 + t*t*x2,
                                (1-t)**2*y0 + 2*(1-t)*t*y1 + t*t*y2))
        else:
            samples = pts
        for a, b in zip(samples, samples[1:]):
            self.line(a, b, width, col)

    def ocurve(self, pts, width, col, ow=5):
        self.curve(pts, width + ow * 2, INK)
        self.curve(pts, width, col)

    def arc(self, cx, cy, r, a0, a1, width, col):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev, p, width, col)
            prev = p

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def orrect(self, x, y, w, h, r, col, ow=5):
        self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
        self.rrect(x, y, w, h, r, col)


def cookie(c, cx, cy, r, tilt=0.0):
    c.ocircle(cx, cy, r, COOKIE, 4)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1),
                   (-0.45, 0.4), (0.5, 0.35)):
        ca, sa = math.cos(tilt), math.sin(tilt)
        c.circle(cx + (dx * ca - dy * sa) * r, cy + (dx * sa + dy * ca) * r,
                 max(3.5, r * 0.16), CHIP)


def paw_print(c, cx, cy, s, col):
    c.ellipse(cx, cy, 16 * s, 12 * s, col)
    for dx, dy in ((-18, -12), (-6, -18), (7, -18), (18, -11)):
        c.ellipse(cx + dx * s, cy + dy * s, 6 * s, 8 * s, col)


def star(c, cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.opoly(pts, col, 3)


# ------------------------------------------------------------------- scene
def draw(c):
    # ---- kitchen backdrop
    c.rect(0, 0, 1024, 1024, WALL)
    c.rect(0, 0, 1024, 120, WALL_D)
    # window with moon (night-time heist), top right
    c.orrect(742, 44, 238, 238, 18, NIGHT, 7)
    c.circle(908, 118, 40, MOON)
    c.circle(888, 104, 36, NIGHT)
    for sx, sy, sr in ((786, 92, 5), (830, 160, 4), (776, 210, 4),
                       (940, 220, 5), (862, 238, 4)):
        star(c, sx, sy, sr * 2.2, MOON)
    c.line((861, 44), (861, 282), 10, INK)
    c.line((742, 163), (980, 163), 10, INK)
    # hanging pans / shelf top-left
    c.orrect(36, 70, 330, 22, 8, SACK_D, 4)
    for jx, jc in ((86, RED), (160, TILE), (238, GOLD), (314, RAC_L)):
        c.orrect(jx - 26, 22, 52, 50, 10, jc, 4)
        c.rect(jx - 16, 12, 32, 14, SACK_D)
    # tile backsplash band
    c.rect(0, 470, 1024, 150, TILE)
    for tx in range(0, 1024, 86):
        c.line((tx, 470), (tx, 620), 4, TILE_D)
    c.line((0, 545), (1024, 545), 4, TILE_D)
    c.rect(0, 462, 1024, 10, TILE_D)
    # floor + rug
    c.rect(0, 856, 1024, 168, FLOOR)
    for fx in range(-40, 1060, 150):
        c.line((fx, 1024), (fx + 70, 856), 5, FLOOR_D)
    c.ellipse(360, 952, 330, 62, RUG_D)
    c.ellipse(360, 946, 330, 62, RUG)
    c.ellipse(360, 946, 252, 42, RUG_D)
    c.ellipse(360, 946, 240, 38, RUG)

    # ---- counter (right half) + cabinets
    c.rect(452, 648, 572, 300, CABINET)
    for dx in (486, 660, 834):
        c.orrect(dx, 684, 150, 222, 12, CABINET_D, 4)
        c.circle(dx + 75, 712, 9, GOLD)
    c.orrect(428, 606, 610, 52, 14, COUNTER, 6)
    c.rect(428, 640, 610, 10, COUNTER_D)
    # crumbs + a spilled cookie on the counter
    for cx, cy in ((520, 600), (640, 604), (700, 598), (958, 602)):
        c.circle(cx, cy, 5, COOKIE_D)
    cookie(c, 972, 592, 24, 0.6)

    # ---- step stool under the dog
    c.opoly([(150, 900), (430, 900), (462, 952), (118, 952)], SACK, 6)
    c.opoly([(196, 812), (400, 812), (430, 900), (150, 900)], (150, 112, 70), 6)
    c.line((176, 858), (414, 858), 7, SACK_D)

    # ---- DOG tail (wagging, motion arcs)
    c.ocurve([(196, 690), (96, 660), (72, 560)], 44, DOG, 6)
    c.circle(74, 552, 26, DOG_L)
    c.arc(150, 600, 92, math.radians(150), math.radians(215), 7, INK)
    c.arc(150, 600, 124, math.radians(155), math.radians(210), 7, INK)

    # ---- DOG body: big, upright, chest puffed toward the counter
    c.oellipse(300, 640, 158, 196, DOG, 7)          # torso
    c.ellipse(330, 676, 104, 142, DOG_L)            # belly
    # hind legs + feet planted on the stool
    c.ocurve([(238, 770), (226, 826), (238, 856)], 62, DOG, 6)
    c.ocurve([(382, 764), (404, 820), (398, 854)], 62, DOG, 6)
    c.oellipse(252, 864, 52, 24, DOG_L, 5)
    c.oellipse(410, 862, 52, 24, DOG_L, 5)
    for tx in (232, 256, 390, 414):
        c.line((tx, 850), (tx, 868), 5, INK)
    # spots
    c.ellipse(212, 596, 40, 56, DOG_D)
    c.ellipse(392, 742, 30, 40, DOG_D)

    # ---- DOG head: huge, dopey-proud, turned toward the raccoon
    # far ear
    c.ocurve([(252, 252), (176, 300), (188, 452)], 78, EAR, 6)
    c.oellipse(352, 330, 158, 140, DOG, 7)          # skull
    c.ellipse(268, 268, 62, 52, DOG_D)              # head spot
    # near ear flopping forward
    c.ocurve([(452, 238), (528, 300), (500, 436)], 72, EAR, 6)
    c.curve([(470, 280), (506, 340), (488, 420)], 34, (176, 108, 62))
    # guard cap, tilted jauntily
    c.opoly([(252, 238), (300, 168), (428, 156), (486, 224), (420, 252),
             (300, 262)], CABINET, 6)
    c.opoly([(400, 238), (540, 226), (552, 254), (420, 270)], CABINET_D, 5)
    star(c, 368, 206, 26, GOLD)
    # muzzle
    c.oellipse(428, 404, 104, 76, DOG_L, 6)
    c.oellipse(500, 372, 40, 30, NOSE, 4)
    c.ellipse(486, 360, 13, 8, WHITE)
    # huge open grin (tongue drawn later, over the collar)
    c.opoly([(366, 424), (506, 416), (490, 492), (404, 498)], (122, 44, 56), 5)
    c.opoly([(386, 426), (426, 424), (422, 454), (390, 454)], WHITE, 3)
    # proud closed happy eyes (arcs) + raised brows
    c.arc(330, 330, 34, math.radians(195), math.radians(345), 11, INK)
    c.arc(446, 322, 30, math.radians(195), math.radians(345), 11, INK)
    c.arc(330, 288, 40, math.radians(210), math.radians(320), 9, EAR)
    c.arc(448, 282, 36, math.radians(210), math.radians(320), 9, EAR)
    c.ellipse(292, 398, 30, 18, CHEEK)
    c.ellipse(516, 430, 22, 14, CHEEK)
    # collar + guard star badge
    c.ocurve([(268, 452), (368, 512), (472, 462)], 34, COLLAR, 6)
    star(c, 382, 512, 34, GOLD)
    # tongue lolling happily over the collar
    c.oellipse(434, 504, 32, 48, TONGUE, 5)
    c.line((434, 474), (434, 532), 5, (214, 84, 112))

    # ---- DOG front legs: one proudly presenting, one holding jar
    # raised paw waving the raccoon in ("right this way!"), clear of muzzle
    c.ocurve([(404, 560), (522, 478), (584, 356)], 56, DOG, 6)
    c.ocircle(590, 330, 40, DOG_L, 6)
    for fx, fy in ((560, 298), (590, 288), (620, 300)):
        c.ocircle(fx, fy, 15, DOG_L, 4)
    # lower paw steadying the cookie jar from beneath
    c.ocurve([(420, 660), (540, 640), (612, 596)], 56, DOG, 6)

    # ---- COOKIE JAR tilted open between them, lid off in dog's paw
    # lid set down on the counter beside the jar (jar wide open)
    c.oellipse(522, 592, 52, 20, RED, 5)
    c.ocircle(522, 576, 12, GOLD, 4)
    # glass jar body
    c.opoly([(586, 424), (726, 404), (742, 572), (716, 612),
             (612, 612), (578, 560)], GLASS, 6)
    # cookies visible inside
    for cx, cy, r in ((636, 520, 42), (692, 548, 40), (648, 580, 38),
                      (700, 486, 34), (620, 462, 30)):
        cookie(c, cx, cy, r, cx * 0.01)
    c.line((606, 448), (600, 560), 12, WHITE)       # glass shine
    # jar rim
    c.oellipse(656, 414, 74, 24, GLASS_D, 5)
    c.ellipse(656, 414, 58, 15, (110, 70, 44))
    cookie(c, 632, 404, 30, 0.4)
    cookie(c, 686, 398, 28, 1.1)
    # dog paw cupping jar bottom
    c.ocircle(622, 606, 36, DOG_L, 6)
    for fx in (598, 624, 650):
        c.line((fx, 586), (fx, 606), 5, INK)

    # (hand-off is told by the raccoon's raised cookie + bulging sack)

    # ---- RACCOON on the counter, delighted thief
    # big striped tail curling up behind
    c.ocurve([(884, 560), (986, 520), (972, 380)], 76, RAC, 6)
    for tx, ty in ((958, 486), (976, 428), (972, 372)):
        c.line((tx - 34, ty + 16), (tx + 30, ty - 18), 26, MASK)
    c.ocircle(968, 340, 30, RAC_D, 5)
    # body crouched over the loot
    c.oellipse(812, 536, 104, 88, RAC, 7)
    c.ellipse(786, 560, 62, 54, RAC_L)
    # feet on counter
    c.oellipse(748, 618, 40, 18, RAC_D, 5)
    c.oellipse(868, 618, 40, 18, RAC_D, 5)
    # head
    c.opoly([(742, 372), (728, 300), (788, 338)], RAC, 5)   # ear L
    c.opoly([(852, 352), (886, 288), (900, 366)], RAC, 5)   # ear R
    c.poly([(750, 356), (744, 318), (776, 342)], CHEEK)
    c.poly([(862, 346), (882, 308), (888, 352)], CHEEK)
    c.oellipse(812, 410, 96, 82, RAC, 7)
    c.oellipse(800, 448, 64, 48, RAC_L, 4)          # muzzle area
    # bandit mask
    c.opoly([(724, 382), (812, 356), (902, 378), (892, 428),
             (812, 440), (734, 428)], MASK, 4)
    # sly half-lidded eyes glancing at the cookies (left)
    for ex in (772, 848):
        c.oellipse(ex, 400, 21, 17, WHITE, 3)
        c.circle(ex - 8, 404, 8, INK)
        c.circle(ex - 11, 400, 3, WHITE)
        c.line((ex - 22, 388), (ex + 22, 384), 9, MASK)   # heavy lid
    c.arc(772, 368, 26, math.radians(215), math.radians(310), 7, INK)
    c.arc(850, 364, 24, math.radians(230), math.radians(325), 7, INK)
    # nose + smug smirk with fang
    c.oellipse(798, 448, 17, 12, NOSE, 3)
    c.arc(806, 452, 40, math.radians(18), math.radians(128), 8, INK)
    c.opoly([(836, 472), (852, 470), (844, 494)], WHITE, 3)
    for wx, wy, exx, eyy in ((748, 452, 700, 440), (750, 466, 706, 472),
                             (846, 452, 892, 442)):
        c.line((wx, wy), (exx, eyy), 4, INK)
    c.ellipse(742, 472, 20, 12, CHEEK)

    # ---- LOOT SACK bulging on the counter, overflowing
    c.opoly([(862, 470), (956, 470), (992, 560), (972, 624),
             (856, 624), (830, 552)], SACK, 6)
    c.oellipse(909, 472, 58, 22, SACK_D, 5)
    cookie(c, 878, 448, 30, 0.2)
    cookie(c, 934, 444, 28, 1.3)
    # candy + sausage poking out
    c.ocircle(908, 428, 20, RED, 4)
    c.opoly([(888, 428), (862, 414), (866, 442)], RED, 3)
    c.opoly([(928, 428), (954, 414), (950, 442)], RED, 3)
    c.ocurve([(946, 452), (978, 420), (966, 388)], 26, (196, 96, 84), 4)
    # plain patch on the sack (no lettering or stitch marks)
    c.orrect(880, 540, 56, 46, 8, (170, 128, 82), 4)
    c.circle(908, 563, 10, SACK_D)

    # raccoon arms: one grabbing a cookie mid-air, one gripping sack
    c.ocurve([(756, 520), (700, 452), (716, 386)], 42, RAC, 6)
    c.ocircle(720, 374, 26, RAC_D, 5)
    cookie(c, 726, 344, 27, 0.7)
    c.ocurve([(876, 528), (916, 500), (930, 478)], 42, RAC, 6)
    c.ocircle(932, 474, 24, RAC_D, 5)

    # ---- paw-print trail across the floor to the counter
    for px, py, s in ((120, 986, 1.0), (238, 1002, 1.0), (560, 988, 0.9),
                      (668, 1004, 0.9), (790, 986, 0.85)):
        paw_print(c, px, py, s, FLOOR_D)
    # sparkles of pure joy around the dog's head
    for sx, sy in ((168, 190), (560, 150), (120, 330)):
        star(c, sx, sy, 20, GOLD)


def downscale(c):
    """Box-average the supersampled canvas to 1024x1024 RGB bytes."""
    src, out = c.px, bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    c = Canvas()
    draw(c)
    write_png("/output/entry.png", downscale(c))


if __name__ == "__main__":
    main()
