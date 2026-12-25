"""Shared Blender helpers: SDF modelling, materials, fur, camera, lights."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

V = Vector


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, a, b):
    """0..1 progress of t inside [a, b]."""
    return clamp((t - a) / (b - a))


def ease(x):
    return x * x * (3 - 2 * x)


def overshoot(x, s=1.9):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def mix(a, b, t):
    return a + (b - a) * t


def wob(t, k=0.0):
    """Smooth pseudo-random -1..1, for hand-held drift."""
    return (math.sin(t * 1.7 + k * 5.1) + math.sin(t * 2.9 + k * 2.3) + math.sin(t * 0.8 + k)) / 3


# ------------------------------------------------------------------ scene
def reset(res=(1280, 720), samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    s = bpy.context.scene
    r, c = s.render, s.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = res
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.06
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "FAST"
    c.max_bounces = 3
    c.diffuse_bounces = 1
    c.glossy_bounces = 1
    c.transmission_bounces = 2
    c.use_fast_gi = True                     # AO replaces deep bounces
    c.fast_gi_method = "REPLACE"
    c.ao_bounces_render = 1
    c.transparent_max_bounces = 6
    c.sample_clamp_indirect = 3
    c.caustics_reflective = c.caustics_refractive = False
    r.hair_type = "STRIP"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .4
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.dof.use_dof = True
    cam.data.clip_end = 2000
    return s


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    return link(ob, parent)


def camera(loc, target, lens=35, fstop=2.8, focus=None, roll=0.0):
    cam = bpy.context.scene.camera
    loc, target = V(loc), V(target)
    q = (target - loc).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll)
    cam.matrix_world = Matrix.LocRotScale(loc, q, None)
    cam.data.lens = lens
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_distance = (V(focus or target) - loc).length
    for k in cam.children:                               # camera-mounted fill light
        k.location = (-.5, .5, .1)


def fill(energy, color=(1, .85, .7), size=.8):
    """Soft fill that travels with the camera."""
    return light("AREA", (0, 0, 0), energy, color, size, parent=bpy.context.scene.camera)


def world(stops, strength=1.0, stars=0.0):
    """Vertical gradient sky. stops: [(pos 0..1, rgb)] from nadir to zenith."""
    nt = bpy.context.scene.world.node_tree
    n = nt.nodes
    n.clear()
    out, bg = n.new("ShaderNodeOutputWorld"), n.new("ShaderNodeBackground")
    tc, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    mr, ramp = n.new("ShaderNodeMapRange"), n.new("ShaderNodeValToRGB")
    mr.inputs["From Min"].default_value = -1
    L = nt.links.new
    L(tc.outputs["Generated"], sep.inputs[0])
    L(sep.outputs["Z"], mr.inputs["Value"])
    L(mr.outputs[0], ramp.inputs[0])
    fill_ramp(ramp, stops)
    col = ramp.outputs[0]
    if stars:
        vor, m = n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeMapRange")
        vor.inputs["Scale"].default_value = 60
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = 0.05, 0.0
        m.inputs["To Max"].default_value = stars
        add = n.new("ShaderNodeVectorMath")
        L(tc.outputs["Generated"], vor.inputs["Vector"])
        L(vor.outputs["Distance"], m.inputs["Value"])
        L(col, add.inputs[0])
        L(m.outputs[0], add.inputs[1])
        col = add.outputs[0]
    L(col, bg.inputs[0])
    bg.inputs[1].default_value = strength
    L(bg.outputs[0], out.inputs[0])


def fill_ramp(ramp, stops):
    e = ramp.color_ramp.elements
    while len(e) > 1:
        e.remove(e[-1])
    e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    for p, c in stops[1:]:
        e.new(p).color = (*c, 1)


def light(kind, loc, energy, color=(1, 1, 1), size=1.0, target=None, parent=None, spot=60, blend=0.4):
    d = bpy.data.lights.new(kind, kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    elif kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(spot), blend
    ob = link(bpy.data.objects.new(kind, d), parent)
    ob.location = loc
    if target is not None:
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (V(target) - V(loc)).to_track_quat("-Z", "Y")
    return ob


# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.6, sss=0.0, radius=(1, .35, .2), sss_scale=.1, coat=0.0, sheen=0.0,
        emit=None, emit_s=0.0, metal=0.0, trans=0.0, var=None, var_scale=3.0, bump=0.0, bump_scale=20.0,
        bump_dist=0.05, spec=0.5, detail=3.0, voronoi=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    I = p.inputs
    p.subsurface_method = "BURLEY"            # 2x faster than random walk here
    I["Base Color"].default_value = (*color, 1)
    I["Roughness"].default_value = rough
    I["Metallic"].default_value = metal
    I["Specular IOR Level"].default_value = spec
    I["Subsurface Weight"].default_value = sss
    I["Subsurface Radius"].default_value = radius
    I["Subsurface Scale"].default_value = sss_scale
    I["Coat Weight"].default_value = coat
    I["Coat Roughness"].default_value = 0.12
    I["Sheen Weight"].default_value = sheen
    I["Transmission Weight"].default_value = trans
    if emit:
        I["Emission Color"].default_value = (*emit, 1)
        I["Emission Strength"].default_value = emit_s
    L = nt.links.new
    if var or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
    if var:
        nz, ramp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = var_scale, detail
        fill_ramp(ramp, [(.32, color), (.68, var)])
        L(tc.outputs["Object"], nz.inputs["Vector"])
        L(nz.outputs[0], ramp.inputs[0])
        L(ramp.outputs[0], I["Base Color"])
    if bump:
        nz = nt.nodes.new("ShaderNodeTexVoronoi" if voronoi else "ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = bump_scale
        if not voronoi:
            nz.inputs["Detail"].default_value = 4
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, bump_dist
        L(tc.outputs["Object"], nz.inputs["Vector"])
        L(nz.outputs[0], b.inputs["Height"])
        L(b.outputs["Normal"], I["Normal"])
    return m


def glow(name, color, strength):
    return mat(name, (0, 0, 0), emit=color, emit_s=strength)


def fur_mat(name, dark, bright):
    """Per-strand colour variation through the Curves Info random value."""
    m = mat(name, bright, rough=.75, sheen=.3, spec=.25)
    nt = m.node_tree
    p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    h, ramp = nt.nodes.new("ShaderNodeHairInfo"), nt.nodes.new("ShaderNodeValToRGB")
    fill_ramp(ramp, [(0, dark), (1, bright)])
    nt.links.new(h.outputs["Random"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ meshes
def mesh(name, verts, faces, material=None, parent=None, loc=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name)
    if isinstance(verts, np.ndarray):
        verts, faces = verts.tolist(), np.asarray(faces).tolist()
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if material:
        me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    return link(ob, parent)


def ball(name, r, material, loc=(0, 0, 0), parent=None, n=32, cut=None):
    """Ellipsoid of radii r; cut(x,y,z on unit sphere)->bool removes faces."""
    r = (r, r, r) if isinstance(r, (int, float)) else r
    m = n // 2
    vs = [(0, 0, 1)] + [(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))
                        for a in (math.pi * i / m for i in range(1, m)) for b in (2 * math.pi * j / n for j in range(n))]
    vs.append((0, 0, -1))
    fs = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(m - 2):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            fs.append((a, a + n, b + n, b))
    k = 1 + (m - 2) * n
    fs += [(k + j, len(vs) - 1, k + (j + 1) % n) for j in range(n)]
    if cut:
        fs = [f for f in fs if not cut(*(sum(vs[i][q] for i in f) / len(f) for q in range(3)))]
    return mesh(name, [(x * r[0], y * r[1], z * r[2]) for x, y, z in vs], fs, material, parent, loc)


def tube(name, pts, radii, material, parent=None, n=16, loc=(0, 0, 0), closed=False):
    """Swept tube with parallel-transported frames and rounded ends."""
    P = np.asarray(pts, float)
    if closed and np.linalg.norm(P[0] - P[-1]) < 1e-2:
        P = P[:-1]
    R = np.broadcast_to(np.asarray(radii, float), (len(P),)).copy()
    if not closed:                                       # rounded caps
        for end, sgn in ((0, -1), (-1, 1)):
            d = P[end] - P[end - sgn]
            d /= np.linalg.norm(d)
            caps = [(P[end] + d * R[end] * math.sin(a), R[end] * math.cos(a)) for a in (.5, 1.0, 1.5)]
            cp, cr = np.array([c[0] for c in caps]), np.array([c[1] for c in caps])
            if sgn < 0:
                P, R = np.vstack([cp[::-1], P]), np.r_[cr[::-1], R]
            else:
                P, R = np.vstack([P, cp]), np.r_[R, cr]
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.cross(T[0], (0, 1, 0) if abs(T[0][1]) < .9 else (1, 0, 0))
    a = 2 * np.pi * np.arange(n) / n
    vs = []
    for p, t, r in zip(P, T, R):
        N = N - t * N.dot(t)
        N /= np.linalg.norm(N)
        B = np.cross(t, N)
        vs.append(p + r * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B))
    k = len(P)
    fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
          for i in range(k - 1) for j in range(n)]
    if closed:
        fs += [((k - 1) * n + j, (k - 1) * n + (j + 1) % n, (j + 1) % n, j) for j in range(n)]
    else:
        fs += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
    return mesh(name, np.vstack(vs).tolist(), fs, material, parent, loc)


def rbox(name, size, material, loc=(0, 0, 0), parent=None, r=.02):
    x, y, z = (s / 2 for s in size)
    vs = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, vs, fs, material, parent, loc)
    b = ob.modifiers.new("b", "BEVEL")
    b.width, b.segments = r, 4
    return ob


def spline(pts, n=200):
    P = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return CubicSpline(d, P)(np.linspace(0, d[-1], n))


# ------------------------------------------------------------------ SDF modelling
class SDF:
    """Signed-distance sculpting on a grid with smooth booleans (clay-like forms)."""

    def __init__(self, lo, hi, step):
        self.lo, self.step = np.array(lo, float), step
        ax = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(lo, hi)]
        self.X, self.Y, self.Z = np.meshgrid(*ax, indexing="ij")
        self.d = np.full(self.X.shape, 1e3, np.float32)

    def ell(self, c, r):
        r = np.broadcast_to(np.asarray(r, float), 3)
        q = [(g - ci) / ri for g, ci, ri in zip((self.X, self.Y, self.Z), c, r)]
        k0 = np.sqrt(sum(a * a for a in q))
        k1 = np.sqrt(sum((a / ri) ** 2 for a, ri in zip(q, r))) + 1e-6
        return k0 * (k0 - 1) / k1

    def curve(self, pts, radii):
        pts = np.asarray(pts, float)
        radii = np.broadcast_to(radii, (len(pts),))
        d, i = cKDTree(pts).query(np.stack([self.X.ravel(), self.Y.ravel(), self.Z.ravel()], 1), workers=-1)
        return (d - radii[i]).reshape(self.X.shape).astype(np.float32)

    def add(self, d, k=.2):
        h = np.clip(.5 + .5 * (self.d - d) / k, 0, 1)
        self.d = self.d * (1 - h) + d * h - k * h * (1 - h)
        return self

    def sub(self, d, k=.2):
        h = np.clip(.5 - .5 * (self.d + d) / k, 0, 1)
        self.d = self.d * (1 - h) - d * h + k * h * (1 - h)
        return self

    def mesh(self, name, material, parent=None):
        v, f, _, _ = marching_cubes(self.d, 0.0, spacing=(self.step,) * 3)
        return mesh(name, v + self.lo, f[:, ::-1], material, parent)


def noise3(p, seed=0, octaves=3):
    """Cheap smooth noise by summed rotated sines, about -1..1."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    out = np.zeros(p.shape[:-1])
    amp = 1.0
    for o in range(octaves):
        for _ in range(4):
            k = rng.normal(size=3)
            k *= 2 ** o / np.linalg.norm(k)
            out += amp * .3 * np.sin(p @ k * 2 + rng.uniform(0, 6.28))
        amp *= .5
    return out


