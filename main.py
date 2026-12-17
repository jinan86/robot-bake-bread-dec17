#!/usr/bin/env python3
"""A tiny flour-dusted kitchen robot proudly holding a hilariously lopsided
sourdough loaf. Pure stdlib: procedural shapes with SDF anti-aliasing,
hand-written PNG encoder (zlib + struct). Deterministic."""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def blend(x, y, r, g, b, a):
    if a <= 0.0:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        px[i] = r
        px[i + 1] = g
        px[i + 2] = b
    else:
        ia = 1.0 - a
        px[i] = int(px[i] * ia + r * a)
        px[i + 1] = int(px[i + 1] * ia + g * a)
        px[i + 2] = int(px[i + 2] * ia + b * a)


def lerp_c(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def fill_bg(top, bottom, y0=0, y1=H):
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0 - 1))
        r, g, b = lerp_c(top, bottom, t)
        row = bytes((r, g, b)) * W
        px[y * W * 3:(y + 1) * W * 3] = row


def ellipse(cx, cy, rx, ry, c1, c2=None, alpha=1.0, rot=0.0, soft=1.6):
    """Filled ellipse, vertical gradient c1->c2, SDF-ish AA edge."""
    if c2 is None:
        c2 = c1
    if alpha <= 0.0:
        return
    cr = math.cos(rot)
    sr = math.sin(rot)
    # d=(q-1)*minr, so the soft falloff reaches zero at q=1+soft/minr;
    # the bbox must extend that far or the glow truncates into a rectangle
    grow = 1.0 + soft / min(rx, ry)
    ext_x = math.sqrt((rx * cr) ** 2 + (ry * sr) ** 2) * grow + 2
    ext_y = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2) * grow + 2
    x0 = max(0, int(cx - ext_x)); x1 = min(W - 1, int(cx + ext_x))
    y0 = max(0, int(cy - ext_y)); y1 = min(H - 1, int(cy + ext_y))
    minr = min(rx, ry)
    for y in range(y0, y1 + 1):
        dy = y - cy
        t = clamp((y - (cy - ry)) / (2 * ry))
        r, g, b = lerp_c(c1, c2, t)
        row = y * W * 3
        for x in range(x0, x1 + 1):
            dx = x - cx
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            q = math.sqrt(u * u + v * v)
            d = (q - 1.0) * minr
            a = alpha * (1.0 - smooth(-soft, soft, d))
            if a > 0.003:
                i = row + x * 3
                if a >= 1.0:
                    px[i] = r; px[i + 1] = g; px[i + 2] = b
                else:
                    ia = 1.0 - a
                    px[i] = int(px[i] * ia + r * a)
                    px[i + 1] = int(px[i + 1] * ia + g * a)
                    px[i + 2] = int(px[i + 2] * ia + b * a)


def circle(cx, cy, rad, c1, c2=None, alpha=1.0, soft=1.6):
    ellipse(cx, cy, rad, rad, c1, c2, alpha, 0.0, soft)


def capsule(x1, y1, x2, y2, rad, c1, c2=None, alpha=1.0, soft=1.6):
    if c2 is None:
        c2 = c1
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy
    ext = rad + soft + 2
    xa = max(0, int(min(x1, x2) - ext)); xb = min(W - 1, int(max(x1, x2) + ext))
    ya = max(0, int(min(y1, y2) - ext)); yb = min(H - 1, int(max(y1, y2) + ext))
    for y in range(ya, yb + 1):
        t = clamp((y - ya) / max(1, yb - ya))
        r, g, b = lerp_c(c1, c2, t)
        for x in range(xa, xb + 1):
            s = clamp(((x - x1) * vx + (y - y1) * vy) / L2) if L2 else 0.0
            dx = x - (x1 + vx * s)
            dy = y - (y1 + vy * s)
            d = math.sqrt(dx * dx + dy * dy) - rad
            a = alpha * (1.0 - smooth(-soft, soft, d))
            if a > 0.003:
                blend(x, y, r, g, b, a)


