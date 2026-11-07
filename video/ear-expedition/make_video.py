#!/usr/bin/env python3
"""귀 속 대탐험 — pixel-art 2D animation generator.

A teddy bear explorer climbs a sleeping giant's auricle, digs through earwax
in the ear canal, opens a door in the eardrum, climbs the ossicles and enters
the cochlea.

Everything (sprites, backgrounds, chiptune music, SFX) is generated
procedurally. Requires: python3, numpy, Pillow, ffmpeg, Unifont.

    python3 make_video.py            # -> ear_expedition.mp4
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 320, 180          # logical pixel canvas
SCALE = 4                # 1280x720 output
FPS = 12                 # choppy on purpose: retro feel
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ear_expedition.mp4")
FONT_PATH = "/usr/share/fonts/opentype/unifont/unifont.otf"
FONT = ImageFont.truetype(FONT_PATH, 16)
FONT_TOP = FONT.getbbox("가Mg")[1]

random.seed(7)
np.random.seed(7)

YY, XX = np.mgrid[0:H, 0:W]
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
THR = (BAYER4[YY % 4, XX % 4] + 0.5) / 16.0
CHECK = (XX + YY) % 2 == 0

# ---------------------------------------------------------------- palette
K = (34, 20, 14)
SKIN = (240, 190, 150)
SKIN_HI = (252, 218, 186)
SKIN_SH = (218, 158, 122)
SKIN_DK = (178, 112, 92)
SKIN_LN = (140, 78, 64)
HOLE = (70, 22, 30)
HOLE_DK = (36, 8, 14)
FLESH = (196, 92, 100)
FLESH_LT = (232, 140, 140)
FLESH_DK = (128, 46, 60)
WAX = (214, 158, 40)
WAX_LT = (248, 206, 92)
WAX_DK = (146, 96, 22)
BONE = (236, 226, 196)
BONE_SH = (192, 176, 140)
BONE_DK = (120, 104, 80)
MEMB = (206, 206, 222)
MEMB_HI = (240, 240, 250)
MEMB_DK = (150, 150, 176)

PAL = {
    "k": K, "b": (160, 102, 58), "l": (224, 174, 120), "h": (224, 206, 142),
    "H": (172, 152, 92), "v": (112, 126, 60), "V": (80, 92, 40), "e": (8, 8, 8),
    "n": (52, 28, 18), "r": (156, 66, 42), "R": (112, 44, 28),
    "y": (255, 244, 120), "w": (255, 255, 255),
}

# ---------------------------------------------------------------- bear sprites (16x20)
HEAD = [
    "....kkkkkk......",
    "...khhhhhhk.....",
    "..khhhhhhhyk....",
    "..khHHHHHHhk....",
    "kkkkkkkkkkkkkk..",
    "kbbkbbbbbbbbk...",
    "kbkbbbbbbbebk...",
    ".kbbbbbbbbblkk..",
    "..kbbbbbbllllnk.",
    "...kkbbbblllkk..",
]
BODY_WALK_A = [
    "...kkkvvvvvk....",
    "..krrkvvvvvbk...",
    "..krrkvVvvvbk...",
    "..krrkvvvvvbk...",
    "..kkkkvVvvvlk...",
    "....kvvvvvkk....",
    "....kbbkkbbk....",
    "...kbbk..kbbk...",
    "...kllk..kllk...",
    "...kkkk..kkkk...",
]
BODY_WALK_B = [
    "...kkkvvvvvk....",
    "..krrkvvvvbk....",
    "..krrkvVvvbk....",
    "..krrkvvvvlk....",
    "..kkkkvVvvvk....",
    "....kvvvvvk.....",
    ".....kbbbbk.....",
    ".....kbbbbk.....",
    ".....kllllk.....",
    ".....kkkkkk.....",
]
BODY_NOARM_A = [
    "...kkkvvvvvk....",
    "..krrkvvvvvk....",
    "..krrkvVvvvk....",
    "..krrkvvvvvk....",
    "..kkkkvVvvvk....",
    "....kvvvvvkk....",
    "....kbbkkbbk....",
    "...kbbk..kbbk...",
    "...kllk..kllk...",
    "...kkkk..kkkk...",
]
BODY_NOARM_B = [
    "...kkkvvvvvk....",
    "..krrkvvvvvk....",
    "..krrkvVvvvk....",
    "..krrkvvvvvk....",
    "..kkkkvVvvvk....",
    "....kvvvvvk.....",
    ".....kbbbbk.....",
    ".....kbbbbk.....",
    ".....kllllk.....",
    ".....kkkkkk.....",
]
SIDE_A = HEAD + BODY_WALK_A
SIDE_B = HEAD + BODY_WALK_B
SIDE_NA_A = HEAD + BODY_NOARM_A
SIDE_NA_B = HEAD + BODY_NOARM_B

BACK_BASE = [
    "................",
    "......kkkk......",
    ".....khhhhk.....",
    "....khhhhhhk....",
    "...kHHHHHHHHk...",
    "..kkkkkkkkkkkk..",
    "..kbkbbbbbbkbk..",
    "...kbbbbbbbbk...",
    "....kbbbbbbk....",
    "....kkrrrrkk....",
    "...kvrrrrrrvk...",
    "...kvrRRRRrvk...",
    "...kvrrrrrrvk...",
    "...kvkkkkkkvk...",
    "....kvvvvvvk....",
    "....kbbbbbbk....",
    "....kbbkkbbk....",
    "....kbbkkbbk....",
    "....kllkkllk....",
    "....kkkkkkkk....",
]


def make_back(left_up, right_up, left_leg_up=False, right_leg_up=False):
    g = [list(r) for r in BACK_BASE]

    def arm(x0, up):
        ys, paw, cap = (range(2, 11), 2, 1) if up else (range(10, 15), 14, 15)
        for y in ys:
            g[y][x0], g[y][x0 + 1], g[y][x0 + 2] = "k", "b", "k"
        g[paw][x0 + 1] = "l"
        g[cap][x0 + 1] = "k"

    def leg(x0, up):
        if not up:
            return
        new = ["kllk", "kkkk", "....", "...."]
        for j, y in enumerate(range(16, 20)):
            for i in range(4):
                g[y][x0 + i] = new[j][i]

    arm(1, left_up)
    arm(12, right_up)
    leg(4, left_leg_up)
    leg(8, right_leg_up)
    return ["".join(r) for r in g]


CLIMB_A = make_back(True, False, right_leg_up=True)
CLIMB_B = make_back(False, True, left_leg_up=True)
ROPE = make_back(True, True)

MINI_A = ["..kk...", ".khhk..", "kkkkkk.", ".kbbek.", ".kvvk..", ".kbbk..", ".k..k.."]
MINI_B = ["..kk...", ".khhk..", "kkkkkk.", ".kbbek.", ".kvvk..", ".kbbk..", "..kk..."]


def blit(img, rows, x, y, flip=False, clip_bottom=None, allow=None):
    px = img.load()
    w = len(rows[0])
    x, y = int(round(x)), int(round(y))
    for j, row in enumerate(rows):
        yy = y + j
        if yy < 0 or yy >= H or (clip_bottom is not None and yy >= clip_bottom):
            continue
        for i, c in enumerate(row):
            if c == ".":
                continue
            xx = x + (w - 1 - i if flip else i)
            if 0 <= xx < W and (allow is None or allow(xx, yy)):
                px[xx, yy] = PAL[c]


def bear(img, rows, fx, fy, right=True, **kw):
    """Draw a 16x20 bear sprite with its feet centred at (fx, fy)."""
    blit(img, rows, fx - 8, fy - 20, flip=not right, **kw)


def bear_center(img, rows, cx, cy, **kw):
    blit(img, rows, cx - 8, cy - 10, **kw)


def side_arm(img, fx, fy, right, angle, tool=None):
    """Arm for the no-arm side sprites. angle: 0=forward, -90=up (deg)."""
    d = ImageDraw.Draw(img)
    x0, y0 = int(round(fx)) - 8, int(round(fy)) - 20
    sx = x0 + (10 if right else 5)
    sy = y0 + 11
    dr = 1 if right else -1
    a = math.radians(angle)
    dx, dy = math.cos(a) * dr, math.sin(a)
    ex, ey = sx + dx * 5, sy + dy * 5
    d.line([(sx, sy), (ex, ey)], fill=K, width=3)
    d.line([(sx, sy), (ex, ey)], fill=PAL["b"], width=1)
    if tool == "pick":
        hx, hy = ex + dx * 9, ey + dy * 9
        d.line([(ex, ey), (hx, hy)], fill=(110, 66, 30), width=2)
        px_, py_ = -dy, dx
        d.line([(hx + px_ * 4, hy + py_ * 4), (hx - px_ * 3, hy - py_ * 3)], fill=K, width=3)
        d.line([(hx + px_ * 4, hy + py_ * 4), (hx - px_ * 3, hy - py_ * 3)], fill=(196, 200, 214), width=1)
    d.rectangle([ex - 1, ey - 1, ex, ey], fill=PAL["l"])


# ---------------------------------------------------------------- text helpers
def text_img(s, color=(255, 255, 255), outline=(0, 0, 0), scale=1):
    l, _, r, _ = FONT.getbbox(s)
    im = Image.new("RGBA", (r - l + 4, 20), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.fontmode = "1"
    ox, oy = 2 - l, 2 - FONT_TOP
    if outline:
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                if ddx or ddy:
                    dr.text((ox + ddx, oy + ddy), s, font=FONT, fill=outline + (255,))
    dr.text((ox, oy), s, font=FONT, fill=tuple(color) + (255,))
    if scale > 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return im


def draw_text(img, s, x, y, color=(255, 255, 255), outline=(0, 0, 0), scale=1, center=False):
    t = text_img(s, color, outline, scale)
    if center:
        x -= t.width // 2
    img.paste(t, (int(x), int(y)), t)


def speech(img, s, x, y):
    t = text_img(s, (20, 20, 20), None)
    w, h = t.width + 4, t.height
    x0, y0 = int(x - w // 2), int(y - h)
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x0 + w, y0 + h - 2], fill=(255, 255, 255), outline=K)
    d.polygon([(x - 3, y0 + h - 2), (x + 2, y0 + h - 2), (x - 2, y0 + h + 3)], fill=(255, 255, 255))
    d.line([(x - 3, y0 + h - 1), (x - 2, y0 + h + 3), (x + 2, y0 + h - 1)], fill=K)
    img.paste(t, (x0 + 2, y0), t)


def caption(img, s):
    arr = np.array(img)
    bar = YY >= 161
    arr[bar & CHECK] = 0
    arr[bar & ~CHECK] = (arr[bar & ~CHECK] * 0.35).astype(np.uint8)
    img = Image.fromarray(arr)
    draw_text(img, s, W // 2, 161, color=(255, 236, 160), center=True)
    return img


# ---------------------------------------------------------------- numpy painting helpers
def ell(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2


def paint(arr, mask, color):
    arr[mask] = color


def dpaint(arr, mask, color, t):
    """Ordered-dither paint: covers fraction t (scalar or array) of mask."""
    arr[mask & (np.broadcast_to(t, mask.shape) > THR)] = color


def outline(mask):
    inner = mask.copy()
    inner[1:, :] &= mask[:-1, :]
    inner[:-1, :] &= mask[1:, :]
    inner[:, 1:] &= mask[:, :-1]
    inner[:, :-1] &= mask[:, 1:]
    return mask & ~inner


def dither_gradient(h, w, colors, yy=None, xx=None):
    yy = np.arange(h)[:, None] if yy is None else yy
    xx = np.arange(w)[None, :] if xx is None else xx
    t = (np.broadcast_to(yy, (h, w)) / max(h - 1, 1)) * (len(colors) - 1)
    idx = np.floor(t).astype(int)
    thr = (BAYER4[np.broadcast_to(yy, (h, w)) % 4, np.broadcast_to(xx, (h, w)) % 4] + 0.5) / 16
    i = np.clip(idx + ((t - idx) > thr), 0, len(colors) - 1)
    return np.array(colors, np.uint8)[i]


STARS = [(random.randrange(W), random.randrange(0, 90), random.random() * 6.28) for _ in range(60)]


def draw_stars(arr, i, ymax=90, keep=None):
    for x, y, ph in STARS:
        if y >= ymax or (keep is not None and not keep[y, x]):
            continue
        v = 0.5 + 0.5 * math.sin(i * 0.5 + ph)
        if v > 0.35:
            c = int(150 + 105 * v)
            arr[y, x] = (c, c, min(255, c + 20))


# ---------------------------------------------------------------- timeline / output
FRAMES = []
EVENTS = []
CUR = 0


def sfx(name):
    EVENTS.append((CUR, name))


def scene(fn, n, fin=3, fout=3):
    global CUR
    for i in range(n):
        arr = np.array(fn(i, n).convert("RGB"))
        k = 1.0
        if i < fin:
            k = (i + 1) / (fin + 1)
        if i >= n - fout:
            k = min(k, (n - i) / (fout + 1))
        if k < 1:
            arr = (arr * k).astype(np.uint8)
        FRAMES.append(arr.tobytes())
        CUR += 1


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


# ================================================================ SCENE 0: title
def s0(i, n):
    arr = dither_gradient(H, W, [(10, 10, 30), (24, 20, 60), (44, 30, 90)])
    draw_stars(arr, i, ymax=180)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    # tiny ear-shaped emblem
    d.rectangle([0, 160, W, H], fill=(30, 24, 64))
    d.line([(0, 160), (W, 160)], fill=(90, 80, 150))
    draw_text(img, "귀 속 대탐험", W // 2, 26 + int(2 * math.sin(i * 0.4)), color=(255, 214, 110), scale=2, center=True)
    draw_text(img, "~ 탐험가 곰돌이의 모험 ~", W // 2, 78, color=(200, 220, 255), center=True)
    fx, fy = 160, 160
    bear(img, SIDE_NA_A, fx, fy)
    side_arm(img, fx, fy, True, -130 + 30 * math.sin(i * 0.9))
    if (i // 4) % 2 == 0 and i > 10:
        draw_text(img, "▶ START", W // 2, 104, color=(255, 255, 255), center=True)
    if i == 12:
        sfx("sparkle")
    return img


# ================================================================ SCENE 1: sleeping giant
def build_s1():
    arr = dither_gradient(H, W, [(24, 24, 60), (48, 40, 96), (96, 64, 128), (190, 100, 120), (245, 160, 110)])
    cx, cy, rx, ry = 218, 122, 150, 104
    head = ell(cx, cy, rx, ry) < 1
    u, v = (XX - cx) / rx, (YY - cy) / ry
    paint(arr, head, SKIN)
    dpaint(arr, head & (v > 0.2), SKIN_SH, np.clip((v - 0.2) * 2.5, 0, 1))
    dpaint(arr, head & (ell(262, 66, 34, 16) < 1), SKIN_HI, 0.4)
    hair = head & ((u < -0.42 + 0.06 * np.sin(v * 14)) | (v < -0.62 + 0.05 * np.sin(u * 18)))
    paint(arr, hair, (70, 44, 34))
    paint(arr, hair & ((XX * 2 + YY) % 9 == 0), (110, 72, 50))
    paint(arr, outline(head), SKIN_LN)
    paint(arr, outline(hair) & head & ~outline(head), (50, 30, 24))
    # ear (small, mid-head)
    ex, ey = 186, 106
    ear = (ell(ex, ey, 22, 30) < 1) | (ell(ex + 4, ey + 26, 11, 9) < 1)
    paint(arr, ear, SKIN)
    dpaint(arr, ear & (ell(ex, ey, 22, 30) > 0.6) & (YY < ey), SKIN_HI, 0.6)
    concha = ell(ex - 3, ey + 3, 11, 13) < 1
    paint(arr, concha, SKIN_DK)
    paint(arr, ell(ex - 5, ey + 4, 4, 6) < 1, HOLE)
    paint(arr, outline(ear), SKIN_LN)
    # blush
    dpaint(arr, ell(298, 116, 12, 5) < 1, (240, 140, 140), 0.5)
    # grass
    g = YY >= 152
    arr[g] = dither_gradient(H, W, [(60, 140, 60), (40, 110, 50), (30, 80, 40)])[g]
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    d.arc([284, 88, 310, 104], 10, 170, fill=(60, 34, 30), width=2)          # closed eye
    for k in range(4):
        x = 288 + k * 6
        d.line([(x, 102), (x - 1, 105)], fill=(60, 34, 30))
    d.arc([282, 72, 312, 86], 200, 340, fill=(70, 44, 34), width=2)          # brow
    for x in range(0, W, 2):
        hgt = random.choice([1, 2, 3, 2])
        d.line([(x, 152), (x, 152 - hgt)], fill=(70, 160, 70) if x % 4 else (50, 120, 50))
    for _ in range(10):
        fx_, fy_ = random.randrange(0, 150), random.randrange(156, 176)
        d.point((fx_, fy_), fill=random.choice([(255, 240, 120), (255, 160, 200), (255, 255, 255)]))
    return np.array(img)


BG1 = build_s1()


def s1(i, n):
    arr = BG1.copy()
    keep = np.all(arr == arr[0, 0], axis=-1) | (YY < 60)
    draw_stars(arr, i, ymax=70, keep=~(ell(218, 122, 150, 104) < 1))
    img = Image.fromarray(arr)
    for k in range(3):
        p = ((i + k * 12) % 36) / 36
        draw_text(img, "Z" if k != 1 else "z", 306 - p * 34 + 3 * math.sin(p * 9), 124 - p * 84,
                  color=(230, 230, 255), outline=(60, 50, 100))
    if i % 36 == 2:
        sfx("snore")
    if i < 48:
        bx = -8 + 178 * i / 48
        blit(img, MINI_A if (i // 2) % 2 == 0 else MINI_B, bx - 3, 151)
        if i % 4 == 0:
            sfx("step")
    else:
        bx = 170
        blit(img, MINI_A, bx - 3, 151)
        if 50 <= i < 66:
            draw_text(img, "!", bx - 3, 128 - (3 if i < 54 else 0), color=(255, 230, 80))
        if i == 50:
            sfx("alert")
    caption(img, "어느 날, 잠든 거인의 곁에..." if i < 38 else "탐험가 곰돌이가 나타났다!")
    return img


# ================================================================ SCENE 2: auricle climb
ECX, ECY, ERX, ERY = 172, 94, 76, 72


def build_s2():
    arr = np.zeros((H, W, 3), np.uint8)
    arr[:] = SKIN_SH
    dpaint(arr, np.ones((H, W), bool), SKIN, 0.5 + 0.3 * np.sin(XX / 40.0 + YY / 60.0))
    hair = XX < 40 + 10 * np.sin(YY / 9.0)
    paint(arr, hair, (70, 44, 34))
    paint(arr, hair & ((XX + YY * 2) % 7 == 0), (104, 70, 50))
    u, v = (XX - ECX) / ERX, (YY - ECY) / ERY
    r = np.sqrt(u * u + v * v)
    main = (r < 1) & (u > -0.75)
    lobe = ell(160, 160, 30, 20) < 1
    ear = main | lobe
    shadow = np.roll(np.roll(ear, 4, 0), 5, 1) & ~ear
    arr[shadow] = (arr[shadow] * 0.72).astype(np.uint8)
    paint(arr, ear, SKIN)
    rimzone = main & (v < 0.6) & ~((u < -0.4) & (v > -0.25))
    paint(arr, rimzone & (r > 0.93), SKIN_HI)
    dpaint(arr, rimzone & (r > 0.86) & (r <= 0.93), SKIN_HI, 0.4)
    paint(arr, rimzone & (r > 0.83) & (r <= 0.86), SKIN_DK)
    paint(arr, rimzone & (r > 0.72) & (r <= 0.83), SKIN_SH)
    dpaint(arr, rimzone & (r > 0.62) & (r <= 0.72), SKIN_HI, 0.35)
    paint(arr, rimzone & (r > 0.58) & (r <= 0.62), SKIN_SH)
    conc = ell(150, 100, 34, 30)
    paint(arr, conc < 1, SKIN_DK)
    dpaint(arr, conc < 1, SKIN_SH, np.clip((conc - 0.55) * 2, 0, 1))
    paint(arr, outline(conc < 1), SKIN_LN)
    hole = ell(140, 104, 12, 15)
    paint(arr, hole < 1, HOLE)
    paint(arr, hole < 0.55, HOLE_DK)
    trag = ell(106, 110, 10, 14) < 1
    paint(arr, trag, SKIN)
    dpaint(arr, trag & (XX < 104), SKIN_HI, 0.6)
    paint(arr, outline(trag), SKIN_LN)
    anti = ell(152, 132, 12, 7) < 1
    paint(arr, anti, SKIN)
    paint(arr, outline(anti) & (YY < 132), SKIN_LN)
    dpaint(arr, lobe & (YY > 165), SKIN_SH, 0.5)
    paint(arr, outline(ear) & (u > -0.73), SKIN_LN)
    dpaint(arr, ear & (u < -0.62), SKIN_SH, np.clip((-0.62 - u) * 9, 0, 1))
    return arr


BG2 = build_s2()


def rim(a_deg, rr):
    a = math.radians(a_deg)
    return ECX + ERX * rr * math.cos(a), ECY + ERY * rr * math.sin(a)


def s2(i, n):
    img = Image.fromarray(BG2.copy())
    d = ImageDraw.Draw(img)
    if i < 14:                                            # walk in from the right
        fx = lerp(335, 220, i / 14)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, 172, right=False)
        if i % 4 == 0:
            sfx("step")
    elif i < 50:                                          # climb the helix
        t = (i - 14) / 36
        cx, cy = rim(lerp(50, -80, t), 0.9)
        bear_center(img, CLIMB_A if (i // 3) % 2 == 0 else CLIMB_B, cx, cy)
        if i % 3 == 0:
            sfx("climb")
    elif i < 66:                                          # walk along the top
        t = (i - 50) / 16
        fx, fy = rim(lerp(-80, -120, t), 1.0)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, fy + 1, right=False)
        if i % 4 == 0:
            sfx("step")
    elif i < 72:                                          # tie the rope
        fx, fy = rim(-120, 1.0)
        bear(img, SIDE_NA_A, fx, fy + 1, right=False)
        side_arm(img, fx, fy + 1, False, 40 if i % 2 else 70)
        if i == 66:
            sfx("rope")
    elif i < 90:                                          # rappel into the concha
        t = (i - 72) / 18
        ax, ay = rim(-120, 1.0)
        fx = lerp(ax, 126, t) + 2 * math.sin(i * 0.9)
        fy = lerp(ay + 12, 98, t)
        d.line([(ax, ay), (fx, fy - 19)], fill=(232, 214, 160))
        d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=(120, 120, 130))
        bear(img, ROPE, fx, fy)
        if i % 4 == 0:
            sfx("rope")
    elif i < 98:                                          # walk to the canal
        ax, ay = rim(-120, 1.0)
        d.line([(ax, ay), (126, 79)], fill=(232, 214, 160))
        d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=(120, 120, 130))
        fx = lerp(126, 140, (i - 90) / 8)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, 98)
        if i % 4 == 0:
            sfx("step")
    else:                                                 # jump into the hole
        ax, ay = rim(-120, 1.0)
        d.line([(ax, ay), (126, 79)], fill=(232, 214, 160))
        t = (i - 98) / 10
        fy = 98 - 14 * math.sin(math.pi * min(t * 1.6, 1)) if t < 0.62 else lerp(98, 130, (t - 0.62) / 0.38)
        bear(img, SIDE_B, 140, fy, clip_bottom=104 if t >= 0.62 else None)
        if i == 98:
            sfx("jump")
        if i == 104:
            sfx("fall")
        if t > 0.6:
            draw_text(img, "슝~!", 152, 70, color=(255, 255, 255))
    return caption(img, "1단계: 거대한 귓바퀴 등반!")


# ================================================================ canal builder (scenes 3, 4)
def build_canal(lw, amp=1.0, seed=3, hairs_until=140):
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:lw]
    xs = np.arange(lw)
    floor = (142 + amp * (4 * np.sin(xs / 37.0) + 2 * np.sin(xs / 13.0))).astype(int)
    ceil = (36 + amp * (5 * np.sin(xs / 45.0 + 1) + 2 * np.sin(xs / 17.0))).astype(int)
    arr = dither_gradient(H, lw, [(70, 20, 34), (110, 36, 50), (140, 52, 64), (110, 36, 50)], yy, xx)
    below = yy >= floor[None, :]
    above = yy <= ceil[None, :]
    dfl = yy - floor[None, :]
    dce = ceil[None, :] - yy
    wall = below | above
    dist = np.where(below, dfl, dce)
    thr = (BAYER4[yy % 4, xx % 4] + 0.5) / 16
    arr[wall] = FLESH
    arr[wall & (dist > 10) & (np.clip((dist - 10) / 14.0, 0, 1) > thr)] = FLESH_DK
    arr[wall & (dist <= 1)] = FLESH_LT
    arr[wall & (dist > 3) & ((xx * 7 + yy * 13) % 23 == 0)] = FLESH_DK
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    for x in range(4, hairs_until, 5):
        x += rng.randrange(-2, 3)
        ln = rng.randrange(4, 9)
        lean = rng.choice([-2, -1, 1, 2])
        d.line([(x, floor[x]), (x + lean, floor[x] - ln)], fill=(70, 40, 30))
        d.line([(x, ceil[x]), (x + lean, ceil[x] + ln)], fill=(70, 40, 30))
    for _ in range(lw // 40):                                     # tiny wax crumbs
        x = rng.randrange(lw - 4)
        d.ellipse([x, floor[x] - 2, x + 3, floor[x] + 1], fill=WAX_DK)
    return np.array(img), floor, ceil


VX, VY = XX, YY


def lamp_light(arr, lx, ly, bx, by, ambient=0.46, extra=None, lamp=True):
    ang = np.arctan2(VY - ly, VX - lx) - 0.12
    dist = np.hypot(VX - lx, VY - ly)
    cone = np.where(lamp & (np.abs(ang) < 0.45) & (VX > lx), np.clip(1.15 - dist / 260.0, 0.5, 1.0), 0)
    glow = np.clip(1.0 - np.hypot(VX - bx, VY - by) / 30.0, 0, 1) * (0.85 if lamp else 0)
    L = np.maximum(np.maximum(ambient, cone), glow)
    if extra is not None:
        L = np.maximum(L, extra)
    Ld = L + (THR - 0.5) * 0.2
    levels = np.array([ambient, 0.62, 0.84, 1.0])
    idx = np.clip(np.searchsorted(levels, Ld, side="right") - 1, 0, 3)
    Lq = levels[idx]
    out = arr.astype(np.float32) * Lq[..., None]
    out[..., 0] += (1 - Lq) * 10          # warm-violet tint in the dark
    out[..., 2] += (1 - Lq) * 14
    return np.clip(out, 0, 255).astype(np.uint8)


# ================================================================ SCENE 3: ear canal + earwax
CANAL, CFL, CCE = build_canal(480)
WAXES = [dict(x=140, w0=30, w=30.0), dict(x=300, w0=42, w=42.0)]
PARTS = []


def wax_face(wx):
    return wx["x"] + (wx["w0"] - wx["w"])


def draw_wax(arr, wx, cam):
    if wx["w"] <= 0.5:
        return
    x0 = wax_face(wx) - cam
    x1 = wx["x"] + wx["w0"] - cam
    lump = 3 * np.sin(YY * 0.35 + wx["x"]) + 2 * np.sin(YY * 0.9)
    gx = np.clip(XX + cam, 0, len(CFL) - 1)
    inside = (XX >= x0 + lump) & (XX <= x1 + 2 * np.sin(YY * 0.4)) & (YY > CCE[gx] - 2) & (YY < CFL[gx] + 2)
    paint(arr, inside, WAX)
    dpaint(arr, inside & (XX > x0 + lump + 6), WAX_DK, np.clip((XX - x0) / max(x1 - x0, 1), 0, 1) * 0.6)
    paint(arr, inside & (XX < x0 + lump + 2), WAX_LT)
    paint(arr, inside & (((XX + cam) * 5 + YY * 11) % 19 == 0), WAX_DK)
    paint(arr, outline(inside), (110, 66, 14))


def update_parts(img):
    d = ImageDraw.Draw(img)
    for p in PARTS[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += 0.5
        p["life"] -= 1
        if p["life"] <= 0:
            PARTS.remove(p)
            continue
        d.rectangle([p["x"], p["y"], p["x"] + 1, p["y"] + 1], fill=p["c"])


S3_STATE = {"bx": 10.0}


def s3(i, n):
    st = S3_STATE
    action, swing = "walk", None
    if i < 30:
        st["bx"] = min(st["bx"] + 4, wax_face(WAXES[0]) - 9)
    elif i < 60:
        action, k = "dig", i - 30
        swing, wx = k % 6, WAXES[0]
    elif i < 100:
        st["bx"] = min(st["bx"] + 4, wax_face(WAXES[1]) - 9)
    elif i < 130:
        action, k = "dig", i - 100
        swing, wx = k % 6, WAXES[1]
    else:
        st["bx"] += 4
    bx = st["bx"]
    if action == "dig":
        if swing == 4:
            wx["w"] = max(0.0, wx["w"] - wx["w0"] / 5)
            sfx("dig")
            fx = wax_face(wx) - (wx["w0"] / 5)
            for _ in range(7):
                PARTS.append(dict(x=fx + random.uniform(-2, 4), y=random.uniform(110, 135),
                                  vx=random.uniform(-2.5, 1.5), vy=random.uniform(-4, -1),
                                  life=random.randint(8, 15), c=random.choice([WAX, WAX_LT, WAX_DK])))
        bx = st["bx"] = min(bx + (2 if swing == 5 else 0), wax_face(wx) - 9 if wx["w"] > 0.5 else bx + 2)
    elif i % 4 == 0:
        sfx("step")
    cam = int(max(0, min(len(CFL) - W, bx - 110)))
    fy = CFL[int(bx)]
    arr = CANAL[:, cam:cam + W].copy()
    for wx in WAXES:
        draw_wax(arr, wx, cam)
    img = Image.fromarray(arr)
    sx = bx - cam
    if action == "dig":
        ang = [-120, -120, -60, -60, 30, 30][swing]
        bear(img, SIDE_NA_A, sx, fy)
        side_arm(img, sx, fy, True, ang, tool="pick")
    else:
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, sx, fy)
    update_parts(img)
    for p in PARTS:
        p["x"] -= 0  # world anchored to screen for simplicity (camera static while digging)
    lit = lamp_light(np.array(img), sx + 2, fy - 18, sx, fy - 10)
    img = Image.fromarray(lit)
    if action == "dig" and swing in (4, 5):
        draw_text(img, "퍽!" if i < 100 else "끈적!", sx + 12, fy - 40, color=(255, 240, 120))
    if 0 <= i < 18:
        speech(img, "어둡다... 헤드램프 ON!", min(sx + 50, 230), fy - 26)
    return caption(img, "2단계: 외이도 — 귀지를 뚫어라!")


# ================================================================ SCENE 4: eardrum door
CANAL4, FL4, CE4 = build_canal(W, amp=0.25, seed=11, hairs_until=0)
MEM_X0 = 236 + 0.0015 * (YY - 90) ** 2
MEM_MASK = (XX >= MEM_X0) & (XX <= MEM_X0 + 12) & (YY > CE4[np.clip(XX, 0, W - 1)] - 2) & (YY < FL4[np.clip(XX, 0, W - 1)] + 3)
BEYOND = (XX > MEM_X0 + 12)
DOOR_X0, DOOR_X1 = 238, 249
DOOR_Y1 = int(FL4[244])
DOOR_Y0 = DOOR_Y1 - 28
DOOR_RECT = (XX >= DOOR_X0) & (XX <= DOOR_X1) & (YY >= DOOR_Y0) & (YY <= DOOR_Y1)


def build_s4():
    arr = CANAL4.copy()
    paint(arr, BEYOND, FLESH)
    dpaint(arr, BEYOND, FLESH_DK, np.clip((XX - MEM_X0 - 12) / 30.0, 0, 1))
    paint(arr, BEYOND & ((XX * 7 + YY * 13) % 23 == 0), FLESH_DK)
    paint(arr, BEYOND & (np.abs(XX - MEM_X0 - 13) < 1), FLESH_LT)
    paint(arr, MEM_MASK, MEMB)
    dpaint(arr, MEM_MASK, MEMB_DK, np.clip((XX - MEM_X0) / 12.0, 0, 1) * 0.7)
    dpaint(arr, MEM_MASK & ((YY // 6) % 2 == 0), MEMB_HI, 0.25)
    cone = MEM_MASK & (YY > 92) & (YY < 136) & (np.abs(XX - MEM_X0 - 4 - (YY - 92) * 0.05) < (YY - 92) * 0.08 + 1)
    paint(arr, cone, MEMB_HI)                     # the "cone of light"
    paint(arr, outline(MEM_MASK) & (XX < MEM_X0 + 2), (120, 120, 150))
    return arr


BG4 = build_s4()


def s4(i, n):
    arr = BG4.copy()
    ripple = None
    if 24 <= i < 42:
        k = (i - 24) % 9
        rr = k * 4
        ring = np.abs(np.hypot(XX - 238, YY - 128) - rr) < 1.2
        ripple = MEM_MASK & ring
        paint(arr, ripple, MEMB_HI)
    # door state
    door_open = 0.0
    if 56 <= i < 68:
        door_open = (i - 56) / 12
    elif 68 <= i < 84:
        door_open = 1.0
    elif 84 <= i < 94:
        door_open = 1 - (i - 84) / 10
    show_door = i >= 46
    if show_door:
        glow = DOOR_RECT
        paint(arr, glow, (255, 196, 130))
        dpaint(arr, glow, (255, 236, 190), np.clip(1 - np.abs(XX - 244) / 7.0, 0, 1))
    img = Image.fromarray(arr)
    # bear
    if i < 24:
        fx = lerp(130, 226, i / 24)
        pose = SIDE_A if (i // 2) % 2 == 0 else SIDE_B
        if i % 4 == 0:
            sfx("step")
    elif i < 68:
        fx, pose = 226, SIDE_NA_A
    elif i < 84:
        fx = lerp(226, 268, (i - 68) / 16)
        pose = SIDE_A if (i // 2) % 2 == 0 else SIDE_B
        if i % 4 == 0:
            sfx("step")
    else:
        fx, pose = 300, None
    fy = int(FL4[min(int(fx), W - 1)]) if fx < 240 else DOOR_Y1
    if pose is not None:
        def allow(x, y):
            return x < MEM_X0[y, x] or (door_open > 0.3 and DOOR_X0 <= x <= DOOR_X1 and DOOR_Y0 <= y <= DOOR_Y1)
        bear(img, pose, fx, fy, allow=allow)
        if pose is SIDE_NA_A:
            knock = i in (26, 27, 34, 35)
            ang = 0 if knock else (-120 if 40 <= i < 46 else 40)
            side_arm(img, fx, fy, True, ang)
    # membrane drawn over the bear where it is "in front"
    a2 = np.array(img)
    front = MEM_MASK & ~(DOOR_RECT & (door_open > 0) if show_door else np.zeros_like(MEM_MASK))
    if show_door:
        front = MEM_MASK & ~DOOR_RECT
    a2[front] = BG4[front]
    if ripple is not None:
        a2[ripple] = MEMB_HI
    if show_door:
        wv = int(round((DOOR_X1 - DOOR_X0) * (1 - door_open))) if door_open > 0 else DOOR_X1 - DOOR_X0
        if wv >= 1:
            panel = (XX >= DOOR_X1 - wv) & (XX <= DOOR_X1) & (YY >= DOOR_Y0) & (YY <= DOOR_Y1)
            paint(a2, panel, (186, 186, 206))
            paint(a2, outline(panel), (100, 90, 120))
            if wv > 4:
                a2[DOOR_Y0 + 15, DOOR_X1 - wv + 2] = (240, 196, 60)
        frame = outline(DOOR_RECT)
        paint(a2, frame, (110, 74, 40) if i >= 52 else (255, 240, 160))
    extra = (DOOR_RECT * (1.0 if (show_door and door_open > 0) else 0.0)) + MEM_MASK * 0.62
    lit = lamp_light(a2, fx + 2, fy - 18, fx, fy - 10, ambient=0.5, extra=extra,
                     lamp=pose is not None and fx < 238)
    img = Image.fromarray(lit)
    if i in (26, 34):
        sfx("boom")
    if 26 <= i < 32 or 34 <= i < 40:
        draw_text(img, "둥!", 206, 82 + (i % 2), color=(255, 255, 255))
    if 40 <= i < 46:
        draw_text(img, "?", fx - 4, fy - 40, color=(255, 255, 255))
    if i == 46:
        sfx("sparkle")
    if 46 <= i < 56:
        draw_text(img, "!", fx - 4, fy - 40, color=(255, 230, 80))
        for _ in range(4):
            x, y = random.randint(DOOR_X0 - 4, DOOR_X1 + 4), random.randint(DOOR_Y0 - 4, DOOR_Y1)
            ImageDraw.Draw(img).point((x, y), fill=(255, 255, 200))
    if i == 56:
        sfx("creak")
    if i == 84:
        sfx("creak")
    if 56 <= i < 66:
        draw_text(img, "끼이익~", 180, 70, color=(255, 230, 200))
    return caption(img, "3단계: 고막의 문을 열어라!")


# ================================================================ SCENE 5: ossicles
def stapes_y(x):
    # quadratic through (122,114),(144,103),(166,106)
    t = (x - 122) / 44.0
    return (1 - t) ** 2 * 114 + 2 * (1 - t) * t * 92 + t * t * 106


def spiral(d, cx, cy, r0, turns, start=math.pi, k=0.15, shade=True):
    steps = int(turns * 2 * math.pi / 0.04)
    pts = []
    for st in range(steps):
        th = st * 0.04
        r = r0 * math.exp(-k * th)
        pts.append((cx + r * math.cos(start + th), cy + r * math.sin(start + th), 0.42 * r))
    for x, y, w in pts:
        d.ellipse([x - w - 1, y - w - 1, x + w + 1, y + w + 1], fill=BONE_DK)
    for x, y, w in pts:
        d.ellipse([x - w, y - w, x + w, y + w], fill=BONE_SH)
    for x, y, w in pts:
        o, ww = 0.22 * w, 0.62 * w
        d.ellipse([x - o - ww, y - o - ww, x - o + ww, y - o + ww], fill=BONE)
    if shade:
        for x, y, w in pts[::6]:
            if w > 4:
                d.point((x - 0.4 * w, y - 0.4 * w), fill=(252, 248, 232))


def build_s5():
    arr = np.zeros((H, W, 3), np.uint8)
    rr = np.hypot(XX - 140, YY - 90) / 190.0
    cols = np.array([(110, 34, 46), (86, 24, 36), (60, 14, 26), (38, 8, 18)], np.uint8)
    t = np.clip(rr * 3.2, 0, 3)
    idx = np.clip(np.floor(t).astype(int) + ((t - np.floor(t)) > THR), 0, 3)
    arr[:] = cols[idx]
    paint(arr, ((XX * 3 + YY * 7) % 29 == 0), (124, 44, 56))
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(5)
    for _ in range(6):                                    # blood vessels
        x, y = rng.randrange(60, 300), rng.randrange(0, 180)
        pts = [(x, y)]
        for _ in range(8):
            x += rng.randint(-6, 6)
            y += rng.randint(-6, 6)
            pts.append((x, y))
        d.line(pts, fill=(150, 30, 40))
    # eardrum (inside) on the left + ledge
    d.rectangle([0, 0, 10, H], fill=MEMB)
    d.line([(11, 0), (11, H)], fill=MEMB_DK)
    d.polygon([(0, 166), (64, 166), (72, 172), (72, H), (0, H)], fill=FLESH_DK)
    d.line([(0, 166), (64, 166), (72, 172)], fill=FLESH_LT)
    # vestibule + semicircular canals
    d.ellipse([196, 62, 246, 98], fill=BONE_DK)
    d.ellipse([198, 64, 244, 96], fill=BONE_SH)
    for (cx, cy, r) in [(226, 40, 20), (262, 30, 16), (284, 60, 14)]:
        d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline=BONE_DK, width=6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BONE, width=4)
    # cochlea
    spiral(d, 250, 120, 58, 2.75)
    d.ellipse([168, 108, 176, 132], fill=(255, 220, 180), outline=BONE_DK)   # oval window
    # malleus
    d.line([(14, 158), (40, 62)], fill=BONE_DK, width=10)
    d.line([(14, 158), (40, 62)], fill=BONE, width=7)
    d.line([(17, 156), (42, 64)], fill=BONE_SH, width=2)
    d.ellipse([33, 33, 63, 59], fill=BONE_DK)
    d.ellipse([35, 35, 61, 57], fill=BONE)
    d.arc([37, 37, 59, 55], 200, 290, fill=(250, 244, 226), width=2)
    # incus
    d.line([(90, 50), (112, 118)], fill=BONE_DK, width=9)
    d.line([(90, 50), (112, 118)], fill=BONE, width=6)
    d.polygon([(90, 36), (118, 30), (98, 46)], fill=BONE_SH, outline=BONE_DK)
    d.ellipse([67, 32, 101, 60], fill=BONE_DK)
    d.ellipse([69, 34, 99, 58], fill=BONE)
    d.arc([71, 36, 97, 56], 200, 290, fill=(250, 244, 226), width=2)
    d.ellipse([108, 114, 120, 124], fill=BONE, outline=BONE_DK)
    # stapes (stirrup)
    up = [(x, stapes_y(x)) for x in range(122, 167, 2)]
    lo = [(x, 2 * 120 - stapes_y(x) + 2) for x in range(122, 167, 2)]
    for pts in (up, lo):
        d.line(pts, fill=BONE_DK, width=6)
        d.line(pts, fill=BONE, width=3)
    d.ellipse([116, 112, 128, 126], fill=BONE, outline=BONE_DK)
    d.rectangle([162, 102, 168, 138], fill=BONE, outline=BONE_DK)
    return np.array(img)


BG5 = build_s5()


def s5(i, n):
    img = Image.fromarray(BG5.copy())
    d = ImageDraw.Draw(img)
    # little door in the eardrum (open at first, then closing)
    dw = 10 if i < 14 else max(0, 10 - (i - 14))
    d.rectangle([0, 138, 10, 166], fill=(255, 196, 130) if dw else MEMB)
    d.rectangle([0, 138, 10, 166], outline=(110, 74, 40))
    labels = []
    if i < 12:
        fx = lerp(6, 28, i / 12)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, 166, allow=lambda x, y: x > 10 or y < 138)
        if i % 4 == 0:
            sfx("step")
    elif i < 48:
        t = (i - 12) / 36
        if t < 0.7:
            tt = t / 0.7
            cx, cy = lerp(19, 38, tt), lerp(140, 70, tt)
        else:
            tt = (t - 0.7) / 0.3
            cx, cy = lerp(38, 46, tt), lerp(70, 26, tt)
        bear_center(img, CLIMB_A if (i // 3) % 2 == 0 else CLIMB_B, cx, cy)
        if i % 3 == 0:
            sfx("climb")
        if i >= 16:
            labels.append(("망치뼈", 48, 92))
    elif i < 70:
        fx = lerp(48, 92, (i - 48) / 22)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, 34)
        if i % 4 == 0:
            sfx("step")
        labels.append(("망치뼈", 48, 92))
        if i >= 58:
            labels.append(("모루뼈", 70, 6))
    elif i < 98:
        t = (i - 70) / 28
        cx, cy = lerp(93, 112, t), lerp(50, 104, t)
        bear_center(img, CLIMB_A if (i // 3) % 2 == 0 else CLIMB_B, cx, cy)
        if i % 3 == 0:
            sfx("climb")
        labels.append(("모루뼈", 70, 6))
    elif i < 104:
        t = (i - 98) / 6
        fx = lerp(114, 124, t)
        fy = lerp(116, stapes_y(124) - 1, t) - 10 * math.sin(math.pi * t)
        bear(img, SIDE_B, fx, fy)
        if i == 98:
            sfx("jump")
    elif i < 122:
        fx = lerp(124, 156, (i - 104) / 18)
        bear(img, SIDE_A if (i // 2) % 2 == 0 else SIDE_B, fx, stapes_y(fx) - 1)
        if i % 4 == 0:
            sfx("step")
        labels.append(("등자뼈", 116, 138))
    else:
        fx = 156
        bear(img, SIDE_NA_A, fx, stapes_y(fx) - 1)
        side_arm(img, fx, stapes_y(fx) - 1, True, 0 if i % 4 < 2 else 20)
        labels.append(("등자뼈", 116, 138))
        labels.append(("달팽이관", 200, 136))
        if i == 122:
            sfx("sparkle")
        glow = 0.5 + 0.5 * math.sin(i)
        c = (255, int(200 + 55 * glow), int(150 + 80 * glow))
        d.ellipse([168, 108, 176, 132], fill=c, outline=BONE_DK)
    for (s, x, y) in labels:
        draw_text(img, s, x, y, color=(255, 255, 255), outline=(60, 20, 30))
    if i in (16, 58, 104, 122):
        sfx("pop")
    return caption(img, "4단계: 이소골 클라이밍!")


# ================================================================ SCENE 6: inside the cochlea
def build_s6():
    arr = dither_gradient(H, W, [(70, 140, 196), (40, 96, 160), (24, 56, 116), (14, 30, 70)])
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    # faint spiral walls hinting the snail shape
    for s in range(0, 900):
        th = s * 0.02
        r = 220 * math.exp(-0.13 * th)
        x, y = 250 + r * math.cos(th + 2.6), 40 + r * math.sin(th + 2.6)
        d.point((x, y), fill=(110, 170, 220))
        d.point((x + 1, y), fill=(90, 150, 210))
    d.rectangle([0, 146, W, 158], fill=(220, 120, 142))
    for x in range(0, W, 6):
        d.line([(x, 147), (x + 3, 157)], fill=(190, 92, 116))
    d.rectangle([0, 158, W, H], fill=BONE_SH)
    d.line([(0, 146), (W, 146)], fill=(250, 170, 186))
    return np.array(img)


BG6 = build_s6()
BUBBLES = [[random.randrange(W), random.randrange(H), random.uniform(0.6, 1.6)] for _ in range(14)]
NOTES = []


def s6(i, n):
    arr = BG6.copy()
    for k in range(3):                                    # caustics
        y = 8 + k * 9
        for x in range(0, W, 2):
            if math.sin(x * 0.07 + i * 0.4 + k * 2) > 0.7:
                arr[y + int(2 * math.sin(x * 0.05 + i * 0.3)), x] = (170, 220, 250)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    for b in BUBBLES:
        b[1] -= b[2]
        b[0] += 0.4 * math.sin(i * 0.3 + b[2] * 5)
        if b[1] < 0:
            b[1] = 150
        d.ellipse([b[0], b[1], b[0] + 2, b[1] + 2], outline=(200, 236, 255))
    wave_on = 56 <= i < 104
    wpos = -40 + (i - 56) * 8.5
    for k, x in enumerate(range(6, W, 10)):              # hair cells (organ of Corti)
        hgt = 14 if k % 2 else 10
        amp = 0.8 * math.sin(0.25 * x - 0.5 * i)
        if wave_on:
            env = math.exp(-((x - wpos) / 26.0) ** 2)
            amp += 7 * env * math.sin(0.4 * x - 1.2 * i)
            if env > 0.8 and random.random() < 0.25:
                NOTES.append(dict(x=x, y=146 - hgt - 8, life=20, s=random.choice(["♪", "♫"]),
                                  c=random.choice([(255, 236, 120), (255, 170, 210), (170, 255, 200)])))
        tx, ty = x + amp, 146 - hgt
        d.line([(x, 146), (tx, ty)], fill=(160, 90, 110), width=3)
        d.line([(x, 146), (tx, ty)], fill=(255, 210, 200), width=1)
        d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=(255, 228, 216), outline=(160, 90, 110))
        for j in (-2, 0, 2):
            d.line([(tx + j * 0.5, ty - 2), (tx + j + amp * 0.3, ty - 6)], fill=(255, 252, 220))
    # bear
    hop = 0.0
    if i < 32:
        fx, right = lerp(-10, 120, i / 32), True
        pose = SIDE_A if (i // 2) % 2 == 0 else SIDE_B
        if i % 4 == 0:
            sfx("step")
    else:
        fx = 120
        right = not (36 <= i < 44)
        pose = SIDE_NA_A
        if wave_on:
            hop = 12 * math.exp(-((fx - wpos) / 22.0) ** 2)
    fy = 146 - hop
    bear(img, pose, fx, fy, right=right)
    if pose is SIDE_NA_A:
        if i >= 100:
            side_arm(img, fx, fy, right, -130 + 30 * math.sin(i * 0.9))
        else:
            side_arm(img, fx, fy, right, -100 if hop > 3 else 40)
    for p in NOTES[:]:
        p["y"] -= 1.2
        p["x"] += 0.5 * math.sin(p["y"] * 0.2)
        p["life"] -= 1
        if p["life"] <= 0:
            NOTES.remove(p)
            continue
        draw_text(img, p["s"], p["x"] - 4, p["y"] - 16, color=p["c"], outline=(20, 30, 70))
    if 38 <= i < 54:
        speech(img, "우와~ 여기가 달팽이관!", 150, 100)
    if i == 40:
        sfx("sparkle")
    if i == 56:
        sfx("snore")
        sfx("wave")
    if 56 <= i < 80:
        draw_text(img, "드르렁~", 10 + (i % 2), 70, color=(255, 255, 255), outline=(30, 40, 90), scale=1)
    if i == 70 or i == 76:
        sfx("jump")
    return caption(img, "5단계: 달팽이관 도착! 소리가 들린다 ♪")


# ================================================================ END card
def s7(i, n):
    arr = dither_gradient(H, W, [(10, 10, 30), (24, 20, 60), (44, 30, 90)])
    draw_stars(arr, i, ymax=180)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    spiral(d, 250, 120, 22, 2.5, shade=False)
    draw_text(img, "귀 속 대탐험", W // 2, 30, color=(255, 214, 110), scale=2, center=True)
    draw_text(img, "THE END", W // 2, 80, color=(255, 255, 255), center=True)
    fx, fy = 150, 150
    bear(img, SIDE_NA_A, fx, fy - abs(6 * math.sin(i * 0.5)))
    side_arm(img, fx, fy - abs(6 * math.sin(i * 0.5)), True, -130 + 30 * math.sin(i * 0.9))
    if i == 0:
        sfx("jingle")
    return img


# ================================================================ audio
SR = 44100


def t_arr(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, a=0.005, r=0.03, decay=None):
    e = np.ones(n)
    na, nr = int(SR * a), int(SR * r)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if decay:
        e *= np.exp(-np.arange(n) / (SR * decay))
    if nr and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def sq(freq, dur, duty=0.5, vol=0.1, decay=None):
    t = t_arr(dur)
    f = np.broadcast_to(freq, t.shape)
    ph = np.cumsum(f) / SR
    return (((ph % 1) < duty) * 2.0 - 1) * vol * env(len(t), decay=decay)


def tri(freq, dur, vol=0.2):
    t = t_arr(dur)
    return (2 * np.abs(2 * ((t * freq) % 1) - 1) - 1) * vol * env(len(t))


def noise(dur, vol=0.2, decay=0.05, smooth=1):
    x = np.random.uniform(-1, 1, int(SR * dur))
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, mode="same") * math.sqrt(smooth) * 0.7
    return x * vol * env(len(x), decay=decay)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def sweep(f0, f1, dur, vol, kind="sq"):
    t = t_arr(dur)
    f = np.geomspace(f0, f1, len(t))
    ph = np.cumsum(f) / SR
    w = ((ph % 1) < 0.5) * 2.0 - 1 if kind == "sq" else np.sin(2 * np.pi * ph)
    return w * vol * env(len(t), r=0.02)


def make_sfx():
    s = {}
    s["step"] = noise(0.04, 0.12, 0.01, smooth=6)
    s["climb"] = sweep(500, 800, 0.05, 0.06)
    s["dig"] = noise(0.14, 0.35, 0.04, smooth=3) + sweep(140, 60, 0.14, 0.4, "sin")
    s["boom"] = sweep(130, 45, 0.45, 0.7, "sin") * np.exp(-t_arr(0.45) / 0.18)
    tt = t_arr(0.55)
    f = 170 + 40 * np.sin(2 * np.pi * 7 * tt) + 60 * tt
    ph = np.cumsum(f) / SR
    s["creak"] = (2 * (ph % 1) - 1) * 0.12 * env(len(tt), r=0.1)
    s["jump"] = sweep(300, 1000, 0.14, 0.09)
    s["fall"] = sweep(1000, 180, 0.35, 0.09)
    s["sparkle"] = np.concatenate([sq(mtof(m), 0.05, 0.25, 0.07, decay=0.04) for m in (84, 88, 91, 96, 100)])
    s["alert"] = np.concatenate([sq(mtof(m), 0.06, 0.25, 0.09) for m in (88, 96)])
    s["pop"] = sweep(600, 1200, 0.05, 0.08)
    s["rope"] = noise(0.12, 0.12, 0.08, smooth=2)
    tt = t_arr(1.0)
    am = 0.5 + 0.5 * np.sin(2 * np.pi * 1.0 * tt - np.pi / 2)
    s["snore"] = (noise(1.0, 0.5, None, smooth=40) * am + np.sin(2 * np.pi * 70 * tt) * 0.25 * am) * env(len(tt), r=0.1)
    tt = t_arr(1.2)
    f = 200 + 400 * np.sin(np.pi * tt / 1.2)
    s["wave"] = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.14 * env(len(tt), a=0.2, r=0.3)
    jing = []
    for m, du in [(72, 0.12), (76, 0.12), (79, 0.12), (84, 0.36), (83, 0.12), (84, 0.6)]:
        jing.append(sq(mtof(m), du, 0.25, 0.12) + tri(mtof(m - 24), du, 0.18))
    s["jingle"] = np.concatenate(jing)
    return s


MELODY = [72, 76, 79, 76, 72, 76, 79, 84,
          83, 79, 74, 79, 83, -1, 81, 79,
          81, 77, 72, 77, 81, 84, 81, 77,
          79, 76, 74, 76, 79, -2, -2, -2,
          76, 77, 79, 81, 79, 76, 72, 76,
          77, 79, 81, 83, 81, 77, 74, 77,
          76, 79, 84, 83, 81, 79, 77, 74,
          72, -2, 67, -2, 72, -2, -2, -2]
ROOTS = [48, 43, 41, 48, 45, 50, 43, 48]


def make_music(duration):
    step = 60 / 128 / 2
    out = np.zeros(int(SR * duration) + SR)
    nsteps = int(duration / step)
    i = 0
    while i < nsteps:
        k = i % 64
        pos = int(i * step * SR)
        m = MELODY[k]
        if m > 0:
            ln = 1
            while ln + k < 64 and MELODY[k + ln] == -2:
                ln += 1
            note = sq(mtof(m), step * ln * 0.95, 0.25, 0.055) + sq(mtof(m) * 1.003, step * ln * 0.95, 0.5, 0.02)
            out[pos:pos + len(note)] += note[: len(out) - pos]
        root = ROOTS[k // 8]
        b = tri(mtof(root + (12 if k % 2 else 0)), step * 0.9, 0.16)
        out[pos:pos + len(b)] += b[: len(out) - pos]
        if k % 4 == 0:
            kick = sweep(120, 40, 0.12, 0.35, "sin")
            out[pos:pos + len(kick)] += kick[: len(out) - pos]
        if k % 2 == 1:
            hh = noise(0.03, 0.05, 0.008)
            out[pos:pos + len(hh)] += hh[: len(out) - pos]
        i += 1
    out = out[: int(SR * duration)]
    fade = int(SR * 0.8)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def build_audio(total_frames, end_start, path):
    dur = total_frames / FPS
    mix = np.zeros(int(SR * dur) + SR * 2)
    music = make_music(end_start / FPS)
    mix[: len(music)] += music
    S = make_sfx()
    for f, name in EVENTS:
        snd = S[name]
        pos = int(f / FPS * SR)
        mix[pos:pos + len(snd)] += snd[: len(mix) - pos]
    mix = mix[: int(SR * dur)]
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.85
    data = (mix * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(data.tobytes())


# ================================================================ main
def main():
    scene(s0, 36, fin=4)
    scene(s1, 72)
    scene(s2, 108)
    scene(s3, 150)
    scene(s4, 96)
    scene(s5, 132)
    scene(s6, 120)
    end_start = CUR
    scene(s7, 54, fout=6)
    total = len(FRAMES)
    wav = os.path.join(HERE, "_audio.wav")
    build_audio(total, end_start, wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-vf", f"scale={W * SCALE}:{H * SCALE}:flags=neighbor", "-r", "24",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "animation", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in FRAMES:
        p.stdin.write(fr)
    p.stdin.close()
    p.wait()
    os.remove(wav)
    if os.environ.get("PREVIEW"):
        for k in map(int, os.environ["PREVIEW"].split(",")):
            Image.frombytes("RGB", (W, H), FRAMES[k]).resize((W * 2, H * 2), Image.NEAREST).save(
                os.path.join(os.environ.get("PREVIEW_DIR", HERE), f"frame_{k:04d}.png"))
    print(f"wrote {OUT}: {total} frames, {total / FPS:.1f}s")


if __name__ == "__main__":
    main()
