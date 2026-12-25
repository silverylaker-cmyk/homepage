"""Second half of the journey: the oval window close-up, then nose, mouth and throat."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import *
from bear import Bear
from shots import BEAR, FLESH, MARKS, SKIN, darken, pulse, step, tunnel

RAINBOW = [(1, .28, .22), (1, .62, .12), (.95, .9, .2), (.35, .95, .4), (.2, .65, 1), (.75, .4, 1)]
HIDDEN = (0, 0, -500)


def bright(m, v):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v


def see_through(m, amount):
    """Mix a material with plain transparency (cheap jelly / water, no refraction rays)."""
    nt = m.node_tree
    p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = amount
    nt.links.new(p.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def verts(ob):
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def set_verts(ob, co):
    ob.data.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    ob.data.update()


def dark_attr(ob, val):
    ob.data.attributes.new("dark", "FLOAT", "POINT").data.foreach_set("value", np.clip(val, 0, 1).astype(np.float32))


class Streaks:
    """Speed lines: slim glowing needles flown along a direction."""

    def __init__(self, n, colors, strength=2.0, r=.02, length=.6, seed=0):
        self.rng = np.random.default_rng(seed)
        ms = [glow(f"streak{seed}_{i}", c, strength) for i, c in enumerate(colors)]
        self.obs = [ball("streak", (r, r, length), ms[i % len(ms)], n=8) for i in range(n)]
        self.u = self.rng.random((n, 4))
        for o in self.obs:
            o.rotation_mode = "QUATERNION"
            o.location = HIDDEN

    def put(self, i, p, d, k=1.0):
        o = self.obs[i]
        o.location = p
        o.rotation_quaternion = V((0, 0, 1)).rotation_difference(V(d).normalized())
        o.scale = (min(1, k), min(1, k), k)

    def hide(self):
        for o in self.obs:
            o.location = HIDDEN


def fly_pose(b, t, flap=.12):
    """Superman pose; use with place(up=travel direction)."""
    s = math.sin(t * 4 * math.pi)
    b.pose((-.45, -.15 + flap * s, 1), (.45, -.15 - flap * s, 1), (-.22, .15 * s, -1), (.22, -.15 * s, -1))
    b.look(pitch=-34)


# =============================================================== oval window
def set_window():
    reset()
    world([(0, (.16, .03, .04)), (1, (.25, .07, .08))], .35)
    flesh = mat("mucosa", **{**FLESH, "color": (.66, .27, .22), "var": (.54, .16, .15), "sss_scale": .25, "var_scale": .5, "bump_scale": 2.2, "bump_dist": .08})
    rimm = mat("rim", (.88, .70, .56), .35, sss=.8, radius=(1, .5, .35), sss_scale=.12, coat=.4)
    bone = mat("bone", (.86, .74, .54), .42, sss=.6, radius=(1, .6, .35), sss_scale=.2, coat=.25, var=(.74, .56, .38), var_scale=.8,
               bump=.35, bump_scale=6, bump_dist=.03)
    A, B = 1.12, .78                                         # half axes of the oval opening
    s = SDF((-6, -2.0, -4), (6, 2.6, 4), .07)
    s.d = (-(s.Y - .0) + .35 * np.sin(s.X * .8 + 1) * np.cos(s.Z * .7) * np.clip(np.hypot(s.X / A, s.Z / B) - 1.3, 0, 1)).astype(np.float32)
    s.add(s.ell((2.6, .7, -2.0), (2.3, 1.2, 1.6)), .8)       # promontory
    s.add(s.ell((0, .35, -1.75), (2.4, 1.35, .62)), .45)     # ledge below the window
    hole = np.hypot(s.X / A, s.Z / B)
    s.sub(((hole - 1) * .85).astype(np.float32), .16)
    s.mesh("wall", flesh)
    a = np.linspace(0, 2 * math.pi, 60)
    tube("rim", np.c_[(A + .10) * np.cos(a), 0 * a - .06, (B + .10) * np.sin(a)], .13, rimm, closed=True, n=20)
    # glowing, fluid-filled vestibule behind the opening
    ph = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    ys = np.linspace(.02, 7, 60)
    Y, F = np.meshgrid(ys, ph, indexing="ij")
    k = 1 + .30 * np.sin(np.clip(Y, 0, 3) / 3 * 1.57) + .05 * np.sin(Y * 7)
    P = np.stack([A * k * np.cos(F) - .10 * Y ** 1.4, Y, B * k * np.sin(F)], -1)
    n, m = F.shape
    idx = np.arange(n * m).reshape(n, m)
    nx = np.roll(idx, -1, 1)
    inside = mat("inside", (.10, .28, .62), .25, sss=.6, radius=(.3, .6, 1), sss_scale=.3, coat=.5, emit=(.05, .30, .85), emit_s=.5)
    mesh("inside", P.reshape(-1, 3), np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4), inside)
    ball("end", (2.5, .2, 2.5), glow("end", (.30, .75, 1), 1.6), (-1.2, 7.0, 0))
    blue = light("AREA", (0, 1.4, 0), 60, (.3, .68, 1), 1.0, (0, -3, 0))
    # stapes: footplate exactly as big as the window, hinged on its left edge
    hinge = empty("hinge", (-A - .02, -.16, 0))
    s = SDF((-.4, -3.2, -1.3), (2.7, .4, 1.3), .05)
    s.add(np.maximum((np.hypot((s.X - A) / A, s.Z / B) - 1) * .8, abs(s.Y) - .10).astype(np.float32), .05)
    for q in (-1, 1):
        s.add(s.curve(spline([(A + q * .84, -.05, 0), (A + q * .80, -.9, 0), (A + q * .48, -1.8, 0), (A, -2.25, 0)], 60), .15), .12)
    s.add(s.ell((A, -2.4, 0), (.30, .34, .30)), .12)
    s.mesh("stapes", bone, hinge)
    # splash of droplets when the bear dives in
    rng = np.random.default_rng(2)
    jelly = mat("drop", (.4, .75, 1), .1, coat=1, emit=(.2, .6, 1), emit_s=.9)
    drops = [ball("drop", float(rng.uniform(.03, .08)), jelly, HIDDEN, n=10) for _ in range(46)]
    dv = np.stack([rng.uniform(-2.0, 2.0, 46), rng.uniform(-3.2, -.8, 46), rng.uniform(.2, 3.0, 46)], 1)
    rings = [tube("ring", np.c_[A * np.cos(a), 0 * a, B * np.sin(a)], .035, glow("ringm", (.45, .85, 1), 3), closed=True, n=8) for _ in range(3)]
    light("AREA", (-4, -7, 5), 640, (1, .80, .62), 3, (0, 0, 0))
    light("AREA", (6, -3, 4), 260, (1, .40, .32), 2, (1, 0, -1))
    fill(60)
    b = BEAR[0] = Bear()
    FL = -1.14                                               # top of the ledge

    def enter(t):
        """Tug, tug, the footplate swings open, the bear dives through the exact middle of the oval."""
        opn = .07 * math.sin(math.pi * seg(t, .5, .85)) + .10 * math.sin(math.pi * seg(t, 1.0, 1.35))
        opn = opn + overshoot(seg(t, 1.5, 1.95), 1.2) if t < 3.2 else 1 - seg(t, 3.2, 3.5) ** 2
        hinge.rotation_euler = (0, 0, -math.radians(104) * opn)
        g = 1 + 2.2 * clamp(opn) + 2.5 * math.exp(-((t - 2.8) / .18) ** 2)
        blue.data.energy = 45 * g
        bright(inside, .45 * g)
        if t < 1.5:                                          # both paws on the right edge of the footplate
            pull = max(math.sin(math.pi * seg(t, .5, .85)), math.sin(math.pi * seg(t, 1.0, 1.35)), ease(seg(t, 1.4, 1.5)))
            b.place((1.28, -.62 - .10 * pull, FL), (-.45, 1, 0), (.0, -.30 * pull, 1), squash=1 - .05 * pull)
            b.pose((-.12, -1, .28 + .1 * pull), (-.10, -1, .05 + .1 * pull), (-.2, -.45 * pull, -1), (.2, .3 * pull, -1))
            b.look(pitch=-6 * pull, roll=5 * pull)
        elif t < 2.45:                                       # swings with the door, then takes position facing the opening
            k = ease(seg(t, 1.5, 1.95))
            x, y = mix(1.28, .30, k), mix(-.72, -1.30, k) - .1 * math.sin(math.pi * k)
            c = seg(t, 2.05, 2.45)
            z = FL + .28 * math.sin(math.pi * seg(t, 1.5, 1.95))
            b.place((x, y, mix(z, FL - .02, c)), (mix(-.45, -.22, k), 1, 0), squash=1 - .24 * math.sin(math.pi / 2 * c))
            q = overshoot(seg(t, 1.7, 2.0))
            b.pose((-.6, .2 * c, -1 + 1.6 * q * (1 - c)), (.6, .2 * c, -1 + 1.6 * q * (1 - c)))
            b.look(pitch=6 - 12 * q)
        else:                                                # head-first through the centre of the oval
            k = seg(t, 2.45, 3.25)
            y = mix(-1.35, 5.2, k ** 1.15)
            lift = ease(seg(y, -1.35, -.55))
            z = mix(FL, -.02, lift) + .22 * math.sin(math.pi * seg(y, -1.35, .0))
            x = mix(.30, 0, lift) - .10 * max(0, y) ** 1.4
            d = V((-.12, 1, mix(1.4, 0, ease(seg(y, -1.35, -.2)))))
            b.place((x, y - .45 * lift, z), (0, .001 + (1 - lift), -lift), d, squash=1.14)
            fly_pose(b, t, 0)
            b.pose((-.18, -.1, 1), (.18, -.1, 1), (-.10, .1, -1), (.10, 0, -1))
        for i, o in enumerate(drops):
            dt = t - 2.72
            o.location = HIDDEN
            if 0 < dt < .95:
                o.location = V((.5 * A * math.cos(i), -.1, .5 * B * math.sin(i))) + V(dv[i]) * dt + V((0, 0, -4.0)) * dt * dt
        for i, o in enumerate(rings):
            dt = (t - 2.75 - i * .13) / .6
            o.location = (0, -.14 - .25 * max(0, dt), 0) if 0 < dt < 1 else HIDDEN
            q = .5 + .75 * max(0, min(1, dt))
            o.scale = (q, 1, q)
        k = ease(seg(t, 1.3, 2.7))
        camera((mix(2.7, 1.0, k), mix(-6.0, -5.2, k), mix(1.0, .55, k)), (mix(.25, -.10, k), 0, mix(-.28, -.22, k)), 37, 3.5,
               focus=(0, -.3, 0))
        MARKS["L1"] = V((.30, -.28, .42)) if t < 1.5 else V((-1.2, -1.2, .1))
        MARKS["L2"] = V((.80, -.08, .72))
        MARKS["bang"] = V((1.75, -.5, 1.0))

    return {"s5_window": (4, enter)}


# =============================================================== nose from outside (and the sneeze)
def set_nose():
    reset()
    world([(0, (.45, .20, .14)), (.5, (1.0, .52, .30)), (.62, (.55, .38, .60)), (1, (.12, .25, .62))], .6)
    skin = mat("skin", **{**SKIN, "sss_scale": .22, "var_scale": .25, "bump_scale": 2.5})
    s = SDF((-8.5, -5.2, -12.5), (8.5, 4, 7), .085)
    s.add(s.ell((0, 6.5, -1), (9.5, 7.2, 12)), .1)
    s.add(s.curve(spline([(0, .2, 6), (0, -.9, 3.6), (0, -2.0, 1.6), (0, -2.7, .2)], 60), np.linspace(1.0, 1.45, 60)), .9)
    s.add(s.ell((0, -2.9, -.1), (1.45, 1.35, 1.2)), .5)
    for q in (-1, 1):
        s.add(s.ell((q * 1.55, -1.75, -.35), (1.05, 1.25, 1.0)), .35)
        s.add(s.ell((q * 4.9, .1, -2.2), (2.4, 1.0, 2.2)), 2.2)                # cheeks
        s.add(s.curve(spline([(0, -1.35, -3.95), (q * .8, -1.25, -3.75), (q * 1.9, -.8, -4.5), (q * 2.5, -.3, -5.4)], 30), np.linspace(.42, .22, 30)), .25)
        s.add(s.curve(spline([(0, -1.1, -7.2), (q * 1.2, -1.0, -6.95), (q * 2.5, -.3, -5.5)], 30), np.linspace(.55, .22, 30)), .25)
    s.sub(s.ell((0, -.6, -3.0), (.28, .5, .8)), .4)                            # philtrum
    s.add(s.ell((0, .9, -9.3), (2.9, 1.7, 1.8)), 2.2)                           # chin
    s.sub(s.ell((0, -.5, -5.45), (2.05, 3.0, 1.18)), .15)                      # open mouth
    NOS = [spline([(q * 1.05, -2.15, -1.9), (q * 1.02, -1.75, -.7), (q * .85, -1.0, .5), (q * .7, .6, 1.4)], 60) for q in (-1, 1)]
    for c in NOS:
        s.sub(s.curve(c, np.linspace(.66, .60, 60)), .22)
    ob = s.mesh("face", darken(skin))
    co = verts(ob)
    dn = np.min([cKDTree(c).query(co)[0] for c in NOS], 0)
    d1 = np.clip((.78 - dn) / .12, 0, 1) * np.clip((co[:, 2] + 1.15) / .45, 0, 1)
    d2 = np.clip((1.12 - np.sqrt((co[:, 0] / 2.05) ** 2 + ((co[:, 2] + 5.45) / 1.18) ** 2)) / .12, 0, 1) * np.clip((co[:, 1] + .7) / .5, 0, 1)
    dark_attr(ob, np.maximum(d1, d2))
    lipm = mat("lip", (.72, .22, .20), .35, sss=1, radius=(1, .3, .2), sss_scale=.2, coat=.3)
    tube("lipu", spline([(-2.35, -.45, -5.3), (-1.7, -1.1, -4.42), (-.7, -1.62, -4.02), (0, -1.58, -4.16), (.7, -1.62, -4.02), (1.7, -1.1, -4.42), (2.35, -.45, -5.3)], 60),
         .30 + .12 * np.sin(np.linspace(0, math.pi, 60)), lipm)
    tube("lipl", spline([(-2.35, -.45, -5.4), (-1.5, -1.25, -6.55), (0, -1.55, -6.95), (1.5, -1.25, -6.55), (2.35, -.45, -5.4)], 60),
         .28 + .26 * np.sin(np.linspace(0, math.pi, 60)), lipm)
    ball("tongue", (1.35, 1.1, .5), mat("tng", (.78, .25, .25), .35, sss=1, sss_scale=.2, coat=.5), (0, .1, -6.45))
    tooth = mat("tooth", (.95, .92, .84), .2, coat=.6)
    for q in range(-3, 4):
        rbox("tooth", (.52, .3, .55), tooth, (q * .54, -.35 + .05 * q * q, -4.62 + .02 * q * q), r=.12)
    # nose hairs around both openings
    P, N = [], []
    rng = np.random.default_rng(5)
    for c, q in zip(NOS, (-1, 1)):
        for a in rng.uniform(0, 6.283, 34):
            r = .60
            P.append((c[0][0] + r * math.cos(a), c[0][1] + .28 + r * math.sin(a), -1.05 + .22 * math.sin(a) + rng.uniform(-.1, .25)))
            N.append((-.55 * math.cos(a), -.55 * math.sin(a), -1))
    N = np.array(N) / np.linalg.norm(N, axis=1)[:, None]
    strands("nosehair", np.array(P), N, .62, .022, mat("nh", (.08, .035, .02), .45), droop=.05, frizz=.22, k=6)
    light("SUN", (0, 0, 0), 3.0, (1, .74, .52), .08, (-.85, .55, -.25))
    light("AREA", (7, -9, 6), 330, (.62, .74, 1), 5, (0, -2, -1))
    light("AREA", (-2, -7, -9), 260, (1, .66, .50), 5, (0, -2, -2))
    b = BEAR[0] = Bear()
    b.size = 1.2
    wind = Streaks(110, [(1, 1, 1), (.75, .92, 1), (.6, .85, 1)] + RAINBOW, 1.5, .022, .55, 1)
    stars = [ball("star", float(rng.uniform(.05, .14)), glow(f"star{i % 6}", RAINBOW[i % 6], 1.6), HIDDEN, n=18) for i in range(60)]
    sv = rng.normal(size=(60, 3)) * (2.6, 1.0, 1.7) + (.6, -7.0, -2.4)
    mist = Streaks(60, [(.9, .97, 1)], 1.8, .03, .7, 7)
    IN = spline([(3.6, -12.2, -6.2), (2.4, -10.0, -5.2), (-.4, -8.0, -3.7), (-1.2, -6.0, -2.7), (.5, -4.0, -3.2), (1.10, -2.35, -2.6), (1.03, -1.9, -1.0), (.9, -1.2, .4)], 300)
    LOOP = spline([(1.02, -1.8, -1.0), (1.2, -4.4, -3.4), (1.6, -6.4, -4.4), (1.2, -7.2, -3.6), (-.2, -6.8, -2.9), (-1.3, -5.8, -4.0), (-1.1, -4.8, -6.6), (-.4, -4.0, -9.6), (0, -3.2, -13)], 300)
    TI = [np.gradient(c, axis=0) for c in (IN, LOOP)]

    def along(c, d, k):
        k = clamp(k) * (len(c) - 1.01)
        i, f = int(k), k % 1
        return V(c[i]).lerp(V(c[i + 1]), f), V(d[i]).normalized()

    def approach(t):
        """Surf the wind to the nose; a big sniff on beat 5 sucks the bear in."""
        mist.hide()
        for o in stars:
            o.location = HIDDEN
        suck = ease(seg(t, 2.0, 2.4))
        k = .62 * ease(seg(t, -1.0, 2.1)) if t < 2.1 else .62 + .38 * seg(t, 2.1, 3.6) ** 1.8
        p, d = along(IN, TI[0], k)
        roll = .5 * math.sin(t * math.pi)
        side = V((math.cos(roll), 0, math.sin(roll)))
        b.place(p - d * .5, V((-.2, .25, -1)) + side * .4, d, squash=1 + .22 * suck)
        fly_pose(b, t)
        b.blink(t, happy=t < 2)
        if t > 2:
            b.pose((-.9, .2 * math.sin(t * 25), -.6), (.9, -.2 * math.sin(t * 25), -.6), (-.35, 0, -1), (.35, 0, -1))
        sp = 1.0 + 2.2 * suck
        for i in range(110):
            u = wind.u[i]
            q = (u[0] + (t * .42 if t < 2 else .84 + (t - 2) * 1.1)) % 1
            pp, dd = along(IN, TI[0], q)
            r = 1.5 * (1 - q) ** .7 + .12
            wind.put(i, pp + V(((u[1] - .5) * 2 * r, (u[2] - .5) * r, (u[3] - .5) * 2 * r)), dd, (.35 + .5 * u[1]) * (1 + .6 * suck) * (1 if q < .93 else .01))
        # nostrils flare with the breath
        fl = 1 + .05 * suck + .012 * pulse(t)
        ob.scale = (fl, 1, 1)
        k = ease(seg(t, 0, 2.6))
        camera((mix(3.4, 1.9, k), mix(-13.5, -8.6, k), mix(-4.6, -5.0, k)), (mix(.2, .45, k), -2, mix(-1.2, -1.5, k)), mix(29, 33, k), 5.6, focus=(p.x, max(-9, p.y), p.z))
        MARKS["bang"] = V((-2.9, -3, 1.0))
        MARKS["L1"] = V((1.35, -2.75, -1.15))

    def sneeze(t):
        """Aa-choo on the downbeat: out of the nostril, one loop, then tumbling down past the chin."""
        wind.hide()
        T0 = .5
        jerk = math.exp(-max(0, t - T0) * 7) if t >= T0 else 0
        ob.scale = (1 + .06 * jerk + .05 * seg(t, 0, .4) * (t < T0), 1, 1)
        ob.rotation_euler = (-.05 * seg(t, 0, .45) * (t < T0) + .07 * jerk, 0, 0)
        k = seg(t, T0, 4.4)       # still falling when we cut
        k = k ** .72
        p, d = along(LOOP, TI[1], k)
        if t < T0:
            p = V((1.0, -.5, .9))
        a = -t * 4 * math.pi
        side = d.cross(V((1, 0, 0))).normalized()
        b.place(p, side * math.cos(a) + d.cross(side) * math.sin(a), d, squash=1.1)
        b.pose((-1, -.3, .5 * math.sin(t * 19)), (1, -.3, -.5 * math.sin(t * 19)), (-.6, -.3, -1), (.6, .3, -1))
        for i, o in enumerate(stars):
            dt = t - T0
            o.location = V((1.0, -2.0, -1.8)) + V(sv[i]) * dt * (1 - .25 * dt) + V((0, 0, -1.2)) * dt * dt if 0 < dt < 1.6 else HIDDEN
        for i in range(60):
            u = mist.u[i]
            dt = t - T0 - u[0] * .25
            if 0 < dt < .6:
                q = 1 if i % 2 else -1
                dd = V((q * .2 + (u[1] - .5) * .9, -1, -.62 + (u[2] - .5) * .8))
                mist.put(i, V((q * 1.03, -2.1, -1.9)) + dd * dt * 13, dd, 1 - dt)
            else:
                mist.put(i, HIDDEN, (0, 0, 1))
        sh = .16 * jerk
        q = ease(seg(t, 1.0, 2.6))
        camera((mix(1.6, .6, q) + sh * math.sin(t * 70), mix(-11.2, -10.4, q), mix(-4.8, -4.6, q) + sh * math.cos(t * 83)), (mix(.35, 0, q), -2, mix(-2.4, -4.9, q)), 28, 5.6,
               focus=(0, max(-8.5, p.y), -3), roll=.05 * jerk)
        MARKS["bang"] = V((-2.6, -4, -.2))
        MARKS["L1"] = V((0, -1.4, -6.9))

    # the way back: heights of the chin / lower lip in front, and of the lip / tongue inside the mouth
    trees = []
    for o in [ob] + [x for x in bpy.context.scene.objects if x.name.startswith(("lipl", "tongue"))]:
        trees.append(BVHTree.FromPolygons(verts(o).tolist() if o.name[0] != "t" else (verts(o) + np.array(o.location)).tolist(), [tuple(p.vertices) for p in o.data.polygons]))

    def cast(p, d):
        return [h[0] for h in (t.ray_cast(V(p), V(d)) for t in trees) if h[0]]
    zs = np.linspace(-12, -6.5, 80)
    front = np.array([min([h.y for h in cast((0, -9, z), (0, 1, 0))] or [0]) for z in zs])
    front = np.convolve(np.pad(front, 6, mode="edge"), np.hanning(15)[1:-1] / np.hanning(15).sum(), "valid")
    yin = np.linspace(-2.0, 3.0, 60)
    sill = np.array([max([h.z for h in cast((0, y, -5.4), (0, 0, -1))] + [-6.55]) for y in yin])
    sill = np.convolve(np.pad(sill, 4, mode="edge"), np.ones(9) / 9, "valid")
    skin_y, floor_z = lambda z: float(np.interp(z, zs, front)), lambda y: float(np.interp(y, yin, sill))

    def climb_in(t):
        """Up the chin one pull per beat, over the lower lip, a wave, and on foot into the mouth."""
        wind.hide()
        mist.hide()
        for o in stars:
            o.location = HIDDEN
        ob.scale, ob.rotation_euler = (1, 1, 1), (0, 0, 0)
        SC = .92
        z1, ylip = -7.75, -1.55
        if t < 2.0:
            z = mix(-10.3, z1, (int(t * 2) + ease(seg(t * 2 % 1, 0, .6))) / 4)
            up = V((0, skin_y(z + 1.0) - skin_y(z), 1.0)).normalized()
            p = V((0, min(skin_y(z), skin_y(z + .5), skin_y(z + 1.0)) - .34, z))
            b.place(p, (0, 1, 0), up, scale=SC)
            b.climb(step(t))
        elif t < 2.5:
            k = seg(t, 2.0, 2.5)
            p = V((0, skin_y(z1) - .45, z1)).lerp(V((0, ylip, floor_z(ylip))), ease(k)) + V((0, -.55 * math.sin(math.pi * k), .55 * math.sin(math.pi * k)))
            b.place(p, (.9 * k, 1 - 1.9 * k, 0), squash=1.08, scale=SC)
            b.pose((-.6, -.4, 1), (.6, -.4, 1), (-.25, -.6, -.8), (.25, .2, -1))
        elif t < 3.25:                                       # ta-dah
            b.place((0, ylip, floor_z(ylip)), (.15, -1, 0), squash=1 - .16 * math.exp(-(t - 2.5) / .07), scale=SC)
            b.wave((t - 2.5) * 4 * math.pi / 9)
            b.blink(t, happy=True)
        else:                                                # turn round and stroll in
            k = seg(t, 3.5, 5.0)
            y = mix(ylip, 1.9, k)
            a = math.pi * ease(seg(t, 3.25, 3.6))
            b.place((0, y, floor_z(y)), (math.sin(a) + .10 * (a == math.pi), -math.cos(a), 0), scale=SC)
            b.walk(step(t), 1 if t > 3.4 else .3)
        q, w = ease(seg(t, .6, 2.6)), ease(seg(t, 3.0, 5.0))
        camera((mix(3.6, .5, q), mix(-8.2, -8.6, q) + 1.6 * w, mix(-9.6, -5.7, q)), (0, -1.3, mix(-8.9, -5.75, q) + .1 * w), 29, 4, focus=(0, -1.6 + 1.5 * w, mix(-8.8, -5.9, q)))
        MARKS["L1"] = V((0, -1.4, -6.9))

    return {"n1_nose": (4, approach), "n3_sneeze": (3, sneeze), "n4_climb": (5, climb_in)}


# =============================================================== nasal cavity: surfing the cilia
def set_cilia():
    reset()
    world([(0, (.16, .03, .06)), (1, (.30, .08, .12))], .8)
    flesh = mat("flesh", **{**FLESH, "color": (.80, .30, .30), "var": (.66, .17, .24), "sss_scale": .3})
    BD, Y1 = 1.0, 46.0
    tun, fz = tunnel(-7, Y1 + 8, 2.35, flesh, 21, amp=.10, bend=BD, floor=-1.35, step=.12, xlim=2.3)
    cx = lambda y: BD * np.sin(np.asarray(y) * .25)
    dcx = lambda y: BD * .25 * math.cos(y * .25)
    ys = np.linspace(-6, Y1 + 6, 260)
    tb = mat("turb", **{**FLESH, "color": (.86, .36, .36), "var": (.72, .22, .28), "sss_scale": .3})
    for q, z, r in [(-1, .35, .50), (1, .35, .50), (-1, 1.35, .36), (1, 1.35, .36)]:       # turbinates: soft shelves on both walls
        tube("turb", np.c_[cx(ys) + q * (1.95 + .10 * np.sin(ys * .9 + z)), ys, z + .14 * np.sin(ys * .7 + q)], r + .06 * np.sin(ys * 1.3 + q), tb, n=20)
    for yy in (-6.6, Y1 + 7):
        ball("end", (4, .1, 4), mat("endm", (.05, .01, .015), 1), (float(cx(yy)), yy, 0))
    # carpet of cilia, moved every frame as a travelling (metachronal) wave
    rng = np.random.default_rng(8)
    n = 64000
    y = rng.uniform(-5, Y1 + 5, n)
    x = rng.uniform(-1.25, 1.25, n)
    root = np.stack([cx(y) + x, y, np.zeros(n)], 1)
    gy, gx = np.arange(-6, Y1 + 6, .1), np.arange(-1.3, 1.31, .1)
    H = np.array([[fz(float(cx(v)) + u, float(v)) for u in gx] for v in gy])
    fi, fj = np.clip((y + 6) / .1, 0, len(gy) - 1.01), np.clip((x + 1.3) / .1, 0, len(gx) - 1.01)
    i0, j0 = fi.astype(int), fj.astype(int)
    fi, fj = fi - i0, fj - j0
    root[:, 2] = (H[i0, j0] * (1 - fi) * (1 - fj) + H[i0 + 1, j0] * fi * (1 - fj) + H[i0, j0 + 1] * (1 - fi) * fj + H[i0 + 1, j0 + 1] * fi * fj) - .03
    ln = rng.uniform(.30, .42, n) * (1 + .5 * np.clip(abs(x) - .6, 0, 1))
    K = 5
    cil = strands("cilia", root, np.tile((0., 0, 1), (n, 1)), .3, .015, fur_mat("cilm", (.95, .42, .48), (1.0, .80, .74)), droop=0, frizz=0, k=K)
    attr = cil.data.attributes["position"].data
    ss = np.linspace(0, 1, K)[None, :]

    def wave_cilia(t, amp=1.0):
        ph = y * 3.4 - t * 4 * math.pi + x * .5              # two strokes per second = one per beat
        bend = amp * (.55 * np.sin(ph) + .20)
        swayx = .10 * np.sin(ph * .5 + x * 3)
        L = (ln * (1 - .18 * bend ** 2))[:, None]
        pts = np.empty((n, K, 3), np.float32)
        pts[..., 0] = root[:, :1] + L * swayx[:, None] * ss ** 2
        pts[..., 1] = root[:, 1:2] + L * bend[:, None] * ss ** 1.7
        pts[..., 2] = root[:, 2:] + L * ss
        attr.foreach_set("vector", pts.ravel())
        cil.data.update_tag()

    # mucus river gliding on the tips
    fy, fx = np.arange(-6, Y1 + 6, .11), np.linspace(-.72, .72, 17)
    FY, FX = np.meshgrid(fy, fx, indexing="ij")
    base = np.interp(FY.ravel(), gy, H[:, len(gx) // 2]).reshape(FY.shape)
    idx = np.arange(FY.size).reshape(FY.shape)
    slime = see_through(mat("slime", (.62, .92, .55), .06, coat=1, spec=.8, emit=(.45, .85, .35), emit_s=.10), .42)
    WX = FX * (1 + .16 * np.sin(FY * 1.1)) + cx(FY)

    def level(yy, xx, t):
        return .36 + .085 * np.sin(yy * 3.4 - t * 4 * math.pi) + .05 * np.sin(yy * 1.1 + xx * 3) - .12 * (abs(xx) / .72) ** 4

    river = mesh("river", np.stack([WX, FY, base], -1).reshape(-1, 3), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4), slime)

    def wave_river(t):
        set_verts(river, np.stack([WX, FY, base + level(FY, FX, t)], -1).reshape(-1, 3))
    # passengers: dust bunnies stuck in the mucus
    dustm = mat("dust", (.36, .33, .36), 1, sheen=.5)
    eye, eyew = mat("eye", (.01, .01, .01), .1), mat("eyew", (.95, .95, .95), .3)
    dust = []
    for i in range(16):
        r = float(rng.uniform(.10, .19))
        e = empty("dust")
        ball("d", r, dustm, parent=e, n=16)
        p, nm = ell_points(r, 420, i)
        strands("df", p, nm, r * .8, .006, fur_mat("dfm", (.22, .20, .23), (.55, .5, .55)), e, droop=.1, frizz=.7, seed=i)
        for q in (-1, 1):
            ball("w", r * .34, eyew, (q * r * .42, -r * 1.05, r * .35), e, 12)
            ball("p", r * .17, eye, (q * r * .42, -r * 1.36, r * .35), e, 10)
        dust.append((e, float(rng.uniform(2, Y1)), float(rng.choice([-1, 1]) * rng.uniform(.35, .6)), r))
    # surfboard
    board = empty("board")
    board.rotation_mode = "QUATERNION"
    ball("bd", (.20, .74, .035), mat("bd", (.95, .32, .10), .25, coat=1), parent=board, n=40)
    ball("bs", (.065, .745, .037), mat("bs", (1, .93, .80), .25, coat=1), parent=board, n=40)
    ball("fin", (.018, .10, .12), mat("fin", (.1, .3, .55), .3), (0, -.55, -.08), board, 16)
    spray = [ball("spray", float(rng.uniform(.02, .055)), mat("spraym", (.7, 1, .65), .1, coat=1, emit=(.5, .9, .4), emit_s=.3) if i == 0 else bpy.data.materials["spraym"], n=8) for i in range(60)]
    su = rng.random((60, 4))
    wind = Streaks(70, [(1, .92, .88), (1, .75, .7)], .9, .010, .55, 3)
    fill(75)
    for i, yy in enumerate(np.arange(-3, Y1 + 6, 5.5)):
        light("AREA", (float(cx(yy)) + .6 * (-1) ** i, float(yy), 1.7), 70, [(1, .74, .60), (1, .55, .62), (.80, .72, 1)][i % 3], 1.6, (float(cx(yy)), float(yy) + 1, -1.2))
    b = BEAR[0] = Bear(lamp=0)

    def where(t):
        """Distance along the river: fast ride, then the nose starts to tickle and everything slows."""
        if t < 5.5:
            return 1.5 + 5.6 * t + .25 * math.sin(2 * math.pi * t)
        q = min(t - 5.5, 2.5)
        return 1.5 + 5.6 * 5.5 + 5.6 * (q - q * q / 5.4) * .9

    def ride(t):
        tick = ease(seg(t, 5.9, 7.6))
        shiver = tick * math.sin(t * 60) * .035
        wave_cilia(t, 1 + .5 * tick)
        wave_river(t)
        yb = where(t)
        weave = .34 * math.sin(math.pi * t) * (1 - .8 * tick)
        slope = .34 * math.pi * math.cos(math.pi * t) / 5.6 * (1 - .8 * tick) + dcx(yb)
        xb = float(cx(yb)) + weave
        zf = float(np.interp(yb, gy, H[:, len(gx) // 2])) + float(level(np.float64(yb), np.float64(weave), t))
        hop = .85 * math.sin(math.pi * seg(t, 3.5, 4.5))     # the big jump: take-off and landing on the beat
        z = zf + .05 + hop
        fw = V((slope, 1, .22 * math.cos(2 * math.pi * t) * .3 + (.55 * math.cos(math.pi * seg(t, 3.5, 4.5)) if 3.5 < t < 4.5 else 0))).normalized()
        bank = -.42 * math.cos(math.pi * t) * (1 - .8 * tick)
        up = V((math.sin(bank), 0, math.cos(bank)))
        up = (up - fw * up.dot(fw)).normalized()
        sd = fw.cross(up)
        board.location = V((xb + shiver, yb, z))
        board.rotation_quaternion = Matrix((sd, fw, up)).transposed().to_quaternion()
        spinj = 2 * math.pi * ease(seg(t, 3.55, 4.4))
        face = sd * math.cos(.5 + spinj) + fw * math.sin(.5 + spinj)
        land = math.exp(-((t - 4.58) / .10) ** 2)
        b.place(V((xb + shiver, yb, z)) + up * .035, face, up, squash=1 - .20 * land + .08 * math.sin(math.pi * seg(t, 3.5, 4.5)) - .05 * pulse(t))
        s = math.sin(math.pi * t)
        b.pose((-1, -.15, .30 + .35 * s), (1, -.15, .30 - .35 * s), (-.42, -.12, -1), (.42, -.12, -1))
        if 3.5 < t < 4.5:
            b.pose((-.7, -.2, 1), (.7, -.2, 1), (-.4, -.5, -.8), (.4, -.5, -.8))
        b.look(pitch=-4, yaw=32, roll=8 * s)
        b.blink(t, happy=2 < t < 5.5)
        if t > 6:
            b.pose((-.5, -.8, .8), (.5, -.8, .8), (-.42, -.12, -1), (.42, -.12, -1))
            b.look(pitch=-16 * tick, yaw=20 * math.sin(t * 6))
        for e, y0, f, r in dust:
            yy = (y0 + 1.3 * t) % Y1
            if abs(yy - yb) < .9 and abs(f - weave) < .4:    # politely step aside
                f = math.copysign(.62, f)
            zz = float(np.interp(yy, gy, H[:, len(gx) // 2])) + float(level(np.float64(yy), np.float64(f), t)) + r * .55
            e.location = (float(cx(yy)) + f, yy, zz)
            e.rotation_euler = (0, .25 * math.sin(2 * math.pi * t + y0), .5 * math.sin(t * 2 + y0) + (math.pi if VIEW(t) > 0 else 0))
        for i, o in enumerate(spray):
            u = su[i]
            q = (u[0] + t * 2.2) % 1
            big = 1 + 1.6 * land
            o.location = V((xb, yb, zf)) - fw * (.45 + 1.4 * q) + V(((u[1] - .5) * (1.0 + q) * big, 0, big * (u[2] * 1.5 * q - 1.5 * q * q) + .02))
            k = max(.01, (1 - q) * (0 if hop > .2 else 1) * (1 - tick))
            o.scale = (k, k, k)
        for i in range(70):
            u = wind.u[i]
            a = u[1] * 6.283
            yy = yb + 9 - ((u[0] + t * (1.5 + u[2])) % 1) * 18
            r = 1.05 + .45 * u[3]
            wind.put(i, V((float(cx(yy)) + r * math.cos(a), yy, .15 + r * .9 * math.sin(a))), (dcx(yy), 1, 0), max(.01, (1 - 1.3 * tick)))
        # cameras, cut on the bar line: front low / chase / side fly-by with the jump / close-up for the tickle
        if t < 2:
            c = yb + mix(3.5, 2.5, ease(t / 2))
            camera((float(cx(c)) + .35, c, zf + .55), (xb, yb, zf + .55), 24, 3.2, focus=(xb, yb, zf + .6), roll=.10 * s)
        elif t < 3.5:
            c = yb - 2.9
            camera((float(cx(c)) - .15, c, zf + 1.15), (float(cx(yb + 2.2)), yb + 2.2, zf + .35), 21, 4, focus=(xb, yb, zf + .6), roll=-.20 * math.cos(math.pi * t))
        elif t < 5.5:
            c = yb + 2.9
            camera((float(cx(c)) - .55, c, zf + .40), (xb + .05, yb, zf + .85 + .25 * hop), 21, 3.6, focus=(xb, yb, zf + .8), roll=.06)
        else:
            c = yb + mix(2.3, 1.55, tick)
            camera((float(cx(c)) + .15 + shiver * .4, c, zf + .62), (xb, yb, zf + .74), 27, 2.4, focus=(xb, yb - .1, zf + .8), roll=.12 * tick * math.sin(2 * math.pi * t))
        MARKS["bang"] = V((xb - .95, yb, zf + 1.45)) if VIEW(t) < 0 else V((xb + .95, yb, zf + 1.45))
        MARKS["L1"] = V((float(cx(yb + 1.6)) + .95, yb + 1.6, zf + .05)) if VIEW(t) < 0 else V((float(cx(yb + .9)) - .95, yb + .9, zf + .05))

    VIEW = lambda t: -1 if 2 <= t < 3.5 else 1               # +1: camera looks back at the bear
    return {"n2_cilia": (8, ride)}


# =============================================================== mouth
def set_mouth():
    reset()
    world([(0, (.20, .04, .05)), (1, (.35, .10, .10))], .7)
    flesh = darken(mat("flesh", **{**FLESH, "color": (.80, .27, .24), "var": (.66, .16, .17), "sss_scale": .25, "bump_scale": 2.6}))
    s = SDF((-4.4, -6, -4), (4.4, 8.5, 4), .08)
    s.d[:] = -5
    s.sub(s.ell((0, -.6, .1), (3.1, 4.6, 2.35)), .1)
    s.sub(s.curve(np.linspace((0, 2.6, -.35), (0, 9, -1.2), 60), np.linspace(1.55, 1.25, 60)), .35)
    for r, yy, k in [(.30, 2.75, 1.0), (.26, 3.75, .90)]:                      # the two arches framing the tonsils
        s.add(s.curve(spline([(-1.85 * k, yy, -2.2), (-1.65 * k, yy, -.7), (-1.05 * k, yy, .75), (0, yy, 1.12), (1.05 * k, yy, .75), (1.65 * k, yy, -.7), (1.85 * k, yy, -2.2)], 90), r), .22)
    ob = s.mesh("mouth", flesh)
    co = verts(ob).copy()
    sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    loose = np.exp(-((co[:, 1] - 3.0) / 1.0) ** 2) * sm((co[:, 2] + .5) / 1.2) * np.exp(-(co[:, 0] / 1.7) ** 2)      # the soft palate
    dark_attr(ob, (co[:, 1] - 4.2) / 1.6)
    ball("deep", (2.2, .3, 2.2), mat("deep", (.002, .001, .001), 1, spec=0), (0, 7.6, -1.0))
    tm = mat("tongue", (.84, .30, .30), .38, sss=1, radius=(1, .3, .2), sss_scale=.25, coat=.45, var=(.72, .20, .22), var_scale=1.0, bump=.6, bump_scale=16, bump_dist=.03, voronoi=True)
    s = SDF((-2.6, -5.2, -3.4), (2.6, 4, .2), .07)
    s.add(s.ell((0, -.7, -1.95), (1.95, 4.0, 1.0)), .1)
    s.sub(s.curve(np.linspace((0, -4.6, -.80), (0, 2.4, -.72), 60), .14), .35)
    s.mesh("tongue", tm)
    TOP = lambda y: -1.95 + 1.0 * math.sqrt(max(0, 1 - ((y + .7) / 4.0) ** 2)) - .05
    tooth = mat("tooth", (.96, .93, .86), .15, coat=.8, sss=.3, sss_scale=.05)
    for up in (1, -1):
        for i in range(-6, 7):
            a = i * .235
            o = rbox("tooth", (.60, .42, .72), tooth, (2.35 * math.sin(a), -.9 - 2.9 * math.cos(a), up * 1.42 + .05), r=.16)
            o.rotation_euler = (0, 0, a)
    pink = mat("uvula", (.92, .36, .34), .25, sss=1, radius=(1, .3, .2), sss_scale=.2, coat=.8)
    uv = empty("uv", (0, 2.62, 1.05))
    s = SDF((-.7, -.6, -1.75), (.7, .6, .4), .04)
    s.add(s.curve(np.linspace((0, 0, .2), (0, 0, -1.0), 40), np.linspace(.30, .17, 40)), .1)
    s.add(s.ell((0, 0, -1.12), (.27, .25, .33)), .18)
    uo = s.mesh("uvula", pink, uv)
    uco = verts(uo).copy()
    ton = []
    for q in (-1, 1):
        e = empty("ton", (q * 1.40, 3.0, -.62))
        o = ball("tonsil", (.55, .50, .70), mat("tonsil", (.94, .42, .38), .3, sss=1, radius=(1, .3, .2), sss_scale=.25, coat=.7, bump=.5, bump_scale=5, bump_dist=.05), parent=e)
        ton.append(e)
    light("AREA", (0, -5.0, .6), 260, (1, .88, .76), 2.2, (0, 2, -.4))
    light("AREA", (1.2, 1.6, 1.9), 60, (1, .60, .50), 1.0, (0, 3, -.8))
    light("AREA", (-1.6, .5, 1.7), 45, (1, .70, .62), 1.0, (0, 2.5, -1))
    fill(70)
    b = BEAR[0] = Bear(lamp=0)
    LEFT, RIGHT = V((-1.05, 2.62, .0)), V((1.05, 2.62, .0))
    HANG = lambda a: V((0, 2.62, 1.05)) + V((math.sin(a), 0, -math.cos(a))) * 1.30
    # each hop takes one beat: tongue, left tonsil, right tonsil, uvula
    hops = [(1.0, V((0, -1.2, TOP(-1.2))), 0), (1.5, V((-.15, .8, TOP(.8))), .8), (2.0, LEFT, .45), (2.5, RIGHT, .22), (3.0, HANG(.40) + V((0, -.28, -1.0)), 0)]
    S0, OUT = 3.0, 7.0                                       # snoring starts / the third snore swallows the bear

    def snore(t):
        """(rattle, puff): one second of rattling breath in, one second of breath out."""
        if t < S0:
            return 0, 0
        q = (t - S0) % 2
        return (math.sin(math.pi * q) ** .6, 0) if q < 1 else (0, math.sin(math.pi * (q - 1)) ** .8)

    def play(t):
        for e, t0 in zip(ton, (2.0, 2.5)):                   # tonsils squash like bouncy cushions
            dt = t - t0
            j = .34 * math.exp(-dt * 5) * math.cos(dt * 22) if dt > 0 else .03 * math.sin(2 * math.pi * t)
            j += .10 * snore(t)[0] * math.sin(8 * math.pi * t)
            e.scale = (1 + .35 * j, 1 + .35 * j, 1 - j)
        rat, puff = snore(t)
        ph = 8 * math.pi * t                                 # four flaps a second, same pulse as the sound
        # soft palate: sucked back and flapping on the way in, billowing forward on the way out
        flap = np.sin(ph - co[:, 1] * 2.2 + abs(co[:, 0]) * 1.4)
        P = co.copy()
        P[:, 2] -= loose * (rat * (.16 + .24 * flap) - .10 * puff)
        P[:, 1] += loose * (rat * (.18 + .16 * flap) - .34 * puff)
        set_verts(ob, P)
        # uvula: a wave runs down to the tip
        bend = lambda u: rat * (.34 * u ** 1.5 + .42 * u * np.sin(ph - 2.6 * u)) - .62 * puff * u ** 1.4
        u = np.clip(-uco[:, 2] / 1.35, 0, 1.1)
        P = uco.copy()
        P[:, 1] += bend(u)
        P[:, 0] += .16 * rat * u * np.sin(ph * .5 - 2 * u)
        P[:, 2] *= 1 + .10 * rat * math.sin(ph)
        set_verts(uo, P)
        lift = V((0, rat * (.18 + .16 * math.sin(ph - 5.8)) - .34 * puff, -rat * (.16 + .24 * math.sin(ph - 5.8)) + .10 * puff)) * .85
        uv.location = V((0, 2.62, 1.05)) + lift
        tip = lift + V((.16 * rat * math.sin(ph * .5 - 2), float(bend(.95)), 0))
        ang = 0
        if t < 1.0:                                          # strolling in over the tongue
            y = mix(-3.3, -1.2, t)
            b.place((0, y, TOP(y)), (0, 1, 0))
            b.walk(step(t))
            b.look(yaw=18 * math.sin(2 * math.pi * t), pitch=-6)
        elif t < S0:
            i = min(3, int(t * 2) - 2)
            (t0, p0, _), (_, p1, h) = hops[i], hops[i + 1]
            k = (t - t0) / .5
            p = p0.lerp(p1, k) + V((0, 0, h * 4 * k * (1 - k)))
            sq = 1 - .26 * math.exp(-(t % .5) / .05) * (i > 0) + .10 * math.sin(math.pi * k)
            f = p1 - p0
            b.place(p, (f.x * .6, -.9 if i in (1, 2) else 1, 0), (.12 * f.x, 0, 1), squash=sq)
            q = math.sin(math.pi * k)
            b.pose((-.75, -.1, -.5 + 1.4 * q), (.75, -.1, -.5 + 1.4 * q), (-.35 * q - .05, -.3 * q, -1), (.35 * q + .05, .3 * q, -1))
            b.blink(t, happy=i in (1, 2))
        elif t < OUT:                                        # hanging on while the giant snores
            ang = .40 * math.cos(math.pi * (t - S0))
            h = HANG(ang) + tip
            d = V((-math.sin(ang) + .10 * rat * math.sin(ph), -.50 * rat + .95 * puff, math.cos(ang))).normalized()
            b.place(h + V((0, -.26, 0)) - d * .86, (.25, -1, 0), d)
            kick = math.sin(ph * .5)
            b.pose((-.12, .35, 1), (.12, .35, 1), (-.25 - .5 * puff, -.3 + .5 * kick * rat, -1), (.25 + .5 * puff, .2 - .5 * kick * rat, -1))
            b.look(pitch=-6 + 12 * rat, roll=-12 * ang + 9 * rat * math.sin(ph))
            b.blink(.5, happy=puff > .15)
        else:                                                # the next breath in takes the bear along
            k = seg(t, OUT + .1, OUT + .95) ** 1.3
            ang = .40 * math.exp(-(t - OUT)) * math.cos(math.pi * (t - S0))
            p0 = HANG(.40) + V((0, -.26, -.86))
            p = p0.lerp(V((0, 6.9, -1.3)), k) + V((0, 0, .15 * math.sin(math.pi * min(1, k * 1.15))))
            b.place(p, (0, 1 - k, -k), (0, .4 + k, 1 - 1.3 * k), squash=1.12)
            fly_pose(b, t)
        uv.rotation_euler = (0, -ang, 0)
        k = ease(seg(t, .4, 2.8))
        z = ease(seg(t, OUT, OUT + 1))
        j = ease(seg(t, 3.0, 5.0)) * (1 - z)
        camera((mix(.75, .12, k) + .55 * z + .35 * j, mix(-4.9, -1.2, k) + 2.9 * z + .55 * j, mix(.15, .10, k) - .1 * z - .15 * j + .025 * rat * math.sin(ph)),
               (0, 3, mix(-.35, -.18, k) - .35 * z + .12 * j), mix(20, 23, k), 3.6, focus=(0, 2.6, -.2), roll=.10 * z)
        MARKS["L1"] = uv.matrix_world @ V((.18, -.2, -.35)) if t > S0 else V((.22, 2.4, .35))
        MARKS["L2"] = V((-1.35, 2.75, -.55))
        MARKS["L4"] = V((.85, 2.45, .95)) + lift

    return {"m1_mouth": (8, play)}


# =============================================================== throat dive (built along +Y = "down")
def set_throat():
    reset()
    world([(0, (.10, .02, .03)), (1, (.16, .04, .05))], .7)
    flesh = darken(mat("flesh", **{**FLESH, "color": (.74, .24, .22), "var": (.55, .12, .13), "sss_scale": .3}))
    Y1 = 44.0
    ys = np.arange(-8, Y1, .1)
    a = np.linspace(0, 2 * np.pi, 121)[:-1]
    Y, A = np.meshgrid(ys, a, indexing="ij")
    U = np.stack([np.cos(A) * 2.1, Y, np.sin(A) * 2.1], -1)
    ring = np.sin(Y * 2 * math.pi / 2.2)
    r = 2.1 * (1 + .09 * noise3(U * .6, 3) - .11 * np.clip(ring, 0, 1) ** 3)
    P = np.stack([r * np.cos(A), Y, r * np.sin(A)], -1).reshape(-1, 3)
    n, m = Y.shape
    idx = np.arange(n * m).reshape(n, m)
    nx = np.roll(idx, -1, 1)
    tun = mesh("throat", P, np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4), flesh)
    dark_attr(tun, (P[:, 1] - Y1 + 3.5) / 9)
    ball("up", (2.4, .2, 2.4), glow("upm", (1, .72, .55), 1.4), (0, -8, 0))
    # larynx entrance with its lid, the epiglottis
    YL = 34.0
    s = SDF((-3, YL - 1.6, -3), (3, YL + 2.2, 3), .07)
    s.add((abs(s.Y - YL - .5) - .55).astype(np.float32), .01)
    s.sub(s.curve(np.linspace((0, YL - 2, 0), (0, YL + 3, 0), 40), .98), .35)
    q = np.linspace(0, 2 * math.pi, 60)
    s.add(s.curve(np.c_[1.12 * np.cos(q), 0 * q + YL - .15, 1.12 * np.sin(q)], .22), .25)
    w = s.mesh("larynx", flesh)
    dark_attr(w, (verts(w)[:, 1] - YL - .3) / 1.6)
    ball("deep", (2.2, .1, 2.2), glow("deep", (1, .55, .28), 1.1), (0, YL + 9, 0))
    lid = empty("lid", (0, YL - .28, 1.18))
    s = SDF((-1.5, -.7, -2.7), (1.5, .7, .4), .05)
    leaf = np.maximum((np.hypot(s.X / (1.05 - .18 * (s.Z + 1.2)), (s.Z + 1.12) / 1.32) - 1) * .8, abs(s.Y + .10 * s.X ** 2 - .06) - .10)
    s.add(leaf.astype(np.float32), .1)
    s.mesh("epiglottis", mat("lidm", (.95, .55, .45), .3, sss=1, radius=(1, .4, .25), sss_scale=.2, coat=.6), lid)
    wind = Streaks(120, [(1, .95, .9), (1, .8, .7), (.7, .85, 1)], 1.6, .014, .8, 5)
    glowl = light("AREA", (0, YL + 1.6, 0), 0, (1, .85, .5), 1.2, (0, 0, 0))
    fill(90)
    for i, yy in enumerate(np.arange(-4, Y1 - 8, 5.0)):
        light("AREA", (1.5 * math.cos(i * 2.1), float(yy), 1.5 * math.sin(i * 2.1)), 55, [(1, .62, .48), (1, .45, .50), (1, .78, .55)][i % 3], 1.2, (0, float(yy) + 1, 0))
    b = BEAR[0] = Bear(lamp=0)

    def fall(t):
        """Free fall with a barrel roll per bar; the lid opens on beat 6 and the bear shoots through on beat 7."""
        y = 2 + 9.2 * t if t < 3 else 2 + 27.6 + 10.5 * (t - 3)
        a = math.pi * t + .25 * math.sin(2 * math.pi * t)
        c = 1 - ease(seg(t, 2.4, 3.1))
        x, z = .42 * c * math.sin(math.pi * t), .30 * c * math.cos(math.pi * t)
        roll = 2 * math.pi * ease(seg(t, .5, 1.5)) + 2 * math.pi * ease(seg(t, 2.0, 3.0))
        b.place((x, y, z), (math.sin(roll), 0, -math.cos(roll)), (.18 * math.cos(math.pi * t) * c, 1, 0), squash=1.08)
        s = math.sin(t * 8 * math.pi)
        if t < 2:                                            # arms wide, flapping scarecrow-style
            b.pose((-1, -.25, .55 + .3 * s), (1, -.25, .55 - .3 * s), (-.4, -.2 * s, -1), (.4, .2 * s, -1))
            b.look(pitch=-40)
        else:
            b.pose((-.2, -.1, 1), (.2, -.1, 1), (-.18, .12 * s, -1), (.18, -.12 * s, -1))
            b.look(pitch=-20)
        b.blink(t, happy=t < 2)
        opn = overshoot(seg(t, 2.5, 2.9), 1.4) + .06 * math.sin(t * 30) * (t > 3)
        lid.rotation_euler = (-math.radians(105) * opn, 0, 0)
        glowl.data.energy = 90 * clamp(opn)
        for i in range(120):
            u = wind.u[i]
            q = u[1] * 6.283
            r = 1.0 + .75 * u[3]
            yy = y + 11 - ((u[0] + t * (1.4 + u[2])) % 1) * 20
            wind.put(i, (r * math.cos(q), yy, r * math.sin(q)), (0, 1, 0), .8 + u[1] if yy < YL - 1.5 else .01)
        if t < 2:                                            # below the bear, looking back up
            camera((.55, y + mix(3.6, 2.9, t / 2), -.35), (x * .5, y, z * .5), 20, 3.2, focus=(x, y + .8, z), roll=.5 * math.sin(math.pi * t))
        else:                                                # behind the bear, looking down at the lid
            q = ease(seg(t, 2, 4))
            camera((.35, y - mix(3.0, 2.5, q), .62), (0, y + 5, -.05), 20, 4, focus=(x, y + .5, z), roll=.45 * (1 - ease(seg(t, 2, 3))))
        MARKS["bang"] = V((-1.15, y, .85)) if t < 2 else V((1.0, y + 1.5, 1.05))
        MARKS["L1"] = V((-.55, YL - .5, -.5)) if opn < .4 else lid.matrix_world @ V((-.6, 0, -1.4))

    return {"m2_throat": (4, fall)}


# =============================================================== vocal cords
def set_cords():
    reset()
    world([(0, (.12, .02, .03)), (1, (.26, .07, .08))], .7)
    flesh = darken(mat("flesh", **{**FLESH, "color": (.78, .26, .24), "var": (.62, .14, .16), "sss_scale": .25}))
    s = SDF((-6.8, -6.8, -4.5), (6.8, 6.8, 4.6), .09)
    s.d[:] = -5
    zz = np.linspace(-6, 5, 80)
    s.sub(s.curve(np.c_[0 * zz, 0 * zz, zz], np.interp(zz, [-6, -.6, 0, .8, 2.2, 5], [1.75, 1.85, 2.35, 2.9, 4.6, 6.6])), .2)
    for z in (-1.5, -2.4, -3.3):                                               # cartilage rings of the windpipe
        a = np.linspace(0, 2 * math.pi, 80)
        s.add(s.curve(np.c_[1.8 * np.cos(a), 1.8 * np.sin(a), 0 * a + z], .20), .2)
    s.add(s.ell((0, 2.55, -.05), (.95, .75, .32)), .3)                          # little stage at the front commissure
    for q in (-1, 1):
        s.add(s.ell((q * .95, -2.05, .15), (.45, .42, .48)), .3)               # arytenoids
        s.add(s.curve(spline([(q * .7, 2.4, .85), (q * 1.9, 1.2, .95), (q * 2.35, -.4, .9), (q * 1.6, -2.0, .8)], 60), .34), .35)    # false folds
    w = s.mesh("larynx", flesh)
    dark_attr(w, (-1.3 - verts(w)[:, 2]) / 2.0)
    ball("deep", (2.4, 2.4, .1), mat("deep", (.003, .001, .001), 1, spec=0), (0, 0, -4.4))
    # epiglottis standing behind the stage
    s = SDF((-1.6, 1.8, -.4), (1.6, 4.0, 3.4), .06)
    s.add(np.maximum((np.hypot(s.X / (.72 + .22 * s.Z), (s.Z - 1.35) / 1.55) - 1) * .75, abs(s.Y - 3.05 - .12 * s.Z + .20 * s.X ** 2) - .11).astype(np.float32), .1)
    s.mesh("epi", mat("lidm", (.95, .52, .44), .3, sss=1, radius=(1, .4, .25), sss_scale=.2, coat=.5))
    # the V: pearly cord edges plus the membrane out to the wall
    pearl = mat("pearl", (.97, .90, .84), .18, sss=.6, sss_scale=.08, coat=1, emit=(1, .85, .7), emit_s=.12)
    memb = mat("memb", (.93, .62, .56), .25, sss=1, radius=(1, .4, .3), sss_scale=.15, coat=.8)
    AP, sides = V((0, 2.05, .12)), []
    for q in (-1, 1):
        PO = V((q * .82, -1.95, .12))
        c = tube("cord", [tuple(AP.lerp(PO, u)) for u in np.linspace(0, 1, 60)], .115, pearl, n=14)
        uu, vv = np.meshgrid(np.linspace(0, 1, 50), np.linspace(0, 1, 14), indexing="ij")
        E = np.array(AP)[None, None] * (1 - uu[..., None]) + np.array(PO)[None, None] * uu[..., None]
        ox = q * np.sqrt(np.maximum(2.55 ** 2 - E[..., 1] ** 2, .3))
        M = np.stack([E[..., 0] + (ox - E[..., 0]) * vv, E[..., 1], .10 + .30 * vv ** 2.5], -1)
        idx = np.arange(uu.size).reshape(uu.shape)
        g = mesh("memb", M.reshape(-1, 3), np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), memb)
        co = verts(c)
        sides.append((q, c, co.copy(), np.clip((2.05 - co[:, 1]) / 4.0, 0, 1), g, verts(g).copy(), uu.ravel(), vv.ravel()))
    cols = RAINBOW
    a = np.linspace(0, 2 * math.pi, 70)
    gm = [glow(f"ring{i}", c, 2.6) for i, c in enumerate(cols)]
    rings = [tube("ring", np.c_[np.cos(a), np.sin(a), 0 * a], .030, gm[i % 6], closed=True, n=8) for i in range(14)]
    note = [ball("nt", .07, gm[i % 6], HIDDEN, n=10) for i in range(40)]
    light("AREA", (-2.2, -4.0, 4.0), 210, (1, .86, .74), 2, (0, .5, 0))
    light("AREA", (2.6, 1.6, 3.6), 110, (1, .55, .50), 1.5, (0, 1, 0))
    under = light("AREA", (0, 0, -1.2), 10, (1, .8, .45), 1.4, (0, 0, 3))
    fill(70)
    b = BEAR[0] = Bear(lamp=0)
    b.size = 1.55
    PL = [.5, 1.0, 1.5, 2.0, 2.5]                            # one vowel per beat
    BL = 6.0                                                 # the big "aah!"

    def sing(t):
        hits = PL + [3.0 + .5 * i for i in range(6)]
        env = [0, 0]
        for i, h in enumerate(hits):
            dt = t - h
            if dt >= 0:
                e = math.exp(-dt * 4.0)
                for j in (0, 1):
                    if h >= 3 or i % 2 == j or h == 2.5:
                        env[j] = max(env[j], e)
        if t >= BL:
            env = [1.25, 1.25]
        for q, c, co, u, g, gc, gu, gv in sides:
            A = .17 * env[0 if q < 0 else 1]
            w = math.sin(t * 2 * math.pi * 11 + (q > 0) * .6)    # aliased against 12 fps: reads as a fast shimmer
            f = np.sin(math.pi * u) ** .8
            f2 = np.sin(math.pi * gu) ** .8 * (1 - gv) ** 1.5
            d = np.zeros_like(co)
            d[:, 2], d[:, 0] = A * w * f, q * A * .7 * (.4 + w) * f
            set_verts(c, co + d)
            d = np.zeros_like(gc)
            d[:, 2], d[:, 0] = A * w * f2, q * A * .7 * (.4 + w) * f2
            set_verts(g, gc + d)
        under.data.energy = 12 + 70 * max(env)
        # rings of sound
        for i, o in enumerate(rings):
            h = hits[i] if i < len(hits) else BL + (i - len(hits)) * .12
            dt = t - h
            if 0 <= dt < 1.1:
                k = dt / 1.1
                o.location = (0, .1 - .3 * k, .2 + 3.1 * k)
                o.scale = (.45 + 1.5 * k, .65 + 1.7 * k, 1 - .8 * k)
            else:
                o.location = HIDDEN
        for i, o in enumerate(note):
            k = (t * .8 + i * .137) % 1
            on = t > 3
            r = .6 + 1.2 * ((i * .618) % 1)
            o.location = (r * math.cos(i * 2.4 + t), r * math.sin(i * 2.4 + t), .3 + 2.8 * k) if on else HIDDEN
            z = math.sin(math.pi * k)
            o.scale = (z, z, z)
        S0 = V((0, 2.30, .24))
        if t < 3:                                            # sitting-harpist: a paw down on each beat, left then right
            i = sum(t >= h - .12 for h in PL)
            dt = min([abs(t - h) for h in PL])
            hit = math.exp(-(dt / .09) ** 2)
            L, R = (i % 2 == 1) or i == 5, (i % 2 == 0 and i > 0) or i == 5
            b.place(S0, (0, -1, 0), (0, -.10 * hit, 1), squash=1 - .08 * hit)
            down, rest = lambda q: (q * .75, -.75, -.9), lambda q: (q * .7, -.35, .55)
            f = lambda on, q: V(rest(q)).lerp(V(down(q)), hit if on else 0)
            b.pose(f(L, -1), f(R, 1), (-.12, -.1, -1), (.12, -.1, -1))
            b.look(pitch=10 * hit, yaw=(14 if R else -14) * hit, roll=(6 if R else -6) * hit)
            b.blink(t, happy=t > 2.4)
        elif t < BL:                                         # trampoline on the cords, landing on every beat
            k = (t % .5) / .5
            i = int(t * 2)
            x = .42 * (1 if i % 2 else -1)
            x0 = -x
            p = V((mix(x0, x, k) if i > 6 else mix(0, x, k), mix(2.3 if i == 6 else .3, .3, k), .24 + .85 * 4 * k * (1 - k)))
            b.place(p, (.2 * math.sin(t * 3), -1, 0), (.10 * x, 0, 1), squash=1 - .24 * math.exp(-(t % .5) / .05) + .08 * math.sin(math.pi * k))
            s = math.sin(math.pi * k)
            b.pose((-.8, -.1, -.4 + 1.5 * s), (.8, -.1, -.4 + 1.5 * s), (-.12 - .5 * s, -.1, -1), (.12 + .5 * s, -.1, -1))
            b.blink(t, happy=True)
        else:                                                # whoosh, up and out
            k = seg(t, BL, 6.7)
            b.place((0, .3 - .6 * k, .24 + 6.5 * k ** 1.4), (math.sin(6 * k), -math.cos(6 * k), 0), squash=1.2)
            b.pose((-.35, -.1, 1), (.35, -.1, 1), (-.2, .1, -1), (.2, .1, -1))
            b.blink(t, happy=True)
        k = ease(seg(t, 0, 5.5))
        up = ease(seg(t, BL, 7))
        a = mix(-.32, .30, k)
        camera((5.3 * math.sin(a), .4 - 4.9 * math.cos(a) * 1.0, mix(3.15, 2.9, k) - .25 * up), (0, mix(.75, .55, k), mix(.62, .80, k) + 1.9 * up), 28, 4, focus=(0, .8, .5))
        MARKS["L1"] = V((-.50, -.6, .2))
        MARKS["bang"] = V((-1.6, .6, 1.9))
        MARKS["v"] = V((0, -.2, 1.2))

    return {"m3_cords": (7, sing)}


SETS = {"window": set_window, "nose": set_nose, "cilia": set_cilia, "mouth": set_mouth, "throat": set_throat, "cords": set_cords}
