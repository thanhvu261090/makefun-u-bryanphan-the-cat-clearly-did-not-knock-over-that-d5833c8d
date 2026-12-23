#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

A deterministic, stdlib-only picture generator for a make.fun bounty.
Draws a wide-eyed orange tabby sitting in perfect innocence beside a
freshly toppled coffee mug, then writes a 1024x1024 PNG.
No text, no randomness, no network -- just pixels and plausible deniability.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor for anti-aliasing
W = H = SIZE * SS


def C(hexcode):
    """'#rrggbb' -> (r, g, b) tuple."""
    h = hexcode.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Tiny RGB rasterizer working in 1024-space, stored at SS scale."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    # -- low level -----------------------------------------------------
    def _span(self, y, x0, x1, rgb):
        """Fill one horizontal run on supersampled row y."""
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        row = y * W * 3
        seg = bytes(rgb) * (x1 - x0 + 1)
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = seg

    # -- primitives (coordinates in 1024-space) ------------------------
    def rect(self, x, y, w, h, rgb):
        x0, x1 = round(x * SS), round((x + w) * SS) - 1
        for yy in range(round(y * SS), round((y + h) * SS)):
            self._span(yy, x0, x1, rgb)

    def vgrad(self, x, y, w, h, top, bottom, steps=64):
        for i in range(steps):
            t = i / max(1, steps - 1)
            self.rect(x, y + h * i / steps, w, h / steps + 1, mix(top, bottom, t))

    def ellipse(self, cx, cy, rx, ry, rgb, y_lo=None, y_hi=None):
        y0 = cy - ry if y_lo is None else max(cy - ry, y_lo)
        y1 = cy + ry if y_hi is None else min(cy + ry, y_hi)
        for yy in range(round(y0 * SS), round(y1 * SS) + 1):
            fy = yy / SS
            k = 1.0 - ((fy - cy) / ry) ** 2
            if k < 0:
                continue
            dx = rx * math.sqrt(k)
            self._span(yy, round((cx - dx) * SS), round((cx + dx) * SS), rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def polygon(self, pts, rgb):
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(round(min(ys) * SS), round(max(ys) * SS) + 1):
            fy = yy / SS + 0.25 / SS
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, round(xs[i] * SS), round(xs[i + 1] * SS), rgb)

    def thick_line(self, p1, p2, width, rgb):
        """Capsule: offset polygon plus round caps."""
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb)
        self.circle(x1, y1, width / 2, rgb)
        self.circle(x2, y2, width / 2, rgb)

    def polyline(self, pts, width, rgb):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a, b, width, rgb)

    def arc(self, cx, cy, rx, ry, a0, a1, width, rgb, steps=40):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.polyline(pts, width, rgb)

    # -- output --------------------------------------------------------
    def downsample(self):
        """Box-filter SSxSS blocks down to SIZE x SIZE RGB bytes."""
        out = bytearray(SIZE * SIZE * 3)
        src = self.px
        for y in range(SIZE):
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * SIZE + x) * 3
                n = SS * SS
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ----------------------------------------------------------------------
# Scene
# ----------------------------------------------------------------------

