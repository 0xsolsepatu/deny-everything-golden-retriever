#!/usr/bin/env python3
"""Never Met That Cushion.

A pure-standard-library editorial cartoon: a golden retriever sits in
state on the remains of an exploded sofa cushion, one paw raised in
denial, fluff on its head, and insists it has never met that cushion.

Drawn at twice size and box-downsampled to 1024x1024 for clean edges.
Writes /output/entry.png (and ./entry.png when that is writable).
"""
import math
import os
import random
import struct
import zlib

W = 1024
SS = 2
CW = W * SS

INK = (43, 32, 28)
WALL = (250, 231, 196)
WALL_DARK = (243, 214, 166)
FLOOR = (196, 116, 78)
RUG = (171, 52, 54)
RUG_DARK = (138, 38, 44)
SOFA = (27, 105, 112)
SOFA_DARK = (18, 76, 84)
SOFA_LIGHT = (52, 139, 143)
CUSHION = (38, 128, 134)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (232, 222, 205)
GOLD = (232, 164, 62)
GOLD_LIGHT = (247, 196, 96)
GOLD_DARK = (196, 120, 38)
CREAM = (255, 238, 199)
NOSE = (52, 38, 34)
PINK = (238, 145, 138)
RED = (196, 48, 49)
WHITE = (255, 255, 255)

canvas = bytearray(CW * CW * 3)


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def fill_all(color):
    row = bytes(color) * CW
    for y in range(CW):
        canvas[y * CW * 3:(y + 1) * CW * 3] = row


def rect(x0, y0, x1, y1, color):
    x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
    x0 = max(0, x0)
    x1 = min(CW, x1)
    row = bytes(color) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CW, y1)):
        i = (y * CW + x0) * 3
        canvas[i:i + len(row)] = row


def span(y, x0, x1, color):
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if 0 <= y < CW and x1 >= x0:
        i = (y * CW + x0) * 3
        canvas[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rot == 0.0:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = 1.0 - ((y - cy) / ry) ** 2
            if t >= 0:
                dx = rx * math.sqrt(t)
                span(y, cx - dx, cx + dx, color)
        return
    reach = int(max(rx, ry)) + 2
    cosr = math.cos(rot)
    sinr = math.sin(rot)
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        lo = None
        hi = None
        for x in range(int(cx) - reach, int(cx) + reach + 1):
            dx = x - cx
            dy = y - cy
            u = dx * cosr + dy * sinr
            v = -dx * sinr + dy * cosr
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                if lo is None:
                    lo = x
                hi = x
        if lo is not None:
            span(y, lo, hi, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def line(x0, y0, x1, y1, width, color):
    dist = max(1.0, math.hypot(x1 - x0, y1 - y0))
    steps = int(dist * SS) + 1
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color)


def outlined_ellipse(cx, cy, rx, ry, fill, width=7, rot=0.0):
    ellipse(cx, cy, rx + width / 2, ry + width / 2, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outlined_rounded(x0, y0, x1, y1, r, fill, width=8):
    rounded_rect(x0 - width / 2, y0 - width / 2,
                 x1 + width / 2, y1 + width / 2, r + width / 2, INK)
    rounded_rect(x0, y0, x1, y1, r, fill)


def cloud(cx, cy, scale, shade=True):
    bumps = [(-46, 8, 34), (-20, -12, 40), (14, -16, 44),
             (44, 4, 34), (0, 14, 42)]
    for dx, dy, r in bumps:
        circle(cx + dx * scale, cy + dy * scale, (r + 4) * scale, INK)
    for dx, dy, r in bumps:
        circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
    if shade:
        ellipse(cx + 6 * scale, cy + 22 * scale, 52 * scale,
                15 * scale, FLUFF_SHADE)
        ellipse(cx - 4 * scale, cy + 8 * scale, 48 * scale,
                16 * scale, FLUFF)


def fluff_bit(cx, cy, r, angle):
    # A mini cloud, not a pill: three overlapping puffs.
    for dx, dy, rr in ((-0.55, 0.12, 0.55), (0.0, -0.22, 0.72),
                       (0.55, 0.12, 0.55), (0.0, 0.28, 0.62)):
        circle(cx + dx * r, cy + dy * r, rr * r + 3, INK)
    for dx, dy, rr in ((-0.55, 0.12, 0.55), (0.0, -0.22, 0.72),
                       (0.55, 0.12, 0.55), (0.0, 0.28, 0.62)):
        circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, message, scale, color):
    width = len(message) * 6 * scale - scale
    x = cx - width / 2
    for ch in message:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * scale, cy + row_i * scale,
                         x + (col_i + 1) * scale,
                         cy + (row_i + 1) * scale, color)
        x += 6 * scale


