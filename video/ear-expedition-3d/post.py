"""Compositing, titles, sound design and encode.

    python post.py <frames_dir> <out.mp4>

Grade: bloom + soft S-curve + vignette + grain. Text is projected from the 3D
markers that render.py stores next to each frame. All audio is synthesised here."""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = sys.argv[1], sys.argv[2]
FPS, W, H = 12, 1280, 720
SR = 44100
rng = np.random.default_rng(3)

# shot, caption, transition into the shot
CUT = [("s0_title", None, "fade"), ("s1_wide", "어느 날, 잠든 거인의 곁에...", "dissolve"), ("s1_reveal", "탐험가 곰돌이가 나타났다!", "cut"),
       ("s2_climb", "1단계  귓바퀴 등반", "dissolve"), ("s2_summit", None, "cut"), ("s2_rappel", "귓구멍으로 돌입!", "cut"),
       ("s3_walk", "2단계  외이도 탐험", "iris"), ("s3_dig", "귀지를 뚫어라!", "cut"), ("s3_burst", None, "cut"),
       ("s4_knock", "3단계  고막의 문", "dissolve"), ("s4_enter", None, "cut"),
       ("s5_malleus", "4단계  이소골 클라이밍", "iris"), ("s5_incus", None, "cut"), ("s5_stapes", None, "cut"),
       ("s6_arrive", "5단계  달팽이관 도착!", "flash"), ("s6_concert", None, "cut"), ("s7_end", None, "fade")]
# comic lettering: shot -> [(start, end, marker, text, size, colour)]
POP = {"s1_reveal": [(1.45, 2.8, "bang", "!", 110, (255, 214, 60))],
       "s2_summit": [(.45, 2.0, "bang", "야호~!", 74, (255, 255, 255))],
       "s2_rappel": [(2.35, 3.4, "bang", "슝~!", 84, (255, 255, 255))],
       "s3_walk": [(.6, 2.4, "bang", "어둡다...", 46, (255, 236, 200))],
       "s3_burst": [(.9, 1.7, "bang", "쾅!", 110, (255, 214, 60)), (2.15, 3.2, "bang", "뚫었다!", 64, (255, 255, 255))],
       "s4_knock": [(2.0, 2.4, "bang", "둥!", 84, (255, 255, 255)), (2.5, 2.95, "bang", "둥!", 96, (255, 255, 255)),
                    (3.15, 4.0, "bang", "어? 문이다!", 60, (255, 236, 140))],
       "s4_enter": [(.4, 1.3, "bang", "끼이익~", 60, (255, 240, 220))],
       "s5_stapes": [(3.75, 4.6, "bang", "쏙~!", 76, (255, 255, 255))],
       "s6_arrive": [(2.0, 4.0, "bang", "우와~!", 70, (255, 255, 255))],
       "s6_concert": [(.5, 1.9, "bang", "드르렁~", 66, (190, 220, 255)), (2.6, 5.8, "bang", "소리가 들려!", 54, (255, 236, 140))]}
LABEL = {"s5_malleus": [(.5, 3.6, "L1", "망치뼈")], "s5_incus": [(0, 2.8, "L1", "망치뼈"), (1.1, 2.8, "L2", "모루뼈")],
         "s5_stapes": [(0, 1.5, "L2", "모루뼈"), (2.0, 4.6, "L3", "등자뼈"), (2.9, 4.6, "L4b", "달팽이관")]}


# ------------------------------------------------------------------ text
def font(size, latin=False):
    return ImageFont.truetype(f"{HERE}/fonts/Jua-{'latin' if latin else 'korean'}.ttf", size)


KO = set(TTFont(f"{HERE}/fonts/Jua-korean.ttf").getBestCmap())


