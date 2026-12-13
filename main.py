#!/usr/bin/env python3
"""Draw one picture: a perfectly innocent cat wearing the fishbowl.

The gag has to land at thumbnail size with no caption, so the frame
holds exactly three things, each oversized:

1. A round orange cat sitting bolt upright in the middle, chin high,
   eyes closed in serene denial, front paws folded together like a
   choirboy. Nothing about the pose admits to anything.
2. The evidence, worn as a hat: the goldfish bowl sits on its head
   like a helmet, rim across the forehead, water still in it, and
   the goldfish still swimming inside, calmly circling above the
   cat's ears. One drip escapes the rim and lands on its cheek.
3. The scene of the crime at its side: the little round table the
   bowl used to live on, now holding nothing but a wet ring.

Avoided on purpose, because the field is full of them: pawprint
trails, halos, paint-covered paws, tipped plant pots and frosting.
A bowl worn as a helmet is the one clue nobody can explain away,
and the fish is unharmed, which keeps the mischief harmless.

Everything is drawn with the standard library only. Shapes are
rasterised on a 2x supersampled canvas and box-downscaled, so the
edges stay smooth, then written as a 1024x1024 PNG to
/output/entry.png (falling back to ./output/entry.png).
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersample factor
W = SIZE * SS
H = SIZE * SS

# Palette: warm room, teal rug, orange cat, glass-blue bowl.
WALL = (247, 231, 199)
WALL_SHADE = (238, 214, 172)
FLOOR = (222, 184, 135)
RUG = (38, 139, 132)
RUG_RING = (52, 168, 156)
INK = (43, 36, 48)
CAT = (245, 158, 66)
CAT_DARK = (214, 116, 40)
CAT_CREAM = (255, 240, 214)
PINK = (244, 143, 157)
GLASS = (168, 216, 234)
WATER = (110, 193, 228)
FISH = (255, 107, 74)
FISH_DARK = (224, 74, 52)
TABLE = (122, 82, 58)
TABLE_TOP = (154, 108, 74)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(colour * (width * height))

    def blend(self, x, y, colour, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(colour)
            else:
                for c in range(3):
                    self.px[i + c] = int(
                        self.px[i + c] * (1.0 - alpha) + colour[c] * alpha
                    )

    def ellipse(self, cx, cy, rx, ry, colour, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry) + 1
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - cy) / ry
            if abs(t) >= 1.0:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            for x in range(max(0, int(cx - half)), min(self.w, int(cx + half) + 1)):
                self.blend(x, y, colour, alpha)

    def polygon(self, points, colour, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                for x in range(max(0, int(a)), min(self.w, int(b) + 1)):
                    self.blend(x, y, colour, alpha)

    def rect(self, x0, y0, x1, y1, colour, alpha=1.0):
        for y in range(max(0, int(y0 * SS)), min(self.h, int(y1 * SS))):
            for x in range(max(0, int(x0 * SS)), min(self.w, int(x1 * SS))):
                self.blend(x, y, colour, alpha)

    def line(self, x1, y1, x2, y2, width, colour, alpha=1.0):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 1.2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                         width / 2, width / 2, colour, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, colour, alpha=1.0):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, colour, alpha)
            prev = p


def outlined_ellipse(cv, cx, cy, rx, ry, fill, outline=INK, ow=7):
    cv.ellipse(cx, cy, rx + ow, ry + ow, outline)
    cv.ellipse(cx, cy, rx, ry, fill)


def draw():
    cv = Canvas(W, H, WALL)

    # Room: shaded arch on the wall, floor band, big round rug.
    cv.ellipse(512, 430, 470, 470, WALL_SHADE)
    cv.rect(0, 800, 1024, 1024, FLOOR)
    cv.ellipse(512, 905, 500, 130, RUG)
    cv.ellipse(512, 905, 430, 105, RUG_RING)
    cv.ellipse(512, 905, 360, 82, RUG)

    # The little table the bowl used to live on, at the cat's left,
    # holding nothing but a wet ring.
    cv.polygon([(150, 700), (196, 700), (206, 905), (140, 905)], TABLE)
    cv.polygon([(118, 668), (228, 668), (218, 706), (128, 706)], TABLE)
    outlined_ellipse(cv, 173, 664, 118, 30, TABLE_TOP, ow=6)
    cv.ellipse(173, 662, 74, 17, WATER, alpha=0.55)
    cv.ellipse(173, 662, 52, 11, TABLE_TOP, alpha=0.85)
    # Drips off the table edge.
    cv.ellipse(120, 730, 7, 13, WATER)
    cv.ellipse(232, 752, 6, 11, WATER)

    # Tail curling round the front, tip still wet.
    cv.arc(512, 850, 320, 105, 15, 180, 46, INK)
    cv.arc(512, 850, 320, 105, 15, 180, 34, CAT)
    cv.arc(512, 850, 320, 105, 38, 62, 34, CAT_DARK)

    # Body: one big sitting pear, cream belly.
    outlined_ellipse(cv, 540, 720, 235, 225, CAT, ow=8)
    cv.ellipse(540, 770, 128, 155, CAT_CREAM)
    # Haunches and feet planted primly side by side.
    outlined_ellipse(cv, 368, 880, 92, 58, CAT, ow=7)
    outlined_ellipse(cv, 712, 880, 92, 58, CAT, ow=7)
    for fx in (440, 640):
        outlined_ellipse(cv, fx, 925, 62, 34, CAT, ow=7)
        for toe in (-24, 0, 24):
            cv.line(fx + toe, 905, fx + toe, 928, 6, INK)
    # Body stripes.
    for sx, sy in ((360, 640), (345, 710), (720, 640), (735, 710)):
        cv.arc(sx, sy, 46, 30, -50, 50, 13, CAT_DARK)

    # Front legs folded together, paws touching at the centre.
    cv.polygon([(470, 640), (532, 640), (528, 905), (452, 905)], INK)
    cv.polygon([(548, 640), (610, 640), (628, 905), (552, 905)], INK)
    cv.polygon([(478, 648), (526, 648), (522, 897), (462, 897)], CAT)
    cv.polygon([(554, 648), (602, 648), (618, 897), (558, 897)], CAT)
    outlined_ellipse(cv, 505, 905, 40, 30, CAT_CREAM, ow=6)
    outlined_ellipse(cv, 578, 905, 40, 30, CAT_CREAM, ow=6)

    # THE EVIDENCE, behind the head so the glass never veils the
    # face: the fishbowl worn as a helmet, water and goldfish still
    # in it, the fish calmly circling above where the ears will be.
    cv.ellipse(540, 268, 252, 212, GLASS, alpha=0.38)
    cv.ellipse(540, 250, 228, 168, WATER, alpha=0.42)
    cv.ellipse(540, 168, 196, 52, WATER, alpha=0.30)
    cv.polygon([(648, 232), (724, 186), (724, 278)], FISH_DARK)
    outlined_ellipse(cv, 578, 232, 86, 52, FISH, ow=6)
    cv.ellipse(528, 220, 13, 13, WHITE)
    cv.ellipse(524, 220, 7, 7, INK)
    cv.arc(486, 238, 16, 14, -70, 70, 7, FISH_DARK)
    cv.polygon([(570, 190), (612, 158), (626, 196)], FISH_DARK)
    # A bubble trail from the fish's mouth: it has no complaints.
    for bx, by, br in ((452, 300, 13), (486, 262, 9), (688, 150, 11),
                       (716, 196, 8), (420, 210, 9), (466, 214, 7),
                       (442, 188, 10), (424, 158, 13)):
        cv.ellipse(bx, by, br, br, WHITE, alpha=0.75)
    cv.arc(540, 268, 252, 212, 180, 360, 12, INK)
    cv.arc(452, 190, 120, 92, 190, 300, 16, WHITE, alpha=0.8)

    # Ears, poking out under the bowl rim, flattened in denial.
    for ex, flip in ((392, -1), (688, 1)):
        cv.polygon([(ex, 420), (ex + 96 * flip, 330), (ex + 118 * flip, 452)], INK)
        cv.polygon([(ex + 10 * flip, 416), (ex + 88 * flip, 352),
                    (ex + 104 * flip, 440)], CAT)
        cv.polygon([(ex + 34 * flip, 410), (ex + 82 * flip, 372),
                    (ex + 90 * flip, 428)], PINK)

    # Head: big, round, chin up.
    outlined_ellipse(cv, 540, 478, 218, 188, CAT, ow=8)
    cv.ellipse(540, 548, 128, 92, CAT_CREAM)
    # Forehead stripes just under the rim.
    for sx in (478, 540, 602):
        cv.line(sx, 322, sx, 356, 13, CAT_DARK)
    # Cheek stripes.
    for sx, flip in ((352, -1), (728, 1)):
        cv.line(sx, 500, sx + 52 * flip, 488, 11, CAT_DARK)
        cv.line(sx, 548, sx + 50 * flip, 552, 11, CAT_DARK)

    # The face of total innocence: eyes shut in two calm arcs,
    # tiny nose, a small smug mouth, long whiskers.
    cv.arc(452, 470, 44, 30, 15, 165, 11, INK)
    cv.arc(628, 470, 44, 30, 15, 165, 11, INK)
    cv.polygon([(522, 532), (558, 532), (540, 554)], PINK)
    cv.arc(516, 552, 26, 20, 10, 150, 8, INK)
    cv.arc(564, 552, 26, 20, 30, 170, 8, INK)
    for wy, tilt in ((520, -26), (548, 0), (576, 26)):
        cv.line(430, wy, 268, wy + tilt, 6, INK)
        cv.line(650, wy, 812, wy + tilt, 6, INK)
    # Blush of a cat who has never done anything, ever.
    cv.ellipse(408, 566, 40, 22, PINK, alpha=0.55)
    cv.ellipse(672, 566, 40, 22, PINK, alpha=0.55)

    # The bowl's rim, a thin glass lip resting across the forehead,
    # with the waterline showing just inside it.
    outlined_ellipse(cv, 540, 330, 238, 26, GLASS, ow=8)
    cv.ellipse(540, 326, 212, 17, WATER, alpha=0.55)
    # One drip escaping the rim onto the cheek. Case closed.
    cv.polygon([(742, 356), (762, 356), (752, 404)], WATER)
    cv.ellipse(752, 408, 13, 16, WATER)
    cv.ellipse(330, 380, 9, 13, WATER)

    # A few wet paw-free puddle sparkles on the rug.
    for px, py in ((250, 940), (860, 860), (820, 955)):
        cv.ellipse(px, py, 34, 9, WATER, alpha=0.6)

    return cv


def downscale(cv):
    """Box-downscale the supersampled canvas to SIZE x SIZE RGB rows."""
    rows = []
    for y in range(SIZE):
        row = bytearray()
        for x in range(SIZE):
            for c in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * cv.w + x * SS) * 3 + c
                    for dx in range(SS):
                        total += cv.px[base + dx * 3]
                row.append(total // (SS * SS))
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main(argv):
    if argv and argv != ["--check"]:
        print(f"unknown argument(s): {' '.join(argv)}", file=sys.stderr)
        return 2
    data = png_bytes(downscale(draw()))
    assert len(data) <= 1024 * 1024, "image over the 1 MiB gate"
    if argv == ["--check"]:
        print(f"{SIZE}x{SIZE} PNG, {len(data)} bytes (gate: <= 1048576)")
        return 0
    for directory in ("/output", os.path.join(os.getcwd(), "output")):
        try:
            os.makedirs(directory, exist_ok=True)
            path = os.path.join(directory, "entry.png")
            with open(path, "wb") as handle:
                handle.write(data)
            print(f"wrote {path} ({len(data)} bytes)")
            return 0
        except OSError:
            continue
    raise OSError("could not write entry.png to /output or ./output")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
