"""Opt-in, instanced detail for the blue courier bike in the ReedArch tracking pair.

All authored dimensions below are in millimetres. The original wheel, pedal and
crank objects keep their animation and parent space. No library data is edited.
The geometry builders can also be inspected with plain NumPy outside Blender.
"""
from math import acos, atan2, cos, pi, radians, sin, sqrt, tau
from functools import lru_cache
import random

import numpy as np


COURIER = 'campus_courier_walkcoatHD_rides02'
REAR, FRONT = -519.5, 519.5
HUB_Z, BB_Y, BB_Z = 312., -67., 273.
CRANK_PHASE, CRANK_PERIOD = .597, 27.
X, Y, Z = np.eye(3)
SIDES = (-1, 1)


def unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


def axes(d):
    """Return two radial axes with u cross v pointing down a bore."""
    d = unit(d)
    u = unit(np.cross(Z if abs(d[2]) < .88 else Y, d))
    return u, np.cross(d, u)


def bezier(a, b, c, d, n=13):
    t = np.linspace(0., 1., n)[:, None]
    return ((1-t)**3 * np.array(a) + 3*t*(1-t)*((1-t)*b + t*c) + t**3*d)


@lru_cache(maxsize=64)
def circle(n):
    a = np.arange(n) * (tau/n)
    return np.stack((np.cos(a), np.sin(a)), axis=1)


def polar(y, a, r, x=0., z=HUB_Z):
    return np.array((x, y+r*cos(a), z+r*sin(a)))


def rounded(w, h, r, steps=5):
    """Counterclockwise loop of a rounded rectangle in its own plane."""
    r = min(w*.4999, h*.4999, r)
    a = np.arange(4)[:, None] * (pi/2) + np.linspace(0., pi/2, steps+1)
    v = np.stack((np.cos(a), np.sin(a)), axis=2)
    q = np.array(((1, 1), (-1, 1), (-1, -1), (1, -1)))
    return (v*r + q[:, None, :]*(np.array([w/2, h/2])-r)).reshape(-1, 2)


class Part:
    """Batched swept solids, local material names and optional audit groups."""

    def __init__(self):
        self.n = 0
        self.blocks, self.faces, self.labels, self.smooth = [], [], [], []
        self.groups = {}
        self.group('other')

    def group(self, key):
        self.groups[key] = self.n

    def positions(self):
        return np.concatenate(self.blocks)

    def points(self, p):
        p = np.asarray(p, float).reshape(-1, 3)
        k = self.n
        self.blocks.append(p)
        self.n += len(p)
        return k

    def face(self, points, mat, smooth=False):
        self.faces.append(tuple(points))
        self.labels.append(mat)
        self.smooth.append(smooth)

    def rings(self, p, mat, *, smooth=True, wrap=False, caps=True, by_section=False):
        """Successive closed sections. Optional return section for a torus."""
        p = np.asarray(p, float)
        rows, n = p.shape[:2]
        base = self.points(p)
        for j in range(rows-1+int(wrap)):
            a = base+j*n
            b = base+(j+1) % rows*n
            m = mat if by_section or isinstance(mat, str) else mat[j]
            gloss = smooth if isinstance(smooth, bool) else smooth[j]
            self.faces.extend((a+k, a+(k+1) % n, b+(k+1) % n, b+k) for k in range(n))
            self.labels.extend(m if by_section else [m]*n)
            self.smooth.extend([gloss]*n)
        if not wrap and caps:
            self.face(range(base+n-1, base-1, -1), mat if isinstance(mat, str) else mat[0])
            self.face(range(base+(rows-1)*n, base+rows*n), mat if isinstance(mat, str) else mat[-1])

    def close_ends(self, start, width, caps, m):
        for k, orientation in ((start, -1), (self.n-width, 1)):
            for cap in caps:
                self.face([k+i for i in cap[::orientation]], m)

    def turn(self, m, p, axis, profile, n=24, *, bore=False, smooth=True):
        """Turn a section about an axle. Trace the outside in increasing station."""
        c = np.asarray(p, float)
        d = unit(axis)
        uv = np.stack(axes(d))
        xy = circle(n) @ uv
        s, r = np.array(profile, float).T
        cloud = c + s[:, None, None]*d + r[:, None, None]*xy
        self.rings(cloud, m, wrap=bore, smooth=smooth)

    def disc(self, m, p, axis, r, length, n=20, bevel=0.):
        a = length*.5
        b = min(bevel, a*.92, r*.8)
        if b > 0:
            t = .293*b
            profile = [(-a, r-b), (-a+t, r-t), (-a+b, r),
                       (a-b, r), (a-t, r-t), (a, r-b)]
        else:
            profile = [(-a, r), (a, r)]
        self.turn(m, p, axis, profile, n, smooth=n >= 9)

    def rod(self, m, a, b, r, n=10, bevel=0.):
        a, b = np.array(a), np.array(b)
        self.disc(m, (a+b)/2, b-a, r, np.linalg.norm(b-a), n, bevel)

    def pipe(self, m, pts, r, n=9, *, loop=False, basis=None):
        pts = np.array(pts, float)
        dirs = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
        if not loop:
            dirs[0], dirs[-1] = pts[1]-pts[0], pts[-1]-pts[-2]
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        u = axes(dirs[0])[0] if basis is None else np.array(basis)
        frames = []
        for d in dirs:
            u = unit(u - np.dot(u, d)*d)
            frames.append((u, np.cross(d, u)))
        radii = np.broadcast_to(r, len(pts))
        self.rings(pts[:, None] + (circle(n) @ np.array(frames))*radii[:, None, None], m, wrap=loop)

    def plate(self, m, p, u, v, w, h, depth, radius=2., bevel=.4, steps=4):
        """Radiused ends, rolled edges and flat faces, centred on p."""
        u, v = unit(u), unit(v)
        d = unit(np.cross(u, v))
        uv = np.stack((u, np.cross(d, u)))
        b = min(radius*.88, bevel, depth*.45, w*.42, h*.42)
        z = depth/2
        section = [(-z, 0.), (z, 0.)]
        if b > 0.:
            section = [(-z, b), (-z+.293*b, .293*b), (-z+b, 0.),
                       (z-b, 0.), (z-.293*b, .293*b), (z, b)]
        rings = [p + d*a + rounded(w-2*c, h-2*c, radius-c, steps) @ uv
                 for a, c in section]
        self.rings(rings, m)

    def bolt(self, base, axis, r=4., m='zinc', kind='socket'):
        """Seated washer, sloped head and a dark six-sided recess."""
        base, d = np.asarray(base), unit(axis)
        self.disc('steel', base+d*(.04*r), d, 1.36*r, .33*r, 20, .07*r)
        if kind == 'nut':
            self.disc(m, base+d*(.61*r), d, r, r, 6, .15*r)
            self.disc('iron', base+d*(1.12*r), d, .58*r, .18*r, 18, .05*r)
            self.disc('steel', base+d*(1.24*r), d, .48*r, .31*r, 16, .07*r)
        else:
            self.disc(m, base+d*(.48*r), d, r, .81*r, 20, .24*r)
            self.disc('iron', base+d*(.89*r), d, .475*r, .08*r, 6)

    def original(self, mesh, lo, hi):
        """Reuse exact saddle and hand-contact surfaces of this fitted model."""
        pts = [tuple(v.co) for v in mesh.vertices[lo:hi]]
        k = self.points(np.array(pts)*1000) - lo
        for f in mesh.polygons:
            ids = tuple(f.vertices)
            if lo <= ids[0] < hi:
                if min(ids) < lo or max(ids) >= hi:
                    raise ValueError('Unexpected courier mesh boundary')
                self.face((i+k for i in ids), mesh.materials[f.material_index], f.use_smooth)


# Colour and build-up of lacquer, galvanisation, rubber and waxed canvas.
# The second swatch is the less exposed pigment. Most of each part retains
# the original bicycle's blue, white, carbon and natural-metal colour scheme.
# base / patina / roughness / metalness / clear coat / bump depth (mm)
FINISHES = {
    'enamel':  ('e4e8ea', 'b0b2ab', .32, .14, .31, .055),
    'band':    ('daebe9', 'abaea7', .39, .08, .14, .05),
    'blue':    ('408fc5', '236a99', .34, .18, .27, .074),
    'blueabs': ('4596cc', '306f98', .40, .05, .19, .09),
    'edge':    ('235c80', '214259', .46, .18, .12, .12),
    'azure':   ('198ccc', '16628b', .32, .16, .25, .065),
    'silver':  ('c4c4be', '80817c', .27, .86, .10, .066),
    'steel':   ('969da1', '5d6264', .34, .79, .08, .074),
    'zinc':    ('c1bdb2', '8d8270', .36, .72, .04, .10),
    'spoke':   ('a4a39a', '827b74', .32, .82, .05, .036),
    'iron':    ('3a3c3d', '242727', .41, .56, .03, .09),
    'powder':  ('292c2e', '1c1e20', .39, .28, .17, .11),
    'abs':     ('27292b', '171819', .43, .02, .06, .11),
    'rubber':  ('222323', '171717', .55, .00, .00, .18),
    'tread':   ('393734', '242422', .61, .00, .00, .36),
    'shoulder':('2f2e2c', '1c1b19', .59, .00, .00, .25),
    'ink':     ('28373f', '212627', .50, .00, .00, .032),
    'vinyl':   ('dedfce', 'aaa998', .49, .00, .04, .04),
    'primer':  ('9e9e97', '686966', .53, .16, .00, .11),
    'nick':    ('8f8b80', '564c40', .51, .42, .00, .16),
    'dust':    ('867b69', '564e44', .71, .00, .00, .20),
    'oil':     ('494540', '302e29', .32, .61, .10, .064),
    'red':     ('b6291c', '7c1712', .25, .24, .38, .05),
    'amber':   ('ee9318', 'ce6011', .27, .13, .38, .042),
    'scarlet': ('dc5d47', 'aa2017', .28, .22, .32, .04),
    'flask':   ('647f79', '455c58', .36, .29, .14, .115),
    'cap':     ('414140', '303031', .49, .03, .02, .17),
    'canvas':  ('95563f', '713c2b', .78, .00, .00, .27),
    'webbing': ('7b4538', '582f23', .71, .00, .00, .31),
    'binding': ('64352b', '47241c', .76, .00, .00, .25),
    'thread':  ('bd8465', '956853', .77, .00, .00, .14),
}


