"""Sets and shots. Each set function builds a scene and returns {shot: (seconds, animate(t))}."""
import math
import random
import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from common import *
from bear import Bear

SKIN = dict(color=(.80, .47, .32), rough=.46, sss=1.0, radius=(1, .30, .15), sss_scale=.16, var=(.70, .30, .20), var_scale=.5,
            bump=.45, bump_scale=4, bump_dist=.05)
FLESH = dict(color=(.62, .20, .17), rough=.45, sss=1.0, radius=(1, .22, .14), sss_scale=.3, var=(.48, .11, .11), var_scale=1.2,
             bump=.5, bump_scale=4, bump_dist=.06, coat=.15)
BEAT = .5         # 120 BPM: one beat = 6 frames at 12 fps, so every action can land on the music


def step(t, per=1):
    """Walk / climb phase whose foot contacts fall exactly on the beat (per = steps per beat)."""
    return 2 * math.pi * t * per + math.pi / 2


def pulse(t, w=.12):
    """1 on every beat, decaying."""
    return math.exp(-(t % BEAT) / w)


BEAR = [None]     # the puppet of the current set (reset to neutral before every frame)
MARKS = {}        # name -> world point, projected to the frame for labels


# =============================================================== ear + giant
HELIX = spline([(-.6, -.5, -.2), (-1.7, -.9, .6), (-2.1, -1.0, 2.0), (-1.6, -1.25, 3.6), (0, -1.5, 4.7), (1.8, -1.8, 4.4),
                (3.1, -2.0, 3.0), (3.3, -2.0, 1.0), (2.7, -1.8, -1.0), (1.7, -1.5, -2.6), (.6, -1.2, -3.8)], 400)


