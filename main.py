#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A tiny courtroom convenes on the middle shelf: the milk judge, a carrot
prosecutor, an egg jury, and a cake defendant with a slice missing and
crumbs on its face. Pure standard library; writes /output/entry.png
(or ./entry.png when /output is not available, for local runs).
Deterministic: no clock, no randomness, no network.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor for smooth edges
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def C(hexstr):
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


def blend(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = col
        else:
            px[i] = int(px[i] * (1 - a) + col[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + col[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + col[2] * a)


def rect(x0, y0, x1, y1, col, a=1.0):
    xa, xb = max(0, int(x0 * SS)), min(CW, int(x1 * SS))
    if a >= 1.0:
        row = bytes(col) * (xb - xa)
        for y in range(max(0, int(y0 * SS)), min(CH, int(y1 * SS))):
            i = (y * CW + xa) * 3
            px[i:i + len(row)] = row
    else:
        for y in range(int(y0 * SS), int(y1 * SS)):
            for x in range(xa, xb):
                blend(x, y, col, a)


def rrect(x0, y0, x1, y1, r, col, a=1.0):
    for y in range(int(y0 * SS), int(y1 * SS)):
        yy = y / SS
        for x in range(int(x0 * SS), int(x1 * SS)):
            xx = x / SS
            dx = max(x0 + r - xx, 0, xx - (x1 - r))
            dy = max(y0 + r - yy, 0, yy - (y1 - r))
            if dx * dx + dy * dy <= r * r:
                blend(x, y, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        for x in range(int((cx - rx) * SS), int((cx + rx) * SS) + 1):
            dx = (x / SS - cx) / rx
            dy = (y / SS - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                blend(x, y, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def poly(pts, col, a=1.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        yy = y / SS
        nodes = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                blend(x, y, col, a)


def line(x0, y0, x1, y1, w, col, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col, a)


def arc(cx, cy, r, a0, a1, w, col, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * r))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * math.sin(t), w / 2, col, alpha)


def gradient(x0, y0, x1, y1, top, bot):
    xa, xb = max(0, int(x0 * SS)), min(CW, int(x1 * SS))
    for y in range(max(0, int(y0 * SS)), min(CH, int(y1 * SS))):
        t = (y / SS - y0) / max(1, (y1 - y0))
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        row = bytes(col) * (xb - xa)
        i = (y * CW + xa) * 3
        px[i:i + len(row)] = row


def eyes(cx, cy, gap, r, look_x=0, look_y=0, worried=False):
    for s in (-1, 1):
        ellipse(cx + s * gap, cy, r, r * 1.18, C("#ffffff"))
        circle(cx + s * gap + look_x, cy + look_y, r * 0.48, C("#1c2430"))
        circle(cx + s * gap + look_x + r * 0.16, cy + look_y - r * 0.18,
               r * 0.15, C("#ffffff"))
        if worried:
            # Inner ends raised: the classic guilty / pleading brow.
            inner_y = cy - r * 1.95
            outer_y = cy - r * 1.45
            line(cx + s * gap - s * r * 0.8, inner_y,
                 cx + s * gap + s * r * 0.8, outer_y,
                 r * 0.34, C("#1c2430"))


def fridge():
    # Night kitchen around the open fridge.
    gradient(0, 0, W, H, C("#0b1226"), C("#16213f"))
    for (x, y, r) in [(70, 90, 3), (940, 70, 3), (880, 160, 2), (60, 300, 2),
                      (960, 420, 3), (40, 700, 2), (975, 760, 2)]:
        circle(x, y, r, C("#cfe4ff"), 0.8)
    # Fridge shell and glowing interior.
    rrect(88, 36, 936, 988, 42, C("#d9e6ee"))
    rrect(104, 52, 920, 972, 34, C("#9fb8c8"))
    gradient(128, 76, 896, 948, C("#dff3f7"), C("#8fc3d4"))
    # Cold light spilling from the top lamp.
    poly([(430, 84), (594, 84), (880, 700), (150, 700)], C("#fff6cf"), 0.20)
    rrect(452, 78, 572, 104, 12, C("#fff3b0"))
    circle(512, 96, 15, C("#ffe66d"))
    # Back-wall vents and a wall clock stuck at 3:00.
    for i in range(5):
        rrect(160, 110 + i * 16, 250, 118 + i * 16, 4, C("#7fb0c2"), 0.75)
    circle(812, 142, 46, C("#ffffff"))
    circle(812, 142, 46, C("#ffffff"))
    arc(812, 142, 43, 0, math.tau, 6, C("#33566b"))
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        circle(812 + 34 * math.cos(t), 142 + 34 * math.sin(t), 3, C("#33566b"))
    line(812, 142, 812, 112, 7, C("#1c2430"))          # minute hand: 12
    line(812, 142, 838, 142, 7, C("#d6455b"))          # hour hand: 3
    circle(812, 142, 6, C("#1c2430"))
    # Shelves.
    for y in (300, 742):
        rrect(140, y, 884, y + 18, 8, C("#eef9fb"))
        rrect(140, y + 14, 884, y + 22, 6, C("#6f9fb4"))
    # Crisper drawer at the bottom with sleepy vegetables.
    rrect(150, 792, 874, 930, 22, C("#bfe0ea"), 0.85)
    rrect(150, 792, 874, 930, 22, C("#ffffff"), 0.10)
    line(150, 792, 874, 792, 6, C("#6f9fb4"))
    rrect(452, 806, 572, 824, 9, C("#6f9fb4"))
    for (x, col) in [(240, "#57b06a"), (350, "#7cc46a"), (680, "#57b06a"),
                     (790, "#e8a13c")]:
        ellipse(x, 892, 52, 34, C(col), 0.9)
        arc(x - 18, 884, 12, 0.15 * math.pi, 0.85 * math.pi, 5, C("#24402c"))
        arc(x + 20, 884, 12, 0.15 * math.pi, 0.85 * math.pi, 5, C("#24402c"))
    # Frost sparkles.
    for (x, y) in [(190, 250), (860, 260), (210, 690), (850, 660), (700, 210)]:
        line(x - 10, y, x + 10, y, 3, C("#ffffff"), 0.8)
        line(x, y - 10, x, y + 10, 3, C("#ffffff"), 0.8)


def jury():
    # Top shelf: the egg jury in its carton, all staring at the cake.
    rrect(300, 258, 724, 302, 14, C("#c9a06a"))
    rrect(300, 258, 724, 276, 12, C("#e0ba84"))
    for i, x in enumerate((356, 448, 540, 632)):
        ellipse(x, 216, 40, 52, C("#fff7e8"))
        ellipse(x - 13, 192, 13, 20, C("#ffffff"), 0.9)
        eyes(x, 214, 14, 8, look_x=3, look_y=3)
        if i % 2 == 0:   # tiny notepads
            rrect(x + 24, 238, x + 58, 272, 4, C("#ffffff"))
            for j in range(3):
                line(x + 30, 248 + j * 8, x + 52, 248 + j * 8, 3, C("#9db8c6"))
        else:            # one juror gasps
            ellipse(x, 244, 8, 11, C("#7a3b2e"))
    # A pickle bailiff standing guard at the end of the jury box.
    rrect(742, 168, 788, 300, 22, C("#4e9a51"))
    for (x, y) in [(758, 200), (772, 240), (756, 272)]:
        circle(x, y, 5, C("#79c47d"))
    eyes(765, 204, 11, 7, look_x=-3, look_y=2)
    line(752, 236, 778, 236, 5, C("#24402c"))
    rrect(738, 146, 792, 172, 8, C("#33566b"))          # bailiff cap
    rrect(732, 166, 798, 178, 6, C("#223d4e"))
    circle(765, 158, 6, C("#ffd166"))
    # Sleeping jam jar on the far left of the top shelf.
    rrect(168, 196, 248, 300, 16, C("#c22f4e"))
    rrect(162, 178, 254, 204, 10, C("#e8b64c"))
    ellipse(208, 252, 30, 34, C("#e2546e"))
    arc(188, 248, 10, 0.1 * math.pi, 0.9 * math.pi, 5, C("#5e1224"))
    arc(228, 248, 10, 0.1 * math.pi, 0.9 * math.pi, 5, C("#5e1224"))


def judge():
    # Milk-carton judge behind a butter-block bench, gavel raised.
    # Bench.
    rrect(150, 560, 392, 742, 16, C("#f2c94c"))
    rrect(150, 560, 392, 596, 14, C("#ffe08a"))
    for x in (196, 271, 346):
        line(x, 610, x, 726, 6, C("#d9a92f"))
    circle(271, 652, 36, C("#fff3cf"))
    arc(271, 652, 32, 0, math.tau, 5, C("#b98a1e"))
    # Scales of justice emblem on the bench.
    line(271, 626, 271, 672, 6, C("#b98a1e"))
    line(240, 634, 302, 634, 6, C("#b98a1e"))
    line(240, 634, 228, 654, 4, C("#b98a1e"))
    line(240, 634, 252, 654, 4, C("#b98a1e"))
    arc(240, 654, 14, 0.05 * math.pi, 0.95 * math.pi, 6, C("#b98a1e"))
    line(302, 634, 290, 654, 4, C("#b98a1e"))
    line(302, 634, 314, 654, 4, C("#b98a1e"))
    arc(302, 654, 14, 0.05 * math.pi, 0.95 * math.pi, 6, C("#b98a1e"))
    line(254, 676, 288, 676, 7, C("#b98a1e"))
    # Carton body and folded top.
    poly([(196, 560), (196, 404), (346, 404), (346, 560)], C("#ffffff"))
    poly([(196, 404), (271, 338), (346, 404)], C("#eef4f8"))
    poly([(271, 338), (346, 404), (271, 404)], C("#d7e6ef"))
    rrect(196, 492, 346, 560, 8, C("#3a7bd5"))
    ellipse(271, 526, 40, 24, C("#ffffff"))
    ellipse(271, 526, 28, 15, C("#bcd8f5"))
    # Judge's wig: white curls over the carton top.
    for (x, y, r) in [(206, 398, 26), (240, 378, 30), (276, 372, 32),
                      (312, 378, 30), (340, 400, 25), (202, 436, 22),
                      (342, 438, 22)]:
        circle(x, y, r, C("#f4f1ea"))
        arc(x, y, r * 0.55, 0.2, 4.4, 4, C("#cfc8b8"))
    # Stern face.
    eyes(271, 448, 27, 13, look_x=5, look_y=2)
    line(228, 420, 258, 432, 8, C("#1c2430"))
    line(314, 420, 284, 432, 8, C("#1c2430"))
    arc(271, 488, 20, 1.15 * math.pi, 1.85 * math.pi, 7, C("#1c2430"))
    # Arm with the gavel, mid-bang; sound marks.
    line(340, 500, 414, 438, 20, C("#ffffff"))
    circle(418, 434, 15, C("#ffffff"))
    line(418, 434, 478, 382, 13, C("#8a5a33"))
    rrect(452, 338, 528, 384, 12, C("#a06a3b"))
    rrect(452, 338, 478, 384, 10, C("#7d5027"))
    rrect(502, 338, 528, 384, 10, C("#7d5027"))
    for (x0, y0, x1, y1) in [(540, 330, 566, 306), (556, 366, 590, 360),
                             (536, 402, 562, 420)]:
        line(x0, y0, x1, y1, 8, C("#ffd166"))


def prosecutor():
    # Carrot prosecutor pointing straight at the cake, evidence in hand.
    # Body: tapered orange cone with ridges.
    poly([(742, 420), (838, 420), (806, 700), (790, 742), (774, 700)],
         C("#f07f2e"))
    poly([(742, 420), (790, 420), (790, 742), (774, 700)], C("#f79a4e"))
    for y, wdt in [(500, 38), (570, 32), (640, 24)]:
        line(790 - wdt, y, 790 + wdt, y - 8, 7, C("#c85a17"))
    # Leafy hair.
    for (x1, y1) in [(742, 336), (772, 318), (804, 320), (834, 344)]:
        line(790, 424, x1, y1, 17, C("#3f9e4d"))
        circle(x1, y1, 13, C("#57b06a"))
    # Determined face, eyes locked on the defendant.
    eyes(790, 478, 25, 13, look_x=-5, look_y=3)
    line(748, 448, 778, 460, 8, C("#5e2c0c"))
    line(832, 448, 802, 460, 8, C("#5e2c0c"))
    ellipse(790, 532, 17, 12, C("#7a3b2e"))
    rrect(776, 520, 804, 532, 4, C("#ffffff"))
    # Pointing arm toward the cake's missing slice.
    line(752, 580, 668, 556, 19, C("#f07f2e"))
    circle(662, 554, 15, C("#f79a4e"))
    line(662, 554, 626, 554, 11, C("#f79a4e"))
    # Other arm holding up Exhibit A: a fork with frosting on it.
    line(828, 560, 884, 492, 19, C("#f07f2e"))
    circle(888, 488, 14, C("#f79a4e"))
    line(888, 488, 888, 398, 9, C("#b9c9d4"))
    for dx in (-14, 0, 14):
        line(888 + dx, 398, 888 + dx, 356, 7, C("#b9c9d4"))
    line(874, 398, 902, 398, 9, C("#b9c9d4"))
    circle(888, 372, 17, C("#ff8fab"))
    circle(874, 384, 11, C("#ffb3c6"))
    circle(902, 384, 11, C("#ffb3c6"))
    # Little shoes.
    ellipse(766, 748, 24, 11, C("#33566b"))
    ellipse(816, 748, 24, 11, C("#33566b"))


def defendant():
    # The cake on the witness stand: one slice gone, crumbs on its face,
    # the missing slice hidden behind its back.
    # Stand (an upturned leftover tub) and plate.
    poly([(428, 742), (452, 640), (596, 640), (620, 742)], C("#7fb6c9"))
    poly([(428, 742), (452, 640), (524, 640), (524, 742)], C("#9ccddd"))
    rrect(440, 624, 608, 648, 10, C("#5e93a8"))
    ellipse(524, 632, 128, 24, C("#ffffff"))
    ellipse(524, 628, 104, 17, C("#dceef4"))
    # Hidden slice peeking out behind the cake's back, on the left.
    poly([(372, 612), (372, 512), (448, 562)], C("#ffe3ec"))
    poly([(372, 512), (448, 562), (372, 548)], C("#ff8fab"))
    poly([(372, 576), (424, 584), (372, 594)], C("#e8a13c"))
    circle(388, 506, 15, C("#d6455b"))
    circle(382, 500, 5, C("#ff9db0"))
    line(452, 592, 396, 578, 17, C("#e8a13c"))          # guilty arm
    circle(392, 576, 14, C("#e8a13c"))
    # Cake body: sponge layers with pink frosting dripping down.
    rrect(430, 470, 618, 626, 18, C("#f6d7a8"))
    rrect(430, 540, 618, 566, 8, C("#e8a13c"))
    rrect(430, 592, 618, 612, 8, C("#fff1d6"))
    # The missing wedge: a clean triangular cut on the right side,
    # its fresh sponge faces showing.
    poly([(618, 496), (618, 612), (552, 554)], C("#c9e6ef"))
    line(618, 496, 552, 554, 7, C("#fff1d6"))
    line(618, 612, 552, 554, 7, C("#f6d7a8"))
    line(618, 496, 552, 554, 3, C("#d99a4e"))
    line(618, 612, 552, 554, 3, C("#d99a4e"))
    # Frosting cap with drips (kept clear of the cut).
    rrect(424, 440, 584, 492, 22, C("#ff8fab"))
    for x, ln in [(452, 34), (492, 48), (532, 30), (566, 42)]:
        rrect(x - 13, 478, x + 13, 478 + ln, 12, C("#ff8fab"))
    # Cherries on top; one stem snapped.
    for x in (466, 524):
        circle(x, 434, 19, C("#d6455b"))
        circle(x - 6, 427, 6, C("#ff9db0"))
        arc(x + 4, 420, 14, -1.7, -0.4, 5, C("#3f7a3a"))
    circle(572, 438, 15, C("#d6455b"))
    line(572, 424, 586, 404, 5, C("#3f7a3a"))
    # Sprinkles.
    for (x, y, col) in [(452, 462, "#ffd166"), (500, 456, "#4cc9f0"),
                        (544, 466, "#80ed99"), (478, 478, "#c77dff"),
                        (556, 452, "#ffd166")]:
        line(x - 7, y, x + 7, y - 5, 6, C(col))
    # Guilty face: wide eyes darting at the judge, wobbly mouth, crumbs.
    eyes(500, 532, 30, 16, look_x=-6, look_y=-2, worried=True)
    for i in range(5):
        x = 472 + i * 14
        line(x, 584 + (6 if i % 2 else -2), x + 14, 584 + (-2 if i % 2 else 6),
             6, C("#7a3b2e"))
    for (x, y, r) in [(452, 574, 6), (466, 592, 5), (540, 580, 6),
                      (552, 596, 5), (524, 600, 4), (446, 556, 4)]:
        circle(x, y, r, C("#ff8fab"))
        circle(x + 8, y + 6, r * 0.6, C("#e8a13c"))
    # Sweat drops flying.
    for (x, y) in [(408, 486), (392, 530), (636, 452)]:
        poly([(x, y - 18), (x - 10, y + 8), (x + 10, y + 8)], C("#7fd4f7"))
        circle(x, y + 8, 10, C("#7fd4f7"))
    # Raised right arm swearing innocence, palm open.
    line(600, 584, 664, 512, 17, C("#e8a13c"))
    circle(668, 504, 16, C("#e8a13c"))
    for dx, dy in [(-12, -22), (0, -28), (12, -22)]:
        line(668, 496, 668 + dx, 496 + dy, 8, C("#e8a13c"))
    # Crumbs scattered on the shelf below the stand.
    for (x, y, r) in [(420, 756, 6), (470, 764, 5), (560, 758, 6),
                      (612, 766, 5), (524, 770, 4)]:
        circle(x, y, r, C("#e8a13c"))


def scene():
    fridge()
    jury()
    judge()
    prosecutor()
    defendant()
    # Cold mist curling along the shelf.
    for (x, y, rx) in [(250, 736, 90), (560, 740, 110), (800, 734, 80)]:
        ellipse(x, y, rx, 15, C("#ffffff"), 0.35)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + ch
                    for dx in range(SS):
                        s += px[base + dx * 3]
                out[i + ch] = s // (SS * SS)
    return bytes(out)


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    scan = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3]
                    for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    raw = downscale()
    if os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
    size = write_png(path, raw)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