def draw_room():
    fill_all(WALL)
    for x in range(0, 1024, 128):
        rect(x, 0, x + 3, 742, WALL_DARK)
    rect(0, 742, 1024, 1024, FLOOR)
    line(0, 742, 1024, 742, 8, INK)
    for x in range(-200, 1200, 170):
        line(x, 1024, x + 150, 742, 4, (172, 96, 64))
    polygon([(120, 1024), (230, 820), (800, 820), (920, 1024)], RUG)
    polygon([(170, 1024), (262, 852), (772, 852), (868, 1024)], RUG_DARK)
    polygon([(215, 1024), (292, 884), (744, 884), (822, 1024)], RUG)
    # A picture frame, knocked crooked by the blast.
    polygon([(92, 96), (286, 66), (306, 238), (112, 268)], INK)
    polygon([(108, 110), (272, 84), (290, 224), (126, 250)],
            (174, 216, 222))
    polygon([(126, 244), (190, 150), (238, 210), (262, 178),
             (286, 220), (130, 248)], (92, 150, 104))
    circle(248, 118, 24, (250, 196, 74))
    # Blast starburst behind the sofa.
    burst = []
    for i in range(28):
        angle = i * math.pi / 14
        radius = 430 if i % 2 == 0 else 330
        burst.append((512 + radius * math.cos(angle),
                      500 + radius * 0.86 * math.sin(angle)))
    polygon(burst, (250, 205, 112))


def draw_sofa():
    # Back and arms.
    outlined_rounded(118, 330, 906, 700, 70, SOFA_DARK, 9)
    outlined_rounded(150, 356, 500, 620, 48, SOFA, 7)
    outlined_rounded(524, 356, 874, 620, 48, SOFA, 7)
    line(512, 366, 512, 612, 7, SOFA_DARK)
    for cx in (325, 699):
        for cy in (440, 540):
            circle(cx, cy, 11, SOFA_DARK)
            circle(cx, cy, 5, SOFA_LIGHT)
    # Seat base.
    outlined_rounded(150, 600, 874, 792, 42, SOFA, 9)
    # The surviving left seat cushion.
    outlined_rounded(176, 596, 478, 724, 38, CUSHION, 8)
    line(196, 630, 458, 630, 5, SOFA_LIGHT)
    # Arms in front.
    outlined_rounded(92, 478, 238, 800, 58, SOFA, 9)
    outlined_rounded(786, 478, 932, 800, 58, SOFA, 9)
    ellipse(165, 512, 58, 34, SOFA_LIGHT)
    ellipse(859, 512, 58, 34, SOFA_LIGHT)
    rect(150, 792, 196, 856, INK)
    rect(828, 792, 874, 856, INK)
    # The exploded right cushion: two torn halves, springs out.
    polygon([(500, 724), (512, 612), (574, 652), (548, 700),
             (590, 724)], INK)
    polygon([(508, 716), (520, 628), (562, 658), (540, 696),
             (576, 716)], CUSHION)
    polygon([(848, 724), (836, 604), (772, 650), (802, 696),
             (758, 724)], INK)
    polygon([(840, 716), (828, 620), (784, 656), (808, 694),
             (772, 716)], CUSHION)
    for sx in (590, 748):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((sx + 26 * math.sin(t * math.pi * 6),
                        724 - 92 * t))
        polyline(pts, 7, INK)
        polyline(pts, 3, (170, 178, 184))
    # Torn seam stuffing along the seat.
    cloud(560, 690, 0.72)
    cloud(792, 682, 0.78)
    cloud(676, 716, 0.9)