def ear_mesh(material, step=.07, base=True):
    s = SDF((-5.5, -3.2, -7), (5.5, 2.6, 7), step)
    if base:
        s.add(s.ell((0, 14.2, -1), (17, 14, 7)), .01)
        ball("headbase", (16.97, 13.97, 6.97), material, (0, 14.2, -1), n=128,
             cut=lambda x, y, z: y < 0 and math.hypot(x * 16.97 + 1.1, z * 6.97 - .2) < 1.9)      # leave the canal open
    s.add(s.ell((.2, .1, 0), (1.9, 1.5, 3.5)), .6)
    s.add(s.ell((.65, -.85, .5), (2.75, .55, 4.2)), .5)
    s.add(s.ell((-.35, -1.05, -4.0), (1.15, .55, 1.2)), .5)
    s.sub(s.ell((-.45, -1.75, -.8), (1.65, 1.35, 1.8)), .35)
    r = np.interp(np.linspace(0, 1, 400), [0, .15, .4, .7, 1], [.25, .40, .52, .45, .34])
    s.add(s.curve(HELIX, r), .22)
    s.add(s.curve(spline([(.3, -1.35, -2.7), (1.4, -1.6, -1.7), (1.95, -1.75, 0), (1.5, -1.7, 1.5), (.3, -1.45, 2.4), (-.9, -1.1, 2.6)]), .38), .3)
    s.add(s.curve(spline([(1.5, -1.6, 1.5), (1.2, -1.5, 2.4), (.7, -1.3, 3.4)]), .28), .35)
    s.add(s.ell((-2.15, -1.05, -1.1), (.6, .5, .9)), .3)
    s.add(s.ell((.1, -1.3, -2.75), (.75, .45, .45)), .3)
    s.sub(s.curve(np.linspace((-1.05, -1.2, -.8), (-1.2, 6, -.8), 60), np.linspace(.92, .78, 60)), .25)
    ob = s.mesh("ear", material)
    n = len(ob.data.vertices)
    co = np.empty(n * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    rad = np.hypot(co[:, 0] + 1.1, co[:, 2] + .8)
    dark = sm((co[:, 1] + .95) / .75) * sm((1.25 - rad) / .25)
    ob.data.attributes.new("dark", "FLOAT", "POINT").data.foreach_set("value", dark.astype(np.float32))
    return ob


def darken(m):
    """Blend a material to black where the point attribute 'dark' is 1 (ear canal, nostrils, throat)."""
    nt = m.node_tree
    p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    at, mx, bk = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfDiffuse")
    at.attribute_name = "dark"
    bk.inputs[0].default_value = (.002, .001, .001, 1)
    nt.links.new(at.outputs["Fac"], mx.inputs[0])
    nt.links.new(p.outputs[0], mx.inputs[1])
    nt.links.new(bk.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def helix_at(z=None, i=None):
    """Point, tangent (upwards), outward normal, radius on the posterior rim."""
    if i is None:
        i = 170 + int(np.argmin(abs(HELIX[170:, 2] - z)))
    p, t = V(HELIX[int(i)]), V(HELIX[int(i) - 1] - HELIX[int(i) + 1]).normalized()
    n = V((-t.z, 0, t.x)).normalized()
    if n.dot(p - V((.6, 0, .4))) < 0:
        n = -n
    return p, t, n


def fuzz(ob, n, keep=None):
    p, nm = surface_points(ob, n, 3, keep)
    m = mat("fuzz", (.95, .75, .6), .5, sss=0)
    strands("fuzz", p, nm, .20, .0035, m, droop=.3, frizz=.3)


def set_giant():
    reset()
    world([(0, (.10, .08, .10)), (.495, (.95, .42, .22)), (.56, (.75, .30, .34)), (.68, (.22, .16, .36)), (1, (.03, .04, .13))], .75, stars=0)
    light("SUN", (0, 0, 0), 3.4, (1, .58, .32), .05, (.75, 1, -.38))
    light("AREA", (30, -45, 40), 26000, (.50, .58, 1), 30, (0, 0, 0))
    skin = mat("skin", **{**SKIN, "sss_scale": 1.6, "var_scale": .12, "bump_scale": 1.6})
    ear_mesh(darken(skin.copy()), .10, base=False)
    s = SDF((-23, -2, -24), (24, 27, 26), .32)
    s.add(s.ell((3, 12, 8), (16, 12.2, 14)), 1)
    s.add(s.ell((-6, 12, -5), (10, 9.5, 12.5)), 4)
    s.add(s.ell((-12.6, 12, 6.6), (3, 7.5, 1.6)), 2)
    s.add(s.curve(spline([(-14.2, 12, 4.5), (-16, 12, 1.5), (-17.6, 12, -1.2)], 40), np.linspace(1.4, 2.5, 40)), 1.6)
    s.add(s.ell((-15.6, 9.7, -2), (1.7, 1.3, 1.3)), .8)
    s.add(s.ell((-10.8, 6.8, -4.6), (4.8, 3.8, 4)), 2.5)
    s.add(s.ell((-15, 12, -7.0), (1.7, 3.8, 1.0)), .8)
    s.add(s.ell((-14.7, 12, -9.0), (1.7, 3.3, 1.1)), .5)
    s.add(s.ell((-12.5, 12, -14), (3.6, 4.4, 3.2)), 2)
    s.add(s.ell((-12.4, 6.6, 2.0), (2.1, 2.8, 2.1)), .5)
    s.add(s.curve(np.linspace((2, 12, -8), (6, 12, -30), 40), 8.6), 3)
    s.mesh("head", skin)

    def on_face(x, z, lift=.0):                          # first hit of the face seen from the camera side
        i, k = int((x + 23) / .32), int((z + 24) / .32)
        j = int(np.argmax(s.d[i, :, k] < 0))
        return (x, -2 + j * .32 - lift, z)
    dark = mat("hair", (.09, .035, .02), .5, sheen=.2, var=(.16, .06, .03), var_scale=.4)
    h = SDF((-15, -3, -14), (26, 28, 28), .3)
    cap = h.ell((4.6, 12, 8.6), (17.2, 13.3, 15.2))
    k = np.clip((h.Z - 5.5) / 5, 0, 1)
    hairline = (1 - k) * (4.2 + .2 * (h.Z + 2)) + k * (-13.2 + .5 * np.sin(h.Y * 1.1))
    cap = np.maximum(cap, .75 * (hairline - h.X))
    cap = np.maximum(cap, -(h.ell((0, 0, .5), (5.0, 9, 7.2))))
    h.add(cap, .01)
    hm = h.mesh("hairs", dark)
    p, nm = surface_points(hm, 80000, 2, lambda P, N: P[:, 1] < 16)
    flow = np.stack([.55 + 0 * p[:, 0], .10 * np.sin(p[:, 0] * .5), .05 - .11 * np.clip(p[:, 0] - 2, -8, 14)], 1)
    strands("locks", p, nm * .16 + flow - nm * np.sum(nm * flow, 1)[:, None], 3.4, .085, fur_mat("bh", (.10, .04, .02), (.32, .14, .06)), droop=.25, frizz=.10, k=6)
    fill(80, size=1.5)
    lash = spline([on_face(-13.6, 1.5), on_face(-12.9, .9), on_face(-11.7, .75), on_face(-10.6, 1.4)], 30)
    tube("lash", lash, .22, dark)
    for i in range(3, 28, 4):
        p = lash[i]
        tube("l", spline([p, p + (-.3, -.7, -.35), p + (-.5, -1.3, -.2)], 8), np.linspace(.12, .03, 8), dark, n=6)
    tube("brow", spline([on_face(-13.4, 6.9), on_face(-11.4, 7.6), on_face(-8.6, 7.0)], 30), np.sin(np.linspace(.5, 2.8, 30)) * .7, dark)

    # meadow
    def gh(x, y):
        r = np.hypot(x - 3, (y + 8) * .9)
        return -13 + 5.6 * np.exp(-(r / 15) ** 2) + 1.0 * np.sin(x * .11 + 1) * np.cos(y * .09) - .00016 * (x * x + y * y)

    g = np.linspace(-150, 150, 260)
    X, Y = np.meshgrid(g, g, indexing="ij")
    n = len(g)
    idx = np.arange(n * n).reshape(n, n)
    fs = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    mesh("ground", np.stack([X, Y, gh(X, Y)], -1).reshape(-1, 3), fs,
         mat("soil", (.07, .13, .035), .9, var=(.14, .20, .05), var_scale=.15))
    rng = np.random.default_rng(1)
    grass = fur_mat("grass", (.05, .12, .02), (.26, .36, .07))

    def field(cx, cy, rad, num, ln, w, seed):
        a, r = rng.uniform(0, 6.283, num), rad * np.sqrt(rng.random(num))
        x, y = cx + r * np.cos(a), cy + r * np.sin(a)
        pd = ptree.query(np.stack([x, y], 1))[0]
        ln = ln * np.clip(pd / 2.6, .45, 1)
        if w > .02:                                      # coarse blades stay away from the close-up area
            m = (pd > 7) & (y > -60)
            x, y, ln, num = x[m], y[m], ln[m], int(m.sum())
        P = np.stack([x, y, gh(x, y) - .02], 1)
        N = np.tile((0., 0., 1.), (num, 1))
        strands("grass", P, N, ln, w, grass, droop=.2, frizz=.28, seed=seed)

    # distance to the walking paths: trampled, short grass there
    paths = np.vstack([spline([(-4, -45), (-14, -45)], 40), spline([(-12, -52), (-10, -46)], 40), spline([(1.4, -26), (1.2, -21), (1.2, -17)], 40), spline([(-4, -34), (-3.2, -39)], 40)])
    ptree = cKDTree(paths)
    field(-6, -36, 27, 240000, .30, .012, 1)
    field(-2, -14, 34, 60000, .6, .028, 2)
    field(-10, -5, 95, 70000, 1.4, .08, 3)
    for i in range(170):
        x, y = rng.uniform(-26, 24), rng.uniform(-44, -5)
        z = float(gh(x, y))
        c = [(.95, .75, .15), (.95, .9, .85), (.9, .35, .45)][i % 3]
        m = bpy.data.materials.get(f"fl{i%3}") or mat(f"fl{i%3}", c, .7, sss=.4)
        hh = rng.uniform(.3, .55)
        tube("st", [(x, y, z), (x + .03, y, z + hh)], .012, grass, n=5)
        ball("fl", (.09, .09, .045), m, (x + .03, y, z + hh), n=10)
    cl = mat("cotton", (.95, .85, .82), 1, emit=(1, .62, .55), emit_s=.22)
    for cx, cy, cz, sc in [(-60, 95, 26, 9), (45, 110, 34, 11), (75, 70, 14, 8), (-95, 80, 10, 9)]:
        for _ in range(34):
            r = sc * rng.uniform(.25, .8)
            r *= .8
            ball("cl", (r * 1.3, r, r * .8), cl, (cx + rng.normal() * sc * 1.2, cy + rng.normal() * sc * .3, cz + abs(rng.normal()) * sc * .3), n=20)
    b = BEAR[0] = Bear()

    def ground(x, y):
        return (x, y, float(gh(x, y)) + .0)

    def title(t):
        x, y = -4.0, -34
        b.place(ground(x, y), (-.15, -1, 0), scale=1.0, squash=1 + .05 * pulse(t))
        b.wave(t * 4 * math.pi / 9)
        b.blink(t)
        z = ground(x, y)[2]
        d = mix(4.1, 3.5, ease(seg(t, 0, 4)))
        camera((x + .9, y - d, z + .38), (x + .55, y, z + 1.10), 30, 3.2, focus=(x, y, z + .8))

    def wide(t):
        x = mix(-6.0, -11.5, seg(t, 0, 3))
        y = -44.5
        b.place(ground(x, y), (-1, -.12, 0), scale=2.1)
        b.walk(step(t))
        b.blink(t)
        k = ease(seg(t, 0, 3))
        camera((mix(-13, -11, k), mix(-61, -57, k), mix(-12.0, -11.0, k)), (mix(-3, -3, k), 2, mix(-1.8, -2.4, k)), 27, 5, focus=(x, y, -13))

    def reveal(t):
        y = mix(-22, -18, ease(seg(t, 0, 1.0)))
        x = 1.2
        gz = ground(x, y)
        b.place(gz, (-.12, 1, 0))
        if t < 1.0:
            b.walk(step(t))
        else:
            k = overshoot(seg(t, 1.0, 1.3))
            b.pose((-.45 - .3 * k, 0, -1 + .9 * k), (.45 + .3 * k, 0, -1 + .9 * k))
            b.look(pitch=-26 * k)
            b.lean(bob=.10 * math.sin(math.pi * seg(t, 1.0, 1.5)))
        k = ease(seg(t, 0, 3))
        camera((x + 1.2, -24.6 + k * 1.6, gz[2] + .55), (x - .6, y + 5, gz[2] + mix(1.2, 3.1, k)), 22, 4, focus=(x, y, gz[2] + .6))
        MARKS["bang"] = V(gz) + V((0, 0, 1.55))

    gap = ball("mouthgap", (1.5, 1.5, .62), mat("gapm", (.004, .001, .001), 1, spec=0), (-14.7, 11.4, -8.0))
    trail = [ball("trail", .30, glow(f"tr{i % 5}", [(1, .25, .2), (1, .65, .1), (.4, 1, .3), (.2, .6, 1), (.8, .35, 1)][i % 5], 2.2), n=12) for i in range(40)]
    for o in trail + [gap]:
        o.hide_render = True
    ARC = spline([(-17, 9, -8), (-21, 0, -2), (-18, -8, 6), (-9, -9, 11), (-2, -4, 9), (0, -1.6, 5.2)], 200)

    def launch(t):
        """The big "aah!" shoots the bear out of the mouth and back up to the ear."""
        gap.hide_render = False
        gap.scale = (1, 1, 1 + .9 * ease(seg(t, 0, .4)) - .8 * ease(seg(t, 1.4, 2.0)))
        k = clamp(seg(t, .3, 2.5)) ** .85
        i = int(k * 198)
        p, d = V(ARC[i]), V(ARC[i + 1] - ARC[i]).normalized()
        land = t >= 2.5
        if land:
            b.place(V(ARC[199]) + V((0, -.1, .25 + .5 * math.sin(math.pi * seg(t, 2.5, 3)))), (-.4, -1, 0), scale=2.9)
            b.pose((-.7, 0, 1), (.7, 0, 1))
        else:
            a = t * 2 * math.pi * 1.0
            side = d.cross(V((0, 0, 1))).normalized()
            fwd = side * math.sin(a) + side.cross(d) * math.cos(a)
            b.place(p, fwd, d, squash=1.12, scale=2.9)
            b.pose((-.5, -.2, 1), (.5, -.2, 1), (-.25, .2, -1), (.25, -.2, -1))
        b.blink(.5, happy=True)
        for j, o in enumerate(trail):
            q = i - 6 - j * 4.5
            o.hide_render = q < 0 or t < .3
            if q >= 0:
                o.location = V(ARC[int(q)]) + V((0, 0, .5 * math.sin(j * 1.7 + t * 6)))
                z = max(.1, 1 - j / 40 - max(0, t - 2.4))
                o.scale = (z, z, z)
        q = ease(seg(t, .2, 2.6))
        camera((mix(-27, -12, q), mix(-33, -31, q), mix(-3, 5, q)), (mix(-11, -4.5, q), 0, mix(-2.5, 4.2, q)), 24, 8, focus=p)
        MARKS["bang"] = V((-21.5, 8, -9.5))
        MARKS["ear"] = V((1.5, -2, 9.5))

    return {"s0_title": (4, title), "s1_wide": (3, wide), "s1_reveal": (3, reveal), "s7_launch": (3, launch)}


def set_ear(night=False):
    reset()
    if night:
        world([(0, (.02, .03, .08)), (.5, (.10, .12, .30)), (.7, (.03, .04, .14)), (1, (.01, .015, .06))], 1.0, stars=1.5)
        light("AREA", (9, 5, 12), 2600, (.62, .72, 1), 4, (0, -1, 3))
        light("AREA", (-7, -11, 4), 900, (1, .72, .45), 4, (0, -1, 3))
    else:
        world([(0, (.45, .20, .14)), (.5, (1.0, .55, .32)), (.65, (.60, .35, .45)), (1, (.16, .20, .45))], .55)
        light("SUN", (0, 0, 0), 3.2, (1, .72, .48), .06, (-.75, .75, -.55))
        light("AREA", (-9, -10, -4), 500, (.55, .62, 1), 6, (0, 0, 0))
        light("AREA", (7, 6, 7), 1500, (1, .45, .25), 4, (2, -1, 2))        # back light through the rim: SSS glow
    ear = ear_mesh(darken(mat("skin", **SKIN)), .06)
    fuzz(ear, 26000)
    p, nm = ell_points((17, 14, 7), 60000, 9, lambda u: (u[:, 2] > .55 + .10 * np.sin(u[:, 0] * 5)) | (u[:, 0] > .46))
    p = p + np.array([0, 14.2, -1])
    m = ~((p[:, 0] > -9) & (p[:, 0] < 4.5) & (p[:, 2] < 4.4))              # keep the ear itself clear
    p, nm = p[m], nm[m]
    strands("bighair", p, nm * .45 + np.array([.8, -.05, -.15]), 3.6, .05, fur_mat("bh", (.10, .04, .02), (.30, .13, .055)), droop=.35, frizz=.12, k=6)
    ball("deep", (1.1, .5, 1.1), mat("deep", (.002, .001, .001), 1, spec=0), (-1.15, 2.2, -.8))
    fill(70 if night else 45)
    b = BEAR[0] = Bear(lamp=0)
    rope = mat("rope", (.75, .62, .42), .9)

    def climb(t):
        z = mix(-1.6, 2.3, (int(t * 2) + ease(seg(t * 2 % 1, 0, .6))) / 8)
        p, tg, n = helix_at(z)
        b.place(p + n * .62 - V((0, .12, 0)), -n + V((0, .25, 0)), tg)
        b.climb(step(t))
        b.blink(t)
        c = p + tg * .5
        k = t / 4
        camera((p.x + mix(2.8, 3.4, k), -4.7, mix(-2.4, .9, k) + .05 * wob(t)), c + V((-.25, 0, mix(.1, .35, k))), 32, 2.4, focus=p + tg * .6 + n * .3)

    def summit(t):
        i = 148
        p, tg, n = helix_at(i=i)
        k = overshoot(seg(t, .0, .4))
        jump = .34 * abs(math.sin(math.pi * t * 2)) * (t < 1.5)
        b.place(p + V((0, 0, .46 + jump)), (-.45, -1, 0), squash=1 - .10 * pulse(t, .08) * (t > .4))
        b.pose((-.5 - .2 * k, -.1, -1 + 2.1 * k), (.5 + .2 * k, -.1, -1 + 2.1 * k))
        b.look(pitch=-10 * k, roll=5 * math.sin(t * 8))
        b.blink(t, happy=t > .5)
        q = ease(seg(t, 0, 2))
        camera((p.x - mix(1.0, 2.0, q), p.y - mix(3.2, 6.0, q), p.z + mix(.5, .7, q)), p + V((-.1, 0, mix(1.0, .55, q))), 32, 2.8, focus=p + V((0, 0, .9)))
        MARKS["bang"] = p + V((0, 0, 2.1))

    rope_ob = tube("rope", [(0, 0, 0), (0, 0, -1)], .035, rope, n=8)
    rope_ob.hide_render = True
    A = V(HELIX[118]) + V((0, -.45, .1))                                 # rope anchor above the canal
    tie = tube("ring", [(A.x + .16 * math.cos(a), A.y, A.z + .16 * math.sin(a)) for a in np.linspace(0, 6.283, 20)], .05, rope, closed=True, n=8)
    tie.hide_render = True

    def rappel(t):
        rope_ob.hide_render = tie.hide_render = False
        H = V((-1.12, -1.3, -.95))
        if t < 2.0:                                                      # feet touch the wall on every beat
            k = (int(t * 2) + ease(t * 2 % 1)) / 4
            pos = V((mix(A.x, -1.12, k), A.y - .45 - .40 * abs(math.sin(t * 2 * math.pi)), mix(A.z - 1.2, H.z - .45, k)))
            fwd = V((.0, 1, 0))
        elif t < 2.5:                                                   # wind-up swing outwards
            k = ease(seg(t, 2.0, 2.5))
            pos = V((-1.12, mix(A.y - .45, A.y - 2.0, k), mix(H.z - .45, H.z - .05, k)))
            fwd = V((0, 1, 0))
        else:
            k = seg(t, 2.5, 3.1)
            pos = V((-1.12, mix(A.y - 2.0, 4.0, k * k * .4 + k * .6), mix(H.z - .05, H.z - .45, ease(min(1, k * 1.6)))))
            fwd = V((0, 1, 0))
        air = t > 2.5
        tilt = V((0, .5, 1)) if air else V((0, -.25, 1))
        b.place(pos, fwd, tilt, squash=1.12 if air else 1)
        if air:
            b.pose((-.5, -.9, .8), (.5, -.9, .8), (-.3, .6, -1), (.3, .6, -1))
            b.look(pitch=-15)
        else:
            s = math.sin(t * 9)
            b.pose((-.06, -.45, 1 + .1 * s), (.06, -.55, .8 - .1 * s), (-.35, -.8, -.6), (.35, -.8, -.6 + .15 * s))
            b.look(pitch=-8, roll=4 * s)
        hand = pos + V((0, .16, .78)) if not air else V((-1.12, A.y - .6 + .5 * math.sin(t * 6), H.z))
        d = hand - A
        rope_ob.location = A
        rope_ob.rotation_mode = "QUATERNION"
        rope_ob.rotation_quaternion = V((0, 0, -1)).rotation_difference(d.normalized())
        rope_ob.scale = (1, 1, d.length + .0)
        k = ease(seg(t, 0, 3.6))
        camera((mix(1.6, -.6, k), mix(-13.5, -6.2, k), mix(1.6, -.5, k)), (mix(.3, -1.0, k), -1, mix(.7, -.7, k)), 32, 2.8, focus=pos + V((0, 0, .5)) if t < 2.6 else (-1.1, -1.4, -.8))
        MARKS["bang"] = V((.9, -1.5, .9))

    moon = None
    if night:
        ball("moon", 3.6, mat("moon", (0, 0, 0), emit=(1, .93, .72), emit_s=2.2), (3.6, 26, 8.6), n=48)

    def ending(t):
        p, tg, n = helix_at(i=150)
        hop = .24 * abs(math.sin(t * 2 * math.pi)) * (1 if t < 4 else 0)
        b.place(p + V((.1, 0, .46 + hop)), (.05, -1, 0), squash=1 - .08 * pulse(t, .08) * (t < 4))
        b.wave(t * 4 * math.pi / 9)
        b.blink(t, happy=t > 2.2)
        k = ease(seg(t, 0, 6))
        camera((mix(-.2, -.8, k), mix(-5.6, -7.6, k), mix(5.1, 4.9, k)), (mix(-.1, -.5, k), 0, mix(6.35, 6.45, k)), 34, 2.8, focus=p + V((0, 0, .9)))

    if night:
        return {"s7_end": (6, ending)}
    return {"s2_climb": (4, climb), "s2_summit": (2, summit), "s2_rappel": (4, rappel)}


# =============================================================== canal
def tunnel(y0, y1, rad, material, seed=0, amp=.16, bend=.25, floor=-1.2, step=.09, xlim=1.4):
    ys = np.arange(y0, y1, step)
    a = np.linspace(0, 2 * np.pi, 121)[:-1]
    Y, A = np.meshgrid(ys, a, indexing="ij")
    U = np.stack([np.cos(A) * rad, Y, np.sin(A) * rad], -1)
    r = rad * (1 + amp * noise3(U * .55, seed) + .05 * np.sin(Y * 3.4 + .8 * np.sin(A * 2)) + .012 * noise3(U * 4, seed + 1, 2))
    X, Z = r * np.cos(A), r * np.sin(A)
    lo = floor + .10 * noise3(U * .8, seed + 2)
    Z = np.where(Z < lo, lo + (Z - lo) * .18, Z)
    X = X + bend * np.sin(Y * .25)
    n, m = X.shape
    idx = np.arange(n * m).reshape(n, m)
    nx = np.roll(idx, -1, 1)
    fs = np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    ob = mesh("tunnel", P, fs, material)
    bvh = BVHTree.FromPolygons(P.tolist(), fs.tolist())

    def fz(x, y):
        """Floor height straight below the tunnel axis."""
        hit = bvh.ray_cast(V((clamp(x, -xlim, xlim), clamp(y, y0 + .1, y1 - .2), 0)), V((0, 0, -1)))[0]
        return hit.z if hit else floor
    return ob, fz


def lumps(material, count=7, seed=0):
    out = []
    for i in range(count):
        o = ball(f"lump{i}", 1, material, n=20)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co *= (1 + .22 * noise3(co * 1.1, seed + i, 2))[:, None]
        o.data.vertices.foreach_set("co", co.ravel())
        o.hide_render = True
        out.append(o.data)
    return out


def set_canal():
    reset()
    world([(0, (.10, .02, .03)), (1, (.20, .05, .05))], .7)
    flesh = mat("flesh", **FLESH)
    tun, fz = tunnel(-3, 26, 1.75, flesh, 4)
    p, n = surface_points(tun, 420, 5, lambda P, N: (P[:, 1] < 7.5) & (P[:, 1] > -2.5))
    n = np.stack([-p[:, 0], 0 * p[:, 0] - .3, -p[:, 2]], 1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    strands("hairs", p, n, np.where(p[:, 2] < -.8, .28, .75), .016, mat("hair", (.07, .03, .015), .45), droop=.35, frizz=.25, k=6)
    fill(38)
    light("AREA", (0, -3.6, .8), 130, (1, .50, .28), 2.6, (0, 3, -.4))
    ball("outside", (3.5, .1, 3.5), glow("outside", (1, .60, .42), .9), (0, -4.6, 0))      # daylight at the entrance
    wax = mat("wax", (.82, .33, .035), .3, sss=1, radius=(1, .30, .05), sss_scale=.10, coat=.5, var=(.55, .17, .012), var_scale=2.2,
              bump=.35, bump_scale=7, bump_dist=.03)
    meshes = lumps(wax)
    rng = random.Random(4)
    W0 = 13.0
    chunks = []
    cx = .25 * math.sin(W0 * .25)
    for layer in range(4):
        for _ in range(58):
            a, r = rng.uniform(0, 6.283), 1.95 * math.sqrt(rng.random())
            x, z = cx + r * math.cos(a), r * math.sin(a)
            if z < -1.35:
                continue
            o = link(bpy.data.objects.new("chunk", rng.choice(meshes)))
            sz = rng.uniform(.26, .42)
            home = V((x, W0 + layer * .33 + rng.uniform(-.1, .1) + .12 * r * r, z))
            o.location, o.scale = home, (sz * 1.1, sz, sz * .95)
            rot0 = Euler([rng.uniform(0, 6) for _ in range(3)])
            o.rotation_euler = rot0
            hole = abs(x - cx) < .60 + rng.uniform(-.08, .08) and z < .28
            chunks.append(dict(o=o, home=home, rot=rot0, layer=layer, hole=hole, sz=sz,
                               v=V((rng.uniform(-1.9, .5), rng.uniform(-2.2, -.7), rng.uniform(.8, 2.6))),
                               w=V([rng.uniform(-9, 9) for _ in range(3)]), h=rng.randrange(2)))
    for i in range(46):                                     # crumbs on the floor and wall drips
        y = rng.uniform(4, 22)
        x = rng.uniform(-1.1, 1.1) + .25 * math.sin(y * .25)
        o = link(bpy.data.objects.new("crumb", rng.choice(meshes)))
        r = rng.uniform(.04, .13)
        o.location, o.scale = (x, y, fz(x, y) + r * .3), (r, r, r * .7)
    b = BEAR[0] = Bear(lamp=170)
    b.lens_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14
    HIT = .5                                                # one swing every .5 s
    cut_y = lambda y: .25 * math.sin(y * .25)

    def fly(c, dt, back):
        v = c["v"].copy()
        if not back:
            v = V((v.x * 1.1, -v.y * .9 + .5, v.z * .8))
        p = c["home"] + v * dt + V((0, 0, -4.6)) * dt * dt
        fl = fz(p.x, p.y) + c["sz"] * .3
        if p.z < fl:
            p.z = fl
            tt = min(dt, .9)
            p.x, p.y = c["home"].x + v.x * tt, c["home"].y + v.y * tt
        c["o"].location = p
        c["o"].rotation_euler = Euler((c["rot"].x + c["w"].x * min(dt, .9), c["rot"].y + c["w"].y * min(dt, .9), c["rot"].z))
        k = c["sz"] * .45
        c["o"].scale = (k, k, k)

    def rest():
        for c in chunks:
            c["o"].location, c["o"].rotation_euler = c["home"], c["rot"]
            c["o"].scale = (c["sz"] * 1.1, c["sz"], c["sz"] * .95)

    def walk(t):
        rest()
        y = mix(1.2, 5.4, t / 3)
        x = cut_y(y)
        b.place((x, y, fz(x, y)), (.06 * math.cos(y), 1, 0))
        b.walk(step(t))
        b.look(pitch=-2 + 4 * math.sin(t * 2), yaw=22 * math.sin(t * 2.6))
        b.blink(t)
        cy = y + mix(3.3, 2.4, t / 3)
        camera((x + .55 + .04 * wob(t), cy, -.62), (x, y, -.46), 28, 2.0, focus=(x, y - .2, -.4))
        MARKS["bang"] = V((x - .75, y, .15))

    def swing(t):
        """returns arm direction; hit lands at the end of each period."""
        k = (t % HIT) / HIT
        a = mix(-20, 150, ease(seg(k, 0, .55))) if k < .6 else mix(150, 35, seg(k, .6, .85) ** 2) if k < .85 else mix(35, -20, seg(k, .85, 1)) * .6 + 14
        return math.radians(a), k

    def dig(t):
        rest()
        nh = int((t + HIT * .15) / HIT)                       # hits landed so far
        for c in chunks:
            if c["hole"]:
                due = c["layer"] * 2 + c["h"] + 1
                if c["layer"] < 3 and nh >= due:
                    fly(c, t - (due * HIT - HIT * .15), True)
        y = mix(11.0, 11.55, seg(t, 1, 4))
        x = cut_y(y) + .02
        b.show_pick(True)
        b.place((x, y, fz(x, y)), (0, 1, 0))
        a, k = swing(t)
        d = (-.42, -math.sin(a), -math.cos(a))
        b.pose(d, (.05, d[1], d[2]), (-.25, -.25, -1), (.25, .3, -1))
        b.lean(pitch=mix(-10, 20, 1 - math.sin(min(a, 1.57)) if k > .6 else 0), bob=.02 * math.sin(k * 6.28))
        b.look(pitch=2, yaw=8)
        shake = .05 * math.exp(-((t + HIT * .15) % HIT) * 14) if nh else 0
        q = t / 4.2
        camera((x + mix(1.32, 1.22, q), y - mix(1.45, 1.25, q), -.22 + shake), (x + .02, y + .62, -.45 - shake), 23, 2.8, focus=(x, y + .3, -.4))
        MARKS["bang"] = V((x - .75, 12.6, .55))
        MARKS["hit"] = V((nh, 0, 0))

    def burst(t):
        rest()
        T0 = 1.0
        for c in chunks:
            if c["hole"]:
                if c["layer"] < 3 and t < T0:
                    c["o"].location = (c["home"].x, c["home"].y - .5, c["home"].z)
                elif t >= T0:
                    fly(c, t - T0 + .02, False)
                elif t > .25:
                    c["o"].location = c["home"] + V((rng.uniform(-.02, .02), .05 * ((t * 12) % 2), rng.uniform(-.02, .02)))
        y = mix(12.0, 15.0, ease(seg(t, T0 - .05, 2.0)))
        x = cut_y(y)
        z = fz(x, y) + .25 * math.sin(math.pi * seg(t, T0, 1.5))
        b.show_pick(t < 1.6)
        b.place((x, y, z), (.12, 1, 0), squash=1 + .1 * math.sin(math.pi * seg(t, T0, 1.4)) - .14 * math.sin(math.pi * seg(t, 1.5, 1.8)))
        if t < 1.5:
            b.pose((-.2, -1, .4), (.4, -.7, .4), (-.2, -.7, -1), (.2, .5, -1))
        elif t < 2.0:
            b.walk(step(t))
        else:
            k = overshoot(seg(t, 2.0, 2.35))
            b.pose((-.35, -.1, -1 + 2.2 * k), (.8, -.2, -.6), (-.12, 0, -1), (.12, 0, -1))
            b.look(pitch=-8 * k)
        b.blink(t, happy=t > 2.2)
        camera((x * .5 - .5, 17.6, -.28), (x * .6, 14.2, -.50), 27, 2.4, focus=(x, max(y, 13.6), -.4))
        MARKS["bang"] = V((x + .9, 14.6, .45))

    # rim light on the far side of the plug
    light("AREA", (.9, 16.6, 1.2), 14, (1, .55, .35), .8, (0, 14, -.5))
    return {"s3_walk": (3, walk), "s3_dig": (4, dig), "s3_burst": (3, burst)}


# =============================================================== eardrum
def set_drum():
    reset()
    world([(0, (.10, .02, .03)), (1, (.20, .05, .05))], .7)
    fill(62)
    flesh = mat("flesh", **FLESH)
    _, fz = tunnel(-6, 10.6, 2.15, flesh, 9, amp=.09, bend=0, floor=-1.4)
    R, D0 = 2.75, 10.0
    FZ = fz(0, 9.7)
    dw, dh = .48, 1.30                                       # half width, height of the door

    g = np.arange(-R, R + .01, .05)
    X, Z = np.meshgrid(g, g, indexing="ij")
    rr = np.hypot(X, Z)
    base = D0 + .50 * np.exp(-(rr / 1.1) ** 2) + Z * -.16
    n = len(g)
    idx = np.arange(n * n).reshape(n, n)
    fs = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    C = np.stack([X, Z], -1).reshape(-1, 2)[fs].mean(1)
    fs = fs[np.hypot(C[:, 0], C[:, 1]) < R]
    C = np.stack([X, Z], -1).reshape(-1, 2)[fs].mean(1)
    inside = (abs(C[:, 0]) < dw) & (C[:, 1] < FZ + dh)
    m = mat("drum", (.80, .66, .62), .22, coat=.7, var=(.70, .42, .42), var_scale=1.6, bump=.25, bump_scale=3, bump_dist=.04)
    nt = m.node_tree
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    pb = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs[0].default_value = (1, .55, .42, 1)
    mx.inputs[0].default_value = .55
    nt.links.new(pb.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    P0 = np.stack([X, base, Z], -1).reshape(-1, 3)
    whole, holed = mesh("drum", P0, fs, m), mesh("drumh", P0, fs[~inside], m)
    bone = mat("bone", (.85, .75, .58), .5)
    tube("malleus", spline([(.05, D0 + .85, 0), (.35, D0 + .75, 1.0), (.7, D0 + .6, 2.4)], 30), np.linspace(.15, .22, 30), bone)
    light("AREA", (.2, 11.5, .9), 95, (1, .56, .32), 2.6, (0, 10, .4))
    light("AREA", (0, -5, 1), 60, (1, .6, .45), 2, (0, 9, 0))
    # door
    dy = float(D0 - .16 * -(.9)) - .02
    door = empty("door", (0, dy, FZ))
    wood = mat("wood", (.34, .15, .055), .55, var=(.20, .08, .03), var_scale=5, bump=.4, bump_scale=14, bump_dist=.01)
    woodl = mat("woodf", (.46, .25, .10), .5, var=(.33, .16, .06), var_scale=6)
    brass = mat("brass", (.85, .55, .18), .2, metal=1)
    for x, z, w, h in [(-dw, dh / 2, .15, dh + .15), (dw, dh / 2, .15, dh + .15), (0, dh, 2 * dw - .15, .15)]:
        rbox("frame", (w, .20, h), woodl, (x, 0, z), door, .025)
    leaf = empty("leaf", (-dw, .02, 0), door)
    for k in range(5):                                       # planks
        x0 = -dw + k * 2 * dw / 5
        ht = dh - .05
        rbox("plank", (2 * dw / 5 - .012, .07, ht), wood, (x0 + dw / 5 + dw, 0, ht / 2), leaf, .012)
    for z in (.28, .92):
        rbox("bar", (2 * dw * .92, .03, .07), brass, (dw, -.045, z), leaf, .01)
    ball("knob", .055, brass, (2 * dw - .14, -.09, .60), leaf, 20)
    ball("plate", (.045, .02, .08), brass, (2 * dw - .14, -.04, .60), leaf, 16)
    inner = glow("inner", (1, .66, .34), 0.0)
    mesh("innerp", [(-2, 11.6, -2.5), (2, 11.6, -2.5), (2, 11.6, .4), (-2, 11.6, .4)], [(0, 1, 2, 3)], inner)
    flood = light("AREA", (0, 11.4, FZ + .8), 0, (1, .70, .40), 1.0, (0, 6, FZ + .3))
    slab = rbox("path", (1.1, 2.6, .08), mat("path", (.45, .16, .14), .5), (0, dy + 1.2, FZ - .045))
    b = BEAR[0] = Bear(lamp=60)
    NEAR = dy - .62

    def ripple(t, hits):
        w = np.zeros_like(rr)
        rx = np.hypot(X, Z - (FZ + .75))
        for h in hits:
            dt = t - h
            if dt > 0:
                w += .11 * np.exp(-dt * 2.2) * np.sin(7 * rx - 16 * dt) * np.exp(-((rx - 2.3 * dt) / .9) ** 2)
        P = np.stack([X, base + w, Z], -1).reshape(-1, 3).astype(np.float32).ravel()
        for o in (whole, holed):
            o.data.vertices.foreach_set("co", P)
            o.data.update()

    def set_door(size, ang):
        on = size > 0
        whole.hide_render, holed.hide_render = on, not on
        slab.hide_render = not on
        for o in list(door.children) + list(leaf.children):
            if o.type != "EMPTY":
                o.hide_render = not on
        door.scale = (max(size, .01),) * 3
        leaf.rotation_euler = (0, 0, math.radians(ang))
        k = ang / 100
        inner.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6 * k
        flood.data.energy = 45 * k

    # the outline the bear draws: four glowing strokes, one per beat
    pen_y = lambda z: float(D0 + .50 * math.exp(-((z * z + .1) / 1.21)) - .16 * z) - .10
    Q = [(-dw, .03), (-dw, dh), (dw, dh), (dw, .03), (-dw, .03)]
    ink = glow("ink", (1, .78, .25), 7)
    line = []
    for (x0, z0), (x1, z1) in zip(Q, Q[1:]):
        for i in range(12):
            q0, q1 = i / 12, (i + 1) / 12
            pts = [(mix(x0, x1, q), pen_y(FZ + mix(z0, z1, q)), FZ + mix(z0, z1, q)) for q in np.linspace(q0, q1, 4)]
            line.append(tube("ink", pts, .035, ink, n=8))
    tip = ball("tip", .075, glow("tip", (1, .9, .55), 14), n=16)
    tipl = light("POINT", (0, 9, 0), 0, (1, .75, .35), .1)
    sparks = [ball("spk", rngd, ink, n=8) for rngd in np.random.default_rng(3).uniform(.015, .04, 44)]
    sdir = np.random.default_rng(4).normal(size=(44, 3)) * (1.2, .5, 1.1) + (0, -1.2, .7)

    def ink_state(u, burst=None):
        """u: strokes completed (0..4); burst: seconds since the outline turned into the door."""
        for i, o in enumerate(line):
            o.hide_render = burst is not None or u * 12 < i + .5
        tip.hide_render = not 0 < u < 4
        tipl.data.energy = 5 if 0 < u < 4 else 0
        for i, o in enumerate(sparks):
            o.hide_render = burst is None or burst > 1.0
            if burst is not None:
                x0, z0 = [(-dw, (i % 11) / 10 * dh), (dw, (i % 11) / 10 * dh), ((i % 11) / 5 * dw - dw, dh), ((i % 11) / 5 * dw - dw, dh)][i % 4]
                d = sdir[i] * burst
                o.location = (x0 + d[0], dy - .1 + d[1], FZ + z0 + d[2] - 1.6 * burst ** 2)
                k = max(.01, 1 - burst)
                o.scale = (k, k, k)

    def pen(u):
        u = clamp(u, 0, 3.999)
        i, f = int(u), u % 1
        x, z = mix(Q[i][0], Q[i + 1][0], f), FZ + mix(Q[i][1], Q[i + 1][1], f)
        return V((x, pen_y(z), z))

    def knock(t):
        ink_state(0)
        y = mix(6.6, NEAR, seg(t, 0, 1.5))
        b.place((0, y, fz(0, y)), (0, 1, 0))
        hits = [2.0, 2.5]
        if t < 1.5:
            b.walk(step(t))
        else:
            k = max(math.exp(-((t - h) / .10) ** 2) for h in hits)
            b.pose((-.45, -.1, -1), (.15, -.5 - .9 * k, .75 - .5 * k))
            b.look(pitch=-6)
            if t > 3.0:                                      # no door... an idea!
                q = overshoot(seg(t, 3.0, 3.3))
                b.pose((-.45, -.1, -1), (.5, -.2, -1 + 2.2 * q))
                b.look(pitch=-8 * q, yaw=30 * q)
                b.lean(bob=.12 * math.sin(math.pi * seg(t, 3.0, 3.5)))
        ripple(t, hits)
        set_door(0, 0)
        k = ease(seg(t, 0, 3))
        camera((mix(1.1, .95, k), mix(2.9, 5.6, k), mix(-.55, -.45, k)), (mix(0, .0, k), 10, mix(.0, -.32, k)), 25, 2.8, focus=(0, y + .1, -.6))
        MARKS["bang"] = V((-.95, 9.6, .75))

    def draw(t):
        ripple(9, [])
        u = min(4, sum(ease(seg(t, .5 + .5 * i, .92 + .5 * i)) for i in range(4)))    # a stroke per beat
        T1 = 3.0
        ink_state(u, t - T1 if t >= T1 else None)
        set_door(mix(1.28, 1, overshoot(seg(t, T1, T1 + .35))) if t >= T1 else 0, 0)
        p = pen(u)
        tip.location, tipl.location = p, p + V((0, -.25, 0))
        gz = fz(0, 9.0)
        if t < 2.6:
            h = p.z - gz                                     # reach: bend down low, hop up high
            d = V((.35, -1, clamp((h - .55) * 1.6, -1.3, 1.1))).normalized()
            paw = V((.175, 0, .50)) + d * .27
            hop = max(0, h - paw.z)
            x = p.x - paw.x
            y = p.y - (-paw.y) - .03
            crouch = clamp((.45 - h) / .45)
            b.place((x, y, gz + hop - .10 * crouch), (0, 1, 0), squash=1 - .12 * crouch)
            swing_ = math.sin(t * 2 * math.pi)
            b.pose((-.8, .1, -.4 + .3 * swing_), d, (-.12, .5 * min(1, hop * 3), -1), (.12, -.2 * min(1, hop * 3), -1))
            b.look(pitch=clamp(-(h - .6) * 40, -28, 22), yaw=-8)
        else:                                                # step back and cheer when the door pops out
            k = ease(seg(t, 2.6, 2.95))
            x, y = mix(-.95, -1.0, k), mix(p.y - .30, NEAR - .35, k)
            q = overshoot(seg(t, T1, T1 + .3))
            b.place((x, y, fz(x, y) + .22 * abs(math.sin(2 * math.pi * t)) * (t > T1)), (.35 - .1 * q, 1 - 1.5 * q, 0))
            b.pose((-.6, -.2, -1 + 2 * q), (.6, -.2, -1 + 2 * q))
            b.blink(.5, happy=t > T1 + .1)
        k = ease(seg(t, 0, 4))
        camera((mix(1.75, 1.35, k), mix(6.75, 6.2, k), FZ + mix(1.0, .95, k)), (mix(.0, -.12, k), 9.9, FZ + .70), 29, 3.2, focus=(0, 9.7, FZ + .7))
        MARKS["bang"] = V((-1.0, 9.6, FZ + 1.75))

    def enter(t):
        ripple(9, [])
        ink_state(0)
        k = ease(seg(t, .5, 1.0))
        shut = seg(t, 3.0, 3.5) ** 2
        set_door(1, 100 * k * (1 - shut))
        if t < 1.5:
            y = NEAR - .30 * ease(seg(t, .4, .9))
            b.place((0, y, fz(0, y)), (.0, 1, 0))
            b.pose((-.45, -.1, -1), (.2, -1, -.1 + .3 * k))
            b.look(yaw=0)
        elif t < 2.0:                                        # glance back at us
            y = NEAR - .30
            q = math.sin(math.pi * seg(t, 1.5, 2.0)) ** .5
            b.place((0, y, fz(0, y)), (.75 * q, 1 - .5 * q, 0))
            b.pose((-.45, -.1, -1), (.7, -.2, -1 + 1.9 * q))
            b.look(yaw=58 * q, pitch=-4)
        else:
            y = mix(NEAR - .30, NEAR + 2.9, seg(t, 2.0, 3.4))
            b.place((0, y, FZ if y > 9.3 else fz(0, y)), (0, 1, 0), scale=1)
            b.walk(step(t, 2))
        b.blink(t)
        q = ease(seg(t, 0, 4))
        camera((mix(1.55, 1.1, q), mix(6.7, 6.2, q), FZ + mix(.85, .75, q)), (.02, 9.8, FZ + .72), 32, 2.4, focus=(0, 9.3, FZ + .6))
        MARKS["bang"] = V((-1.0, 9.6, FZ + 1.7))

    return {"s4_knock": (4, knock), "s4_draw": (4, draw), "s4_enter": (4, enter)}


# =============================================================== ossicles
def set_bones():
    reset()
    world([(0, (.16, .03, .04)), (1, (.25, .07, .08))], .35)
    flesh = mat("mucosa", **{**FLESH, "sss_scale": .6, "var_scale": .25, "bump_scale": 1.4, "bump_dist": .2})
    c = ball("cave", 1, flesh, n=160)
    co = np.empty(len(c.data.vertices) * 3)
    c.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    co = co * np.array([15, 19, 10]) * (1 + .13 * noise3(co * 2.2, 7, 4))[:, None] + (1.5, 0, 0)
    c.data.vertices.foreach_set("co", co.ravel())
    bone = mat("bone", (.86, .74, .54), .42, sss=.6, radius=(1, .6, .35), sss_scale=.25, coat=.25, var=(.74, .56, .38), var_scale=.8,
               bump=.35, bump_scale=6, bump_dist=.03)
    HAND = spline([(-4.3, 0, -3.4), (-3.9, 0, -1.4), (-3.2, 0, .8), (-2.7, 0, 2.3)], 80)
    LONG = spline([(-.45, 0, 2.4), (.1, 0, .9), (.75, 0, -.8), (1.25, 0, -1.7), (1.75, 0, -1.95)], 80)
    s = SDF((-5.2, -1.6, -4.2), (2.4, 1.6, 4.8), .06)
    s.add(s.curve(HAND, np.linspace(.26, .36, 80)), .1)
    s.add(s.ell((-2.4, 0, 3.0), (1.02, .85, 1.12)), .45)
    s.add(s.ell((-3.6, -.5, 1.5), (.55, .28, .25)), .35)
    s.mesh("malleus", bone)
    s = SDF((-1.9, -1.6, -3), (2.6, 1.8, 4.8), .06)
    s.add(s.ell((-.45, 0, 2.95), (1.08, .8, .95)), .1)
    s.add(s.curve(spline([(0, 0, 3.0), (1.0, .4, 3.2), (1.9, .8, 3.25)], 40), np.linspace(.6, .2, 40)), .4)
    s.add(s.curve(LONG, np.linspace(.42, .25, 80)), .35)
    s.add(s.ell((1.75, 0, -1.95), (.30, .32, .32)), .15)
    s.mesh("incus", bone)
    UP = spline([(2.25, 0, -1.8), (2.9, 0, -1.05), (3.8, 0, -.85), (4.75, 0, -1.0)], 60)
    LO = spline([(2.25, 0, -2.1), (2.9, 0, -2.85), (3.8, 0, -3.05), (4.75, 0, -2.9)], 60)
    s = SDF((1.8, -1.6, -4), (5.4, 1.6, 0), .05)
    s.add(s.ell((2.25, 0, -1.95), (.34, .34, .36)), .1)
    s.add(s.curve(UP, .20), .15)
    s.add(s.curve(LO, .20), .15)
    s.add(s.ell((4.85, 0, -1.95), (.20, .75, 1.35)), .15)
    s.mesh("stapes", bone)
    # cochlea, vestibule and semicircular canals
    shell = mat("shell", (.80, .62, .58), .3, sss=1, radius=(.6, .5, 1), sss_scale=.7, coat=.5, var=(.66, .42, .48), var_scale=.6)
    th = np.linspace(0, 2.6 * 2 * math.pi, 300)
    r = 2.9 * np.exp(-.125 * th)
    cc = V((8.6, .4, -2.0))
    P = np.stack([cc.x - r * np.cos(th), cc.y - .10 * th * 1.0, cc.z + r * np.sin(th)], 1)
    P = np.vstack([spline([(5.2, .1, -1.95), (5.4, .2, -1.95), tuple(P[0])], 12)[:-1], P])
    s = SDF((4.6, -3.2, -7), (13.5, 3.8, 2.8), .09)
    s.add(s.curve(P, np.r_[np.full(11, 1.15), .40 * r + .02]), .07)
    s.add(s.ell((6.5, .8, .6), (1.5, 1.1, 1.3)), .5)
    s.mesh("cochlea", shell)
    for c0, rad, nrm in [((6.9, .8, 2.6), 1.6, (0, 1, 0)), ((8.6, 1.2, 1.6), 1.3, (.8, .6, 0)), ((7.6, 1.0, 1.4), 1.5, (0, .5, 1))]:
        q = V((0, 0, 1)).rotation_difference(V(nrm).normalized())
        tube("scc", [tuple(V(c0) + q @ V((rad * math.cos(a), rad * math.sin(a), 0))) for a in np.linspace(0, 6.283, 50)], .28, shell, closed=True)
    win = glow("win", (.22, .62, 1), 2.0)
    ball("window", (.12, .70, 1.26), win, (5.03, .02, -1.95))
    blue = light("POINT", (5.05, -1.6, -1.6), 40, (.25, .6, 1), .5)
    # inner side of the eardrum with the little door
    dr = mat("drumin", (.72, .40, .34), .3, sss=1, sss_scale=.4, coat=.5, emit=(1, .35, .2), emit_s=.10)
    ball("drum", (.7, 6, 5), dr, (-5.55, 0, -.6), n=64)
    wood = mat("wood", (.30, .13, .05), .55, var=(.20, .08, .03), var_scale=5)
    rbox("ledge", (1.6, 2.4, .5), flesh, (-4.7, -.3, -3.95), r=.2)
    rbox("door", (.10, .85, 1.25), wood, (-4.93, -.75, -3.1), r=.05)
    # thin mucosal ligaments for depth
    for p0, p1 in [((-2.4, 0, 4), (-2.2, .8, 9)), ((1.9, .8, 3.25), (4.5, 4, 5)), ((-.4, 0, 3.8), (.4, 1, 9)), ((-3.2, .3, 1), (-6, 5, 4))]:
        tube("lig", spline([p0, tuple((V(p0) + V(p1)) / 2 + V((.2, 0, -.3))), p1], 20), .07, flesh, n=8)
    light("AREA", (-3, -13, 7), 2100, (1, .80, .62), 4, (0, 0, 0))
    light("AREA", (4, 7, 7), 1500, (1, .34, .28), 4, (0, 0, 0))
    fill(110)
    light("AREA", (12, -9, 2), 420, (.45, .65, 1), 3, (6, 0, -1))
    b = BEAR[0] = Bear()
    b.size = 1.3

    def on(curve, u, side, off):
        i = min(int(u * (len(curve) - 1)), len(curve) - 2)
        f = u * (len(curve) - 1) - i
        p = V(curve[i]).lerp(V(curve[i + 1]), f)
        t = V(curve[i + 1] - curve[i]).normalized()
        return p + V(side) * off, t

    def malleus(t):
        u = mix(.05, .72, (int(t * 2) + ease(seg(t * 2 % 1, 0, .6))) / 8)
        p, tg = on(HAND, u, (.25, -1, 0), .66)
        b.place(p, (-.25, 1, 0), tg)
        b.climb(step(t))
        b.look(pitch=-20, yaw=20 * math.sin(t * 2))
        k = ease(t / 4)
        camera((mix(-.9, .8, k), mix(-4.8, -5.9, k), mix(-4.0, -1.4, k)), (p.x + .55, p.y, p.z + mix(.8, .9, k)), 27, 2.6, focus=p + V((0, 0, .5)))
        MARKS["L1"] = V((-3.45, -.35, .3)) if t < 2 else V((-3.0, -.6, 2.6))

    def incus(t):
        # walk across the malleus head, hop onto the incus
        x = mix(-2.9, -1.95, seg(t, 0, 1.0)) if t < 1 else mix(-1.95, -.95, seg(t, 1.0, 1.5)) if t < 1.5 else mix(-.95, .1, seg(t, 1.5, 2.9))
        zm = 3.0 + 1.12 * math.sqrt(max(0, 1 - ((x + 2.4) / 1.02) ** 2))
        zi = 2.95 + .95 * math.sqrt(max(0, 1 - ((x + .45) / 1.08) ** 2))
        hop = seg(x, -1.95, -.95)
        z = max(zm, zi) if hop in (0, 1) else mix(4.0, 3.80, hop) + .55 * math.sin(math.pi * hop)
        b.place((x, 0, z - .02), (1, -.25, 0), squash=1 + .12 * math.sin(math.pi * hop) - .14 * math.sin(math.pi * seg(hop, .9, 1)))
        if 0 < hop < 1:
            b.pose((-1, -.2, .7), (1, -.2, .7), (-.1, -.7, -.8), (.1, .6, -.8))
        else:
            b.walk(step(t))
        b.blink(t)
        q = ease(t / 3)
        camera((mix(-4.2, -1.2, q), mix(-7.6, -9.2, q), mix(5.0, 4.6, q)), (mix(-1.6, 1.0, q), 0, mix(3.9, 2.2, q)), 27, 4, focus=(x, 0, z + .5))
        MARKS["L1"] = V((-2.7, -.8, 2.9))
        MARKS["L2"] = V((-.4, -.8, 2.8))

    def stapes(t):
        if t < 1.0:                                          # slide down the long process
            k = ease(seg(t, 0, 1.0))
            p, tg = on(LONG, mix(.22, .72, k), (.35, -1, 0), .72)
            b.place(p, (-.3, 1, 0), -tg)
            b.climb(step(t, 2))
        elif t < 1.5:                                        # hop, landing on the beat
            k = seg(t, 1.0, 1.5)
            a, _ = on(LONG, .72, (.35, -1, 0), .72)
            e = V((2.9, 0, -.84))
            p = a.lerp(e, k) + V((0, 0, .55 * math.sin(math.pi * k)))
            b.place(p, (1, -.2, 0), squash=1.1)
            b.pose((-1, 0, .8), (1, 0, .8), (-.1, -.5, -1), (.1, .4, -1))
        else:                                                # tightrope across the upper crus
            p, tg = on(UP, mix(.32, .80, seg(t, 1.5, 3.0)), (0, 0, 1), .19)
            w = math.sin(2 * math.pi * t)
            b.place(p, (1, -.12, 0), (0, .10 * w, 1), squash=1 - .12 * pulse(t, .08) * (t < 1.75))
            b.walk(step(t), .55)
            b.limb(b.arms[0], (-1, 0, .25 * w))
            b.limb(b.arms[1], (1, 0, -.25 * w))
        k = ease(seg(t, .1, 3.0))
        camera((mix(1.4, 3.1, k), mix(-9.4, -7.4, k), mix(-.2, -.2, k)), (mix(1.6, 5.0, k), 0, mix(-.9, -1.15, k)), 27, 3.2, focus=p + V((0, 0, .5)))
        MARKS["L2"] = V((.35, -.4, .3))
        MARKS["L3"] = V((3.6, -.2, -3.0))
        MARKS["L4b"] = V((6.9, -1.0, .3))

    return {"s5_malleus": (4, malleus), "s5_incus": (3, incus), "s5_stapes": (3, stapes)}


# =============================================================== cochlea interior
def set_cochlea():
    reset()
    world([(0, (.01, .04, .12)), (1, (.02, .10, .22))], .5)
    wall = mat("wall", (.10, .20, .46), .3, sss=1, radius=(.3, .6, 1), sss_scale=.6, coat=.4, var=(.28, .13, .44), var_scale=.5,
               bump=.5, bump_scale=2.5, bump_dist=.08, emit=(.02, .10, .30), emit_s=.22)
    # duct curling away along a big spiral
    RC = 11.0
    path = lambda a, rad: ((RC - a * .55) * math.cos(a) - RC, (RC - a * .55) * math.sin(a), 0)
    al = np.linspace(-.7, 2.6, 260)
    ph = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    A, F = np.meshgrid(al, ph, indexing="ij")
    U = np.stack([A * 9, np.cos(F) * 3, np.sin(F) * 3], -1)
    rr = 3.0 * (1 + .10 * noise3(U * .5, 3) + .05 * np.sin(A * 40))
    cr, cz = rr * np.cos(F), rr * np.sin(F) * .92 + 1.5
    RD = RC - A * .55 + cr
    P = np.stack([RD * np.cos(A) - RC, RD * np.sin(A), cz], -1)
    n, m = A.shape
    idx = np.arange(n * m).reshape(n, m)
    nx = np.roll(idx, -1, 1)
    mesh("duct", P.reshape(-1, 3), np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4), wall)
    # basilar membrane = the floor ribbon
    fr = np.linspace(-3, 3, 40)
    A, F = np.meshgrid(al, fr, indexing="ij")
    RD = RC - A * .55 + F
    Zf = .05 * np.sin(A * 60) + .10 * (F / 3) ** 2 * 3
    idx = np.arange(A.size).reshape(A.shape)
    floor = mesh("floor", np.stack([RD * np.cos(A) - RC, RD * np.sin(A), Zf], -1).reshape(-1, 3),
                 np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4),
                 mat("basilar", (.75, .28, .42), .3, sss=1, radius=(1, .35, .4), sss_scale=.35, coat=.5, var=(.55, .16, .38), var_scale=1))
    # hair cells: rows of glowing anemone-like stalks; colour driven per object
    cell = mat("cell", (.95, .55, .60), .3, sss=1, radius=(1, .4, .5), sss_scale=.12, coat=.5)
    tip = bpy.data.materials.new("tip")
    tip.use_nodes = True
    nt = tip.node_tree
    pb = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    pb.inputs["Base Color"].default_value = (.55, .28, .30, 1)
    nt.links.new(oi.outputs["Color"], pb.inputs["Emission Color"])
    nt.links.new(oi.outputs["Alpha"], pb.inputs["Emission Strength"])
    ht = .85
    st = tube("stalk", [(0, 0, -.1), (0, 0, .3 * ht), (0, 0, .7 * ht), (0, 0, ht)], [.13, .085, .10, .15], cell, n=14)
    parts = []
    for row, (rad, hh) in enumerate([(.02, .42), (.075, .34), (.12, .25)]):
        for k in range(1 if row == 0 else 6):
            a = k * 2 * math.pi / 6 + row
            d = V((math.cos(a), math.sin(a), 0)) * rad
            parts.append(tube("t", [d + V((0, 0, ht)), d * 1.4 + V((0, 0, ht + hh * .6)), d * 1.9 + V((0, 0, ht + hh))], [.024, .022, .026], tip, n=8))
    with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts, object=parts[0], selected_objects=parts):
        bpy.ops.object.join()
    tuft = parts[0]
    tuft.data.materials.clear()
    tuft.data.materials.append(tip)
    st.hide_render = tuft.hide_render = True
    cells = []
    rng = random.Random(2)
    for a in np.arange(-.42, 2.1, .052):
        for f in (-2.15, -1.55, -.95, 1.05, 1.6, 2.2):
            aa = a + rng.uniform(-.008, .008) + (.026 if int(f * 10) % 2 else 0)
            r = RC - aa * .55 + f + rng.uniform(-.08, .08)
            e = empty("cell", (r * math.cos(aa) - RC, r * math.sin(aa), .04 + .3 * (f / 3) ** 2))
            sc = rng.uniform(.75, 1.15) * (1.0 if abs(f) > 1.2 else .72)
            e.scale = (sc,) * 3
            e.rotation_mode = "QUATERNION"
            o1, o2 = link(bpy.data.objects.new("s", st.data), e), link(bpy.data.objects.new("u", tuft.data), e)
            cells.append((e, o2, aa, f, rng.uniform(0, 6)))
    bub = mat("bub", (.7, .9, 1), .02, trans=0, coat=1, emit=(.35, .7, 1), emit_s=.5)
    nb = bub.node_tree
    fres, trn, mx = nb.nodes.new("ShaderNodeLayerWeight"), nb.nodes.new("ShaderNodeBsdfTransparent"), nb.nodes.new("ShaderNodeMixShader")
    fres.inputs[0].default_value = .25
    nb.links.new(fres.outputs["Facing"], mx.inputs[0])
    nb.links.new(trn.outputs[0], mx.inputs[1])
    nb.links.new(next(x for x in nb.nodes if x.type == "BSDF_PRINCIPLED").outputs[0], mx.inputs[2])
    nb.links.new(mx.outputs[0], next(x for x in nb.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    b0 = ball("bubble", 1, bub, n=20)
    b0.hide_render = True
    bubbles = []
    for _ in range(80):
        o = link(bpy.data.objects.new("b", b0.data))
        r = rng.uniform(.02, .10)
        o.scale = (r, r, r)
        a, f = rng.uniform(-.35, 1.5), rng.uniform(-2.2, 2.2)
        bubbles.append((o, a, f, rng.uniform(0, 4), rng.uniform(.35, .9)))
    # floating musical notes
    notes = []
    cols = [(1, .55, .05), (1, .12, .32), (.10, .85, .42), (.15, .45, 1)]
    nmat = [mat(f"note{i}", c, .3, coat=.5, emit=c, emit_s=.45) for i, c in enumerate(cols)]
    for i in range(16):
        e = empty("note")
        M = nmat[i % 4]
        ball("nh", (.13, .06, .10), M, parent=e, n=16)
        tube("ns", [(.11, 0, 0), (.11, 0, .48)], .022, M, e, n=8)
        if i % 2:
            tube("nf", spline([(.11, 0, .48), (.22, 0, .38), (.28, 0, .22)], 10), np.linspace(.035, .012, 10), M, e, n=8)
        else:
            ball("nh", (.13, .06, .10), M, (.38, 0, .04), e, 16)
            tube("ns", [(.49, 0, .04), (.49, 0, .52)], .022, M, e, n=8)
            tube("nb", [(.11, 0, .47), (.49, 0, .51)], .045, M, e, n=8)
        notes.append((e, rng.uniform(.10, .62), rng.uniform(-1.9, 1.9), rng.uniform(0, 1.4), rng.uniform(0, 6)))
    for a, col, en in [(-.30, (1, .75, .55), 160), (.42, (.25, .65, 1), 300), (1.0, (.75, .35, 1), 300), (1.6, (.2, .9, .9), 260)]:
        x, y, _ = path(a, 0)
        light("AREA", (x, y, 4.0), en, col, 3.0, (x, y, 0))
    b = BEAR[0] = Bear(fur=1.0)
    b.size = 1.3
    fill(75)

    def at(a, f=0.0, z=0.0):
        r = RC - a * .55 + f
        return V((r * math.cos(a) - RC, r * math.sin(a), z))

    def update(t, front):
        """front: angular position of the travelling sound wave (None = calm)."""
        for e, o, a, f, ph0 in cells:
            env = 0 if front is None else math.exp(-((a - front) / .13) ** 2)
            tail = 0 if front is None or a > front else .35 * math.exp(-(front - a) * 2.2)
            s = .07 * math.sin(t * 2 + ph0) + .55 * env * math.sin((a - front) * 26 if front is not None else 0) + .25 * tail * math.sin(t * 13 + a * 18)
            e.rotation_quaternion = Quaternion(V((math.cos(a), math.sin(a), 0)), -s)
            e.location.z = .04 + .3 * (f / 3) ** 2
            e.delta_scale = (1, 1, 1 + .22 * env)            # stretch with the wave, roots stay planted
            g = clamp(env + tail)
            hue = cols[int((a * 9 + f) * 1.0) % 4]
            o.color = (mix(.25 + .5 * hue[0], hue[0], g), mix(.25 + .5 * hue[1], hue[1], g), mix(.25 + .5 * hue[2], hue[2], g), .45 + 5 * g)
        for o, a, f, p0, sp in bubbles:
            z = (p0 + t * sp) % 4
            o.location = at(a + .01 * math.sin(t * 2 + p0 * 5), f + .1 * math.sin(t * 1.6 + p0 * 3), z)
        for e, a, f, dl, ph0 in notes:
            t0 = None if front is None else t - dl - .5
            s = 0 if t0 is None or t0 < 0 else overshoot(seg(t0, 0, .35))
            e.scale = (max(s, .001) * 1.1,) * 3
            if s:
                e.location = at(a + .03 * math.sin(t * 2 + ph0), f, .9 + t0 * .62 + .12 * math.sin(t * 3 + ph0))
                e.rotation_euler = (0, .35 * math.sin(t * 3 + ph0), .5 * math.sin(t * 2 + ph0) + .3)

    def arrive(t):
        update(t, None)
        a = mix(-.05, .22, ease(seg(t, 0, 2.4)))
        z = .75 * (1 - ease(seg(t, 0, 1.8))) + .05 * abs(math.sin(t * 4)) + .04
        turn = math.pi * .93 * ease(seg(t, 2.45, 2.95))
        z += .22 * math.sin(math.pi * seg(t, 2.45, 2.95))
        b.place(at(a, .1, z), (-math.sin(a + turn), math.cos(a + turn), 0), (0, 0, 1))
        if t < 1.8:                                          # slow underwater float
            s = math.sin(t * 4)
            b.pose((-.9, -.2, .25 * s), (.9, -.2, -.25 * s), (-.15, .4 * s, -1), (.15, -.4 * s, -1))
            b.look(pitch=-8, yaw=20 * math.sin(t * 1.8))
        else:
            k = overshoot(seg(t, 1.8, 2.3))
            b.pose((-.7, -.2, -1 + 1.5 * k), (.7, -.2, -1 + 1.5 * k))
            b.look(pitch=-14 * k, yaw=(26 if t < 2.4 else 6) * math.sin(t * 2.2))
        b.blink(t, happy=t > 3.1)
        k = ease(t / 4)
        c = at(mix(-.36, -.20, k), mix(.95, .7, k), mix(1.55, 1.15, k))
        camera(c, at(mix(.5, .52, k), -.35, mix(1.0, .95, k)), 23, 2.8, focus=at(a, .1, z + .6))
        MARKS["bang"] = at(a, -.2, z + 1.75)

    def concert(t):
        front = mix(-.35, 1.5, seg(t, .5, 2.9)) if t > .5 else -.6
        update(t, front)
        a = .30
        lift = .34 * math.exp(-((front - a) / .15) ** 2) if t > .5 else 0
        beat = abs(math.sin(t * 2 * math.pi)) if t > 2 else 0
        s = math.sin(t * 2 * math.pi)
        b.place(at(a, .1, -.02 + lift + .13 * beat), (math.sin(a) + .28, -math.cos(a), 0), (.12 * s * (t > 2), 0, 1), squash=1 + .07 * (beat - .5) * (t > 2))
        if lift > .1:
            b.pose((-.8, -.1, 1), (.8, -.1, 1), (-.4, -.2, -1), (.4, -.2, -1))
            b.look(pitch=-10)
        elif t > 2:
            b.pose((-.7, -.3, .6 + .6 * s), (.7, -.3, .6 - .6 * s), (-.15 - .1 * s, 0, -1), (.15 - .1 * s, 0, -1))
            b.look(roll=10 * s, pitch=-5)
        else:
            b.pose((-.5, -.2, -1), (.5, -.55, .75))          # paw to the ear, listening
            b.look(yaw=-18, roll=10)
        b.blink(t, happy=t > 1.6)
        k = ease(t / 6)
        c = at(mix(.02, -.08, k), mix(-.35, .35, k), mix(.75, 1.1, k))
        camera(c, at(.34, .12, mix(.72, .95, k)), mix(27, 24, k), 2.4, focus=at(a, .1, .7 + lift))
        MARKS["bang"] = at(.36, -1.15, 1.9)

    return {"s6_arrive": (4.0, arrive), "s6_concert": (6.0, concert)}


SETS = {"giant": set_giant, "ear": set_ear, "night": lambda: set_ear(True), "canal": set_canal, "drum": set_drum,
        "bones": set_bones, "cochlea": set_cochlea}

from shots_ent import SETS as ENT_SETS  # noqa: E402  (oval window, nose, mouth, throat; needs the helpers above)

SETS.update(ENT_SETS)
