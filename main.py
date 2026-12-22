#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Stdlib-only program: rasterizes one square 1024x1024 picture with a small
supersampling painter and writes a PNG to /output/entry.png (falling back to
./output/entry.png when /output is not writable, e.g. local runs).
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def blend(px, py, col, a):
    if 0 <= px < SW and 0 <= py < SH:
        i = (py * SW + px) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        elif a > 0.0:
            ia = 1.0 - a
            buf[i] = int(buf[i] * ia + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * ia + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * ia + col[2] * a)


def rect(x0, y0, x1, y1, col, a=1.0):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    for py in range(max(0, y0), min(SH, y1)):
        base = py * SW
        for px in range(max(0, x0), min(SW, x1)):
            blend(px, py, col, a)


def vgrad(x0, y0, x1, y1, top, bot):
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1.0, (y1 - y0))
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        rect(x0, y, x1, y + 1, col)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for py in range(max(0, y0), min(SH, y1)):
        t = (py + 0.5 - cy) / ry
        if abs(t) >= 1.0:
            continue
        half = rx * math.sqrt(1.0 - t * t)
        for px in range(max(0, int(cx - half)), min(SW, int(cx + half) + 1)):
            blend(px, py, col, a)


def ring(cx, cy, rx, ry, thick, col, a=1.0, a0=0.0, a1=2 * math.pi):
    steps = max(24, int(max(rx, ry) * abs(a1 - a0) * 1.6))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(t), cy + ry * math.sin(t),
                thick, thick, col, a)


def polygon(pts, col, a=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for py in range(max(0, int(min(ys))), min(SH, int(max(ys)) + 1)):
        yc = py + 0.5
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            for px in range(max(0, int(xs[j])), min(SW, int(xs[j + 1]) + 1)):
                blend(px, py, col, a)


def line(x0, y0, x1, y1, thick, col, a=1.0):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick, thick, col, a)