def text(s, size, fill, stroke=0, sfill=(40, 22, 18), shadow=True):
    """Render a string; characters missing from the Korean subset use the Latin one."""
    fs = [font(size, ord(c) not in KO) for c in s]
    xs, x = [], 0
    for c, f in zip(s, fs):
        xs.append(x)
        x += f.getlength(c)
    pad = stroke + 14
    im = Image.new("RGBA", (int(x) + 2 * pad, int(size * 1.35) + 2 * pad))
    d = ImageDraw.Draw(im)
    if shadow:
        for c, f, q in zip(s, fs, xs):
            d.text((pad + q, pad + size + 4), c, font=f, fill=(0, 0, 0, 130), anchor="ls", stroke_width=stroke)
        im = im.filter(ImageFilter.GaussianBlur(4))
        d = ImageDraw.Draw(im)
    if stroke:
        for c, f, q in zip(s, fs, xs):
            d.text((pad + q, pad + size), c, font=f, fill=sfill + (255,), anchor="ls", stroke_width=stroke, stroke_fill=sfill + (255,))
    for c, f, q in zip(s, fs, xs):
        d.text((pad + q, pad + size), c, font=f, fill=tuple(fill) + (255,), anchor="ls")
    return im


CACHE = {}


def ctext(*a, **k):
    key = (a, tuple(k.items()))
    if key not in CACHE:
        CACHE[key] = text(*a, **k)
    return CACHE[key]


def paste(img, t, cx, cy, scale=1.0, alpha=1.0, rot=0.0, keep=True):
    if rot:
        t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
    if scale != 1:
        t = t.resize((max(1, int(t.width * scale)), max(1, int(t.height * scale))), Image.LANCZOS)
    if alpha < 1:
        t = t.copy()
        t.putalpha(t.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(cx - t.width / 2), int(cy - t.height / 2)
    if keep:
        x, y = max(6, min(W - t.width - 6, x)), max(6, min(H - t.height - 6, y))
    img.paste(t, (x, y), t)


def clamp(x):
    return max(0., min(1., x))


def back(x, s=2.2):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def caption(img, s, t, dur):
    a = clamp(t / .25) * clamp((dur - t) / .2)
    if a <= 0:
        return img
    tx = ctext(s, 38, (255, 246, 226), shadow=False)
    w, h = tx.width + 36, 62
    pill = Image.new("RGBA", (w * 2, h * 2))
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], h, fill=(44, 24, 20, 190))
    pill = pill.resize((w, h), Image.LANCZOS)
    pill.alpha_composite(tx, ((w - tx.width) // 2, (h - tx.height) // 2 - 1))
    paste(img, pill, W / 2, H - 58 + 24 * (1 - a), alpha=a)
    return img


def label(img, s, p, t):
    """Anatomical call-out: dot, leader line, tag."""
    k = back(t / .3)
    x, y = p
    if not (20 < x < W - 20 and 20 < y < H - 20):
        return
    sx = 1 if x < W * .72 else -1
    ex, ey = x + sx * 80 * k, y - 46 * k
    ov = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(ov)
    d.line([(x, y), (ex, ey), (ex + sx * 24, ey)], fill=(255, 255, 255, 235), width=3)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 214, 60, 255), outline=(255, 255, 255, 255), width=2)
    img.paste(ov, (0, 0), ov)
    tx = ctext(s, 36, (255, 255, 255), stroke=5)
    paste(img, tx, ex + sx * (30 + tx.width / 2 - 14), ey, scale=max(.05, min(1, k)))


# ------------------------------------------------------------------ grade
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - .30 * np.clip(np.hypot((xx - W / 2) / (W * .62), (yy - H / 2) / (H * .72)), 0, 1.3) ** 2.6)[..., None]
GRAIN = [rng.normal(0, 1.1, (H, W, 1)).astype(np.float32) for _ in range(6)]


