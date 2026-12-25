"""Compositing, titles, sound design and encode.

    python post.py <frames_dir> <out.mp4>

Grade: bloom + soft S-curve + vignette + grain. Text is projected from the 3D
markers that render.py stores next to each frame. The music lives in score.py; the
sound effects are synthesised here. Everything sits on a 120 BPM grid."""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

import score
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = sys.argv[1], sys.argv[2]
FPS, W, H = 12, 1280, 720
SR = 44100
rng = np.random.default_rng(3)

# shot, caption, transition into the shot
CUT = [("s0_title", None, "fade"), ("s1_wide", "어느 날, 잠든 거인의 곁에...", "dissolve"), ("s1_reveal", "탐험가 곰돌이가 나타났다!", "cut"),
       ("s2_climb", "1단계  귓바퀴 등반", "cut"), ("s2_summit", None, "cut"), ("s2_rappel", "귓구멍으로 돌입!", "cut"),
       ("s3_walk", "2단계  외이도 탐험", "iris"), ("s3_dig", "귀지를 뚫어라!", "cut"), ("s3_burst", None, "cut"),
       ("s4_knock", "3단계  고막을 두드려라", "dissolve"), ("s4_draw", "문이 없으면, 그리면 되지!", "cut"), ("s4_enter", None, "cut"),
       ("s5_malleus", "4단계  이소골 클라이밍", "iris"), ("s5_incus", None, "cut"), ("s5_stapes", None, "cut"), ("s5_window", "난원창을 열어라!", "cut"),
       ("s6_arrive", "5단계  달팽이관 도착!", "flash"), ("s6_concert", None, "cut"),
       ("n1_nose", "6단계  바람을 타고 콧속으로!", "flash"), ("n2_cilia", "7단계  섬모 파도타기", "iris"), ("n3_sneeze", None, "cut"),
       ("n4_climb", "입으로 다시 올라가자!", "cut"),
       ("m1_mouth", "8단계  입속 탐험", "iris"), ("m2_throat", "9단계  목구멍 다이빙", "cut"), ("m3_cords", "10단계  성대 콘서트", "iris"),
       ("s7_launch", None, "flash"), ("s7_end", None, "dissolve")]
WHITE, YEL, SOFT, CYAN = (255, 255, 255), (255, 214, 60), (255, 236, 200), (120, 235, 250)
VOW = [(255, 120, 100), (255, 176, 60), (240, 226, 90), (120, 226, 130), (110, 180, 255)]
# comic lettering: shot -> [(start, end, 3D marker or fixed (x, y), text, size, colour)]
POP = {"s1_reveal": [(1.0, 3.0, "bang", "!", 110, YEL)],
       "s2_summit": [(0, 2.0, "bang", "야호~!", 74, WHITE)],
       "s2_rappel": [(2.5, 4, "bang", "슝~!", 84, WHITE)],
       "s3_walk": [(.5, 2.5, "bang", "어둡다...", 46, SOFT)],
       "s3_burst": [(1.0, 1.9, "bang", "쾅!", 110, YEL), (2.0, 3.0, "bang", "뚫었다!", 64, WHITE)],
       "s4_knock": [(2.0, 2.42, "bang", "둥!", 84, WHITE), (2.5, 2.95, "bang", "둥!", 96, WHITE), (3.0, 4.0, "bang", "아하!", 70, (255, 236, 140))],
       "s4_draw": [(.5, .92, "bang", "쓱", 56, WHITE), (1.0, 1.42, "bang", "쓱", 62, WHITE), (1.5, 1.92, "bang", "쓱", 68, WHITE), (2.0, 2.42, "bang", "쓱!", 76, WHITE),
                   (3.0, 4.0, "bang", "짠! 문이다!", 72, YEL)],
       "s4_enter": [(.5, 1.5, "bang", "끼이익~", 60, (255, 240, 220))],
       "s5_window": [(.5, .92, (250, 100), "영차!", 62, WHITE), (1.0, 1.42, (250, 100), "영차!", 70, WHITE), (1.5, 2.3, (250, 100), "열렸다!", 72, YEL), (2.75, 3.5, (250, 100), "쏙~!", 92, CYAN)],
       "s6_arrive": [(2.0, 4.0, "bang", "우와~!", 70, WHITE)],
       "s6_concert": [(.5, 1.9, "bang", "드르렁~", 66, (190, 220, 255)), (2.5, 5.8, "bang", "소리가 들려!", 54, (255, 236, 140))],
       "n1_nose": [(2.0, 3.6, (330, 150), "흐으읍~!", 92, WHITE)],
       "n2_cilia": [(2.0, 2.9, "bang", "슝!", 84, CYAN), (3.0, 3.5, "bang", "슝!", 92, YEL), (3.5, 4.5, "bang", "점프!", 76, WHITE), (4.5, 5.4, "bang", "착!", 84, YEL),
                    (6.5, 7.2, "bang", "흐...", 70, WHITE), (7.25, 8, "bang", "흐...!", 92, WHITE)],
       "n3_sneeze": [(.5, 1.7, (640, 150), "에에취!!", 150, YEL), (2.0, 3.0, (270, 330), "으아아~", 80, WHITE)],
       "n4_climb": [(.5 * i, .42 + .5 * i, (980, 480 - 60 * i), "영차!", 56 + 6 * i, WHITE) for i in range(4)] + [(2.5, 3.4, (1000, 240), "도착!", 76, YEL)],
       "m1_mouth": [(2.0, 2.45, (260, 150), "통!", 74, YEL), (2.5, 2.95, (1020, 150), "통!", 82, CYAN), (3.0, 3.95, (260, 120), "드르렁~!", 88, WHITE), (4.0, 4.9, (1020, 520), "푸우~", 70, CYAN),
                    (5.0, 5.95, (260, 120), "드르렁~!!", 98, WHITE), (6.0, 6.9, (1020, 520), "푸우~", 70, CYAN), (7.0, 8.0, (260, 120), "슈욱~!", 92, YEL)],
       "m2_throat": [(0, 1.9, "bang", "슈우웅~", 84, CYAN)],
       "m3_cords": [(.5 + .5 * i, (1.0 + .5 * i if i < 4 else 3.0), (230, 300) if i % 2 == 0 else (1050, 300), c, 150, VOW[i]) for i, c in enumerate("아에이오우")] + [(6.0, 7.0, (640, 480), "아~~~!", 150, YEL)],
       "s7_launch": [(0, .6, "bang", "아~!", 90, YEL), (2.5, 3.0, "ear", "착지!", 72, YEL)]}