def draw_dog():
    # Tail, wagging hard enough to need motion arcs.
    polyline([(650, 690), (748, 650), (806, 574)], 58, INK)
    polyline([(650, 690), (748, 650), (806, 574)], 42, GOLD)
    polyline([(772, 604), (806, 574)], 44, GOLD_LIGHT)
    for r in (92, 128):
        pts = []
        for i in range(13):
            a = -0.9 + i * 0.11
            pts.append((760 + r * math.cos(a), 620 + r * math.sin(a)))
        polyline(pts, 7, INK)
    # Sitting haunches and body, planted dead centre of the wreck.
    outlined_ellipse(512, 668, 196, 150, GOLD, 9)
    outlined_ellipse(392, 724, 104, 82, GOLD, 8, rot=0.35)
    outlined_ellipse(632, 724, 104, 82, GOLD, 8, rot=-0.35)
    ellipse(512, 650, 128, 132, GOLD_LIGHT)
    ellipse(512, 676, 92, 112, CREAM)
    # Chest fluff zigzag.
    for i, y in enumerate(range(596, 748, 34)):
        offset = 26 if i % 2 else -26
        line(512 + offset, y, 512 - offset, y + 22, 6, GOLD_DARK)
    # Front legs: left planted, right raised in a firm "stop".
    polyline([(438, 640), (430, 776)], 66, INK)
    polyline([(438, 640), (430, 776)], 50, GOLD)
    outlined_ellipse(428, 796, 58, 34, GOLD_LIGHT, 7)
    for dx in (-28, 0, 28):
        line(428 + dx, 778, 428 + dx, 806, 5, INK)
    polyline([(592, 622), (700, 520), (742, 420)], 66, INK)
    polyline([(592, 622), (700, 520), (742, 420)], 50, GOLD)
    outlined_ellipse(752, 392, 62, 74, GOLD_LIGHT, 8, rot=-0.25)
    for dx, dy in ((-34, -52), (0, -66), (34, -52)):
        line(752 + dx * 0.5, 392 + dy * 0.5, 752 + dx, 392 + dy, 6, INK)
    ellipse(752, 408, 30, 36, PINK)
    for dx in (-38, 0, 38):
        circle(752 + dx, 352, 13, PINK)
    # Hind paws splayed in the fluff.
    outlined_ellipse(338, 800, 76, 38, GOLD_LIGHT, 7, rot=0.15)
    outlined_ellipse(686, 800, 76, 38, GOLD_LIGHT, 7, rot=-0.15)
    for cx in (338, 686):
        for dx in (-34, 0, 34):
            line(cx + dx, 780, cx + dx, 812, 5, INK)
    # Head held high.
    outlined_ellipse(372, 330, 62, 132, GOLD_DARK, 8, rot=0.28)
    outlined_ellipse(652, 330, 62, 132, GOLD_DARK, 8, rot=-0.28)
    ellipse(386, 344, 34, 104, GOLD, rot=0.28)
    ellipse(638, 344, 34, 104, GOLD, rot=-0.28)
    outlined_ellipse(512, 322, 158, 142, GOLD, 9)
    ellipse(512, 268, 122, 82, GOLD_LIGHT)
    # Muzzle.
    outlined_ellipse(512, 404, 92, 66, CREAM, 7)
    outlined_ellipse(512, 372, 42, 28, NOSE, 5)
    ellipse(496, 362, 14, 8, WHITE)
    line(512, 398, 512, 428, 6, INK)
    # A perfectly flat, unbothered mouth.
    line(452, 442, 572, 442, 8, INK)
    line(452, 442, 438, 430, 8, INK)
    line(572, 442, 586, 430, 8, INK)
    # Eyes sliding sideways, away from the evidence.
    for cx in (446, 578):
        outlined_ellipse(cx, 306, 34, 27, WHITE, 6)
        circle(cx - 15, 308, 13, INK)
        circle(cx - 19, 303, 4, WHITE)
    # Innocent raised brows, arched high in the middle.
    polyline([(404, 262), (446, 238), (488, 260)], 9, INK)
    polyline([(536, 260), (578, 238), (620, 262)], 9, INK)
    # Blush of a dog who knows.
    ellipse(404, 386, 30, 16, PINK)
    ellipse(620, 386, 30, 16, PINK)
    # Fluff wig and one piece stuck to the nose.
    cloud(512, 176, 0.92)
    fluff_bit(548, 352, 24, 0.5)
    fluff_bit(420, 452, 22, -0.4)


