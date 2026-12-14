"""Ginkgo biloba blades for the moving camera.

The silhouettes, clefts, curled rims and petioles are geometry. A small
packed *data* atlas supplies only the fine forked veins, spots and grain.
All distances in this module are metres. Local +Y runs out of the petiole.
"""
from math import cos, sin, pi
import random

import bpy
import numpy as np


PIGMENTS = (
    (0.736, 0.434, 0.025), (0.815, 0.514, 0.032),
    (0.764, 0.553, 0.046), (0.684, 0.341, 0.019),
    (0.620, 0.401, 0.041), (0.72, 0.501, 0.025),
    (0.779, 0.476, 0.020), (0.606, 0.438, 0.031),
)
TILES = 4
ATLAS = "Ginkgo • vein relief, spots, wax"
TISSUE = "Ginkgo • October lamina"
STEM = "Ginkgo • dry petiole"
MOTE = "Autumn • suspended fibres"


def _veins(k, width=640, height=288):
    """Each branch has two daughters with independent division radii.

    The branches start close to the petiole and subdivide repeatedly at
    staggered distances. Narrow ribs and broad intervein ridges are tracked
    separately. UV V is the uncut radius so a cleft really interrupts a vein.
    """
    rng = random.Random(318331 + k * 1747)
    u = rng.uniform
    x = (np.arange(width, dtype=np.float32) + .5)[None, :] / width
    y = (np.arange(height, dtype=np.float32) + .5)[:, None] / height
    ridge = np.zeros((height, width), np.float32)
    flank = ridge.copy()

    def branch(lo, hi, root, t, level):
        mid = lo + (hi - lo) * u(.418, .582)
        end = (1.23 if level >= 5 else t + u(.119, .198))
        tail = root + (mid - root) * u(.789, .965)
        i, j = max(0, int(height * t)), min(height, int(height * end) + 1)
        frac = np.clip((y[i:j] - t) / (end - t), 0., 1.)
        axis = root + frac * (tail - root) + u(-.0016, .0016) * np.sin(pi * frac)
        # The angular span of one vein gets smaller with increasing radius.
        d = (x - axis) * (y[i:j] + .043)
        r = (1.83 - .205 * level) / width
        rib = np.exp(-(d / r) ** 2)
        ridge[i:j] = np.maximum(ridge[i:j], rib)
        flank[i:j] = np.maximum(flank[i:j], np.exp(-(d / (.0035 + r)) ** 2))
        if level < 5:
            branch(lo, mid, tail, end, level + 1)
            branch(mid, hi, tail, end, level + 1)

    branch(-.008, .5, .463, 0., 0)
    branch(.5, 1.008, .537, 0., 0)
    marks = np.zeros_like(ridge)
    phase = u(0., 2. * pi)
    for _ in range(rng.randrange(5, 17)):
        cx, cy = u(.01, .99), u(.247, .944)
        r = u(.0017, .0087)
        delta = ((x - cx) * (cy + .15) * 1.68) ** 2 + (y - cy) ** 2
        marks += u(.31, 1.) * np.exp(-delta / r ** 2)
        marks += .21 * np.exp(-delta / (3.2 * r) ** 2)
    pigment = np.sin(x * 46.3 + 4.7 * y + phase) * .095
    pigment += np.sin(x * 131.71 + 5.2 * y + phase * 1.831) * .044
    pigment += np.sin(x * 275.638 + 3.77 * y - phase) * .038
    grain = np.random.default_rng(12947 + k).normal(0., .071, ridge.shape)
    data = np.stack((.093 + .756 * ridge + .112 * flank + grain * .51,
                     marks,
                     .5 + pigment + grain + .181 * ridge,
                     np.ones_like(ridge)), axis=2)
    return np.clip(data, 0., 1.).astype(np.float32)