def rgb(s):
    a = np.array(tuple(bytes.fromhex(s))) / 255.
    return np.where(a < .04045, a/12.92, ((a+.055)/1.055)**2.4)


def material(name):
    import bpy
    primary, patina, roughness, metal, coat, height = FINISHES[name]
    m = bpy.data.materials.new('Reed / cycle / '+name)
    m.use_nodes = True
    p, d = rgb(primary), rgb(patina)
    m.diffuse_color = (*p, 1.)
    nodes = m.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.location = (300, 90)
    next(n for n in nodes if n.type == 'OUTPUT_MATERIAL').location = (640, 90)
    wire = m.node_tree.links.new

    def node(kind, x, y, title):
        t = nodes.new('ShaderNode'+kind)
        t.location, t.label = (x, y), title
        return t

    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Coat Weight'].default_value = coat
    shader.inputs['Coat Roughness'].default_value = roughness*.78
    cloth = name in ('canvas', 'webbing', 'binding', 'thread')
    if cloth:
        shader.inputs['Sheen Weight'].default_value = .13
        shader.inputs['Sheen Roughness'].default_value = .76
    uv = node('TexCoord', -1120, 190, 'Local to part')
    field = node('TexNoise', -840, 365, 'Uneven exposure')
    field.inputs['Scale'].default_value = 28. if not cloth else 61.
    field.inputs['Detail'].default_value = 4.
    field.inputs['Roughness'].default_value = .66
    grain = node('TexNoise', -815, -80, 'Fibre' if cloth else 'Surface tooth')
    grain.inputs['Scale'].default_value = 790. if cloth else 502.
    grain.inputs['Detail'].default_value = 2.
    coords = uv.outputs['Object']
    wire(coords, field.inputs['Vector'])
    if cloth or name in ('flask', 'silver', 'blueabs', 'enamel', 'steel'):
        v = node('VectorMath', -1030, -164, 'Nap' if cloth else 'Brushed grain')
        v.operation = 'MULTIPLY'
        v.inputs[1].default_value = (1., .69, 2.2) if cloth else (.7, .46, 1.57)
        wire(coords, v.inputs[0])
        coords = v.outputs['Vector']
    wire(coords, grain.inputs['Vector'])
    pat = node('ValToRGB', -514, 367, 'Worn pigment')
    ramp = pat.color_ramp
    exposed = name in ('enamel', 'blueabs', 'blue', 'band')
    ramp.elements[0].position = .19 if exposed else .235
    ramp.elements[0].color = (*(d*.71+p*.29 if exposed else d), 1.)
    ramp.elements[1].position = .754
    ramp.elements[1].color = (*np.minimum(p*(1.044 if exposed else 1.085), 1.), 1.)
    ramp.elements.new(.48).color = (*(p*.93+d*.07 if exposed else p*.825+d*.175), 1.)
    wire(field.outputs['Fac'], pat.inputs['Fac'])
    color = pat.outputs['Color']
    if name in ('enamel', 'blueabs', 'steel', 'canvas', 'blue', 'zinc', 'flask', 'band'):
        # Physically driven short-range staining in recesses of the model only.
        ao = node('AmbientOcclusion', -211, 331, 'Settling around joints')
        ao.samples = 3
        ao.inputs['Distance'].default_value = .013 if not cloth else .009
        wire(color, ao.inputs['Color'])
        color = ao.outputs['Color']
    wire(color, shader.inputs['Base Color'])
    rough = node('Math', -160, 14, 'Scuffed clear coat')
    rough.operation = 'MULTIPLY_ADD'
    rough.inputs[1].default_value = .285 if coat > .12 else .23
    rough.inputs[2].default_value = roughness-.5*rough.inputs[1].default_value
    wire(field.outputs['Fac'], rough.inputs[0])
    wire(rough.outputs[0], shader.inputs['Roughness'])
    bump = node('Bump', -135, -230, 'Microsurface')
    bump.inputs['Strength'].default_value = .34 if cloth else .25
    bump.inputs['Distance'].default_value = height*.001
    wire(grain.outputs['Fac'], bump.inputs['Height'])
    wire(bump.outputs[0], shader.inputs['Normal'])
    return m


def tyre(g):
    """Cut swept shoulder grooves without changing the 312 mm rolling line."""
    # Axial offset, radius, compound to next station, tread depth.
    profile = [
        (0., 312., 'tread', 0.), (3.8, 311.81, 'tread', 0.),
        (5.4, 311.36, 'tread', .72), (6.1, 310.34, 'shoulder', .92),
        (6.8, 310.25, 'tread', 1.), (7.6, 310.99, 'tread', 1.12),
        (11., 309.84, 'tread', 1.44), (14.2, 307.8, 'shoulder', 1.53),
        (16.8, 305.4, 'shoulder', 1.22), (18.85, 302.7, 'shoulder', .89),
        (20.14, 299.5, 'shoulder', .35), (20.56, 298., 'rubber', 0.),
        (21.28, 296.3, 'rubber', 0.), (21.45, 294.8, 'rubber', 0.),
        (21.97, 294.3, 'shoulder', 0.), (22., 293.62, 'rubber', 0.),
        (21.74, 293.08, 'rubber', 0.), (21.8, 290.6, 'rubber', 0.),
        (22., 290.1, 'blue', 0.), (21.92, 288.48, 'rubber', 0.),
        (21.44, 287.9, 'rubber', 0.), (20.85, 283., 'rubber', 0.),
        (20., 280.45, 'rubber', 0.), (18.35, 277.28, 'rubber', 0.),
        (16.8, 275.6, 'shoulder', 0.), (16.58, 274.9, 'rubber', 0.),
        (15.27, 273.9, 'rubber', 0.), (13.75, 272., 'rubber', 0.)]
    n = 384
    rings, mats = [], []
    for side in SIDES:
        ids = range(len(profile)-1, 0, -1) if side < 0 else range(len(profile))
        for i in ids:
            x, r, compound, depth = profile[i]
            mats.append(profile[i-1][2] if side < 0 else compound)
            # Stagger the two rows of mould cuts along the shoulders.
            phase = (np.arange(n)*.75+.21*x+(1.8 if side > 0 else 0.)) % 4.5
            relief = np.maximum(0., 1.-np.abs(phase-2.25)*1.13)
            rad = r - depth*relief
            rings.append(np.column_stack((np.full(n, side*x), rad[:, None]*circle(n))))
    g.rings(rings, mats, wrap=True)


def wheel(front):
    g = Part()
    g.group('tyre')
    tyre(g)
    g.group('rim')
    # Rolled lip, glint of bare metal, painted aero section, spoke bed.
    section = [(-15.1, 275.), (15.1, 275.), (16.58, 274.4), (16.97, 273.36),
               (17., 272.45), (16.61, 271.79), (16.52, 269.8), (16.45, 257.1),
               (16.12, 255.4), (15.24, 254.35), (13.77, 253.), (7.7, 250.4),
               (4.5, 249.7), (-4.5, 249.7), (-7.7, 250.4), (-13.77, 253.),
               (-15.24, 254.35), (-16.12, 255.4), (-16.45, 257.1), (-16.52, 269.8),
               (-16.61, 271.79), (-17., 272.45), (-16.97, 273.36), (-16.58, 274.4)]
    mats = ('iron', 'steel', 'silver', 'silver', 'edge', 'blue', 'blue', 'blue',
            'blue', 'silver', 'blue', 'edge', 'edge', 'edge', 'blue', 'silver',
            'blue', 'blue', 'blue', 'blue', 'edge', 'silver', 'silver', 'steel')
    blue_wall = [(16.41, 268.8), (16.73, 266.8), (16.96, 263.),
                 (16.95, 261.4), (16.68, 260.), (16.44, 259.2)]
    section = (section[:7] + blue_wall + section[7:-7] +
               [(-x, r) for x, r in reversed(blue_wall)] + section[-7:])
    mats = (mats[:7] + ('blue',)*len(blue_wall) + mats[7:-7] +
            ('blue',)*len(blue_wall) + mats[-7:])
    g.turn(mats, (0, 0, 0), X, section, 192, bore=True)
    rng = random.Random(434 if front else 390)
    for s in SIDES:
        for _ in range(16):
            a = rng.uniform(0., tau)
            length = rng.uniform(.009, .081)
            height = rng.choice((257.7, 259.4, 269.5))+rng.uniform(-.7, .7)
            x = 16.54 if height < 259. or height > 268. else 16.65
            pts = [polar(0, a+length*t, height+t*.85, x*s, 0)
                   for t in np.linspace(0., 1., 5)]
            g.pipe(rng.choice(('nick', 'primer', 'edge')), pts, [.16, .43, .46, .25, .09], 5)
        # Longer rub marks stay perceptible through a moving half-frame exposure.
        for a, r, length in ((.27, 264., .35), (2.07, 262., .19), (4.21, 263.5, .59)):
            a += rng.uniform(-.25, .25)
            angles = np.linspace(a, a+length, 26)
            pts = [polar(0, t, r+.6*sin(8*t), 16.83*s, 0) for t in angles]
            g.pipe('primer', pts, .08+.61*np.sin(np.linspace(0., pi, len(angles))), 6, basis=X)
    g.group('drum')
    # The shell turns with the rim. Cups and lock nuts stay on the fork.
    g.turn(['iron', 'silver', 'silver', 'steel', 'steel', 'powder', 'steel',
            'steel', 'silver', 'silver', 'iron'], (0, 0, 0), X,
           [(-32., 23.), (-31.4, 29.), (-30., 30.5), (-27., 30.5),
            (-23., 29.), (-17., 26.5), (17., 26.5), (23., 29.), (27., 30.5),
            (30., 30.5), (31.4, 29.), (32., 23.)], 48)
    for side in SIDES:
        g.disc('steel', (29.*side, 0, 0), X, 38.25, 4.8, 48, 1.05)
        g.disc('silver', (31.1*side, 0, 0), X, 31.7, 1.65, 48, .6)
        g.disc('iron', (32.*side, 0, 0), X, 19., 2.4, 36, .65)
    g.group('spokes')
    for j in range(32):
        side = 1 if j % 2 else -1
        a = tau*j/32.
        twist = 1 if j % 4 < 2 else -1
        start = polar(0., a+twist*pi/4, 34., side*(29.+twist*1.6), 0.)
        end = polar(0., a, 251.1, side*2., 0.)
        line = unit(end-start)
        g.rod('spoke', start, end, 1.22, 6)
        g.disc('zinc', start + side*(2.1-1.6*twist)*X, X, 2.38, 2.7, 10, .8)
        g.rod('zinc', end-10.85*line, end, 2.1, 6, .25)
        g.rod('steel', end-3.15*line, end, 3.65, 12, .4)
        if j == (2 if front else 14):
            # Clip to this actual spoke rather than to a radial approximation.
            c = end-line*75.
            v = unit(np.cross(X, line))
            d = unit(np.cross(line, v))
            g.plate('zinc', c, line, v, 83., 24., 5.2, 8., 1.8)
            for s in SIDES:
                g.plate('amber', c+s*3.6*d, line, v, 80., 22., 4.9, 7., 1.9)
                for along in (-30., 30.):
                    g.disc('nick', c+along*line+s*6.1*d, d, 1.92, .65, 8)
            for along in (-40., 40.):
                g.disc('abs', c+along*line, line, 3.2, 7., 10, .5)
    a = tau*(11.5 if front else 2.5)/32
    radial = polar(0., a, 1., 0., 0.)
    for r, length, width, m in [(248., 4., 5., 'iron'), (236., 23., 2.67, 'zinc'),
                                (222., 10., 3.65, 'abs')]:
        g.disc(m, radial*r, radial, width, length, 12, .55)
    return g