LABEL = {"s5_malleus": [(.5, 4, "L1", "망치뼈")], "s5_incus": [(0, 3, "L1", "망치뼈"), (1.0, 3, "L2", "모루뼈")],
         "s5_stapes": [(0, 1.5, "L2", "모루뼈"), (1.5, 3, "L3", "등자뼈"), (2.0, 3, "L4b", "달팽이관")],
         "s5_window": [(0, 1.5, "L1", "등자뼈"), (1.75, 3.2, "L2", "난원창")],
         "n1_nose": [(.5, 2.0, "L1", "코털")], "n2_cilia": [(.5, 2, "L1", "섬모")],
         "m1_mouth": [(1.5, 3.0, "L2", "편도"), (3.25, 4.9, "L1", "목젖"), (5.0, 6.9, "L4", "연구개")], "m2_throat": [(2.0, 3.3, "L1", "후두덮개")], "m3_cords": [(3.0, 6.0, "L1", "성대")]}
# picture punches (a short zoom) that land with the accents of the score: shot -> [(time, strength)]
HITS = {"s1_reveal": [(1.0, .05)], "s2_climb": [(k * .5, .010) for k in range(8)], "s2_summit": [(0, .04)], "s2_rappel": [(2.5, .04)],
        "s3_dig": [(k * .5 - .08, .02) for k in range(1, 9)], "s3_burst": [(1.0, .10)], "s4_knock": [(2.0, .05), (2.5, .06)],
        "s4_draw": [(.5, .015), (1.0, .015), (1.5, .015), (2.0, .015), (3.0, .07)], "s4_enter": [(3.5, .05)], "s5_malleus": [(k * .5, .010) for k in range(8)],
        "s5_incus": [(1.5, .03)], "s5_stapes": [(1.5, .03)], "s5_window": [(.5, .03), (1.0, .035), (1.5, .06), (2.75, .05), (3.5, .06)],
        "s6_concert": [(2 + k * .5, .018) for k in range(8)], "n1_nose": [(2.0, .04)], "n2_cilia": [(k * .5, .014) for k in range(7)] + [(4.5, .07), (5, .014), (5.5, .014)],
        "n3_sneeze": [(.5, .13)], "n4_climb": [(0, .012), (.5, .012), (1.0, .012), (1.5, .012), (2.5, .05)],
        "m1_mouth": [(1.5, .02), (2.0, .035), (2.5, .035), (3.0, .03), (5.0, .03), (7.0, .03)],
        "m2_throat": [(k * .5, .02) for k in range(8)], "m3_cords": [(.5 + k * .5, .022) for k in range(5)] + [(3 + k * .5, .03) for k in range(6)] + [(6.0, .09)],
        "s7_launch": [(2.5, .05)], "s7_end": [(3.0, .025), (3.5, .03), (4.0, .05)]}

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
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 45, 0))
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
            raw, z = load(shot, f), 1 + sum(a * math.exp(-(t - h) / .09) for h, a in HITS.get(shot, []) if t >= h - .02)
            if z > 1.002:
                bw, bh = W / z, H / z
                raw = raw.resize((W, H), Image.BICUBIC, box=((W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2))
            img = grade(raw, i)
            marks = json.load(open(f"{SRC}/{shot}/{f:04d}.json"))
            pt = {k: ((v[0] - .5) * W * z + W / 2, (.5 - v[1]) * H * z + H / 2) for k, v in marks.items()}
            if shot == "s0_title":
                for q, c in enumerate("귀코목대탐험"):           # one letter per eighth note
                    t0 = .5 + q * .25
                    if t >= t0:
                        k = back((t - t0 + .08) / .3)
                        x = 262 + q * 138 + (62 if q > 2 else 0)
                        paste(img, ctext(c, 128, [(255, 120, 100), (255, 206, 70), (110, 200, 255)][q] if q < 3 else (255, 246, 226), stroke=10), x,
                              128 - 60 * (1 - k) - 14 * math.exp(-(t % .5) / .12) * (t > 2), scale=max(.05, k), rot=(-5, 4, -3, 4, -4, 3)[q])
                a = clamp((t - 2.0) / .25)
                if a:
                    paste(img, ctext("탐험가 곰돌이의 모험", 44, (255, 246, 226), stroke=5), 640, 232, alpha=a)
            if shot == "s7_end":
                bob = -10 * math.exp(-(t % .5) / .12) * (t < 4.1)
                for q, (c, col) in enumerate(zip("귀코목", [(226, 84, 70), (240, 168, 40), (60, 140, 220)])):
                    t0 = .5 + q * .5
                    if t >= t0:
                        k = back((t - t0 + .08) / .3)
                        bd = Image.new("RGBA", (300, 300))
                        ImageDraw.Draw(bd).ellipse([12, 12, 288, 288], fill=col + (255,), outline=(255, 246, 226, 255), width=16)
                        bd = bd.resize((150, 150), Image.LANCZOS)
                        g = ctext(c, 84, (255, 255, 255), shadow=False)
                        bd.alpha_composite(g, ((150 - g.width) // 2, (150 - g.height) // 2 + 2))
                        paste(img, bd, 640 + (q - 1) * 180, 112 + bob, scale=max(.05, k))
                if 2.0 <= t < 4.0:
                    paste(img, ctext("탐험 완료!", 72, YEL, stroke=8), 640, 236 + bob, scale=max(.05, back((t - 1.92) / .3)))
                if t >= 4.0:
                    paste(img, ctext("THE END", 84, YEL, stroke=8), 640, 240, scale=max(.05, back((t - 3.92) / .3)))
            for t0, t1, m, s in LABEL.get(shot, []):
                if t0 <= t < t1 and m in pt:
                    label(img, s, pt[m], t - t0 + (.3 if t0 == 0 else 0))
            for t0, t1, m, s, size, col in POP.get(shot, []):
                if t0 <= t < t1 and (m in pt or isinstance(m, tuple)):
                    k = back((t - t0 + .08) / .28)
                    paste(img, ctext(s, size, col, stroke=8), *(m if isinstance(m, tuple) else pt[m]), scale=max(.05, k), rot=3 * math.sin(t * 14), alpha=clamp((t1 - t) / .15 + .1))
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
        "tom": lambda: add(swp(150, 78, .5, .8, 8), nz(.03, .3, 60, 8)),
        "scratch": lambda: soft(rng.uniform(-1, 1, int(SR * .4)), 3) * .30 * np.sin(np.pi * tt(.4) / .4) ** .7 * (1 + .4 * np.sin(6.2832 * 24 * tt(.4))),
        "boing": lambda: .34 * np.sin(6.2832 * np.cumsum(170 + 120 * np.exp(-tt(.6) * 5) + 60 * np.sin(6.2832 * 13 * tt(.6)) * np.exp(-tt(.6) * 4)) / SR) * np.exp(-tt(.6) * 5),
        "thud": lambda: add(swp(120, 48, .28, .8, 12), nz(.08, .35, 45, 20)),
        "wind": lambda: soft(rng.uniform(-1, 1, int(SR * 2)), 22) * 1.0 * np.sin(np.pi * tt(2) / 2) ** 1.2 * (1 + .3 * np.sin(6.2832 * 2 * tt(2))),
        "inhale": lambda: np.diff(soft(rng.uniform(-1, 1, int(SR * 1.4) + 1), 7)) * 5.5 * (tt(1.4) / 1.4) ** 1.6 * np.clip((1.4 - tt(1.4)) / .05, 0, 1),
        "sneeze": lambda: add(np.diff(soft(rng.uniform(-1, 1, int(SR * .8) + 1), 4)) * 4.0 * np.exp(-tt(.8) * 5), nz(.7, 1.1, 7, 18), swp(300, 60, .5, .7, 7)),
        "splash": lambda: add(nz(.6, .5, 8, 5), swp(420, 160, .18, .22, 12), np.r_[np.zeros(int(.1 * SR)), swp(500, 1300, .09, .16, 10)]),
        "pop": lambda: swp(320, 980, .10, .28, 12),
        "jump": lambda: swp(240, 720, .20, .20, 5),
        "whoosh": lambda: soft(rng.uniform(-1, 1, int(SR * .7)), 14) * 1.3 * np.sin(np.pi * tt(.7) / .7) ** 2,
        "sparkle": lambda: sum_at([(k * .06, marimba(m, .8, .16)) for k, m in enumerate((84, 88, 91, 96, 100))]),
        "creak": lambda: .16 * soft(np.sign(np.sin(6.2832 * np.cumsum(95 + 60 * tt(.9) + 25 * np.sin(17 * tt(.9))) / SR)) * (rng.random(int(SR * .9)) * .3 + .7), 14) * np.sin(np.pi * tt(.9) / .9) ** .5,
        "shut": lambda: add(swp(150, 70, .2, .5, 16), nz(.1, .3, 40, 14)),
        "snore": lambda: 1.1 * soft(rng.uniform(-1, 1, len(t)), 60) * (np.sin(6.2832 * 27 * t) * .5 + .5) ** 2 * np.sin(np.pi * t / 1.4) ** 2 * 2.6,
        # snore in time with the picture: four palate flaps a second with a 26 Hz flutter inside
        "rattle": lambda: (lambda q: np.sin(np.pi * q) ** .6 * (.35 + .65 * np.clip(np.sin(8 * np.pi * q), 0, 1)) * (np.sin(6.2832 * 26 * q) * .5 + .5) ** 2
                           * (4.2 * soft(rng.uniform(-1, 1, len(q)), 34) + .55 * np.sign(np.sin(6.2832 * 78 * q))))(tt(1.0)),
        "puff": lambda: soft(rng.uniform(-1, 1, int(SR * .95)), 9) * 1.5 * np.sin(np.pi * tt(.95) / .95) ** 1.5,
        "bubble": lambda: sum_at([(k * .09 + rng.uniform(0, .04), swp(rng.uniform(350, 700), rng.uniform(900, 1500), .07, .13, 8)) for k in range(6)]),
        "wave": lambda: add(swp(90, 420, 1.6, .22) * np.sin(np.pi * tt(1.6) / 1.6), soft(rng.uniform(-1, 1, int(SR * 1.6)), 40) * np.sin(np.pi * tt(1.6) / 1.6) ** 2 * 1.2),
    }[name]()


def sum_at(items):
    out = np.zeros(int(SR * max(a for a, _ in items)) + max(len(x) for _, x in items) + 10)
    for a, x in items:
        i = int(a * SR)
        out[i:i + len(x)] += x
    return out


def seq(name, *ts):
    return [(t, name) for t in ts]


# feet land on beats (see shots.step), tools and hits likewise
CUES = {
    "s0_title": seq("pop", *(.5 + k * .25 for k in range(6))) + seq("sparkle", 2.0),
    "s1_wide": seq("snore", .3, 2.0) + seq("step", 0, .5, 1, 1.5, 2, 2.5), "s1_reveal": seq("step", 0, .5) + seq("jump", 1.0) + seq("sparkle", 1.0),
    "s2_climb": seq("grip", *(k * .5 for k in range(8))), "s2_summit": seq("jump", 0, .5, 1.0),
    "s2_rappel": seq("thud", .5, 1.0, 1.5) + seq("rope", .1, .6, 1.1, 1.6) + seq("whoosh", 2.3) + seq("jump", 2.5),
    "s3_walk": seq("step", *(k * .5 for k in range(6))), "s3_dig": seq("hit", *(k * .5 - .075 for k in range(1, 9))),
    "s3_burst": seq("grip", .25, .5, .75) + seq("burst", 1.0) + seq("sparkle", 2.0),
    "s4_knock": seq("step", 0, .5, 1, 1.5) + seq("boom", 2.0, 2.5) + seq("pop", 3.0), "s4_draw": seq("scratch", .5, 1.0, 1.5, 2.0) + seq("whoosh", 2.6) + seq("sparkle", 3.0) + seq("thud", 3.0),
    "s4_enter": seq("creak", .5) + seq("step", 2.0, 2.25, 2.5, 2.75, 3.0) + seq("shut", 3.5),
    "s5_malleus": seq("grip", *(k * .5 for k in range(8))) + seq("pop", .5), "s5_incus": seq("step", 0, .5, 2, 2.5) + seq("jump", 1.0) + seq("thud", 1.5) + seq("pop", 1.0),
    "s5_stapes": seq("rope", .1, .5) + seq("jump", 1.0) + seq("thud", 1.5) + seq("step", 2, 2.5) + seq("pop", 1.5, 2.0),
    "s5_window": seq("creak", .4, 1.4) + seq("grip", .5, 1.0) + seq("whoosh", 2.35) + seq("splash", 2.72) + seq("shut", 3.5) + seq("bubble", 3.0),
    "s6_arrive": seq("bubble", 0, 1.0, 2.5) + seq("sparkle", 2.0), "s6_concert": seq("snore", .1) + seq("wave", .5) + seq("sparkle", 2.0) + seq("bubble", 2.5, 4.0),
    "n1_nose": seq("wind", 0) + seq("inhale", 2.0) + seq("whoosh", 2.7), "n2_cilia": seq("splash", 0, 1.0, 2.0, 3.0, 4.5, 5.5) + seq("wind", 0, 1.8, 3.4) + seq("jump", 3.5) + seq("inhale", 6.4),
    "n3_sneeze": seq("sneeze", .5) + seq("burst", .5) + seq("whoosh", 1.2, 2.2), "n4_climb": seq("grip", 0, .5, 1.0, 1.5) + seq("jump", 2.0) + seq("thud", 2.5) + seq("sparkle", 2.5) + seq("step", 3.5, 4.0, 4.5),
    "m1_mouth": seq("step", 0, .5) + seq("thud", 1.0, 1.5) + seq("boing", 2.0, 2.5) + seq("rattle", 3.0, 5.0, 7.0) + seq("puff", 4.0, 6.0) + seq("whoosh", 7.2),
    "m2_throat": seq("wind", 0, 1.6) + seq("pop", 2.5) + seq("creak", 2.4) + seq("whoosh", 3.0), "m3_cords": seq("boing", *(3 + k * .5 for k in range(6))) + seq("burst", 6.0) + seq("whoosh", 6.1),
    "s7_launch": seq("whoosh", .1, 1.0) + seq("thud", 2.5) + seq("sparkle", 2.5), "s7_end": seq("pop", .5, 1.0, 1.5) + seq("sparkle", 2.0, 4.0) + seq("step", 0, .5, 1, 1.5, 2, 2.5, 3)}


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
    m = score.render(START, total + 1.5)
    n = len(m)
    fx, cave = np.zeros(n), np.zeros(n)
    for shot, cues in CUES.items():
        for t, name in cues:
            x = sfx(name)
            bus = cave if shot[0] in "nm" or shot[:2] in ("s3", "s4", "s5", "s6") else fx
            i = max(0, int((START[shot] + t) * SR))
            x = x[:n - i]
            bus[i:i + len(x)] += x
    level = soft(np.abs(fx + cave)[::64], 80)
    duck = 1 / (1 + .45 * np.repeat(level, 64)[:n])         # music dips a little under big effects
    s = m * duck[:, None] * .92 + (reverb(fx, .8, .10) + reverb(cave, 1.3, .24)) * .27
    s = s[:int(total * SR)]
    s[-int(.7 * SR):] *= np.linspace(1, 0, int(.7 * SR))[:, None]
    s = np.tanh(s * 1.15) * .92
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
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
    os.remove(tmp)
    os.remove(wav)
    print(f"{OUT}: {n} frames, {n / FPS:.1f}s")


if __name__ == "__main__":
    main()