def _atlas():
    image = bpy.data.images.get(ATLAS)
    if image:
        return image
    data = np.concatenate([_veins(i) for i in range(TILES)], axis=0)
    image = bpy.data.images.new(ATLAS, width=data.shape[1], height=data.shape[0],
                                alpha=False, float_buffer=False, is_data=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(data.ravel())
    image.update()
    image.pack()
    return image


def _network(name, display):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*display, 1.)
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def new(kind, x, y, label=""):
        node = tree.nodes.new("ShaderNode" + kind)
        node.location = x, y
        if label:
            node.label = label
        return node

    def link(node, ix, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, node.inputs[ix])
        else:
            node.inputs[ix].default_value = value

    def math(op, a, b, x, y, c=None):
        node = new("Math", x, y)
        node.operation = op
        link(node, 0, a)
        link(node, 1, b)
        if c is not None:
            link(node, 2, c)
        return node.outputs[0]

    def tint(a, b, factor, x, y, label, mode="MULTIPLY"):
        node = new("MixRGB", x, y, label)
        node.blend_type = mode
        link(node, 0, factor)
        link(node, 1, a)
        link(node, 2, b)
        return node.outputs[0]

    return mat, new, link, math, tint


def _blade_material():
    existing = bpy.data.materials.get(TISSUE)
    if existing:
        return existing
    mat, new, link, math, tint = _network(TISSUE, PIGMENTS[0])
    uv = new("UVMap", -1480, -263)
    uv.uv_map = "Ginkgo fan"
    atlas = new("TexImage", -1260, -152, "Dichotomous veins • data")
    atlas.image = _atlas()
    atlas.extension = "EXTEND"
    link(atlas, 0, uv.outputs[0])
    split = new("SeparateColor", -934, -98)
    link(split, 0, atlas.outputs[0])
    relief, marks, grain = split.outputs[:3]
    c = new("VertexColor", -935, 409, "Leaf age • edge necrosis")
    c.layer_name = "Pigment"
    # Drying rims are amber, with just a few dark circular lesions.
    body = tint(c.outputs[0], (.237, .158, .261, 1.), marks,
                -676, 415, "Weathering")
    v = math("MULTIPLY_ADD", grain, .427, -674, 140, .789)
    body = tint(body, v, 1., -464, 338, "Waxy striations")
    geo = new("NewGeometry", -431, 653)
    body = tint(body, (1.047, 1.126, 1.39, 1.), geo.outputs["Backfacing"],
                -224, 503, "Paler cuticle underneath")
    # The veins catch grazing light on the front and absorb more light
    # than the interveinal tissue when the sun is behind the leaf.
    vein = math("MULTIPLY_ADD", relief, -.282, -456, 58, 1.065)
    through = tint(body, (1.241, 1.193, .893, 1.), 1.,
                   -19, 153, "Warm filtered light")
    through = tint(through, vein, 1., 190, 118, "Veins in transmission")
    bump = new("Bump", -42, -170, "Raised veins")
    link(bump, "Strength", .431)
    link(bump, "Distance", .000137)
    link(bump, "Height", relief)
    gloss = math("MULTIPLY_ADD", grain, -.196, -258, -361, .631)
    bsdf = new("BsdfPrincipled", 434, 555)
    link(bsdf, "Base Color", body)
    link(bsdf, "Roughness", gloss)
    link(bsdf, "Specular IOR Level", .228)
    link(bsdf, "IOR", 1.451)
    link(bsdf, "Normal", bump.outputs[0])
    trans = new("BsdfTranslucent", 455, -217)
    link(trans, 0, through)
    link(trans, "Normal", bump.outputs[0])
    mix = new("MixShader", 785, 276, "Thin mesophyll")
    link(mix, 0, .365)
    link(mix, 1, bsdf.outputs[0])
    link(mix, 2, trans.outputs[0])
    link(new("OutputMaterial", 1019, 285), 0, mix.outputs[0])
    return mat


def _petiole_material():
    existing = bpy.data.materials.get(STEM)
    if existing:
        return existing
    mat, new, link, _, _ = _network(STEM, (.395, .201, .018))
    c = new("VertexColor", -362, 390)
    c.layer_name = "Pigment"
    stem = new("BsdfPrincipled", -113, 429)
    link(stem, "Base Color", c.outputs[0])
    link(stem, "Roughness", .647)
    link(stem, "Specular IOR Level", .204)
    link(new("OutputMaterial", 249, 346), 0, stem.outputs[0])
    return mat