CHAIN_X, TEETH, COG, LINKS = 60., 40, 20, 102


class Transmission:
    """Closed common-tangent chain line in frame space. Positive travel
    takes the top run forwards, around the pedals, then back under the stay.
    The driven cog rides its own freewheel, allowing the original road speed
    and the original, slightly slower, rider cadence to coexist.
    """
    def __init__(self):
        dy, dz = BB_Y-REAR, BB_Z-HUB_Z
        a, length = atan2(dz, dy), np.hypot(dy, dz)
        pitch = 12.7
        for _ in range(14):
            self.big, self.small = pitch*TEETH/tau, pitch*COG/tau
            alpha = acos((self.small-self.big)/length)
            self.hi, self.lo = a+alpha, a-alpha
            self.span = length*sin(alpha)
            self.arc = 2*alpha*self.big
            pitch = (2*self.span + self.arc + (tau-2*alpha)*self.small)/LINKS
        self.pitch = pitch
        self.t0 = self.span + self.big*(self.hi + tau*CRANK_PHASE)
        self.t1 = self.span + self.arc
        self.t2 = self.t1 + self.span
        self.cog_phase = (self.lo - (self.t0-self.t2)/self.small) % tau
        self.period = CRANK_PERIOD*LINKS/TEETH

    def path(self, s):
        s = np.asarray(s) % (self.pitch*LINKS)
        above = s < self.span
        below = (s >= self.t1) & (s < self.t2)
        u = np.select([above, s < self.t1, below],
                      [self.hi, self.hi-(s-self.span)/self.big, self.lo],
                      self.lo-(s-self.t2)/self.small)
        front = (s >= self.span) & (s < self.t2)
        r = np.where(front, self.big, self.small)
        t = np.where(above, s, np.where(below, s-self.t1, 0.))
        y = np.where(front, BB_Y, REAR) + r*np.cos(u) + t*np.sin(u)
        z = np.where(front, BB_Z, HUB_Z) + r*np.sin(u) - t*np.cos(u)
        return np.stack((np.full_like(y, CHAIN_X), y, z), axis=-1)

    def pins(self, turn):
        return self.path(self.t0 + (np.arange(LINKS) + LINKS*turn)*self.pitch)

    def chain(self):
        g = Part()
        owners = []
        # Waist plates overlap in projection, in separate inner and outer rows.
        p = self.pitch
        for j in range(LINKS):
            start = g.n
            w = 4.25 if j % 2 else 4.12
            plate = [(0, -w), (.51*p, -3.04), (p, -w), (p+3.32, -2.63),
                     (p+4.22, 0), (p+3.32, 2.63), (p, w), (.51*p, 3.04),
                     (0, w), (-3.32, 2.63), (-4.22, 0), (-3.32, -2.63)]
            for s in SIDES:
                x = s*(4.06 if j % 2 else 2.91)
                g.rings([[(x+d, y, z) for y, z in plate] for d in (-.49, .49)],
                        'steel' if j % 2 else 'oil', smooth=False)
            g.disc('oil', (0, 0, 0), X, 3.49, 5.14, 10)
            g.disc('zinc', (0, 0, 0), X, 1.95, 10.2, 8)
            owners.extend([j]*(g.n-start))
        ids = np.array(owners)
        dx, dy, dz = g.positions().T[..., None]

        def pose(turn):
            pins = self.pins(turn)
            d = np.roll(pins, -1, axis=0) - pins
            normal = np.cross(X, d)
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            return pins[ids] + dx*X + dy/p*d[ids] + dz*normal[ids]

        g.blocks = [pose(0.)]
        return g, pose


def teeth(g, r, count, metal):
    """A roller valley at angle zero, backed by a machined annulus."""
    step = tau/count
    profile = [(-1.57, 1.7), (-1.14, 3.15), (1.14, 3.15), (1.57, 1.7)]
    # Station through thickness, then outside contour traced around each tooth.
    def contour(x, clearance):
        pts = []
        for k in range(count):
            for f, h in ((0., -4.), (.2, -3.45), (.326, -.7), (.408, clearance),
                         (.592, clearance), (.674, -.7), (.8, -3.45)):
                angle = (k+f)*step
                pts.append((x, (r+h)*cos(angle), (r+h)*sin(angle)))
        return pts
    outside = [np.asarray(contour(CHAIN_X+x, clearance)) for x, clearance in profile]
    direction = outside[0].copy()
    direction[:, 0] = 0.
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    inside = [(CHAIN_X+s*1.57)*X + direction*(r-10.1) for s in SIDES]
    g.rings([inside[0], *outside, inside[1]],
            (metal, 'silver', 'steel', 'silver', metal, 'iron'),
            smooth=False, wrap=True)


def cog(drive):
    g = Part()
    teeth(g, drive.small, COG, 'steel')
    g.turn(['iron', 'iron', 'oil', 'oil', 'oil', 'oil', 'oil', 'zinc', 'zinc',
            'zinc', 'iron', 'iron'], (0., 0., 0.), X,
           [(50.35, 21.), (51.4, 22.), (58.6, 22.), (58.6, 31.5), (59.2, 32.4),
            (60.75, 32.4), (61.35, 31.5), (61.35, 20.), (62.6, 20.), (63., 19.),
            (63., 9.4), (50.35, 9.4)], 40, bore=True)
    return g


def crank(drive):
    g = Part()
    g.group('ring')
    teeth(g, drive.big, TEETH, 'iron')
    g.turn('azure', (0., 0., 0.), X,
           [(57., 73.55), (63., 73.55), (63.6, 72.), (63.6, 65.5),
            (62., 64.45), (58., 64.45), (56.4, 65.5), (56.4, 72.)], 80, bore=True)
    for j in range(5):
        a = j*tau/5+.17
        u = np.array((0., cos(a), sin(a)))
        g.plate('iron', 60.*X+39.*u, u, np.cross(X, u), 65., 14.4, 6., 6., 1.3)
        for side in SIDES:
            g.bolt((60.+3.*side)*X+67.8*u, X*side, 3.45)
    g.disc('iron', (60., 0, 0), X, 20.1, 13., 40, 2.)
    g.group('spindles')
    g.rod('steel', (-93., 0., 0.), (81., 0., 0.), 11.5, 32, 2.)
    for s in SIDES:
        b = 95.*s*X
        k = b + 164.*s*Z
        start = len(g.blocks)
        g.plate('iron', (b+k)/2, Y, Z, 20.65, 163., 13.8, 9., 2.8)
        g.plate('steel', b+s*(6.2*X+78.*Z), Y, Z, 7.9, 112., 2.3, 3.4, 1.)
        g.disc('iron', b, X, 17.5, 15.5, 32, 2.)
        g.disc('iron', k, X, 13.3, 13.9, 28, 1.7)
        g.disc('silver', b+s*X*7.3, X, 12.2, 2.6, 24, .9)
        if s < 0:
            g.bolt(b+s*X*8.4, s*X, 7.9, 'steel')
        else:
            # The right trouser cuff passes very close at bottom dead centre.
            # Crank the arm inwards and flush-mount the right bolt. Both pedal
            # sockets and the crank axis stay in their fitted local positions.
            g.disc('iron', b+8.62*X, X, 6.4, .95, 6)
            for xyz in g.blocks[start:]:
                u = np.clip((xyz[:, 2]-84.)/64., 0., 1.)
                xyz[:, 0] -= 12.8*(1.-u*u*(3.-2.*u))
        g.rod('iron', k, k+s*96.*X, 8.9, 16, .85)
        g.disc('zinc', k+s*16.*X, X, 10.75, 8., 6, 1.)
        g.disc('silver', k-6.75*s*X, X, 8., 2.55, 20, .6)
        g.disc('iron', k-8.1*s*X, X, 4.6, 1., 6)
    return g