def curve(pts, thick, col, a=1.0):
    """Catmull-Rom spline through pts."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        steps = 40
        prev = None
        for s in range(steps + 1):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            if prev is not None:
                line(prev[0], prev[1], x, y, thick, col, a)
            prev = (x, y)


def blob(cx, cy, rx, ry, wobbles, col, a=1.0, phase=0.0):
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        r = 1.0 + sum(amp * math.sin(k * t + phase + k) for k, amp in wobbles)
        pts.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    polygon(pts, col, a)


# 5x7 bitmap font (only the glyphs this picture needs)
FONT = {
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(s, cx, cy, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, cy + gy * scale,
                         x + (gx + 1) * scale, cy + (gy + 1) * scale, col)
        x += 6 * scale


# ---------------------------------------------------------------- palette
WALL_T, WALL_B = C('#f8ead2'), C('#eed9b4')
WOOD_T, WOOD_B = C('#b07a45'), C('#8a5a30')
WOOD_D = C('#6f4525')
FUR = C('#f39c3d')
FUR_D = C('#d97c26')
FUR_DD = C('#b85f16')
CREAM = C('#fff3df')
PINK = C('#f49bb4')
PINK_D = C('#e2728f')
INK = C('#33241a')
COFFEE = C('#4a2a16')
COFFEE_L = C('#7a4a26')
TEAL = C('#1f8a8c')
TEAL_D = C('#146668')
GOLD = C('#f6c945')
WHITE = C('#ffffff')


def scene():
    # ---- room: wall, window, picture, sticky note
    vgrad(0, 0, W, 660, WALL_T, WALL_B)
    # wallpaper dots
    for gy in range(40, 640, 72):
        for gx in range(36 + (gy // 72 % 2) * 36, 1024, 72):
            ellipse(gx, gy, 4, 4, C('#e6cf9f'), 0.55)
    # window (left)
    rect(58, 58, 338, 408, C('#fffaf0'))
    vgrad(76, 76, 320, 390, C('#bfe6f5'), C('#e8f7ee'))
    ellipse(258, 138, 40, 40, C('#ffd94d'))
    ellipse(258, 138, 54, 54, C('#ffe98a'), 0.45)
    for cx, cy, s in [(140, 140, 1.0), (210, 210, 0.7), (120, 300, 0.8)]:
        ellipse(cx, cy, 44 * s, 20 * s, WHITE, 0.95)
        ellipse(cx + 34 * s, cy + 6 * s, 34 * s, 16 * s, WHITE, 0.95)
        ellipse(cx - 36 * s, cy + 8 * s, 30 * s, 14 * s, WHITE, 0.95)
    polygon([(76, 390), (170, 300), (250, 390)], C('#9fd08a'))
    polygon([(190, 390), (280, 315), (320, 390)], C('#7fb96e'))
    rect(190, 76, 206, 390, C('#fffaf0'))
    rect(76, 224, 320, 240, C('#fffaf0'))
    # curtains
    for x0 in (58, 292):
        polygon([(x0, 58), (x0 + 46, 58), (x0 + 30, 250), (x0 + 44, 408),
                 (x0, 408)], C('#e2728f'))
        for i in range(3):
            line(x0 + 10 + i * 13, 66, x0 + 8 + i * 11, 400, 3, C('#c95577'), 0.7)
    rect(44, 44, 352, 62, C('#8a5a30'))
    # framed fish picture (right wall)
    rect(786, 196, 982, 386, C('#8a5a30'))
    rect(802, 212, 966, 370, C('#fdf6e3'))
    ellipse(876, 292, 58, 32, C('#5aa7c7'))
    polygon([(926, 292), (958, 262), (958, 322)], C('#5aa7c7'))
    ellipse(840, 282, 7, 7, INK)
    ring(888, 292, 24, 22, 4, C('#3d7f9c'), 1.0, -1.2, 1.2)
    for bx, by in [(826, 244), (856, 230), (938, 240)]:
        ring(bx, by, 9, 9, 3, C('#a8d4e6'))
    # sticky note: the alibi
    polygon([(664, 72), (772, 60), (782, 168), (672, 180)], C('#ffe066'))
    polygon([(672, 180), (782, 168), (742, 182)], C('#f2c94c'))
    ellipse(722, 82, 8, 8, C('#e05252'))
    text("NOT ME!", 724, 110, 2.6, C('#5a4310'))

    # ---- table
    vgrad(0, 648, W, H, WOOD_T, WOOD_B)
    rect(0, 648, W, 660, C('#c98d55'))
    for y in (724, 812, 900, 972):
        rect(0, y, W, y + 4, WOOD_D, 0.55)
    for i in range(46):                       # grain streaks (deterministic)
        gx = (i * 173) % 1000 + 10
        gy = 672 + (i * 97) % 330
        line(gx, gy, gx + 46 + (i * 31) % 60, gy + 2, 2, WOOD_D, 0.28)

    # soft shadows
    ellipse(452, 908, 268, 44, C('#5d3a1e'), 0.35)
    ellipse(812, 884, 190, 34, C('#5d3a1e'), 0.30)

    # ---- coffee spill (under mug, reaching toward the cat)
    blob(742, 884, 238, 58, [(3, 0.10), (5, 0.07), (8, 0.04)], COFFEE, 0.96, 0.7)
    blob(730, 876, 196, 42, [(4, 0.09), (7, 0.05)], COFFEE_L, 0.75, 2.1)
    ellipse(668, 862, 74, 13, C('#a06a3a'), 0.55)       # glossy sheen
    ellipse(820, 900, 52, 9, C('#a06a3a'), 0.4)
    for dx, dy, r in [(512, 856, 12), (486, 884, 8), (946, 842, 10),
                      (972, 896, 7), (560, 918, 9), (908, 928, 8)]:
        ellipse(dx, dy, r, r * 0.55, COFFEE, 0.95)

    # ---- the cat: tail first (curls round the front, tip near the spill)
    curve([(596, 846), (680, 884), (700, 928), (606, 952), (486, 946)],
          34, FUR)
    curve([(596, 846), (680, 884), (700, 928), (606, 952), (486, 946)],
          34, FUR_D, 0.0)  # no-op keeps spline warm; stripes below
    for tx, ty in [(648, 868), (684, 906), (664, 938), (592, 950)]:
        line(tx - 8, ty - 22, tx + 10, ty + 20, 9, FUR_D, 0.85)
    ellipse(486, 946, 30, 26, CREAM)                     # tail tip
    ellipse(472, 958, 16, 9, COFFEE, 0.85)               # ...dipped in coffee

    # body (sitting pear)
    ellipse(448, 726, 196, 196, FUR)
    ellipse(448, 806, 218, 140, FUR)
    ellipse(448, 760, 118, 150, CREAM)                   # chest bib
    for sx, sy, ln in [(292, 700, 44), (284, 762, 50), (604, 700, 44),
                       (612, 762, 50)]:
        line(sx, sy, sx + (ln if sx < 448 else -ln), sy + 12, 10, FUR_D, 0.8)
    # haunches + planted front paw
    ellipse(300, 858, 86, 66, FUR)
    ellipse(596, 858, 86, 66, FUR)
    ellipse(300, 892, 62, 30, FUR)
    ellipse(596, 892, 62, 30, FUR)
    for px in (300, 596):
        for k in (-1, 0, 1):
            line(px + k * 26, 884, px + k * 26, 904, 4, FUR_DD, 0.8)
    ellipse(392, 716, 40, 150, FUR)                      # planted foreleg
    curve([(358, 648), (352, 760), (364, 852)], 4, FUR_DD, 0.45)
    curve([(426, 648), (432, 760), (420, 852)], 4, FUR_DD, 0.45)
    ellipse(392, 884, 52, 30, FUR)
    for k in (-1, 0, 1):
        line(388 + k * 24, 876, 388 + k * 24, 898, 4, FUR_DD, 0.8)
    ellipse(388, 906, 30, 8, COFFEE, 0.55)               # coffee on the paw

    # raised "wasn't me" paw, pad to camera, one drip betraying it
    curve([(556, 660), (628, 620), (652, 552)], 40, FUR)
    ellipse(656, 516, 52, 58, FUR)
    ellipse(656, 532, 30, 34, PINK)                      # main pad
    for bx, by in [(618, 482), (646, 468), (676, 468), (700, 486)]:
        ellipse(bx, by, 13, 16, PINK)
    ellipse(594, 596, 8, 14, COFFEE, 0.95)               # the drip
    ellipse(594, 640, 6, 10, COFFEE, 0.9)
    ellipse(594, 700, 15, 5, COFFEE, 0.85)

    # ears, slightly flattened sideways (guilt ears)
    polygon([(300, 300), (252, 128), (420, 196)], FUR)
    polygon([(596, 300), (644, 128), (476, 196)], FUR)
    polygon([(306, 272), (282, 168), (392, 208)], PINK)
    polygon([(590, 272), (614, 168), (504, 208)], PINK)
    polygon([(306, 272), (282, 168), (392, 208)], PINK_D, 0.35)
    # head
    ellipse(448, 392, 202, 182, FUR)
    ellipse(448, 470, 150, 104, CREAM)                   # muzzle/chin light
    # forehead + cheek stripes
    for sx, tilt in [(392, -10), (448, 0), (504, 10)]:
        line(sx, 226, sx + tilt, 282, 11, FUR_D, 0.9)
    for sx, sy, dx in [(262, 420, 52), (268, 472, 48), (634, 420, -52),
                       (628, 472, -48)]:
        line(sx, sy, sx + dx, sy + 8, 9, FUR_D, 0.85)
    # blush
    ellipse(300, 486, 34, 18, PINK, 0.55)
    ellipse(596, 486, 34, 18, PINK, 0.55)

    # eyes: huge, pupils slid hard AWAY from the mug (to the left, up)
    for ex in (368, 528):
        ellipse(ex, 398, 52, 62, WHITE)
        ring(ex, 398, 52, 62, 5, INK, 0.9)
        ellipse(ex - 30, 378, 21, 27, INK)               # pupil, far left
        ellipse(ex - 37, 366, 7, 9, WHITE)
        ellipse(ex - 22, 392, 4, 5, WHITE, 0.9)
        # heavy innocent upper lid line
        ring(ex, 392, 54, 64, 7, FUR_DD, 0.95, math.pi * 1.08, math.pi * 1.92)
    # raised brows
    curve([(322, 318), (368, 300), (414, 316)], 7, FUR_DD)
    curve([(482, 316), (528, 300), (574, 318)], 7, FUR_DD)
    # nose + tiny whistling mouth, off to the innocent side
    polygon([(428, 470), (468, 470), (448, 492)], PINK_D)
    ring(430, 500, 17, 13, 5, INK, 0.9, 0.15 * math.pi, 0.95 * math.pi)
    ring(464, 500, 17, 13, 5, INK, 0.9, 0.05 * math.pi, 0.85 * math.pi)
    ellipse(448, 540, 13, 16, C('#8a4a3a'))              # little "o" whistle
    ellipse(448, 540, 7, 10, C('#5d2f24'))
    # whiskers
    for wy, tilt in [(462, -16), (486, 0), (510, 16)]:
        curve([(356, wy), (284, wy + tilt), (222, wy + tilt * 2)], 3, WHITE, 0.9)
        curve([(540, wy), (612, wy + tilt), (668, wy + tilt * 2)], 3, WHITE, 0.9)
    # crooked halo
    ring(452, 138, 96, 26, 13, GOLD)
    ring(452, 134, 96, 26, 6, C('#ffe082'))
    for sx, sy in [(356, 108), (552, 96), (452, 84)]:
        line(sx - 8, sy, sx + 8, sy, 3, GOLD, 0.9)
        line(sx, sy - 8, sx, sy + 8, 3, GOLD, 0.9)

    # ---- tipped mug on its side, mouth toward the spill
    # handle (behind body, up-right)
    ring(902, 762, 52, 58, 17, TEAL_D)
    ring(902, 762, 52, 58, 10, TEAL)
    # body: lying cylinder
    polygon([(742, 742), (884, 718), (896, 838), (754, 862)], TEAL)
    polygon([(742, 742), (884, 718), (888, 762), (746, 786)], C('#35a3a5'))
    polygon([(750, 830), (894, 806), (896, 838), (754, 862)], TEAL_D)
    # paw-print logo on the mug (of course)
    ellipse(822, 788, 17, 13, WHITE, 0.95)
    for k in range(4):
        a = (k - 1.5) * 0.55 - math.pi / 2
        ellipse(822 + 23 * math.cos(a), 788 + 19 * math.sin(a), 7, 9, WHITE, 0.95)
    # opening ellipse, coffee still inside the rim
    ellipse(748, 802, 30, 62, TEAL_D)
    ellipse(746, 802, 23, 53, C('#fdf6e3'))
    ellipse(744, 812, 18, 42, COFFEE)
    ellipse(740, 788, 7, 16, COFFEE_L, 0.8)
    # dribble from rim to puddle
    curve([(736, 852), (724, 876), (716, 894)], 9, COFFEE, 0.95)
    # steam curls off the spill
    for sx, sy in [(700, 820), (790, 806), (862, 828)]:
        curve([(sx, sy), (sx - 16, sy - 44), (sx + 14, sy - 82),
               (sx - 8, sy - 122)], 7, WHITE, 0.75)


    # damning paw prints: across the spill, then across the table to the cat
    for px, py, sc, ang, col in [(726, 920, 1.05, -0.4, COFFEE_L),
                                 (668, 966, 1.0, 0.3, COFFEE),
                                 (588, 990, 0.95, -0.3, COFFEE)]:
        ellipse(px, py, 13 * sc, 10 * sc, col, 0.95)
        for k in range(4):
            a = ang + (k - 1.5) * 0.55 - math.pi / 2
            ellipse(px + 17 * sc * math.cos(a), py + 14 * sc * math.sin(a),
                    5.5 * sc, 7 * sc, col, 0.95)

    # ---- foreground props: spoon, sugar, beans, croissant plate
    curve([(120, 946), (196, 922), (252, 910)], 9, C('#c9ccd4'))
    ellipse(112, 950, 30, 17, C('#dde1e8'))
    ellipse(112, 948, 20, 10, C('#b9bec9'))
    for sx, sy in [(884, 938), (934, 958)]:
        polygon([(sx, sy), (sx + 44, sy - 10), (sx + 48, sy + 26),
                 (sx + 4, sy + 36)], WHITE)
        polygon([(sx, sy), (sx + 34, sy - 8), (sx + 38, sy + 20),
                 (sx + 4, sy + 28)], C('#d8d2c4'), 0.0)
        line(sx + 4, sy + 2, sx + 46, sy - 7, 3, C('#d8d2c4'))
        line(sx + 4, sy + 34, sx + 48, sy + 24, 3, C('#d8d2c4'))
    for bx, by, ang in [(150, 856, 0.6), (196, 884, -0.4), (660, 958, 0.9),
                        (706, 940, -0.7), (964, 876, 0.3)]:
        ellipse(bx, by, 15, 10, C('#5d3a1e'))
        line(bx - 11 * math.cos(ang), by - 7 * math.sin(ang),
             bx + 11 * math.cos(ang), by + 7 * math.sin(ang), 3, C('#3d2410'))
    ellipse(158, 822, 104, 30, WHITE)                    # plate
    ellipse(158, 816, 88, 23, C('#eef0f4'))
    blob(158, 792, 74, 34, [(2, 0.16), (3, 0.08)], C('#d99a4e'), 1.0, 1.2)
    for cx in (112, 158, 204):
        curve([(cx - 16, 766), (cx, 792), (cx - 12, 814)], 6, C('#b5762f'), 0.8)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row = bytearray(W * 3)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = SS * SS
            row[x * 3] = acc[0] // n
            row[x * 3 + 1] = acc[1] // n
            row[x * 3 + 2] = acc[2] // n
        raw += row

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    scene()
    try:
        size = write_png('/output/entry.png')
        print('/output/entry.png', size)
    except OSError:
        size = write_png(os.path.join('output', 'entry.png'))
        print('output/entry.png', size)


if __name__ == '__main__':
    main()