def blade(seed, radius, detail=True, broad=False):
    """Return mesh, flex modes, projected reference area and conserv. radius.

    The blade is parameterised in polar coordinates to let creases run from
    the junction to the two lobes. Arc length is shortened near folded tips
    as their out-of-plane bend grows. No transparency trims the outline.
    """
    rng = random.Random(seed)
    u = rng.uniform
    n, m = (145, 25) if detail else (81, 15)
    x = np.linspace(-1., 1., n, dtype=float)[None, :]
    y = np.linspace(.019, 1., m, dtype=float)[:, None]
    phi, psi, eta = (u(-pi, pi) for _ in range(3))
    angle = u(.914, 1.199) * x + u(-.072, .074) * x ** 2
    split = u(-.078, .078)
    wing = x - split
    flaw = u(.041, .158) if rng.random() < .38 else u(.166, .283)
    if broad:
        flaw = .213 + .516 * flaw
    cleft_width = u(.043, .109) + (.031 if broad else 0.)
    cleft = flaw * np.exp(-(np.abs(wing) / cleft_width) ** 1.136)
    # Shallow lateral cracks, slightly lopsided shoulders and fine scallops.
    limb = 1. - u(.081, .192) * x ** 4 + u(-.051, .051) * x
    limb += .017 * np.sin(12.82 * x + phi) + .011 * np.sin(24.3 * x + psi)
    limb += .0073 * np.sin(49.46 * x + eta) + .0038 * np.sin(119.337 * x - phi)
    for _ in range(rng.randrange(2, 8)):
        x0 = u(.124, .971) * rng.choice((-1., 1.))
        limb -= u(.012, .082) * np.exp(-np.abs((x - x0) / u(.007, .027)) ** 1.54)
    length = limb - cleft
    r = length * y
    fold = (u(-.121, .163) * x ** 2 + u(.014, .046) * np.sin(8.311 * x + phi)
            + .0114 * np.sin(19.38 * x + psi) + .0043 * np.cos(44.84 * x + eta))
    cup, twist = u(-.146, .128), u(-.157, .153)
    down = u(.013, .101)
    curl = u(.027, .092) * rng.choice((-1., 1.))
    w = np.clip((np.abs(x) - .639) * 2.77, 0., 1.) ** 2.15
    # Last millimetres of each lip lift independently of the main folds.
    h = fold * r + r ** 2 * (cup + twist * x - down * x ** 2)
    h += curl * w * (1. + .296 * x) * r
    h += y ** 6 * (.019 * np.cos(15.7 * x + phi) + .008 * np.sin(38.9 * x + eta))
    h += .021 * np.sin(pi * r) * np.sin(4.13 * x + psi)
    arc = np.sqrt(np.maximum(r ** 2 - h ** 2, r ** 2 * .61))
    theta = angle * (.789 + .211 * np.sqrt(r)) + .035 * np.sin(r * pi) * sin(psi)
    a = arc * np.sin(theta)
    b = arc * np.cos(theta)
    coords = radius * np.stack((a, b, h), axis=-1)
    # Weighted natural modes at low deflection, zero at the petiole joint.
    flap = r ** 1.77 * (.036 * x + .011 * np.sin(11.46 * x + eta))
    bowl = r ** 2 * (.025 - .069 * x ** 2 + .018 * np.cos(7.63 * x - phi))
    modes = np.stack((flap, bowl), axis=-1).reshape(-1, 2) * radius
    tint = np.asarray(rng.choice(PIGMENTS))
    green = np.clip((1. - y) ** 1.37 * (.67 + .36 * np.cos(5.73 * x + phi)), 0., 1.)
    green *= u(.18, .839)
    local = 1. + .093 * np.sin(6.7 * x - 3.49 * y + eta)
    local += .036 * np.cos(26.4 * x + 5.893 * y + phi) + .042 * np.cos(13.114 * y + 9.67 * x)
    edge = np.clip((y - .909) * (1.05 + .331 * np.cos(27.5 * x + psi)) * 11.5, 0., 1.)
    dry = edge ** 2 * (.274 + .164 * np.sin(11.5 * x + 3.71 * y + psi))
    dry += (np.abs(x) ** 23) * (.129 + .16 * np.abs(np.cos(7.06 * y + eta)))
    dry += 1.37 * cleft * y ** 9
    cols = tint * (local[..., None] * (1. - .456 * green[..., None]))
    cols[..., 1] *= 1. + .513 * green
    cols = cols * (1. - dry[..., None]) + np.array([.238, .078, .007]) * dry[..., None]
    tile = seed % TILES
    uv = np.stack((np.broadcast_to(.5 + .497 * x, r.shape),
                   (tile + .012 + r * .876) / TILES), axis=-1)
    points = coords.reshape(-1, 3).tolist()
    pigment = cols.reshape(-1, 3).tolist()
    uv = uv.reshape(-1, 2).tolist()
    # A common radial vertex joins the entire basal arc at the petiole.
    root = len(points)
    points.append((0., 0., 0.))
    pigment.append(tuple(tint * [.56, .791, .77]))
    uv.append((.5, (tile + .012) / TILES))
    faces = [(root, j + 1, j) for j in range(n - 1)]
    faces += [(i, i + 1, i + n + 1, i + n) for i in range(n * (m - 1))
              if (i + 1) % n]
    blade_faces = len(faces)
    # The abscission scar finishes a slightly bowed, grooved petiole.
    stem_len, bow, bow_z = radius * u(.497, .771), u(-.089, .088), u(-.102, .101)
    rx = u(.000512, .000729) + (.000183 if broad else 0.)
    rings, sides = (16, 9) if detail else (10, 6)
    for j in range(rings):
        v = j / (rings - 1)
        p = np.array([radius * bow * v ** 2, .00118 - stem_len * v,
                      radius * bow_z * (v ** 2 - .559 * v)])
        size = rx * (1. - .224 * v + .39 * (1. - v) ** 9 + .5 * v ** 21)
        first = len(points)
        for k in range(sides):
            ang = 2. * pi * k / sides + psi * .111
            xk, zk = cos(ang), sin(ang)
            points.append(tuple(p + [xk * size, 0., (.766 * zk - .21 * max(0., zk) ** 8) * size]))
            pigment.append(tuple(np.array((.458, .256, .026))
                                 * (.836 + .192 * xk + .125 * cos(3. * ang))
                                 * (1.12 - .21 * v - .498 * v ** 19)))
            uv.append((0., 0.))
            if j:
                here, near = first + k, first + (k + 1) % sides
                faces.append((here - sides, near - sides, near, here))
        if j == 0:
            faces.append(tuple(range(first + sides - 1, first - 1, -1)))
        if j == rings - 1:
            faces.append(tuple(range(first, first + sides)))
    # Rotate around an area centroid, with a small contribution from the stem.
    v = np.asarray(points)
    mids = .25 * (coords[1:, 1:] + coords[1:, :-1] + coords[:-1, :-1] + coords[:-1, 1:])
    cross = .5 * np.cross(coords[1:, 1:] - coords[:-1, :-1],
                          coords[1:, :-1] - coords[:-1, 1:])
    weights = np.linalg.norm(cross, axis=-1)
    area = float(weights.sum())
    center = (mids * weights[..., None]).sum(axis=(0, 1)) / area
    center = .905 * center + .095 * np.array([0., -.487 * stem_len, 0.])
    v -= center
    mesh = bpy.data.meshes.new("银杏 • %08x" % seed)
    mesh.from_pydata(v.tolist(), [], faces, shade_flat=False)
    mesh.update()
    mesh.materials.append(_blade_material())
    mesh.materials.append(_petiole_material())
    ids = np.arange(len(faces)) >= blade_faces
    mesh.polygons.foreach_set("material_index", ids.astype(np.int32))
    col = mesh.color_attributes.new(name="Pigment", type="FLOAT_COLOR", domain="POINT")
    col.data.foreach_set("color", np.column_stack((pigment, np.ones(len(v)))).astype("f4").ravel())
    loops = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    channel = mesh.uv_layers.new(name="Ginkgo fan")
    channel.uv.foreach_set("vector", np.asarray(uv, dtype="f4")[loops].ravel())
    return mesh, v, modes, area