def draw_wreck_front():
    # The burst cushion rim, in front of the haunches: the dog is
    # sitting IN the wreck, not merely near it. Jagged torn teal
    # fabric, white stuffing spilling over the seam, springs sprung.
    left = [(228, 812), (238, 676), (292, 726), (322, 648),
            (372, 716), (404, 662), (438, 812)]
    right = [(796, 812), (786, 676), (732, 726), (702, 648),
             (652, 716), (620, 662), (586, 812)]
    for shape in (left, right):
        polygon([(x, y - 8) for x, y in shape], INK)
        polygon(shape, CUSHION)
    for cx, cy in ((300, 700), (724, 700), (368, 748), (656, 748)):
        circle(cx, cy, 10, SOFA_DARK)
    for sx in (262, 762):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((sx + 24 * math.sin(t * math.pi * 6),
                        700 - 108 * t))
        polyline(pts, 8, INK)
        polyline(pts, 4, (178, 186, 192))
    cloud(330, 668, 0.8)
    cloud(694, 668, 0.8)
    cloud(512, 812, 1.0)
    # A strip of torn fabric draped over one hind paw, like a trophy.
    polygon([(612, 756), (700, 724), (736, 792), (648, 824)], INK)
    polygon([(620, 758), (696, 732), (726, 788), (652, 814)], CUSHION)
    line(640, 770, 706, 748, 5, SOFA_LIGHT)


def draw_fluff_field():
    rng = random.Random(20261215)
    spots = [(250, 760), (770, 770), (512, 838), (300, 880),
             (724, 884), (180, 700), (850, 690), (420, 910),
             (620, 916), (512, 770)]
    for cx, cy in spots:
        cloud(cx, cy, rng.uniform(0.55, 0.95))
    for _ in range(30):
        cx = rng.uniform(70, 954)
        cy = rng.uniform(90, 960)
        if 330 < cx < 700 and 130 < cy < 580:
            continue
        fluff_bit(cx, cy, rng.uniform(16, 30), rng.uniform(-0.8, 0.8))
    # A few heroic puffs still airborne.
    for cx, cy in ((300, 300), (724, 250), (210, 470), (830, 430)):
        fluff_bit(cx, cy, 34, 0.0)


def draw_speech():
    # Bubble top-left; the raised paw points the other way.
    polygon([(330, 150), (408, 236), (452, 128)], INK)
    polygon([(342, 146), (404, 218), (440, 132)], WHITE)
    outlined_rounded(56, 40, 640, 168, 52, WHITE, 9)
    text(348, 62, "NEVER MET", 7, INK)
    text(348, 118, "THAT CUSHION.", 7, RED)


def downsample():
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            for ch in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + ch
                    for dx in range(SS):
                        total += canvas[base + dx * 3]
                out[(y * W + x) * 3 + ch] = total // (SS * SS)
    return bytes(out)


def png_bytes(pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw_room()
    draw_sofa()
    draw_dog()
    draw_wreck_front()
    draw_fluff_field()
    draw_speech()
    data = png_bytes(downsample())
    written = []
    for path in ("/output/entry.png", "entry.png"):
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
            written.append(path)
        except OSError:
            pass
    if not written:
        raise SystemExit("could not write entry.png")
    print("wrote " + ", ".join(written) + f" ({len(data)} bytes)")


if __name__ == "__main__":
    main()