def draw_scene(cv):
    # --- cozy kitchen wall + window light (right) ---
    cv.vgrad(0, 0, SIZE, 640, C("#f7e3c3"), C("#eecfa4"))
    # window
    cv.rect(690, 60, 270, 360, C("#fff6e0"))
    cv.rect(706, 76, 238, 328, C("#bfe3ef"))
    cv.vgrad(706, 76, 238, 328, C("#d8f0f7"), C("#a8d4e8"), steps=40)
    cv.circle(880, 150, 42, C("#fff3b0"))          # sun
    cv.ellipse(788, 368, 80, 30, C("#9fc9a8"))     # distant hills (in-frame)
    cv.ellipse(882, 378, 60, 24, C("#8ab894"))
    cv.rect(818, 76, 12, 328, C("#fff6e0"))        # muntins
    cv.rect(706, 228, 238, 12, C("#fff6e0"))
    cv.rect(690, 420, 270, 16, C("#e8d5b5"))       # sill
    # little plant on the sill
    cv.polygon([(730, 420), (770, 420), (762, 386), (738, 386)], C("#c96f4a"))
    for ang in (-0.9, -0.45, 0.0, 0.45, 0.9):
        cv.thick_line((750, 390),
                      (750 + 34 * math.sin(ang), 390 - 40 * math.cos(ang)),
                      9, C("#5d9c66"))
    # hanging picture frame (left, abstract fish -- no text)
    cv.rect(70, 90, 190, 150, C("#a9714b"))
    cv.rect(84, 104, 162, 122, C("#fdf3dd"))
    cv.ellipse(155, 165, 52, 26, C("#7fb3c8"))
    cv.polygon([(200, 165), (232, 140), (232, 190)], C("#7fb3c8"))
    cv.circle(128, 156, 6, C("#33555f"))
    # bunting garland across the top
    pts = [(0, 30), (170, 78), (340, 92), (512, 84), (684, 60), (860, 40), (1024, 26)]
    cv.polyline(pts, 4, C("#b08968"))
    flag_cols = ["#e76f51", "#f4a261", "#e9c46a", "#2a9d8f", "#e76f51", "#f4a261"]
    for i in range(18):
        t = i / 17
        x = 30 + t * 960
        y = 34 + 58 * math.sin(math.pi * min(1.0, t * 1.15)) - 14 * t
        cv.polygon([(x - 20, y), (x + 20, y), (x, y + 44)], C(flag_cols[i % 6]))

    # --- table ---
    cv.vgrad(0, 628, SIZE, SIZE - 628, C("#b07a4e"), C("#8a5a36"), steps=48)
    cv.rect(0, 628, SIZE, 10, C("#c98d5c"))
    for gy in (700, 786, 872, 952):                # plank seams
        cv.rect(0, gy, SIZE, 4, C("#7c4f2e"))
    for gx, gy, gw in ((120, 742, 260), (560, 742, 200), (240, 918, 300),
                       (700, 918, 220), (80, 830, 180)):   # grain
        cv.rect(gx, gy, gw, 3, C("#96653c"))
    # soft pool of window light on the table
    cv.ellipse(760, 800, 330, 130, C("#bd8757"))

    # --- coffee spill (drawn before mug + cat paws overlap it) ---
    coffee = C("#4a2c17")
    coffee_hi = C("#6b4226")
    cv.ellipse(700, 905, 215, 62, coffee)
    cv.ellipse(585, 880, 120, 44, coffee)
    cv.ellipse(820, 940, 150, 40, coffee)
    cv.ellipse(668, 888, 130, 30, coffee_hi)
    cv.ellipse(600, 868, 62, 16, coffee_hi)
    for dx, dy, dr in ((470, 902, 13), (440, 868, 9), (905, 885, 11),
                       (945, 925, 8), (520, 945, 10), (975, 880, 6),
                       (415, 920, 7)):
        cv.ellipse(dx, dy, dr, dr * 0.62, coffee)
    # glossy highlights on the puddle
    cv.ellipse(640, 878, 56, 9, C("#8a5a36"))
    cv.ellipse(790, 922, 40, 7, C("#8a5a36"))
    draw_cat(cv)
    draw_mug(cv)

    # tiny wet paw prints tiptoeing away from the scene (drawn last,
    # on top of the table shadow, so the evidence stays visible)
    for px, py, s in ((582, 912, 0.85), (524, 944, 1.0), (458, 974, 1.12)):
        cv.ellipse(px, py, 13 * s, 10 * s, coffee)
        for ox, oy in ((-15, -11), (-5, -16), (6, -16), (15, -10)):
            cv.ellipse(px + ox * s, py + oy * s, 5.2 * s, 6.4 * s, coffee)