def pedal():
    g = Part()
    g.plate('abs', (0., 0., 0.), X, Y, 86., 66., 23., 7., 2.5)
    for s in SIDES:
        g.plate('iron', s*32.3*Y, X, Z, 67., 15., 4.8, 4., .8)
        g.plate('amber', s*34.4*Y, X, Z, 58., 11., 3.4, 2.9, .95)
        g.disc('iron', s*42.5*X, X, 9.85, 5., 16, 1.2)
        for i in (-1, 0, 1):
            # Retain each of the three fitted treads' original top planes exactly.
            g.plate('rubber', (0., i*22., s*14.), X, Y, 81., 7., 8., 1.2, .6, 2)
    return g


# A small set of original rounded strokes for the four inherited inventory IDs.
# No remote fonts, brands, URLs or decodable customer data.
DIGITS = {
    '0': [(.49, 1), (.2, .96), (.06, .78), (.05, .29), (.16, .081),
          (.49, 0), (.79, .065), (.93, .26), (.94, .73), (.81, .93), (.49, 1)],
    '1': [(.16, .81), (.58, 1), (.58, 0)],
    '2': [(0, .82), (.2, .97), (.59, .99), (.86, .9), (.94, .73), (.79, .54),
          (.03, .06), (.03, 0), (.98, 0)],
    '3': [(.07, .86), (.28, .97), (.67, .98), (.89, .89), (.91, .72),
          (.78, .59), (.47, .52), (.8, .46), (.97, .33), (.92, .15), (.68, .023),
          (.26, .02), (.02, .13)],
    '4': [(.75, 0), (.75, .99), (.64, .99), (.02, .36), (.02, .29), (1, .29)],
    '5': [(.92, .99), (.16, .99), (.1, .57), (.49, .64), (.8, .58), (.94, .41),
          (.91, .19), (.7, .035), (.34, 0), (.02, .09)],
    '6': [(.85, .94), (.61, 1), (.33, .96), (.11, .79), (.04, .42), (.09, .16),
          (.29, .02), (.67, 0), (.91, .14), (.96, .36), (.78, .55), (.42, .6), (.06, .46)],
    '7': [(0, .99), (.95, .99), (.94, .91), (.28, 0)],
    '9': [(.07, .066), (.33, 0), (.66, .05), (.87, .25), (.94, .65), (.82, .9),
          (.54, 1), (.23, .97), (.04, .79), (.09, .56), (.34, .43), (.71, .45), (.93, .55)],
}


def sticker(g, p, u, v, code, width, height, barcode=False):
    """Thin laminate with variable stripe widths and quiet zones on the stock tag."""
    u, v = unit(u), unit(v)
    n = np.cross(u, v)
    p = np.asarray(p)
    g.plate('ink', p+.07*n, u, v, width+.66, height+.66, .31, height*.106, .065)
    g.plate('vinyl', p+.25*n, u, v, width, height, .26, height*.097, .09)
    p = p+.401*n

    def printed(a, b, w, h, m='ink'):
        g.plate(m, p+u*a+v*b, u, v, w, h, .092, min(.22, w*.22), 0., 1)

    if barcode:
        # An offset blue tab, tall asset number and separate variable-width stripes.
        printed(-.437*width, 0., width*.071, height*.824, 'edge')
        printed(-.437*width, height*.19, width*.071, height*.08, 'blue')
        printed(-.437*width, height*.065, width*.071, height*.032, 'blue')
        left, right = .057*width, .455*width
        widths = (3, 1, 1, 2, 1, 1, 1, 4, 3, 1, 2, 2, 1, 1, 3, 1, 2, 2, 2, 3,
                  1, 1, 3, 2, 1, 1, 1, 2, 3, 1, 2, 1, 1, 2, 1, 1, 3)
        unit_width = (right-left)/sum(widths)
        for i, w in enumerate(widths):
            if i % 2 == 0:
                h = height*(.61 if i in (0, 2, 18, 34, 36) else .55)
                printed(left+unit_width*w*.5, .047*height, w*unit_width, h)
            left += w*unit_width
        for i, w in enumerate((.058, .088, .041, .08)):
            printed(width*(.11+.095*i), -.335*height, w*width, height*.027, 'edge')
        digit_w, digit_h, mid = width*.068, height*.43, -.175*width
        printed(mid, .302*height, .36*width, .032*height, 'edge')
    else:
        printed(-.432*width, 0., .055*width, height*.81, 'edge')
        digit_w, digit_h, mid = width*.131, height*.58, width*.042
    stroke = digit_h*.059
    for k, char in enumerate(code):
        t = p + (mid+(k-1.5)*digit_w*1.42)*u
        points = [t+digit_w*(a-.5)*u+digit_h*(b-.51)*v for a, b in DIGITS[char]]
        g.pipe('ink', points, stroke, 7, basis=n)
        # Flatten the printed strokes into the laminate.
        ink = g.blocks[-1]
        ink -= np.outer((ink-p) @ n, n)*(1.-.044/stroke)


def mudguard(g, front):
    y = FRONT if front else REAR
    lo, hi = np.radians((51., 188.) if front else (3., 192.))
    # A folded steel edge, lacquered crown and thinner, shadowed reverse.
    section = [(-31., 323.7), (-30.8, 321.6), (-29.3, 320.8), (-28.1, 321.4),
               (-27.2, 324.8), (-24., 329.5), (-18.5, 332.6), (-8., 334.5),
               (8., 334.5), (18.5, 332.6), (24., 329.5), (27.2, 324.8),
               (28.1, 321.4), (29.3, 320.8), (30.8, 321.6), (31., 323.7),
               (30.6, 326.4), (28.6, 330.4), (24.8, 333.8), (18., 336.25),
               (7., 337.72), (0., 337.93), (-7., 337.72), (-18., 336.25),
               (-24.8, 333.8), (-28.6, 330.4), (-30.6, 326.4)]
    angles = np.linspace(lo, hi, 80 if front else 108)
    cloud = [[polar(y, a, r, x) for x, r in section] for a in angles]
    g.rings(cloud, ['steel']*3+['primer']*9+['steel']*3+['enamel']*12, by_section=True)
    rng = random.Random(614 if front else 839)
    for s in SIDES:
        g.pipe('silver', [polar(y, a, 322.85, s*30.6) for a in angles], .78, 7, basis=X)
        for _ in range(13):
            a = rng.uniform(lo, hi-.07)
            da = rng.uniform(.005, .067)
            line = [polar(y, a+da*t, 326.13+t*.31, 30.5*s) for t in (0, .25, .6, 1.)]
            g.pipe(rng.choice(('primer', 'nick', 'dust')), line, [.04, .47, .5, .14], 6, basis=X)
        # The paired stays terminate at a riveted cleat, from the fixed axle.
        for angle in ([hi-.233] if front else [lo+.252, hi-.217]):
            tip = polar(y, angle, 326.5, s*33.6)
            pivot = np.array((s*(52. if front or s < 0 else 75.), y, HUB_Z))
            radial = np.array((0., cos(angle), sin(angle)))
            tangent = np.cross(X, radial)
            if not front and s > 0 and angle < 1.:
                # Bow the stay around the rising run of the chain.
                g.pipe('steel', [pivot, (78., -459., 331.), (78., -370., 363.),
                                 (74., -347., 374.), (67., -319., 382.), tip], 2.72, 10)
            else:
                g.rod('steel', pivot, tip, 2.72, 10)
            g.plate('steel', tip-2.45*s*X, tangent, radial, 19., 11., 5.25, 4., 1.)
            g.bolt(tip, s*X, 3.8)
    if front:
        return
    # Curved trailing apron cut above the ground. Bolt through its shared lip.
    a = hi
    tangent = np.array((0., -sin(a), cos(a)))
    radial = np.array((0., cos(a), sin(a)))
    g.plate('rubber', polar(y, a, 329.)+27.*tangent, X, tangent, 53., 70., 5.4, 7., 1.6)
    for s in SIDES:
        g.bolt(polar(y, a-.018, 336., 15.*s), radial, 3.)
    a = radians(158.)
    normal, up = np.array((0., cos(a), sin(a))), np.array((0., sin(a), -cos(a)))
    p = polar(y, a, 337.)
    g.plate('abs', p+normal*7., X, up, 64., 64., 21., 11., 4.)
    g.plate('iron', p+normal*16., X, up, 60., 50., 8., 9., 2.5)
    g.plate('red', p+normal*20., X, up, 55., 45., 10., 7., 3.)
    for i in range(-6, 7):
        g.plate('scarlet' if i % 3 == 0 else 'red', p+24.9*normal+3.63*i*X,
                X, up, 1.65, 36.-.9*abs(i), 1.35, .73, .55, 2)
    for s in SIDES:
        g.bolt(p+17.3*normal+27.*s*up, normal, 2.2, 'steel')