# ------------------------------------------------------------------ curves (fur, grass, fuzz)
def strands(name, roots, normals, length, radius, material, parent=None, droop=0.25, frizz=.35, seed=0, k=4):
    """Hair curves object. length may be an array (one per strand)."""
    rng = np.random.default_rng(seed)
    n = len(roots)
    L = (np.broadcast_to(length, (n,)) * rng.uniform(.7, 1.15, n))[:, None]
    d = normals + rng.normal(0, frizz, (n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = rng.normal(0, frizz * .8, (n, 3))
    pts = np.zeros((n, k, 3), np.float32)
    for i in range(k):
        s = i / (k - 1)
        pts[:, i] = roots + d * L * s + (side + np.array([0, 0, -droop])) * L * s * s
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.attributes["position"].data.foreach_set("vector", pts.ravel())
    ra = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", np.tile(radius * np.linspace(1, .25, k), n).astype(np.float32))
    c.materials.append(material)
    return link(bpy.data.objects.new(name, c), parent)


def ell_points(r, n, seed=0, keep=None):
    rng = np.random.default_rng(seed)
    r = np.broadcast_to(np.asarray(r, float), 3)
    u = rng.normal(size=(int(n * 1.5) if keep else n, 3))
    u /= np.linalg.norm(u, axis=1)[:, None]
    if keep:
        u = u[keep(u)][:n]
    nm = u / r
    return u * r, nm / np.linalg.norm(nm, axis=1)[:, None]


def surface_points(ob, n, seed=0, keep=None):
    """Area-weighted samples (points, normals) on a triangle mesh object."""
    me = ob.data
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", tri)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    T = co.reshape(-1, 3)[tri.reshape(-1, 3)]
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ar = np.linalg.norm(cr, axis=1)
    rng = np.random.default_rng(seed)
    i = rng.choice(len(T), n, p=ar / ar.sum())
    a, b = rng.random(n), rng.random(n)
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    P = T[i, 0] + a[:, None] * (T[i, 1] - T[i, 0]) + b[:, None] * (T[i, 2] - T[i, 0])
    N = cr[i] / (ar[i][:, None] + 1e-12)
    if keep is not None:
        m = keep(P, N)
        P, N = P[m], N[m]
    return P, N