def rrect(cx, cy, w, h, rad, c1, c2=None, alpha=1.0, rot=0.0, soft=1.6):
    if c2 is None:
        c2 = c1
    if alpha <= 0.0:
        return
    cr = math.cos(rot); sr = math.sin(rot)
    hw, hh = w / 2.0, h / 2.0
    ext_x = abs(hw * cr) + abs(hh * sr) + soft + 2
    ext_y = abs(hw * sr) + abs(hh * cr) + soft + 2
    x0 = max(0, int(cx - ext_x)); x1 = min(W - 1, int(cx + ext_x))
    y0 = max(0, int(cy - ext_y)); y1 = min(H - 1, int(cy + ext_y))
    for y in range(y0, y1 + 1):
        dy = y - cy
        t = clamp((y - (cy - hh)) / (2 * hh))
        r, g, b = lerp_c(c1, c2, t)
        for x in range(x0, x1 + 1):
            dx = x - cx
            u = abs(dx * cr + dy * sr) - (hw - rad)
            v = abs(-dx * sr + dy * cr) - (hh - rad)
            ax = max(u, 0.0); ay = max(v, 0.0)
            d = math.sqrt(ax * ax + ay * ay) + min(max(u, v), 0.0) - rad
            a = alpha * (1.0 - smooth(-soft, soft, d))
            if a > 0.003:
                blend(x, y, r, g, b, a)


def polygon(pts, c1, c2=None, alpha=1.0, soft=1.6):
    if c2 is None:
        c2 = c1
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    m = soft + 3
    x0 = max(0, int(min(xs) - m)); x1 = min(W - 1, int(max(xs) + m))
    y0 = max(0, int(min(ys) - m)); y1 = min(H - 1, int(max(ys) + m))
    n = len(pts)
    for y in range(y0, y1 + 1):
        t = clamp((y - min(ys)) / max(1.0, max(ys) - min(ys)))
        r, g, b = lerp_c(c1, c2, t)
        for x in range(x0, x1 + 1):
            inside = False
            dmin = 1e9
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                vx, vy = bx - ax, by - ay
                L2 = vx * vx + vy * vy
                s = clamp(((x - ax) * vx + (y - ay) * vy) / L2) if L2 else 0.0
                dx = x - (ax + vx * s); dy = y - (ay + vy * s)
                dd = dx * dx + dy * dy
                if dd < dmin:
                    dmin = dd
                if (ay > y) != (by > y):
                    if x < ax + (y - ay) * vx / vy:
                        inside = not inside
            d = math.sqrt(dmin) * (-1.0 if inside else 1.0)
            a = alpha * (1.0 - smooth(-soft, soft, d))
            if a > 0.003:
                blend(x, y, r, g, b, a)


def polyline(pts, rad, color, alpha=1.0):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                rad, color, color, alpha)


def arc_pts(cx, cy, rx, ry, a0, a1, n=28):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ---------------------------------------------------------------- palette
CREAM = (255, 243, 222)
TEAL = (64, 166, 168)
TEAL_D = (38, 120, 130)
TEAL_L = (140, 216, 208)
ORANGE = (244, 141, 74)
CORAL = (240, 110, 92)
INK = (52, 44, 48)
WHITE = (255, 252, 246)
FLOUR = (255, 251, 242)