def grade(im, i):
    a = np.asarray(im, np.float32)
    small = im.resize((W // 4, H // 4), Image.BILINEAR)
    br = np.clip((np.asarray(small, np.float32) - 185) * 1.5, 0, 255).astype(np.uint8)
    bl = Image.fromarray(br)
    glow = sum(np.asarray(bl.filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BILINEAR), np.float32) for r in (3, 12)) * .24
    a = 255 - (255 - a) * (255 - np.clip(glow, 0, 255)) / 255
    x = a / 255
    x = x + .22 * (x * x * (3 - 2 * x) - x)                 # gentle S-curve
    lum = x @ np.array([.3, .59, .11], np.float32)
    x = lum[..., None] + (x - lum[..., None]) * 1.18        # saturation lost to AgX
    a = x * 255 * VIG + GRAIN[i % 6]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def load(shot, f):
    im = Image.open(f"{SRC}/{shot}/{f:04d}.png").convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def compose():
    """Yield finished frames; returns the shot start times via START."""
    prev = None
    i = 0
    for shot, cap, trans in CUT:
        n = len([x for x in os.listdir(f"{SRC}/{shot}") if x.endswith(".png") and "tmp" not in x])
        START[shot] = i / FPS
        dur = n / FPS
        for f in range(n):
            t = f / FPS
            img = grade(load(shot, f), i)
            marks = json.load(open(f"{SRC}/{shot}/{f:04d}.json"))
            pt = {k: (v[0] * W, (1 - v[1]) * H) for k, v in marks.items()}
            if shot == "s0_title":
                s, x = "귀속대탐험", [430, 560, 730, 850, 970]
                for q, c in enumerate(s):
                    k = back((t - .35 - q * .11) / .4)
                    if t > .35 + q * .11:
                        paste(img, ctext(c, 128, (255, 206, 70), stroke=10), x[q] - 60, 128 - 60 * (1 - k) + 5 * math.sin(t * 4 + q),
                              scale=max(.05, k), rot=(-5, 4, -3, 4, -4)[q])
                a = clamp((t - 1.3) / .4)
                if a:
                    paste(img, ctext("탐험가 곰돌이의 모험", 44, (255, 246, 226), stroke=5), 640, 232, alpha=a)
            if shot == "s7_end":
                for q, c in enumerate("THEEND"):
                    t0 = .5 + q * .1
                    if t > t0:
                        k = back((t - t0) / .4)
                        paste(img, ctext(c, 120, (255, 214, 90), stroke=9), 300 + q * 112 + (70 if q > 2 else 0), 130 + 5 * math.sin(t * 3 + q), scale=max(.05, k))
                a = clamp((t - 1.6) / .5)
                if a:
                    paste(img, ctext("귀 속 대탐험", 46, (235, 240, 255), stroke=5), 640, 235, alpha=a)
            for t0, t1, m, s in LABEL.get(shot, []):
                if t0 <= t < t1 and m in pt:
                    label(img, s, pt[m], t - t0 + (.3 if t0 == 0 else 0))
            for t0, t1, m, s, size, col in POP.get(shot, []):
                if t0 <= t < t1 and m in pt:
                    k = back((t - t0 + .08) / .28)
                    paste(img, ctext(s, size, col, stroke=8), *pt[m], scale=max(.05, k), rot=3 * math.sin(t * 14), alpha=clamp((t1 - t) / .15 + .1))
            if shot == "s3_dig" and "hit" in pt:
                n_hit = int(round(marks["hit"][0]))
                dt = t - (n_hit * .5 - .075)
                if n_hit > 0 and 0 <= dt < .28:
                    paste(img, ctext("퍽!", 88, (255, 214, 60), stroke=8), pt["bang"][0] + 40 * (-1) ** n_hit, pt["bang"][1] + 24 * (n_hit % 3 - 1), scale=back(dt / .16 + .4), rot=8 * (-1) ** n_hit)
            if cap:
                img = caption(img, cap, t - .15, dur - .15)
            # transitions
            if trans == "dissolve" and prev is not None and f < 5:
                img = Image.blend(prev, img, (f + 1) / 6)
            elif trans == "iris" and f < 7:
                r = (f / 7) ** 1.6 * 800
                m = Image.new("L", (W * 2, H * 2))
                ImageDraw.Draw(m).ellipse([W - 2 * r, H - 2 * r, W + 2 * r, H + 2 * r], fill=255)
                img = Image.composite(img, Image.new("RGB", (W, H), (18, 6, 8)), m.resize((W, H), Image.LANCZOS))
            elif trans == "flash" and f < 7:
                img = Image.blend(Image.new("RGB", (W, H), (205, 235, 255)), img, (f / 7) ** 1.3)
            elif trans == "fade" and f < 7:
                img = Image.blend(Image.new("RGB", (W, H), (10, 8, 16)), img, f / 7)
            nxt = CUT[[c[0] for c in CUT].index(shot) + 1][2] if shot != "s7_end" else "fade"
            if nxt in ("iris", "fade", "flash") and n - f <= 6:
                img = Image.blend(img, Image.new("RGB", (W, H), (205, 235, 255) if nxt == "flash" else (14, 6, 10)), 1 - (n - f - 1) / 6)
            yield img
            keep = img
            i += 1
        prev = keep


START = {}


# ================================================================== audio
def tt(d):
    return np.arange(int(SR * d)) / SR


def fr(m):
    return 440 * 2 ** ((m - 69) / 12)


def soft(x, n):
    k = np.hanning(n + 2)[1:-1]
    return np.convolve(x, k / k.sum(), "same")


def marimba(m, d=.7, v=.3):
    t, f = tt(d), fr(m)
    return v * (np.sin(6.2832 * f * t) * np.exp(-t * 5.5) + .35 * np.sin(6.2832 * 3.93 * f * t) * np.exp(-t * 16)
                + .12 * np.sin(6.2832 * 9.2 * f * t) * np.exp(-t * 40)) * np.minimum(1, t / .002)


def pizz(m, d=.45, v=.3):
    """Karplus-Strong pluck."""
    n = max(2, int(SR / fr(m)))
    tot = int(SR * d)
    b = soft(rng.uniform(-1, 1, n), max(2, n // 24))
    out = np.empty(tot)
    for i in range(0, tot, n):
        out[i:i + n] = b[:min(n, tot - i)]
        b = .496 * (b + np.roll(b, 1))
    return v * 2.2 * out * np.exp(-tt(d)[:tot] * 4)


def flute(m, d, v=.12):
    t, f = tt(d), fr(m)
    vib = 1 + .004 * np.sin(6.2832 * 5.2 * t) * np.clip(t / .25, 0, 1)
    ph = 6.2832 * np.cumsum(f * vib) / SR
    e = np.minimum(1, t / .05) * np.clip((d - t) / .09, 0, 1)
    return v * e * (np.sin(ph) + .22 * np.sin(2 * ph) + .06 * np.sin(3 * ph) + .02 * soft(rng.normal(size=len(t)), 6))


def pad(ms, d, v=.05):
    t = tt(d)
    e = np.minimum(1, t / .5) * np.clip((d - t) / .6, 0, 1)
    return v * e * sum(np.sin(6.2832 * fr(m) * (1 + c) * t + m) + .3 * np.sin(12.566 * fr(m) * t) for m in ms for c in (-.002, .002))


def swp(f0, f1, d, v, dec=0):
    t = tt(d)
    return v * np.sin(6.2832 * np.cumsum(np.geomspace(f0, f1, len(t))) / SR) * np.exp(-t * dec) * np.clip((d - t) / .02, 0, 1)


def nz(d, v, dec, n=4):
    return v * soft(rng.uniform(-1, 1, int(SR * d)), n) * math.sqrt(n) * np.exp(-tt(d) * dec)


def add(*xs):
    out = np.zeros(max(map(len, xs)))
    for x in xs:
        out[:len(x)] += x
    return out


def sfx(name):
    t = tt(1.4)
    return {
        "step": lambda: nz(.09, .16, 45, 30),
        "grip": lambda: add(nz(.07, .16, 50, 12), swp(260, 180, .06, .08, 30)),
        "rope": lambda: soft(rng.uniform(-1, 1, int(SR * .22)), 9) * .5 * np.sin(np.pi * tt(.22) / .22) ** 2,
        "hit": lambda: add(nz(.22, .55, 22, 10), swp(170, 55, .22, .6, 14), nz(.35, .2, 9, 50)),
        "burst": lambda: add(nz(.9, .9, 6, 26), swp(130, 32, .8, .9, 5), nz(1.2, .3, 3, 90)),
        "boom": lambda: add(swp(105, 62, .9, .85, 5), swp(212, 150, .5, .22, 9), nz(.03, .3, 60, 8)),
        "pop": lambda: swp(320, 980, .10, .28, 12),
        "jump": lambda: swp(240, 720, .20, .20, 5),
        "whoosh": lambda: soft(rng.uniform(-1, 1, int(SR * .7)), 14) * 1.3 * np.sin(np.pi * tt(.7) / .7) ** 2,
        "sparkle": lambda: sum_at([(k * .06, marimba(m, .8, .16)) for k, m in enumerate((84, 88, 91, 96, 100))]),
        "creak": lambda: .16 * soft(np.sign(np.sin(6.2832 * np.cumsum(95 + 60 * tt(.9) + 25 * np.sin(17 * tt(.9))) / SR)) * (rng.random(int(SR * .9)) * .3 + .7), 14) * np.sin(np.pi * tt(.9) / .9) ** .5,
        "shut": lambda: add(swp(150, 70, .2, .5, 16), nz(.1, .3, 40, 14)),
        "snore": lambda: 1.1 * soft(rng.uniform(-1, 1, len(t)), 60) * (np.sin(6.2832 * 27 * t) * .5 + .5) ** 2 * np.sin(np.pi * t / 1.4) ** 2 * 2.6,
        "bubble": lambda: sum_at([(k * .09 + rng.uniform(0, .04), swp(rng.uniform(350, 700), rng.uniform(900, 1500), .07, .13, 8)) for k in range(6)]),
        "wave": lambda: add(swp(90, 420, 1.6, .22) * np.sin(np.pi * tt(1.6) / 1.6), soft(rng.uniform(-1, 1, int(SR * 1.6)), 40) * np.sin(np.pi * tt(1.6) / 1.6) ** 2 * 1.2),
    }[name]()


def sum_at(items):
    out = np.zeros(int(SR * max(a for a, _ in items)) + max(len(x) for _, x in items) + 10)
    for a, x in items:
        i = int(a * SR)
        out[i:i + len(x)] += x
    return out


CUES = {
    "s0_title": [(.35 + k * .11, "pop") for k in range(5)] + [(1.3, "sparkle")],
    "s1_wide": [(.2, "snore"), (2.2, "snore")] + [(k * .35, "step") for k in range(9)],
    "s1_reveal": [(k * .35, "step") for k in range(4)] + [(1.45, "jump"), (1.5, "sparkle")],
    "s2_climb": [(.1 + k * .45, "grip") for k in range(8)], "s2_summit": [(.15, "jump"), (.55, "sparkle"), (.75, "jump")],
    "s2_rappel": [(.1, "rope"), (.6, "rope"), (1.1, "rope"), (1.7, "rope"), (2.2, "whoosh"), (2.3, "jump")],
    "s3_walk": [(k * .35, "step") for k in range(10)],
    "s3_dig": [(k * .5 - .075, "hit") for k in range(1, 9)],
    "s3_burst": [(.3, "grip"), (.55, "grip"), (.88, "burst"), (2.1, "sparkle")],
    "s4_knock": [(k * .35, "step") for k in range(5)] + [(2.0, "boom"), (2.5, "boom"), (3.0, "pop"), (3.1, "sparkle")],
    "s4_enter": [(.35, "creak"), (2.1, "step"), (2.45, "step"), (2.8, "step"), (3.3, "creak"), (3.8, "shut")],
    "s5_malleus": [(.1 + k * .45, "grip") for k in range(8)] + [(.5, "pop")],
    "s5_incus": [(0, "step"), (.35, "step"), (.85, "jump"), (1.75, "step"), (1.1, "pop"), (2.1, "step"), (2.45, "step")],
    "s5_stapes": [(.1, "grip"), (.45, "grip"), (.8, "grip"), (1.15, "grip"), (1.5, "jump"), (2.0, "pop"), (2.9, "pop"), (3.4, "sparkle"), (3.7, "jump"), (3.75, "whoosh"), (4.2, "bubble")],
    "s6_arrive": [(0, "bubble"), (.9, "bubble"), (2.0, "sparkle"), (2.6, "bubble")],
    "s6_concert": [(.1, "snore"), (.4, "wave"), (1.2, "sparkle"), (1.8, "sparkle"), (2.6, "bubble"), (4.2, "bubble")],
    "s7_end": [(.5 + k * .1, "pop") for k in range(6)]}

BEAT = 60 / 116
CH = {"C": (48, 64, 67, 72), "G": (43, 62, 67, 71), "F": (41, 65, 69, 72), "Am": (45, 64, 69, 72), "Dm": (50, 65, 69, 74), "Em": (40, 64, 67, 71),
      "E": (40, 64, 68, 71), "Bb": (46, 65, 70, 74)}
A_MEL = [(72, 1), (76, .5), (79, .5), (81, 1), (79, 1), (76, 1), (74, .5), (76, .5), (79, 2), (77, 1), (76, .5), (74, .5), (76, 1), (72, 1),
         (74, 1), (76, .5), (74, .5), (71, 1), (67, 1), (72, 1), (76, .5), (79, .5), (84, 1), (83, 1), (81, 1), (79, .5), (77, .5), (76, 2),
         (77, 1), (79, .5), (81, .5), (79, 1), (74, 1), (72, 2), (0, 2)]
A_CH = ["C", "C", "F", "G", "C", "Am", "F", "C"]
M_CH = ["Am", "E", "Am", "Dm", "Am", "Bb", "E", "Am"]        # sneaky, for the dark canal
M_MEL = [(69, .5), (0, .5), (72, .5), (0, .5), (76, .5), (75, .5), (76, .5), (0, .5), (71, .5), (0, .5), (68, .5), (0, .5), (71, 1), (0, 1),
         (69, .5), (72, .5), (76, .5), (81, .5), (80, .5), (81, .5), (76, 1), (77, .5), (76, .5), (74, .5), (72, .5), (69, 2)] * 2


def music(total):
    out = np.zeros(int(SR * (total + 3)))

    def put(t, x):
        i = int(t * SR)
        x = x[:max(0, len(out) - i)]
        out[i:i + len(x)] += x

    def section(t0, t1, chords, mel, lead, drums, vol=1.0, dreamy=False):
        bar = 0
        while t0 + bar * 4 * BEAT < t1 - .05:
            c = CH[chords[bar % len(chords)]]
            for b in range(8):
                t = t0 + (bar * 4 + b * .5) * BEAT
                if t > t1 - .1:
                    break
                if dreamy:
                    put(t, marimba(c[1 + (b * 2) % 3] + 12, 1.2, .10 * vol))
                else:
                    if b % 2 == 0:
                        put(t, pizz(c[0] if b % 4 == 0 else c[0] + 7, .5, .34 * vol))
                    else:
                        for m in c[1:]:
                            put(t, pizz(m, .22, .085 * vol))
                if drums:
                    put(t, nz(.05, .05 if b % 2 else .025, 60, 2))
                    if b % 4 == 0:
                        put(t, swp(110, 48, .16, .30, 14))
                    if b % 4 == 2:
                        put(t, nz(.10, .10, 32, 3))
            put(t0 + bar * 4 * BEAT, pad(c[1:], min(4 * BEAT + .5, t1 - t0 - bar * 4 * BEAT + .5), .05 if dreamy else .016))
            bar += 1
        t = t0
        while t < t1 - .2:
            for m, d in mel:
                if t > t1 - .2:
                    break
                if m:
                    ln = min(d * BEAT, t1 - t)
                    put(t, flute(m, ln * .95 + .04, .13 * vol) if lead == "flute" else marimba(m, .8, .26 * vol))
                    if lead == "both":
                        put(t, flute(m, ln * .95, .09 * vol))
                t += d * BEAT

    S = START
    section(.3, S["s2_climb"], A_CH, A_MEL, "flute", False, .85)
    section(S["s2_climb"], S["s3_walk"], A_CH, A_MEL, "both", True)
    section(S["s3_walk"] + .1, S["s3_burst"] + .85, M_CH, M_MEL, "mar", False, .9)
    section(S["s3_burst"] + 1.4, S["s4_knock"], A_CH, A_MEL, "both", True)
    section(S["s4_knock"] + .1, S["s4_enter"], M_CH, M_MEL, "mar", False, .7)
    section(S["s4_enter"] + .35, S["s5_malleus"], ["F", "G"], [(0, 1), (72, 1), (77, 1), (81, 1), (79, 2)], "flute", False, .8, True)
    section(S["s5_malleus"], S["s6_arrive"], A_CH, A_MEL, "both", True)
    section(S["s6_arrive"], S["s6_concert"] + .4, ["F", "Am"], [(84, 2), (81, 1), (79, 1), (81, 3), (0, 1)], "flute", False, 1, True)
    section(S["s6_concert"] + 1.0, S["s7_end"], A_CH[4:] + A_CH[:4], A_MEL[19:] + A_MEL, "both", True, 1.05)
    e = S["s7_end"]
    for k, m in enumerate((67, 72, 76, 79, 84)):
        put(e + .2 + k * .13, marimba(m, 1.2, .24))
    for m in (48, 60, 64, 67, 72, 76):
        put(e + .95, pizz(m, 1.4, .18))
        put(e + .95, marimba(m + 12, 2, .10))
    put(e + .95, pad((60, 64, 67, 72), 3.2, .05))
    put(e + .95, flute(84, 1.8, .10))
    return out


def reverb(x, d=1.5, mixv=.2):
    n = int(SR * d)
    out = []
    for _ in range(2):                                     # decorrelated tails = stereo width
        ir = soft(rng.normal(size=n), 5) * np.exp(-np.arange(n) / SR * 4.2)
        ir[:int(.012 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        N = 1 << (len(x) + n).bit_length()
        out.append(x + mixv * np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)])
    return np.stack(out, 1)


def audio(total, path):
    m = music(total)
    fx, cave = np.zeros_like(m), np.zeros_like(m)
    for shot, cues in CUES.items():
        for t, name in cues:
            x = sfx(name)
            bus = cave if shot[:2] in ("s3", "s4", "s5", "s6") else fx
            i = max(0, int((START[shot] + t) * SR))
            x = x[:len(bus) - i]
            bus[i:i + len(x)] += x
    level = soft(np.abs(fx + cave)[::64], 80)
    duck = 1 / (1 + 1.6 * np.repeat(level, 64)[:len(m)])     # side-chain: music dips under SFX
    s = reverb(m * duck, 1.5, .16) * .85 + reverb(fx, 1.0, .10) + reverb(cave, 2.0, .34)
    s = s[:int(total * SR)]
    s[-int(.8 * SR):] *= np.linspace(1, 0, int(.8 * SR))[:, None]
    s = np.tanh(s / np.percentile(np.abs(s), 99.9) * 1.0) * .92
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((s * 32767).astype(np.int16).tobytes())


def main():
    tmp, wav = OUT + ".video.mp4", OUT + ".wav"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-r", "24", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    n = 0
    for im in compose():
        p.stdin.write(im.tobytes())
        n += 1
    p.stdin.close()
    if p.wait():
        sys.exit("video encode failed")
    audio(n / FPS, wav)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
    os.remove(tmp)
    os.remove(wav)
    print(f"{OUT}: {n} frames, {n / FPS:.1f}s")


if __name__ == "__main__":
    main()