def wing(g, s):
    """Thermoformed skirt guard with a return lip, inset and mounting ears."""
    # radius, visible side plane, pigment to next station, corner relief
    section = [(122., 33.2, 'edge', 8.), (123., 35.2, 'edge', 5.),
               (125., 36.8, 'blue', 2.9), (128., 37.35, 'blue', 1.6),
               (132., 37.3, 'blue', .65), (136., 35.25, 'blueabs', 0.),
               (143., 35.25, 'blueabs', 0.), (150., 36.25, 'blueabs', 0.),
               (162., 36.9, 'blueabs', 0.), (256., 36.9, 'blueabs', 0.),
               (263., 36.45, 'blueabs', 0.), (268., 35.5, 'blue', 0.),
               (270., 35.5, 'blueabs', 0.), (275., 36.52, 'blueabs', 0.),
               (281., 36.9, 'band', 0.), (282.5, 36.9, 'blueabs', 0.),
               (287., 36.9, 'band', 0.), (298., 36.9, 'blueabs', 0.),
               (300., 36.9, 'blue', .12), (303., 37.26, 'blue', .37),
               (305., 37.35, 'blue', .71), (307., 37., 'edge', 1.36),
               (309., 35.8, 'edge', 2.74), (309.6, 33.5, 'edge', 4.04)]
    inner = [(r, x-2.68, 'edge', f) for r, x, _, f in reversed(section)]
    profile = section+inner
    rows = []
    for t in np.linspace(0., 1., 80)[::s]:
        rows.append([polar(REAR, radians(26.+f+(123.-2*f)*t), r, x*s)
                     for r, x, _, f in profile])
    k, w = g.n, len(profile)
    g.rings(rows, [j[2] for j in profile], caps=False, by_section=True)
    # The angular ends curve in two dimensions. Close each with quads.
    for end in (0, 1):
        base = k+end*(len(rows)-1)*w
        for j in range(len(section)-1):
            a, b = base+j, base+w-1-j
            g.face([a, b, b-1, a+1][::1 if end == 0 else -1], 'blue')
    for a in (radians(61), radians(106), radians(142)):
        u = np.array((0., cos(a), sin(a)))
        v = np.cross(X, u)
        g.plate('steel', polar(REAR, a, 315., 32.4*s), u, v, 34., 14., 5.2, 5., 1.)
        g.bolt(polar(REAR, a, 302., 36.8*s), X*s, 3.24)
        g.bolt(polar(REAR, a, 326., 34.55*s), X*s, 3.45)
    for a, sign in ((radians(32.), 1), (radians(142.), -1)):
        for offset in (0., .056):
            p = [polar(REAR, a+sign*(offset+t*.096), 159.+101.*t, 36.68*s)
                 for t in np.linspace(0, 1, 14)]
            g.pipe('blueabs', p, [1.1]+[1.96]*12+[.58], 8, basis=X)
    theta = radians(-1.35)
    u, v = s*cos(theta)*Y+sin(theta)*Z, -s*sin(theta)*Y+cos(theta)*Z
    sticker(g, (s*36.9, REAR-6., HUB_Z+204.), u, v, '7042', 118., 38., True)
    rng = random.Random(1401+s)
    for _ in range(29):
        radius = rng.choice((130., 163., 239., 291., 303.))
        x = float(np.interp(radius, *np.array([pt[:2] for pt in section]).T))
        angle = radians(rng.uniform(31., 71.) if radius == 239. else rng.uniform(31., 138.))
        run = rng.uniform(.01, .083)
        delta = rng.uniform(-1.44, 1.65)
        pts = [polar(REAR, angle+run*t, radius+t*delta, s*(x-.05))
               for t in (0., .21, .66, 1.)]
        g.pipe(rng.choice(('edge', 'primer', 'blue', 'dust')), pts,
               [.09, rng.uniform(.18, .65), rng.uniform(.22, .54), .09], 5, basis=X)


def collar(g, p, d, r, length, m='enamel'):
    """A low rolled ring meeting the tube on both sides."""
    a = length*.5
    g.turn(m, p, d, [(-a, r-.64), (-a*.79, r+.39), (-a*.42, r+1.2),
                     (a*.48, r+1.25), (a*.82, r+.49), (a, r-.61)], 24)


def core(g):
    g.group('frame')
    bb = np.array((0., BB_Y, BB_Z))
    seat = np.array((0., -194., 671.))
    saddle = np.array((0., -212.924, 754.))
    post = unit(seat-bb)
    # The bearing cups clear the spindle through the whole bottom bracket.
    g.turn('enamel', bb, X, [(-44., 33.), (-42., 36.), (-38., 39.5), (-34., 40.),
                             (34., 40.), (38., 39.5), (42., 36.), (44., 33.),
                             (44., 16.), (-44., 16.)], 48, bore=True)
    for s in SIDES:
        g.turn('steel', bb, s*X, [(43., 27.), (47.8, 27.), (49.5, 25.),
                                  (50., 14.), (50., 12.), (43., 12.)], 36, bore=True)
        g.turn('iron', bb+50.6*s*X, X, [(-1., 18.), (1., 18.), (1., 12.), (-1., 12.)],
               28, bore=True)
    g.rod('enamel', bb+17.*post, seat, 21., 32)
    collar(g, bb+36.55*post, post, 21., 8.)
    g.rod('silver', seat-3.*post, saddle, 15., 32)
    g.turn(['iron', 'powder', 'powder', 'blue', 'blue', 'powder', 'iron', 'steel'],
           seat, post, [(-40., 22.), (-38., 26.), (-34., 27.), (-23., 27.),
                        (-22., 27.6), (-17., 27.6), (-16., 27.), (8., 26.), (10., 24.)], 32)
    g.plate('iron', (0, -213., 664.), X, Z, 45., 26., 22., 5., 2.)
    g.bolt((-23., -216., 664.), -X, 5.)
    # Seat clamp lands on both inherited rails.
    g.plate('iron', (0., -211., 743.), X, Y, 54., 48., 14., 7., 2.5)
    g.disc('steel', (0., -212., 741.), X, 9., 58., 20, 1.45)
    for s in SIDES:
        g.bolt((s*28., -212., 741.), s*X, 5.1)
    # Leave running clearance above the front fender through the head joint.
    t = np.linspace(0., 1., 31)
    pts = bezier(bb, (0., 75., 405.), (0., 225., 546.), (0., 382., 718.), len(t))
    sizes = np.interp(t, (0., .32, .8, 1.), (36., 40.5, 34., 28.9))
    g.pipe('enamel', pts[1:], sizes[1:], 32, basis=X)
    for j in (2, 28):
        collar(g, pts[j], pts[j+1]-pts[j-1], sizes[j], 8.)
    bridge = bezier((0., -149., 529.), (0., -66., 493.),
                    (0., 62., 431.), (0., 115., 462.), 20)
    g.pipe('azure', bridge, np.linspace(14., 15.5, len(bridge)), 24, basis=X)
    collar(g, bridge[2], bridge[3]-bridge[1], 14., 8., 'azure')
    # A cast gusset with its own ID, seated in the frame triangle.
    p = np.array((0., -18., 391.))
    g.plate('enamel', p, Y, Z, 130., 64., 67., 13., 5.)
    g.plate('enamel', (0., -82., 391.), Y, Z, 42., 44., 31., 9., 4.)
    for s in SIDES:
        g.plate('primer', p+s*33.18*X, Y, Z, 117., 47., 1.18, 7., .42)
        g.plate('enamel', p+s*33.91*X, Y, Z, 115.4, 45.8, 1.04, 6.45, .41)
        sticker(g, p+s*34.43*X, s*Y, Z, '0326', 74., 24.)
        for j in SIDES:
            g.bolt(p+s*34.24*X+j*47.5*Y, s*X, 2.35, 'steel')


def rear_stays(g, drive):
    g.group('stays')
    for s in SIDES:
        hub = np.array((-51. if s < 0 else 75., REAR, HUB_Z))
        g.plate('enamel', hub+12.*Y+2.7*Z, Y, Z, 67., 41., 11.8, 17., 2.)
        if s > 0:
            p = bezier(hub+11.*Y, (78., -481., 309.), (72., -447., 306.),
                       (68., -418., 302.), 9)
            q = bezier(p[-1], (55., -329., 299.), (42., -134., 276.),
                       (26., -94., 273.), 19)
            p = np.vstack((p, q[1:]))
        else:
            p = bezier(hub+11.*Y, (-49., -437., 305.), (-47., -153., 276.),
                       (-26., -94., 273.), 24)
        g.pipe('enamel', p, np.linspace(9., 11.7, len(p)), 18)
        collar(g, p[2], p[3]-p[1], 9.1, 6.)
        if s > 0:
            p = bezier(hub+9.*Y+9.*Z+3.*X, (92., -458., 379.), (68., -380., 469.),
                       (58., -341., 511.), 15)
            q = bezier(p[-1], (56., -321., 529.), (53., -279., 571.),
                       (47., -245., 604.), 11)
            p = np.vstack((p, q[1:]))
        else:
            p = bezier(hub+9.*Y+9.*Z, (-54., -366., 487.), (-53., -279., 571.),
                       (-47., -245., 604.), 23)
        q = bezier(p[-1], (s*40., -214., 634.), (s*27., -207., 645.), (s*8., -191., 653.), 10)
        g.pipe('enamel', np.vstack((p, q[1:])), 8.55, 16)
        collar(g, p[1], p[2]-p[0], 8.55, 5.55)
        collar(g, q[-4], q[-3]-q[-5], 8.55, 5.45)
        # Rolled stays share a cross-tie just forward of the guard.
        g.plate('steel', (s*49., -275., 572.), Y, Z, 21., 16., 7., 5., 1.4)
    g.rod('steel', (-47., -275., 572.), (47., -275., 572.), 5.25, 14)
    g.rod('steel', (0., -275., 572.), (0., -290., 551.), 6., 16)
    # Chain guard: thin turned flange over the loaded run, open at the bottom.
    g.group('guard')
    p = drive.path(0.)
    q = drive.path(drive.span)
    u = unit(q-p)
    n = np.cross(X, u)
    g.plate('powder', .5*(p+q)+9.1*X+1.5*n, u, n, drive.span+43., 15., 4., 5., 1.2)
    g.plate('abs', .5*(p+q)+9.2*n, u, n, drive.span+21., 3.4, 21., 1.2, .72)
    for t in (.089, .684):
        a = p+(q-p)*t + 9.1*X
        b = np.array((68. if t < .1 else 46., a[1]+5., 305. if t < .1 else 282.))
        g.plate('steel', a-7.*n, u, n, 17., 19., 4.1, 4., .8)
        g.pipe('iron', [a-7.*n, a-23.*n, b], 3.15, 10)
        g.bolt(a+2.*X, X, 3.6)
    # Outer flange remains outside the two pin rows and inside the right crank.
    angles = np.linspace(radians(-18.), drive.hi+.067, 34)
    section = [(49.5, 90.5), (67.2, 90.5), (67.2, 76.), (71.1, 76.),
               (71.1, 92.), (69.7, 93.5), (50., 93.5), (49.5, 92.5)]
    start = g.n
    g.rings([[polar(BB_Y, a, r, x, BB_Z) for x, r in section] for a in angles],
            'powder', caps=False)
    g.close_ends(start, len(section), [(1, 2, 3, 4), (0, 1, 4, 5, 6, 7)], 'powder')
    g.rod('steel', (44., BB_Y+24., BB_Z-9.), (47.8, BB_Y+88., BB_Z-25.), 3.1, 10)