def draw_bread(cx, cy, rx, ry, rot):
    """Lopsided sourdough: one side swollen, the other pinched flat."""
    cr = math.cos(rot); sr = math.sin(rot)
    ext = rx * 1.35 + 4
    x0 = max(0, int(cx - ext)); x1 = min(W - 1, int(cx + ext))
    y0 = max(0, int(cy - ext)); y1 = min(H - 1, int(cy + ext))
    crust_hi = (238, 176, 96)
    crust_mid = (205, 126, 58)
    crust_lo = (150, 82, 38)
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            q = math.sqrt(u * u + v * v)
            if q > 1.45:
                continue
            th = math.atan2(v, u)
            # swollen upper-left lobe, deflated pinched lower-right side,
            # flatter base: gloriously lopsided, not a tidy oval
            bound = (1.0
                     + 0.30 * math.cos(th + 2.45)
                     + 0.11 * math.cos(2 * th + 0.7)
                     + 0.06 * math.cos(3 * th - 0.9)
                     - 0.26 * max(0.0, math.cos(th - 0.30)) ** 2
                     - 0.10 * max(0.0, math.sin(th)) ** 3)
            d = (q - bound) * ry
            a = 1.0 - smooth(-1.8, 1.8, d)
            if a <= 0.003:
                continue
            # shading: light from upper-left, darker toward rim/bottom
            light = clamp(0.92 - 0.62 * v - 0.28 * u
                          - 0.85 * max(0.0, q - 0.72))
            if light > 0.5:
                r, g, b = lerp_c(crust_mid, crust_hi, (light - 0.5) * 2)
            else:
                r, g, b = lerp_c(crust_lo, crust_mid, light * 2)
            blend(x, y, r, g, b, a)
    # flour dusting patches on the crust
    ellipse(cx - 150, cy - 88, 120, 40, FLOUR, FLOUR, 0.34, rot - 0.25, 26)
    ellipse(cx + 60, cy - 112, 95, 32, FLOUR, FLOUR, 0.28, rot - 0.1, 24)
    ellipse(cx - 235, cy - 20, 62, 30, FLOUR, FLOUR, 0.22, rot + 0.4, 22)
    ellipse(cx + 185, cy - 55, 58, 26, FLOUR, FLOUR, 0.20, rot, 20)
    # toasted blotches for a baked, uneven crust
    ellipse(cx - 190, cy + 55, 95, 52, (172, 96, 44), (172, 96, 44),
            0.30, rot + 0.3, 34)
    ellipse(cx + 120, cy + 80, 110, 48, (164, 88, 40), (164, 88, 40),
            0.28, rot - 0.15, 34)
    ellipse(cx + 235, cy - 5, 55, 40, (150, 78, 36), (150, 78, 36),
            0.30, rot + 0.5, 26)
    # scoring slashes: short diagonal opened cuts following the tilt,
    # each a curved tapered chain with a thin toasted lip underneath
    for (sx, sy, ln) in [(-185, -58, 112), (-62, -96, 130),
                         (66, -92, 114), (182, -62, 86)]:
        wx = cx + sx * cr - sy * sr
        wy = cy + sx * sr + sy * cr
        ang = rot - 0.88
        ex = wx + ln * math.cos(ang)
        ey = wy + ln * math.sin(ang)
        # perpendicular for the gentle curve of the cut
        qx, qy = -math.sin(ang), math.cos(ang)
        steps = 16
        for pass_i, (off, col, al, wid) in enumerate(
                [(5, (140, 76, 34), 0.55, 9), (0, (246, 216, 164), 0.95, 8)]):
            for i in range(steps):
                t0 = i / steps; t1 = (i + 1) / steps
                taper = math.sin(math.pi * clamp((t0 + t1) / 2)) ** 0.55
                bow0 = 7 * math.sin(math.pi * t0)
                bow1 = 7 * math.sin(math.pi * t1)
                capsule(wx + (ex - wx) * t0 + qx * (bow0 + off),
                        wy + (ey - wy) * t0 + qy * (bow0 + off),
                        wx + (ex - wx) * t1 + qx * (bow1 + off),
                        wy + (ey - wy) * t1 + qy * (bow1 + off),
                        2.5 + wid * taper, col, col, al)
    # warm sheen
    ellipse(cx - 120, cy - 105, 170, 50, (255, 220, 160), (255, 220, 160),
            0.20, rot - 0.3, 40)


def flour_splotch(cx, cy, scale, alpha=0.85):
    ellipse(cx, cy, 34 * scale, 17 * scale, FLOUR, FLOUR, alpha, 0.3, 10)
    ellipse(cx + 26 * scale, cy + 6 * scale, 22 * scale, 12 * scale,
            FLOUR, FLOUR, alpha * 0.8, -0.4, 9)
    ellipse(cx - 28 * scale, cy + 8 * scale, 19 * scale, 11 * scale,
            FLOUR, FLOUR, alpha * 0.75, 0.5, 9)


def dust_cloud(cx, cy, scale, alpha=0.5):
    for (ox, oy, r) in [(0, 0, 30), (-32, 8, 21), (32, 9, 23),
                        (-14, -16, 19), (16, -14, 17), (0, 16, 20)]:
        circle(cx + ox * scale, cy + oy * scale, r * scale,
               FLOUR, FLOUR, alpha, soft=16 * scale)