def flex(obj, vertices, modes, frames, values):
    """Native relative shape keys. No drivers, frame handlers or simulation cache."""
    from leaf_space import channels
    obj.shape_key_add(name="Rest", from_mix=False)
    keys = {}
    for ix, label in enumerate(("Torsion", "Camber")):
        key = obj.shape_key_add(name=label, from_mix=False)
        key.slider_min = -1.
        key.slider_max = 1.
        xyz = vertices.copy()
        xyz[:len(modes), 2] += modes[:, ix]
        key.data.foreach_set("co", xyz.astype("f4").ravel())
        key.keyframe_insert("value", frame=float(frames[0]))
        keys[key.path_from_id("value")] = values[:, ix]
    for curve in channels(obj.data.shape_keys).values():
        curve.keyframe_points.add(len(frames) - 1)
        data = np.column_stack((frames, keys[curve.data_path]))
        curve.keyframe_points.foreach_set("co", data.astype("f4").ravel())
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
        curve.update()


def mote_material(sun):
    """A porous seed fibre. Backscatter is weak and there is no emission.

    The angular term only modulates the opacity of a scattering surface.
    Ordinary Cycles shadow rays still decide whether the fibre sees the sun.
    """
    mat, new, link, math, _ = _network(MOTE, (.693, .577, .402))
    geo = new("NewGeometry", -1137, 526)
    dot = new("VectorMath", -910, 413)
    dot.operation = "DOT_PRODUCT"
    link(dot, 0, geo.outputs["Incoming"])
    link(dot, 1, tuple(-a for a in sun))
    phase = math("MAXIMUM", dot.outputs["Value"], 0., -697, 491)
    phase = math("POWER", phase, 4.6, -491, 491)
    phase = math("MULTIPLY_ADD", phase, .668, -294, 494, .075)
    edge = new("LayerWeight", -494, 222)
    link(edge, "Blend", .32)
    opacity = math("SUBTRACT", 1., edge.outputs["Facing"], -285, 229)
    opacity = math("MULTIPLY", opacity, phase, -72, 427)
    diffuse = new("BsdfDiffuse", -502, -212)
    link(diffuse, 0, (.57, .504, .371, 1.))
    trans = new("BsdfTranslucent", -492, -422)
    link(trans, 0, (.998, .876, .649, 1.))
    mix = new("MixShader", -275, -238)
    link(mix, 0, .862)
    link(mix, 1, diffuse.outputs[0])
    link(mix, 2, trans.outputs[0])
    clear = new("BsdfTransparent", -67, 118)
    veil = new("MixShader", 203, 221, "Solar phase and coverage")
    link(veil, 0, opacity)
    link(veil, 1, clear.outputs[0])
    link(veil, 2, mix.outputs[0])
    link(new("OutputMaterial", 461, 222), 0, veil.outputs[0])
    return mat


def mote(seed, radius, material):
    """Small closed, asymmetric tufts with real parallax and defocus."""
    rng = random.Random(seed)
    u = rng.uniform
    n = 7
    w, h = u(.54, .914), u(.398, .827)
    points = [(0., 0., -h)]
    faces = []
    for j, z in enumerate((-.684, -.143, .524)):
        for k in range(n):
            phi = 2. * pi * (k + .413 * j) / n
            r = u(.871, 1.118) * (1. - z ** 2) ** .5
            i, nxt = 1 + j * n + k, 1 + j * n + (k + 1) % n
            points.append((r * cos(phi) + .26 * z, r * w * sin(phi), h * (z + u(-.08, .07))))
            faces.append((0, nxt, i) if not j else (i - n, nxt - n, nxt, i))
            if j == 2:
                faces.append((i, nxt, 1 + 3 * n))
    points.append((.21, 0., h))
    mesh = bpy.data.meshes.new("悬浮纤维 • %08x" % seed)
    mesh.from_pydata((np.asarray(points) * radius).tolist(), [], faces, shade_flat=False)
    mesh.update()
    mesh.materials.append(material)
    return mesh