def hubs(g):
    g.group('dropouts')
    for y in (FRONT, REAR):
        for s in SIDES:
            x = 75. if s > 0 and y == REAR else 51.
            ctr = np.array((0., y, HUB_Z))
            d = s*X
            # The threaded spindle extends from the rotating bearing face.
            g.rod('steel', ctr+d*33.4, ctr+d*(x+13.), 8.2, 20)
            g.disc('iron', ctr+d*35., X, 17.25, 3.2, 32, .67)
            g.disc('zinc', ctr+d*40., X, 14.9, 10.45, 6, .96)
            if x > 70.:
                g.disc('iron', ctr+d*47., X, 18., 5.66, 28, .5)
                g.disc('zinc', ctr+d*67.1, X, 12., 7.4, 6, .69)
            g.disc('iron', ctr+(x+5.65)*d, X, 16.8, 3., 24, .67)
            g.bolt(ctr+(x+7.)*d, d, 10.3, 'zinc', 'nut')
        # A fixed drum plate and torque arm, separate from the rotating shell.
        c = np.array((-39., y, HUB_Z))
        g.disc('steel', c, X, 33., 10.7, 40, 1.4)
        g.disc('iron', c-X*5., X, 26., 2.4, 40, .87)
        g.disc('steel', c-X*6., X, 22., 1.9, 40, .61)
        a = radians(53. if y == FRONT else 24.)
        radial = np.array((0., cos(a), sin(a)))
        g.plate('steel', c+36.*radial, radial, np.cross(X, radial), 47., 10., 7., 4., 1.)
        g.bolt(c+26.2*radial-5.5*X, -X, 3.15)
        g.bolt(c+55.*radial-3.*X, -X, 3.2)
        for b in (.29, 2.72, 4.94):
            g.bolt(c+28.5*np.array((0., cos(b), sin(b)))-5.21*X, -X, 2.38, 'steel')


def lock(g):
    g.group('lock')
    a = radians(65.)
    r = np.array((0., cos(a), sin(a)))
    t = np.array((0., sin(a), -cos(a)))
    p = polar(REAR, a, 368.)
    # The lower lock housing sits on the outside of the metal crown.
    g.plate('powder', p-20.*r, X, t, 129., 85., 25., 13., 5.)
    g.plate('abs', p+6.*r, X, t, 127., 84., 46., 12., 5.1)
    g.plate('iron', p-9.2*r, X, t, 130., 86., 2.8, 12., 1.1)
    g.plate('powder', p+27.*r, X, t, 113., 73., 9., 12., 3.1)
    sticker(g, p-42.*t+6.*r, X, r, '0653', 74., 24.)
    for s in SIDES:
        # Offset yokes straddle the tyre and attach directly to the stays.
        base = np.array((-51. if s < 0 else 56., -346., 507.))
        yoke = bezier(base, base+29.*Z-6.*Y, p-r*67.+s*53.*X,
                      p+25.*t-r*14.+s*53.*X, 16)
        g.pipe('powder', yoke, np.linspace(10.7, 12.1, len(yoke)), 16)
        g.plate('iron', base, t, r, 34., 28., 19., 7., 2.25)
        g.bolt(base+s*9.5*X, s*X, 4.2)
        g.plate('blue', p+s*63.9*X+5.*r, t, r, 61., 33., 5.3, 9., 2.)
        g.plate('edge', p+s*66.52*X+5.*r, t, r, 31., 16., 2.4, 4., .91)
        g.plate('zinc', p+s*67.72*X+5.*r, t, r, 25., 11., 2.3, 3., 1.)
        g.plate('iron', p+s*69.*X+5.*r, t, r, 9.6, 3.2, .94, 1.4, .38)
        for k in SIDES:
            g.bolt(p+s*63.*X+k*33.*t-12.*r, s*X, 2.45, 'steel')


def fork(g):
    g.group('fork')
    toe = np.array((0., 385.5, 710.))
    d = unit((0., -43., 133.))
    g.turn(['steel', 'steel', 'silver', 'iron', 'enamel', 'enamel', 'enamel',
            'enamel', 'enamel', 'enamel', 'steel', 'iron', 'silver', 'iron'],
           toe, d, [(-19., 23.7), (-17., 27.6), (-13., 28.5), (-11., 28.5),
                    (-9.5, 27.), (-6.5, 30.), (4., 30.1), (42., 28.4), (110., 27.6),
                    (127., 29.4), (132., 29.5), (133.5, 27.), (136., 26.8),
                    (140., 26.25), (144., 20.)], 40)
    collar(g, toe+117.*d, d, 28.4, 5., 'blue')
    g.pipe('powder', [toe+133.*d, toe+144.*d, (0., 342.5, 864.),
                      (0., 342.5, 884.), (0., 342.5, 989.)], [18., 17.1, 14., 14., 14.], 28, basis=X)
    g.disc('iron', (0., 342.5, 872.), Z, 16., 13., 32, 1.9)
    g.disc('silver', (0., 342.5, 988.), Z, 16.4, 5.5, 24, 1.1)
    crown = np.array((0., 392., 690.))
    g.plate('enamel', crown, X, d, 86., 33., 36., 13., 5.)
    g.bolt(crown+16.9*Y-4.*Z, Y, 5.)
    radial = np.array((0., cos(radians(109.)), sin(radians(109.))))
    p = np.array((0., FRONT, HUB_Z))
    g.rod('steel', p+335.*radial, p+403.*radial, 6.35, 16)
    for s in SIDES:
        hub = p+s*51.*X
        uv = unit((0., -36., 102.))
        g.plate('enamel', hub+8.*uv, uv, np.cross(X, uv), 51., 37., 12., 16., 2.4)
        line = bezier(hub+8.*uv, hub-48.*Y+109.*Z, (s*50., 412., 616.),
                      (s*50., 399., 659.), 25)
        cap = bezier(line[-1], (s*49., 394., 676.), (s*43., 392., 689.),
                     (s*19., 392., 690.), 11)
        g.pipe('enamel', np.vstack((line, cap[1:])),
               np.interp(np.arange(len(line)+len(cap)-1), [0, 5, 22, 30, 34],
                         [10.7, 12.8, 15.5, 16.6, 15.5]), 22)
        for j, m in ((2, 'enamel'), (15, 'silver'), (22, 'enamel')):
            axis = line[j+1]-line[j-1]
            r = np.interp(j, [0, 5, 22], [10.7, 12.8, 15.5])
            collar(g, line[j], axis, r, 5., m)


def cockpit(g, mesh):
    g.group('cockpit')
    g.plate('powder', (0., 342.5, 998.), X, Y, 46., 41., 37., 7., 3.2)
    g.plate('iron', (0., 329., 997.), X, Z, 44., 37., 15., 6., 2.8)
    for s in SIDES:
        for v in SIDES:
            g.bolt((s*14., 321.5, 997.+v*11.), -Y, 3.)
        # Preserve the fitted bars and levers down to the glove-contact vertices.
        if mesh is not None:
            first, last = (1889, 2089) if s < 0 else (2144, 2344)
            g.original(mesh, first, last)
        p = np.array((s*289., 248.5, 1055.))
        axis = unit((101.*s, -57., 7.))
        g.disc('iron', p+.8*axis, axis, 16.25, 5.9, 24, 1.75)
        g.disc('cap', p+3.45*axis, axis, 12.45, 2.45, 24, .9)
        g.disc('rubber', p+4.63*axis, axis, 7.3, .87, 24, .3)
        g.disc('iron', (159.*s, 312., 1044.), X, 17., 11., 24, 1.9)
        # Brake-lever pivot and threaded barrel meet the existing lever blade.
        g.plate('iron', (168.*s, 332., 1040.), Y, Z, 37., 18., 15., 7., 2.)
        g.bolt((176.*s, 328., 1041.), X*s, 3.65, 'silver')
        g.rod('steel', (168.*s, 346., 1037.), (164.*s, 363., 1030.), 5.2, 6, .7)
    center = np.array((-135., 344.5, 1059.))
    g.disc('iron', center-18.*Z, Z, 8.95, 38., 20, 1.)
    g.disc('rubber', center, Z, 23.1, 8.5, 32, 1.75)
    g.turn('blue', center, Z, [(3.5, 24.4), (5.2, 25.1), (8., 24.5), (11., 22.6),
                              (14., 19.7), (17.1, 14.), (19., 6.), (19.4, 1.8)], 32)
    g.disc('silver', center+4.2*Z, Z, 25.15, 1.25, 32, .4)
    g.bolt(center+19.22*Z, Z, 2.2)
    g.rod('powder', center-5.*Z, center-24.*X-24.*Y-9.*Z, 3.5, 10)
    g.plate('rubber', center-25.*X-25.*Y-9.*Z, X, Y, 14., 13., 7., 4., 1.4)
    g.rod('iron', (0., 329.5, 1008.), (0., 329.5, 1064.), 11., 18)
    g.plate('powder', (0., 320., 1069.), X, Y, 73., 95., 21., 10., 4.5)
    g.plate('ink', (0., 320., 1079.), X, Y, 64., 85., 5., 7., 2.1)
    g.plate('blueabs', (0., 298., 1081.4), X, Y, 12., 14., 2.6, 3., .8)