def sparkle(cx, cy, s, color=(255, 205, 110), alpha=0.95):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rad = s if i % 2 == 0 else s * 0.30
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color, color, alpha, soft=1.2)


def main():
    # ---------------------------------------------------------- background
    fill_bg((252, 231, 196), (246, 205, 155))
    # soft vignette glow upper centre
    ellipse(512, 330, 620, 520, (255, 240, 210), (255, 240, 210), 0.35, 0, 170)

    # window (left) with morning light
    rrect(168, 268, 232, 330, 90, (255, 248, 224), (255, 226, 168), 1.0)
    rrect(168, 268, 232, 330, 90, (214, 154, 96), (214, 154, 96), 0.0)
    # window frame ring: draw inner pane over a frame-coloured slab
    # (slab first would be cleaner; emulate by border capsules)
    polyline(arc_pts(168, 190, 104, 78, math.pi, 2 * math.pi), 9, (196, 132, 80))
    capsule(64, 190, 64, 420, 9, (196, 132, 80))
    capsule(272, 190, 272, 420, 9, (196, 132, 80))
    capsule(56, 428, 280, 428, 10, (196, 132, 80))
    capsule(168, 118, 168, 428, 7, (214, 154, 96))
    capsule(64, 300, 272, 300, 7, (214, 154, 96))
    circle(122, 205, 34, (255, 214, 120), (255, 214, 120), 0.9, soft=20)
    # light spill
    polygon([(90, 430), (280, 430), (560, 800), (250, 800)],
            (255, 236, 190), (255, 236, 190), 0.20, soft=30)

    # shelf (right) with jars, kept quiet
    capsule(760, 300, 986, 300, 10, (186, 124, 78))
    capsule(760, 452, 986, 452, 10, (186, 124, 78))
    for (jx, jy, jw, jh, jc) in [(812, 256, 62, 80, (232, 168, 110)),
                                 (892, 248, 54, 96, (168, 205, 196)),
                                 (958, 262, 44, 68, (240, 190, 130)),
                                 (820, 408, 70, 80, (240, 200, 150)),
                                 (918, 414, 58, 68, (214, 150, 110))]:
        rrect(jx, jy, jw, jh, 14, jc, lerp_c(jc, (120, 80, 50), 0.25), 0.92)
        rrect(jx, jy - jh / 2 - 6, jw * 0.7, 16, 7, (150, 98, 62),
              (150, 98, 62), 0.92)
        ellipse(jx - jw * 0.22, jy - 8, 8, jh * 0.3, WHITE, WHITE, 0.35, 0, 8)

    # floor: warm planks
    fill_bg((222, 166, 108), (196, 132, 78), 792, H)
    capsule(0, 792, W, 792, 4, (176, 116, 70), (176, 116, 70), 0.8)
    for fy in (852, 918, 978):
        capsule(0, fy, W, fy, 3, (178, 120, 72), (178, 120, 72), 0.45)
    for (fx, fy) in [(180, 852), (640, 852), (420, 918), (860, 918), (260, 978)]:
        capsule(fx, fy - 30, fx, fy + 30, 3, (178, 120, 72), (178, 120, 72), 0.4)

    # soft shadow + flour spill on floor
    ellipse(520, 928, 265, 42, (120, 74, 44), (120, 74, 44), 0.38, 0, 34)
    ellipse(505, 920, 215, 34, FLOUR, FLOUR, 0.55, 0, 22)
    ellipse(360, 938, 95, 20, FLOUR, FLOUR, 0.45, 0, 18)
    ellipse(672, 934, 105, 21, FLOUR, FLOUR, 0.45, 0, 18)
    for (fx, fy, fr) in [(300, 905, 13), (742, 908, 15), (610, 952, 11),
                         (408, 958, 12), (700, 878, 9), (330, 872, 8)]:
        circle(fx, fy, fr, FLOUR, FLOUR, 0.5, soft=9)

    # ---------------------------------------------------------- robot legs
    # planted leg (viewer left), straining straight under the weight
    capsule(470, 838, 454, 902, 21, TEAL_D, TEAL)
    # lifted leg (viewer right), kicked up sideways for balance
    capsule(568, 834, 652, 862, 21, TEAL_D, TEAL)
    capsule(652, 862, 640, 922, 19, TEAL_D, TEAL)
    # feet: chunky coral shoes (one planted, one dangling mid-air)
    ellipse(440, 918, 54, 26, CORAL, (205, 78, 66), 1.0, -0.06)
    ellipse(440, 932, 54, 13, (170, 58, 52), (170, 58, 52), 1.0, -0.06)
    ellipse(640, 938, 50, 25, CORAL, (205, 78, 66), 1.0, 0.55)
    ellipse(622, 954, 46, 12, (170, 58, 52), (170, 58, 52), 1.0, 0.55)
    flour_splotch(432, 906, 0.55, 0.7)

    # ---------------------------------------------------------- torso
    # little round body leaning away from the loaf's heavy side
    ellipse(512, 768, 130, 112, TEAL_L, TEAL_D, 1.0, 0.10)
    ellipse(476, 738, 62, 70, (196, 238, 228), (196, 238, 228), 0.5, 0.2, 30)
    # apron skirt peeking out below the loaf
    polygon([(424, 742), (602, 734), (638, 858), (398, 868)],
            (255, 248, 232), (240, 222, 192), 1.0)
    rrect(518, 816, 94, 58, 16, (250, 236, 210), (238, 218, 184), 1.0, 0.02)
    polyline([(474, 792), (562, 790), (560, 840), (476, 842)], 4,
              (224, 178, 128), 0.8)                            # pocket stitch
    flour_splotch(462, 842, 0.8, 0.75)
    flour_splotch(592, 792, 0.6, 0.65)

    # skinny arms straining up to grip the loaf (hands drawn over crust)
    capsule(404, 712, 288, 664, 19, TEAL_D, TEAL)   # left upper arm
    capsule(288, 664, 254, 590, 17, TEAL_D, TEAL)   # left forearm up
    capsule(622, 704, 756, 716, 19, TEAL_D, TEAL)   # right upper arm
    capsule(756, 716, 814, 698, 17, TEAL_D, TEAL)   # right forearm

    # ---------------------------------------------------------- head
    rrect(500, 566, 56, 48, 14, TEAL_D, TEAL_D)     # neck
    # ear knobs
    circle(336, 340, 34, ORANGE, (216, 106, 50))
    circle(336, 340, 17, (255, 196, 130), (255, 196, 130))
    circle(678, 322, 34, ORANGE, (216, 106, 50))
    circle(678, 322, 17, (255, 196, 130), (255, 196, 130))
    # big round head, tilted toward the heavy side, well above the loaf
    ellipse(506, 338, 180, 164, TEAL_L, TEAL, 1.0, 0.07)
    ellipse(450, 264, 96, 60, (210, 244, 236), (210, 244, 236), 0.55, -0.4, 34)
    # cream face plate
    ellipse(506, 360, 148, 130, (255, 246, 226), (250, 228, 196), 1.0, 0.07)
    # flour smears on the shell (heavier dusting so it reads at a glance)
    flour_splotch(390, 248, 1.15, 0.92)
    flour_splotch(624, 254, 0.95, 0.85)
    flour_splotch(352, 420, 0.8, 0.8)
    ellipse(506, 206, 70, 20, FLOUR, FLOUR, 0.5, 0.05, 16)

    # antenna poking out beside the hat, ball wobbling with effort
    capsule(638, 216, 702, 126, 8, TEAL_D, TEAL_D)
    circle(708, 116, 24, CORAL, (205, 78, 66))
    circle(699, 107, 8, (255, 210, 190), (255, 210, 190), 0.9, soft=4)
    polyline(arc_pts(708, 116, 44, 40, -2.4, -1.2), 5, (214, 154, 96), 0.7)
    polyline(arc_pts(708, 116, 60, 54, -2.5, -1.1), 5, (214, 154, 96), 0.45)

    # chef hat, tilted and flour-dusted
    ellipse(466, 146, 128, 80, WHITE, (238, 226, 206), 1.0, -0.14)
    circle(380, 176, 62, WHITE, (240, 228, 208))
    circle(554, 164, 66, WHITE, (240, 228, 208))
    circle(468, 108, 72, WHITE, (242, 232, 214))
    ellipse(428, 100, 52, 30, (255, 255, 255), (255, 255, 255), 0.8, -0.3, 18)
    rrect(474, 212, 240, 58, 24, (252, 244, 228), (232, 216, 190), 1.0, -0.10)
    flour_splotch(418, 146, 1.0, 0.9)
    flour_splotch(538, 118, 0.75, 0.8)
    ellipse(474, 202, 86, 16, FLOUR, FLOUR, 0.6, -0.1, 12)

    # ---------------------------------------------------------- face
    # proud-anxious brows, raised high
    polyline(arc_pts(442, 302, 40, 26, math.pi * 1.08, math.pi * 1.92), 8, INK)
    polyline(arc_pts(568, 294, 40, 26, math.pi * 1.08, math.pi * 1.92), 8, INK)
    # big glossy eyes glancing sideways-down at the bread (viewer right)
    for (ex, ey) in [(442, 352), (568, 344)]:
        ellipse(ex, ey, 38, 47, (255, 255, 255), (238, 232, 224), 1.0)
        circle(ex + 14, ey + 12, 21, INK, INK)
        circle(ex + 21, ey + 2, 8, WHITE, WHITE, 1.0, soft=3)
        circle(ex + 7, ey + 22, 4.5, WHITE, WHITE, 0.9, soft=2)
    # blush
    ellipse(396, 416, 34, 19, (250, 158, 138), (250, 158, 138), 0.75, 0, 14)
    ellipse(616, 408, 34, 19, (250, 158, 138), (250, 158, 138), 0.75, 0, 14)
    # flour nose smudge + proud open smile
    ellipse(508, 398, 17, 12, FLOUR, FLOUR, 0.9, 0.2, 6)
    ellipse(508, 428, 34, 24, (150, 62, 58), (150, 62, 58), 1.0, 0, 3)
    ellipse(508, 438, 21, 11, (240, 128, 120), (240, 128, 120), 1.0, 0, 3)
    polyline(arc_pts(508, 412, 46, 34, 0.30, math.pi - 0.30), 9, INK)
    ellipse(508, 412, 40, 12, (255, 246, 226), (255, 246, 226), 1.0, 0, 4)
    # a bead of effort
    ellipse(652, 282, 11, 17, (150, 210, 230), (110, 180, 220), 0.95, 0.3, 3)
    circle(648, 274, 4, WHITE, WHITE, 0.9, soft=2)

    # ---------------------------------------------------------- the loaf
    # held like a trophy at chest height, sagging heavily to viewer-right,
    # far bigger than the robot's head
    draw_bread(548, 672, 312, 170, 0.24)

    # hands gripping the crust, fingers curled over the edge
    for (hx, hy) in [(250, 596), (820, 700)]:
        circle(hx, hy, 35, TEAL_L, TEAL)
        for k in range(3):
            capsule(hx - 16 + k * 16, hy - 24, hx - 12 + k * 16, hy + 6,
                    8, TEAL, TEAL_D)
        ellipse(hx - 10, hy - 18, 15, 9, (214, 246, 238), (214, 246, 238),
                0.7, -0.4, 6)
        flour_splotch(hx, hy + 16, 0.5, 0.7)

    # ---------------------------------------------------------- flour air
    dust_cloud(240, 452, 0.95, 0.40)
    dust_cloud(822, 512, 0.8, 0.36)
    dust_cloud(668, 206, 0.6, 0.32)
    dust_cloud(330, 776, 0.7, 0.28)
    for (dx, dy, dr) in [(196, 600, 7), (872, 392, 8), (752, 150, 6),
                         (286, 210, 6), (890, 700, 7), (156, 720, 6),
                         (660, 852, 6), (380, 892, 5), (786, 800, 5)]:
        circle(dx, dy, dr, FLOUR, FLOUR, 0.75, soft=4)
    sparkle(178, 540, 26)
    sparkle(884, 566, 30)
    sparkle(800, 262, 20, alpha=0.8)
    sparkle(296, 104, 18, alpha=0.75)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        write_png(os.path.join(out_dir, "entry.png"))
    except OSError:
        out_dir = os.path.join(".", "output")
        os.makedirs(out_dir, exist_ok=True)
        write_png(os.path.join(out_dir, "entry.png"))
