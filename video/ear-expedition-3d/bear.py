"""The teddy explorer: a jointed plush puppet (~1.1 units tall, faces -Y)."""
import math
import numpy as np
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from common import (V, ball, ell_points, empty, fur_mat, glow, light, mat, mesh, rbox, strands, tube)

DOWN = V((0, 0, -1))


class Bear:
    def __init__(self, lamp=0.0, fur=1.0):
        F = fur_mat("fur", (.36, .16, .055), (.80, .45, .19))
        F2 = fur_mat("fur2", (.72, .50, .29), (.95, .76, .52))
        skin = mat("plush", (.42, .20, .075), .9)
        skin2 = mat("plush2", (.66, .46, .27), .9)
        black = mat("glass", (.008, .006, .005), .08, coat=1)
        khaki = mat("khaki", (.50, .40, .21), .85, sheen=.4, var=(.40, .31, .15), bump=.5, bump_scale=90, bump_dist=.004)
        olive = mat("olive", (.16, .22, .085), .9, sheen=.4, bump=.5, bump_scale=90, bump_dist=.004)
        leather = mat("leather", (.22, .075, .03), .45, var=(.32, .12, .05), bump=.3, bump_scale=30, bump_dist=.006)
        red = mat("red", (.55, .035, .025), .8, sheen=.5)
        brass = mat("brass", (.8, .52, .18), .25, metal=1)
        cream = mat("roll", (.62, .52, .36), .9, sheen=.4)
        self.lens_mat = glow("lens", (1, .85, .55), 6 if lamp else .6)

        self.size = 1.0
        self.root = empty("bear")
        self.root.rotation_mode = "QUATERNION"
        R = self.root
        fk = lambda n: int(n * fur)

        # torso, vest, scarf, belt, tail
        self.torso = empty("torso", (0, 0, .2), R)
        T = self.torso
        br = (.185, .16, .215)
        ball("belly", br, skin, (0, 0, .17), T)
        p, n = ell_points(br, fk(3000), 1, lambda u: (u[:, 1] < -.2) & (np.abs(u[:, 0]) < .5) | (u[:, 2] < -.3))
        strands("f", p, n, .035, .0022, F2, T, seed=1).location = (0, 0, .17)
        vest = ball("vest", (.212, .19, .222), olive, (0, 0, .175), T, n=48,
                    cut=lambda x, y, z: (y < 0 and abs(x) < .20 + .25 * max(z, 0)) or z < -.62)
        sol = vest.modifiers.new("s", "SOLIDIFY")
        sol.thickness, sol.offset = .016, 1
        for s in (-1, 1):
            rbox("pocket", (.085, .025, .07), khaki, (s * .115, -.165, .12), T, .012).rotation_euler = (0, 0, s * .62)
            ball("btn", .010, brass, (s * .118, -.186, .128), T, 12)
        a = np.linspace(0, 2 * np.pi, 40)
        tube("belt", np.c_[.195 * np.cos(a), .175 * np.sin(a), 0 * a + .045], .020, leather, T, closed=True)
        rbox("buckle", (.05, .02, .045), brass, (0, -.192, .045), T, .008)
        tube("scarf", np.c_[.125 * np.cos(a), .115 * np.sin(a) - .01, .345 + .02 * np.sin(a)], .036, red, T, closed=True)
        mesh("tri", [(-.09, -.13, .34), (.09, -.13, .34), (0, -.215, .215), (0, -.17, .33)],
             [(0, 2, 3), (3, 2, 1)], red, T).modifiers.new("s", "SOLIDIFY").thickness = .012
        # backpack, bed roll, rope coil
        rbox("pack", (.27, .15, .27), leather, (0, .245, .20), T, .045)
        rbox("flap", (.28, .165, .10), khaki, (0, .245, .31), T, .035)
        rbox("strap", (.03, .175, .11), leather, (0, .246, .27), T, .01)
        tube("bed", [(-.17, .25, .40), (.17, .25, .40)], .058, cream, T)
        for s in (-1, 1):
            b = a[:]
            tube("bs", np.c_[0 * b + s * .10, .25 + .061 * np.cos(b), .40 + .061 * np.sin(b)], .009, leather, T, closed=True, n=8)
        for i in range(3):
            tube("rope", np.c_[0 * a + .155 + i * .018, .25 + .075 * np.cos(a), .19 + .085 * np.sin(a)], .011, cream, T, n=8, closed=True)

        # head
        self.head = empty("head", (0, 0, .37), T)
        self.head.rotation_mode = "XYZ"
        H = self.head
        hr, hc = (.235, .205, .205), (0, -.01, .165)
        ball("skull", hr, skin, hc, H)
        p, n = ell_points(hr, fk(10000), 2, lambda u: (u[:, 2] < .62) & ~((u[:, 1] < -.7) & (abs(u[:, 0]) < .28) & (u[:, 2] < .05))
                         & ~((u[:, 1] < 0) & (np.hypot(abs(u[:, 0]) - .40, u[:, 2] - .10) < .22)))
        strands("f", p, n, .040, .0018, F, H, seed=2).location = hc
        mr, mc = (.105, .085, .078), (0, -.195, .105)
        ball("muzzle", mr, skin2, mc, H)
        p, n = ell_points(mr, fk(1800), 3, lambda u: u[:, 1] < .5)
        strands("f", p, n, .018, .0018, F2, H, seed=3).location = mc
        ball("nose", (.038, .026, .027), black, (0, -.287, .148), H, 24)
        for s in (-1, 1):
            m = np.linspace(0, 1, 10)
            tube("mouth", np.c_[s * .048 * m, -.292 + .035 * m ** 2, .086 - .032 * np.sin(m * 3.0) + .034 * m ** 2], .0055, black, H, n=8)
            ec, er = (s * .215, .0, .29), (.082, .045, .082)
            ball("ear", er, skin, ec, H)
            p, n = ell_points(er, fk(1300), 4 + s)
            strands("f", p, n, .032, .0020, F, H, seed=5 + s).location = ec
            ball("earin", (.05, .03, .05), skin2, (s * .215, -.025, .287), H)
        self.eyes, self.smiles = [], []
        for s in (-1, 1):
            e = empty("eye", (s * .090, -.212, .198), H)
            ball("ball", (.041, .030, .046), black, (0, 0, 0), e, 24)
            ball("shine", .011, glow("sh", (1, 1, 1), 2.5), (.012, -.028, .017), e, 12)
            self.eyes.append(e)
            q = np.linspace(-1, 1, 14)                       # "^ ^" laughing eye
            self.smiles.append(tube("smile", np.c_[s * .090 + .040 * q, -.232 + .012 * q ** 2, .212 - .034 * q ** 2], .0095, black, H, n=10))
        # pith helmet + headlamp
        self.hat = empty("hat", (0, -.005, .285), H)
        self.hat.rotation_euler = (math.radians(-6), 0, 0)
        ball("dome", (.185, .19, .165), khaki, (0, 0, 0), self.hat, 48, cut=lambda x, y, z: z < -.02)
        ang = np.linspace(0, 2 * np.pi, 49)[:-1]
        prof = [(.17, .02), (.21, .008), (.25, -.012), (.285, -.040), (.29, -.048), (.28, -.052), (.24, -.028), (.17, 0)]
        vs = [(r * math.cos(q), r * 1.08 * math.sin(q), z - .008 * math.cos(2 * q)) for r, z in prof for q in ang]
        N = len(ang)
        mesh("brim", vs, [(i * N + j, (i + 1) * N + j, (i + 1) * N + (j + 1) % N, i * N + (j + 1) % N)
                          for i in range(len(prof) - 1) for j in range(N)], khaki, self.hat)
        tube("band", np.c_[.186 * np.cos(a), .191 * np.sin(a), 0 * a + .022], .015, leather, self.hat, closed=True)
        ball("knob", .02, khaki, (0, 0, .168), self.hat, 16)
        tube("lampb", [(0, -.18, .055), (0, -.225, .055)], .040, brass, self.hat, n=24)
        ball("lens", (.036, .014, .036), self.lens_mat, (0, -.262, .055), self.hat, 24)
        self.lamp = None
        if lamp:
            self.lamp = light("SPOT", (0, -.31, .055), lamp, (1, .86, .62), .03, (0, -2, -.32), self.hat, 62, .55)

        # limbs
        self.arms, self.legs = [], []
        for s in (-1, 1):
            j = empty("arm", (s * .175, -.005, .295), T)
            j.rotation_mode = "QUATERNION"
            tube("a", [(0, 0, 0), (0, 0, -.19)], [.058, .062], skin, j)
            p, n = ell_points((.064, .064, .15), fk(1900), 7 + s)
            strands("f", p, n, .032, .0021, F, j, seed=8 + s).location = (0, 0, -.12)
            tube("cuff", np.c_[.062 * np.cos(a), .062 * np.sin(a), 0 * a - .045], .022, olive, j, closed=True)
            ball("pad", (.042, .03, .042), skin2, (0, -.045, -.235), j)
            self.arms.append(j)
            j = empty("leg", (s * .098, 0, .03), T)
            j.rotation_mode = "QUATERNION"
            tube("l", [(0, 0, 0), (0, 0, -.13)], .074, skin, j)
            ball("foot", (.080, .115, .058), skin, (0, -.035, -.172), j)
            p, n = ell_points((.076, .076, .10), fk(1000), 10 + s)
            strands("f", p, n, .030, .0021, F, j, seed=11 + s).location = (0, 0, -.07)
            p, n = ell_points((.080, .115, .058), fk(1300), 12 + s)
            strands("f", p, n, .026, .0021, F, j, seed=13 + s).location = (0, -.035, -.172)
            self.legs.append(j)

        # pickaxe held in the right-hand paw (hidden by default)
        self.pick = empty("pick", (0, -.02, -.235), self.arms[0])
        self.pick.scale = (1.35, 1.35, 1.35)
        wood = mat("wood", (.30, .15, .06), .6, var=(.2, .09, .03), var_scale=12)
        steel = mat("steel", (.55, .57, .6), .3, metal=1)
        tube("h", [(0, .12, 0), (0, -.40, 0)], .016, wood, self.pick, n=10)
        q = np.linspace(-1, 1, 15)
        tube("p", np.c_[0 * q, -.40 + .06 * q ** 2, .19 * q], .024 * (1.05 - q ** 2 * .85), steel, self.pick, n=10)
        self.show_pick(False)
        self.neutral()

    def show_pick(self, on):
        for o in self.pick.children:
            o.hide_render = not on

    # ---------------------------------------------------------------- posing
    def place(self, loc, fwd=(0, -1, 0), up=(0, 0, 1), squash=1.0, scale=1.0):
        z = V(up).normalized()
        y = -(V(fwd) - z * V(fwd).dot(z)).normalized()
        x = y.cross(z)
        q = Matrix((x, y, z)).transposed().to_quaternion()
        self.root.location = V(loc)
        self.root.rotation_quaternion = q
        scale *= self.size
        w = scale / math.sqrt(squash)
        self.root.scale = (w, w, scale * squash)

    def limb(self, j, d):
        j.rotation_quaternion = DOWN.rotation_difference(V(d).normalized())

    def pose(self, la, ra, ll=(-.0, 0, -1), rl=(0, 0, -1)):
        """Directions in bear space: x = side, -y = forward, z = up. 'l' is x<0."""
        self.limb(self.arms[0], la)
        self.limb(self.arms[1], ra)
        self.limb(self.legs[0], ll)
        self.limb(self.legs[1], rl)

    def look(self, pitch=0, yaw=0, roll=0):
        self.head.rotation_euler = Euler((math.radians(pitch), math.radians(roll), math.radians(yaw)))

    def lean(self, pitch=0, yaw=0, roll=0, bob=0):
        self.torso.rotation_euler = Euler((math.radians(pitch), math.radians(roll), math.radians(yaw)))
        self.torso.location = (0, 0, .2 + bob)

    def blink(self, t, happy=False):
        for e in self.eyes:
            for o in e.children:
                o.hide_render = happy
        for o in self.smiles:
            o.hide_render = not happy
        k = .12 if (t * .37 % 1) < .035 else 1
        for e in self.eyes:
            e.scale = (1, 1, k)

    def neutral(self):
        self.pose((-.45, -.1, -1), (.45, -.1, -1), (-.05, 0, -1), (.05, 0, -1))
        self.look()
        self.lean()
        self.blink(.5)

    def walk(self, ph, amp=1.0):
        """ph in steps*pi. Call after place()."""
        s, c = math.sin(ph), math.cos(ph)
        self.pose((-.4, .65 * s * amp, -1), (.4, -.65 * s * amp, -1), (-.03, -.6 * s * amp, -1), (.03, .6 * s * amp, -1))
        self.lean(pitch=5, yaw=7 * s * amp, roll=5 * c * amp, bob=.035 * abs(c) * amp - .012)
        self.look(pitch=-3 + 3 * abs(c), yaw=-6 * s * amp, roll=-5 * c * amp)

    def climb(self, ph):
        """Climbing something straight ahead (-Y)."""
        s = math.sin(ph)
        self.pose((-.35, -.75, .55 + .75 * s), (.35, -.75, .55 - .75 * s),
                  (-.45, -.55 + .1 * s, -.75 - .3 * s), (.45, -.55 - .1 * s, -.75 + .3 * s))
        self.lean(roll=9 * s, bob=.03 * math.cos(2 * ph))
        self.look(pitch=-22, roll=-7 * s)

    def wave(self, t):
        self.pose((-.5, -.1, -1), (.62 + .38 * math.sin(t * 9), -.15, .9), (-.05, 0, -1), (.05, 0, -1))
        self.lean(roll=3 * math.sin(t * 4.5))
        self.look(pitch=-4, roll=6 * math.sin(t * 4.5))