def cables(g):
    g.group('cables')
    for s in SIDES:
        line = bezier((s*164., 362., 1031.), (s*172., 410., 986.),
                      (s*32., 434., 928.), (s*39., 392., 828.), 29)
        if s < 0:
            lower = bezier(line[-1], (-42., 374., 783.), (-84., 379., 732.),
                           (-72., 400., 652.), 19)
            trace = bezier(lower[-1], (-72., 420., 583.), (-69., 457., 486.),
                           (-68., 484., 434.), 16)
            turn = bezier(trace[-1], (-71., 513., 405.), (-69., 541., 400.),
                          (-64., 549., 388.), 15)
            tip = bezier(turn[-1], (-58., 558., 377.), (-40., 554., 372.),
                         (-39., 552.6, 355.9), 12)
            line = np.vstack((line, lower[1:], trace[1:], turn[1:], tip[1:]))
            for q in (trace[0], trace[11]):
                g.rod('iron', q+20.*X, q, 4.25, 10, .65)
                g.bolt(q-1.6*X, -X, 2.62, 'steel')
        else:
            line = np.vstack((line, bezier(line[-1], (59., 374., 772.),
                                          (41., 349., 767.), (19., 354., 734.), 16)[1:]))
        g.pipe('rubber', line, 2.78, 9)
        g.rod('zinc', line[-2], line[-1], 3.7, 10, .63)
    # Rear cable leaves its internal run at the chain stay.
    rear = bezier((-46., -197., 282.), (-68., -297., 333.), (-59., -394., 345.),
                  (-39., -469.2, 334.4), 30)
    g.pipe('rubber', rear, 2.63, 9)
    for sl in (rear[:2], rear[-2:]):
        g.rod('steel', sl[0], sl[1], 3.95, 12, .45)


def basket(g):
    """Welded, tapered wire basket. The vertical strands meet both top rails."""
    g.group('carrier')
    y, z = 581.5, 690.
    def ring(t):
        w, d = 346.*(.809+.191*t), 263.*(.815+.185*t)
        xy = rounded(w, d, 38.+19.*t, 5)
        return np.column_stack((xy[:, 0], xy[:, 1]+y+26.*t, np.full(len(xy), z+218.*t)))

    for t, r in ((0., 4.7), (.22, 1.92), (.485, 1.95), (.742, 1.93),
                 (.928, 4.6), (1., 6.66)):
        g.pipe('powder', ring(t), r, 12 if r > 3. else 7, loop=True, basis=Z)
    lo, hi = ring(0.), ring(1.)
    for j in range(len(lo)):
        k = (j+1) % len(lo)
        count = int(max(1., round(np.linalg.norm(hi[k]-hi[j])/19.5)))
        for t in np.arange(count)/count:
            g.rod('powder', lo[j]*(1-t)+lo[k]*t, hi[j]*(1-t)+hi[k]*t, 1.77, 7)
    # Small paint chips on the top rail at the high-wear bend, not decals.
    for j in (0, 2, 4, 9, 13, 14, 19, 21, 22):
        a, b = hi[j], hi[j+1]
        outward = unit(np.cross(b-a, Z))
        c = a*.67 + b*.33 + 6.39*unit(.57*outward+Z)
        tangent = unit(b-a)
        g.pipe('nick', [c-3.*tangent, c, c+2.*tangent, c+6.*tangent],
               [.21, .64, .45, .1], 5)
    for j in range(-7, 8):
        off = j*14.
        x = 102.+sqrt(38.**2-max(0., abs(off)-69.)**2)
        g.rod('powder', (-x, y+off, 695.2), (x, y+off, 695.2), 2.65, 9)
    for dx in (-110., -62., -18., 18., 62., 110.):
        g.rod('powder', (dx, y-105., 691.2), (dx, y+105., 691.2), 2.52, 8)
    for s in SIDES:
        x = s*62.
        g.plate('powder', (x, 591., 686.4), X, Y, 10., 173., 6., 3., 1.)
        leg = [(s*54., FRONT, HUB_Z), (s*58., 531., 448.),
               (x, 546., 638.), (x, 549., 650.), (x, 556., 666.),
               (x, 564., 679.), (x, 571., 682.), (x, 650., 682.)]
        g.pipe('steel', leg, 3.83, 10)
        for y0 in (578., 642.):
            g.plate('steel', (x, y0, 683.), X, Y, 18., 14., 5.1, 3., 1.)
            g.bolt((x, y0, 680.5), -Z, 3.7)
    p = np.array((0., 475., 817.))
    g.plate('powder', p, X, Z, 136., 140., 16., 11., 4.)
    g.plate('steel', (0., 417., 790.), X, Y, 77., 111., 19., 6., 2.5)
    collar(g, (0., 360., 789.), (0., -43., 133.), 29.2, 27., 'steel')
    for s in SIDES:
        g.rod('iron', (s*29., 381., 791.), (s*38., 471., 849.), 6., 10)
        g.plate('steel', (45.*s, 468., 839.), X, Z, 25., 61., 8., 6., 1.)
        for h in (825., 856.):
            g.bolt((s*45., 464., h), -Y, 4.75)
            g.bolt((s*45., 482., h), Y, 4.75, 'steel')
    p = np.array((0., 728., 839.))
    v = unit((0., .232, 1.))
    n = np.cross(-X, v)
    g.plate('powder', p+2.*n, X, v, 146., 72., 18., 11., 3.55)
    g.plate('blue', p+11.*n, X, v, 138., 61., 6., 7., 1.7)
    for s in SIDES:
        g.bolt(p+56.*s*X+14.*n, n, 4.15)
    sticker(g, p+14.*n, -X, v, '6391', 79., 28.)


BAG, BOTTLE, END = 6178, 6980, 7226


def flask_axis(z):
    return np.array((-95.4-.048*(z-698.), 575.4+.023*(z-698.), z))


def pack(points):
    """Set the static contents on the grate. Only the basket slice is passed in."""
    assert points.shape == (END-BAG, 3)
    pts = np.array(points, float, copy=True)
    bag = pts[:BOTTLE-BAG]
    x, y, z = bag.T
    # Cloth compresses to clear the flask. Keep the handle and seam construction.
    x[:] = x*.818+19.7
    limit = -57.8-26.*np.clip((y-618.)/29., 0., 1.) + 1.35*np.sin(.124*z)
    x[:] = limit+4.2*np.logaddexp(0., (x-limit)*.238095)
    z[:24] = 697.65+.0008*(z[:24]-700.)**2
    z[24:48] = np.maximum(z[24:48], 704.)
    bottle = pts[BOTTLE-BAG:]
    u, v = bottle[:22, :2].mean(axis=0)
    bottle[:, 0] += -95.4-.048*(bottle[:, 2]-698.)-u
    bottle[:, 1] += 575.4+.023*(bottle[:, 2]-698.)-v
    return pts


def luggage(g, pts):
    g.group('luggage')
    # The elastomer boot has a flat base seated on all five central cross wires.
    def lathe(m, rows):
        cloud = [flask_axis(z)+r*(circle(40) @ np.array((X, Y))) for z, r in rows]
        g.rings(cloud, m)

    lathe('cap', [(697.66, 32.), (698.45, 34.9), (701., 36.9), (713., 37.),
                  (717., 36.76), (718.2, 36.12)])
    lathe('iron', [(703., 36.94), (704.4, 37.37), (706., 36.96)])
    lathe('silver', [(947., 32.7), (948., 33.), (951., 32.93), (952., 32.)])
    lathe('cap', [(956., 33.25), (961., 34.26), (984., 32.32),
                  (987., 31.), (989., 28.), (989.6, 19.)])
    for j in range(40):
        u = circle(40)[j] @ np.array((X, Y))
        g.rod('cap', flask_axis(963.)+34.*u, flask_axis(983.5)+32.28*u, .89, 6)
    # Sunk seam cord, visible doubled handle edges and interrupted top stitch.
    fabric = pts[:216].reshape(9, 24, 3)
    for k in (1, 6, 14, 22):
        g.pipe('binding', fabric[1:, k], 1.55, 7)
    for idx in (6444, 6722):
        strap = pts[idx-BAG:idx-BAG+76].reshape(19, 4, 3)
        for j in (1, 3):
            seam = strap[:, j]*.9 + strap[:, (j-1) % 4]*.1
            g.pipe('webbing', seam, .85, 6)
            for a, b in zip(seam[:-1], seam[1:]):
                g.rod('thread', a*.94+b*.06, a*.33+b*.67, .46, 5)
    # Carry the seams into the front wall and anchor the old closure to its welt.
    lip = fabric[-1]
    g.pipe('binding', lip, 1.8, 7, loop=True, basis=Z)
    mid = pts[6394-BAG:6424-BAG].reshape(6, 5, 3).mean(axis=1)
    g.pipe('webbing', mid, 4.4, 10)
    g.plate('zinc', mid[3]+Z*3.9, X, Y, 13., 8., 4., 2., .9)
    g.plate('nick', mid[3]+8.*Y+Z*5.4, X, Y, 6., 17., 2.3, 2.6, .8)


def frame(drive, pts, mesh=None):
    g = Part()
    g.group('guards')
    for front in (True, False):
        mudguard(g, front)
    g.group('skirts')
    for s in SIDES:
        wing(g, s)
    core(g)
    rear_stays(g, drive)
    hubs(g)
    lock(g)
    fork(g)
    cockpit(g, mesh)
    cables(g)
    basket(g)
    luggage(g, pts)
    if mesh is not None:
        g.group('saddle')
        g.original(mesh, 987, 1223)
    return g


def mesh_data(name, g, finishes):
    import bpy
    data = bpy.data.meshes.new('Reed / courier / '+name)
    data.from_pydata((g.positions()*.001).tolist(), [], g.faces)
    slots = {m: i for i, m in enumerate(dict.fromkeys(g.labels))}
    for m in slots:
        data.materials.append(finishes[m] if isinstance(m, str) else m)
    data.polygons.foreach_set('material_index', np.array([slots[m] for m in g.labels], dtype=np.int32))
    data.polygons.foreach_set('use_smooth', np.asarray(g.smooth, bool))
    data.update()
    return data