def draw_cat(cv):
    fur = C("#f2a65a")
    fur_dark = C("#d9822b")
    fur_deep = C("#b9651d")
    cream = C("#fff1dc")
    pink = C("#f49ac1")

    # ground shadow
    cv.ellipse(385, 892, 250, 46, C("#7c4f2e"))
    cv.ellipse(385, 886, 225, 40, C("#8a5a36"))

    # tail curling innocently around the far side, tip up
    tail_pts = [(215, 845), (140, 855), (92, 815), (88, 745), (118, 690)]
    cv.polyline(tail_pts, 52, fur)
    cv.polyline(tail_pts, 52, fur)  # (kept simple; stripes below)
    for tx, ty in ((150, 852), (104, 812), (94, 752)):
        cv.thick_line((tx - 16, ty - 14), (tx + 18, ty + 12), 13, fur_dark)
    cv.circle(118, 688, 27, cream)                # cream tail tip

    # body: plump seated pear
    cv.ellipse(385, 690, 205, 225, fur)
    cv.ellipse(300, 700, 120, 200, C("#f6b878"))  # lit side
    cv.ellipse(385, 745, 118, 158, cream)         # chest/belly
    # haunches
    cv.ellipse(225, 825, 88, 72, fur)
    cv.ellipse(545, 825, 88, 72, fur)
    cv.ellipse(225, 835, 60, 48, C("#f6b878"))
    cv.ellipse(545, 835, 60, 48, C("#f6b878"))
    # body stripes on the flanks
    for sx, sy, ex, ey in ((215, 640, 268, 662), (205, 705, 262, 722),
                           (555, 640, 502, 662), (565, 705, 508, 722)):
        cv.thick_line((sx, sy), (ex, ey), 15, fur_dark)

    # front legs, paws placed *very* neatly together
    for lx in (338, 432):
        cv.rect(lx - 34, 700, 68, 160, fur)
        cv.ellipse(lx, 712, 34, 30, fur)
        cv.ellipse(lx, 862, 44, 27, cream)        # paw
        for toe in (-16, 0, 16):
            cv.thick_line((lx + toe, 848), (lx + toe, 862), 4, C("#e3c39a"))
    cv.thick_line((385, 730), (385, 845), 5, C("#e8cba6"))  # leg divide

    # a faint halo of total innocence (the cat insists on it)
    cv.arc(385, 148, 98, 27, 0, 2 * math.pi, 11, C("#f4d35e"))
    cv.arc(385, 148, 98, 27, math.pi * 1.05, math.pi * 1.95, 5, C("#fff3b0"))

    # ears up, alert, definitely not guilty (behind head)
    for ear, inner in (
            ([(222, 318), (242, 172), (345, 252)],
             [(246, 288), (259, 212), (312, 256)]),
            ([(548, 318), (528, 172), (425, 252)],
             [(524, 288), (511, 212), (458, 256)])):
        cv.polygon(ear, fur)
        cv.polygon(inner, pink)
        cv.thick_line(ear[1], ear[2], 7, fur_deep)

    # head: big and round
    cv.ellipse(385, 392, 192, 168, fur)
    cv.ellipse(320, 380, 120, 140, C("#f6b878"))
    # cheek fluff
    cv.polygon([(205, 430), (158, 470), (212, 492)], fur)
    cv.polygon([(565, 430), (612, 470), (558, 492)], fur)
    # muzzle
    cv.ellipse(385, 478, 104, 66, cream)
    # forehead stripes
    for sx in (330, 385, 440):
        cv.thick_line((sx, 248), (sx + (sx - 385) // 6, 306), 15, fur_dark)
    for sx, sy, ex, ey in ((228, 380, 282, 392), (542, 380, 488, 392)):
        cv.thick_line((sx, sy), (ex, ey), 12, fur_dark)

    # HUGE wide innocent eyes, staring straight at the viewer
    for ex in (305, 465):
        cv.ellipse(ex, 398, 56, 64, C("#ffffff"))
        cv.ellipse(ex, 402, 40, 50, C("#3f9d63"))     # iris
        cv.ellipse(ex, 402, 40, 50, C("#3f9d63"))
        cv.ellipse(ex, 404, 21, 34, C("#17301f"))     # pupil (dilated!)
        cv.circle(ex - 14, 376, 13, C("#ffffff"))      # highlights
        cv.circle(ex + 13, 424, 7, C("#ffffff"))
        # upper lash line
        cv.arc(ex, 398, 57, 65, math.pi * 1.08, math.pi * 1.92, 8, C("#7a4416"))
    # raised brows of total innocence
    cv.arc(305, 330, 46, 26, math.pi * 1.15, math.pi * 1.85, 8, fur_deep)
    cv.arc(465, 330, 46, 26, math.pi * 1.15, math.pi * 1.85, 8, fur_deep)

    # nose + tiny 'who, me?' mouth
    cv.polygon([(366, 458), (404, 458), (385, 480)], C("#e56b8c"))
    cv.thick_line((385, 480), (385, 492), 5, C("#b9651d"))
    cv.arc(368, 492, 17, 12, 0.15 * math.pi, 0.95 * math.pi, 5, C("#b9651d"))
    cv.arc(402, 492, 17, 12, 0.05 * math.pi, 0.85 * math.pi, 5, C("#b9651d"))
    # blush
    cv.ellipse(252, 468, 34, 18, C("#f8b4a0"))
    cv.ellipse(518, 468, 34, 18, C("#f8b4a0"))
    # whiskers
    for side in (-1, 1):
        for wy, tilt in ((452, -16), (472, 0), (492, 16)):
            cv.thick_line((385 + side * 62, wy),
                          (385 + side * 205, wy + tilt), 4, C("#fff8ec"))


def draw_mug(cv):
    """A teal mug lying on its side, opening toward the spill."""
    teal = C("#2a9d8f")
    teal_dark = C("#1f7a6e")
    teal_lite = C("#57bcae")

    # shadow under the mug
    cv.ellipse(790, 872, 165, 30, C("#7c4f2e"))
    # handle, sticking up (it fell that way, honest)
    cv.arc(812, 712, 62, 52, math.pi * 0.95, math.pi * 2.05, 26, teal_dark)
    cv.arc(812, 712, 62, 52, math.pi * 1.05, math.pi * 1.95, 12, teal_lite)
    # body: horizontal barrel, opening at left, base at right
    cv.polygon([(672, 724), (898, 742), (898, 852), (672, 868)], teal)
    cv.polygon([(672, 724), (898, 742), (898, 782), (672, 768)], teal_lite)
    cv.polygon([(672, 830), (898, 820), (898, 852), (672, 868)], teal_dark)
    # cheerful stripe + polka dots on the barrel
    cv.polygon([(742, 730), (776, 732), (776, 860), (742, 862)], C("#f4d35e"))
    for dx, dy in ((700, 796), (820, 786), (855, 822), (700, 838)):
        cv.circle(dx, dy, 11, C("#fdf3dd"))
    # base (right end)
    cv.ellipse(898, 797, 30, 56, teal_dark)
    cv.ellipse(900, 797, 20, 44, teal)
    # opening (left end): rim + dark coffee still inside
    cv.ellipse(672, 796, 38, 74, C("#fdf3dd"))
    cv.ellipse(670, 796, 29, 63, C("#3a2412"))
    cv.ellipse(664, 812, 18, 40, C("#57381e"))
    cv.ellipse(660, 768, 8, 20, C("#8a5a36"))     # glossy rim light
    # coffee dribbling from the lip into the puddle
    cv.polygon([(648, 848), (668, 852), (676, 902), (640, 900)], C("#4a2c17"))
    cv.ellipse(658, 902, 26, 10, C("#4a2c17"))
    # a few dramatic splash droplets mid-air
    for dx, dy, dr in ((622, 820, 8), (600, 852, 6), (638, 788, 5)):
        cv.circle(dx, dy, dr, C("#5a3a20"))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas()
    draw_scene(cv)
    write_png(os.path.join(out_dir, "entry.png"), cv.downsample())


if __name__ == "__main__":
    main()