def pack_data(source, finishes):
    """Clone this instance's props, including its animated glove shape keys.
    Only the final, static slice (basket and flask) is moved or re-finished.
    """
    data = source.copy()
    data.name = 'Reed / courier / loaded carrier'
    if source.shape_keys and (not data.shape_keys or source.shape_keys == data.shape_keys):
        raise ValueError('Cannot independently own the courier props')
    layers = [data.vertices]
    if data.shape_keys:
        layers.extend(k.data for k in data.shape_keys.key_blocks)
    v = np.empty((END, 3), 'f4')
    source.vertices.foreach_get('co', v.ravel())
    base = v[BAG:].copy()
    pts = pack(base*1000.)
    for layer in layers:
        layer.foreach_get('co', v.ravel())
        if not np.allclose(base, v[BAG:], rtol=0., atol=1.e-6):
            raise ValueError('Basket contents are no longer static')
        v[BAG:] = pts*.001
        layer.foreach_set('co', v.ravel())
    # All six slots are used exclusively by the static contents.
    for face, label in ((5819, 'canvas'), (6013, 'binding'), (6040, 'webbing'),
                        (6564, 'flask'), (6654, 'silver'), (6696, 'cap')):
        index = data.polygons[face].material_index
        if any(f.material_index == index for f in data.polygons[:5819]):
            raise ValueError('Courier glove and bag slots overlap')
        data.materials[index] = finishes[label]
    data.update()
    return data, pts


LOADED_RADIUS = .31035


def load_patch(parent):
    """Use parent up in the rotating wheel's local space, at every subframe.

    The ReedArch axles are 310.26 mm above the asphalt. Form a pressure patch
    in the last 1.65 mm, and spread the sidewalls by about 0.8 mm. The rim is
    below the displacement threshold. Painted road marks sit above the asphalt.
    """
    import bpy
    tree = bpy.data.node_groups.new('Reed / rolling contact', 'GeometryNodeTree')
    for io in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=io, socket_type='NodeSocketGeometry')
    wire = tree.links.new

    def node(kind, x, y, label):
        n = tree.nodes.new(kind)
        n.location, n.label = (x, y), label
        return n

    def op(kind, x, y, label):
        n = node('ShaderNodeVectorMath', x, y, label)
        n.operation = kind
        return n

    source = node('NodeGroupInput', 290, 535, 'Wheel')
    target = node('NodeGroupOutput', 1005, 530, 'Rolling wheel')
    ref = node('GeometryNodeObjectInfo', -1240, 258, 'Frame orientation')
    ref.transform_space = 'RELATIVE'
    ref.inputs['Object'].default_value = parent
    up = node('FunctionNodeRotateVector', -1000, 262, 'Up in axle space')
    up.inputs['Vector'].default_value = (0., 0., 1.)
    wire(ref.outputs['Rotation'], up.inputs['Rotation'])
    position = node('GeometryNodeInputPosition', -991, -199, 'Unloaded')
    height = op('DOT_PRODUCT', -754, -15, 'Above axle')
    wire(up.outputs[0], height.inputs[0])
    wire(position.outputs[0], height.inputs[1])
    depth = node('ShaderNodeMath', -496, 106, 'Compression')
    depth.operation = 'SUBTRACT'
    depth.inputs[0].default_value = -LOADED_RADIUS
    depth.use_clamp = True
    wire(height.outputs['Value'], depth.inputs[1])
    vertical = op('SCALE', -215, 314, 'Flatten tread')
    wire(up.outputs[0], vertical.inputs[0])
    wire(depth.outputs[0], vertical.inputs['Scale'])
    spread = node('ShaderNodeMapRange', -495, -120, 'Displace shoulders')
    spread.interpolation_type = 'SMOOTHERSTEP'
    spread.clamp = True
    for i, value in enumerate((-.276, -.298, 0., .043), start=1):
        spread.inputs[i].default_value = value
    wire(height.outputs['Value'], spread.inputs[0])
    axial = op('MULTIPLY', -216, -261, 'Along axle only')
    axial.inputs[1].default_value = (1., 0., 0.)
    wire(position.outputs[0], axial.inputs[0])
    outward = op('SCALE', 28, -95, 'Sidewall give')
    wire(axial.outputs[0], outward.inputs[0])
    wire(spread.outputs[0], outward.inputs['Scale'])
    offset = op('ADD', 304, 116, 'Loaded tyre')
    wire(vertical.outputs[0], offset.inputs[0])
    wire(outward.outputs[0], offset.inputs[1])
    deform = node('GeometryNodeSetPosition', 721, 531, 'Contact patch')
    wire(source.outputs[0], deform.inputs['Geometry'])
    wire(offset.outputs[0], deform.inputs['Offset'])
    wire(deform.outputs[0], target.inputs[0])
    return tree


def verify(sc, wheels, roller, drive, pose, props, original):
    """Optional in-scene probe. No frame handlers, caches or saved edits."""
    import bpy
    import json
    hold = sc.frame_current, sc.frame_subframe
    samples = (218.75, 219., 219.25, 176.75, 177.25, 176., 177., 177.25,
               260.25, 21., 69.85, 193.5, 219.25, 219., 218.75)
    result = {'n': len(samples), 'repeat_mm': 0., 'rim_mm': 0.,
              'chain_max_mm': 0., 'glove_max_mm': 0., 'tyre_radii_mm': []}
    seen = {}
    try:
        for t in samples:
            frame = int(t)
            sc.frame_set(frame, subframe=t-frame)
            dg = bpy.context.evaluated_depsgraph_get()

            def vertices(ob):
                mesh = ob.evaluated_get(dg).data
                q = np.empty((len(mesh.vertices), 3), dtype='f4')
                mesh.vertices.foreach_get('co', q.ravel())
                return q*1000.

            phase = ((t-1.)/drive.period) % 1.
            chain = vertices(roller)
            err = np.linalg.norm(chain-pose(phase), axis=1).max()
            result['chain_max_mm'] = max(result['chain_max_mm'], float(err))
            points = [chain]
            for ob in wheels:
                v = vertices(ob)
                points.append(v)
                up = ob.evaluated_get(dg).matrix_local.to_3x3()[2]
                z = v @ np.array(up)
                result['tyre_radii_mm'].append(round(float(-z.min()), 4))
                mask = np.linalg.norm(v[:, 1:], axis=1) < 260.
                src = np.empty_like(v)
                ob.data.vertices.foreach_get('co', src.ravel())
                err = np.max(np.abs((src*1000.-v)[mask]))
                result['rim_mm'] = max(result['rim_mm'], float(err))
            v = vertices(props)
            a = (t-1.) % CRANK_PERIOD
            i = int(a)
            q = np.empty_like(v)
            expected = np.zeros_like(v)
            for k, w in ((i, 1.+i-a), ((i+1) % int(CRANK_PERIOD), a-i)):
                original.shape_keys.key_blocks[k].data.foreach_get('co', q.ravel())
                expected += q*(w*1000.)
            err = np.max(np.abs((v-expected)[:BAG]))
            result['glove_max_mm'] = max(result['glove_max_mm'], float(err))
            if t in seen:
                err = max(np.max(np.abs(a-b)) for a, b in zip(points, seen[t]))
                result['repeat_mm'] = max(result['repeat_mm'], float(err))
            seen[t] = points
    finally:
        sc.frame_set(hold[0], subframe=hold[1])
    print('FILM_CYCLE_CHECK', json.dumps(result), flush=True)


def add(sc, cam, spec):
    """Insert on the unique live courier instance after the shot has been framed."""
    if spec.get('key') not in ('B02', 'B03'):
        return
    import bpy
    import motion
    actors = [o for o in sc.objects if o.parent and o.name.endswith(' | '+COURIER)]
    if len(actors) != 1:
        raise ValueError('Expected the one live ReedArch courier')
    parent = actors[0].parent
    children = {o.name.rsplit(' | ', 1)[-1]: o for o in parent.children}
    body = children['ride3']
    if body.data.get('Reed cycle'):
        return
    props = children[COURIER+'_items']
    spin = children['ride_chain']
    pedals = [o for o in spin.children if ' | ride_pedal' in o.name]
    if (len(body.data.vertices) != 5002 or len(props.data.vertices) != END
            or len(pedals) != 2 or abs(parent.get('m/s', 0.)-3.528) > 1.e-5):
        raise ValueError('Unexpected bike or carrier in the courier rig')
    drive = Transmission()
    finishes = {label: material(label) for label in FINISHES}
    original = props.data
    luggage_data, points = pack_data(original, finishes)
    parts = {body: frame(drive, points, body.data), spin: crank(drive)}
    for s in SIDES:
        parts[children['ride3_'+str(s)]] = wheel(s > 0)
    for ob, part in parts.items():
        ob.data = mesh_data(ob.name.rsplit(' | ', 1)[-1], part, finishes)
    wheels = [children['ride3_'+str(s)] for s in SIDES]
    if spec.get('cycle_load', True):
        patch = load_patch(parent)
        for ob in wheels:
            ob.modifiers.new('Compression', 'NODES').node_group = patch
            ob.cycles.use_deform_motion = True
            ob.cycles.motion_steps = 2
    tread = mesh_data('pedals', pedal(), finishes)
    for ob in pedals:
        ob.data = tread
    props.data = luggage_data

    def detail(name, part):
        obj = bpy.data.objects.new('Reed / courier / '+name, mesh_data(name, part, finishes))
        body.users_collection[0].objects.link(obj)
        obj.parent = parent
        return obj

    freewheel = detail('freewheel', cog(drive))
    freewheel.location = (0., REAR*.001, HUB_Z*.001)
    motion.rotate(freewheel, -tau*TEETH/(COG*CRANK_PERIOD), drive.cog_phase)
    chain, pose = drive.chain()
    roller = detail('102 pitch chain', chain)
    count = 2*LINKS
    positions = np.empty((count, chain.n, 3), dtype='f4')
    for j in range(count):
        positions[j] = pose(j/count)*.001
    motion.samples(roller, None, 'Reed chain', drive.period, stack=positions)
    roller.cycles.use_deform_motion = True
    roller.cycles.motion_steps = 2
    if spec.get('cycle_audit'):
        verify(sc, wheels, roller, drive, pose, props, original)
    body.data['Reed cycle'] = True
    print('FILM_CYCLE', parent.name, 'links', LINKS, 'pitch', round(drive.pitch, 4),
          'frames', drive.period, 'body', len(body.data.vertices), 'props', props.name, flush=True)
