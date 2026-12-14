"""Late autumn in the Jinchun Garden inlet, K08.

The geography and named botanical parts come from the existing campus assembly.
The leaf envelope follows the same sector grid and wind keys as the film.
This runs once on the exhibition master or a local shooting window.
Per-stand changes are strictly limited to the near field of the K08 path.
Shared meshes, proxy meshes, vertex order and animation remain intact.
"""
import bpy
import math
import numpy as np
from mathutils import Vector, Matrix, Euler

from film_academy_finish import Surface, _layout
from film_river_lotus146 import Petiole, _vector

BAY = 'Linyi • stand'
SHIFT = 'Linyi • displacement'
REST = 'Linyi • material point'
WATER = -.687
ORIGIN = (-763.243, -106.958, 1.098)
TERRACE = '近春园 | 南侧亲水石台与临水条凳'
PAVILION = '临漪榭 | 三开间歇山水榭'

FLAT = {'pad0', 'pad4', 'pad10', 'pad20', 'pad31', 'pad35'}


def _read(seq, name='co', size=3, dt='f4'):
    q = np.empty((len(seq), size), dtype=dt)
    seq.foreach_get(name, q.ravel())
    return q if size != 1 else q[:, 0]


def _span(o):
    start, cols, _ = o['aqua_lamina']
    return slice(start, start + 1 + cols*len(o['aqua_radii']))


def _base(o):
    return np.stack([_read(m.data) for m in o.data.shape_keys.key_blocks])


def _seat(o, states):
    # Height datum is the undisturbed waterline, before scale and placement.
    p = states[0]
    z = p[:, 2].copy()
    qf = np.quantile(z[_span(o)], .081)
    r = np.minimum(1., np.linalg.norm(p[:, :2], axis=1)/(.64*o['aqua_size']))
    raw = z - qf*(.621 + .379*r*r*(3. - 2.*r))
    q = np.where(raw >= .0, raw*.848, .00283*np.tanh(raw/.003216))
    active = np.clip((z+.091)/.081, .0, 1.)
    states[:, :, 2] += ((q-z)*active).astype('f4')[None, :]


def _sweep(poses):
    # Coefficients are allowed to vary independently in [-1,1].
    a = poses[0]
    return a, np.sum(np.abs(poses[1:]-a), axis=0)


def _axes():
    # Conservative separating axes for the moving blade, including wind.
    d = [[0., 0., 1.]]
    for theta, count in ((0., 10), (.491, 13), (.958, 11), (1.323, 7)):
        for j in range(count):
            az = j*math.pi*(2 if theta else 1)/count
            d.append([math.cos(az)*math.cos(theta), math.sin(az)*math.cos(theta), math.sin(theta)])
    return np.array(d)


def _intervals(leaf, stands, directions):
    lower, upper = [], []
    axes = directions.astype('f4').T
    for _, _, o, T in stands:
        p, r = leaf[o['asset']]
        m = np.array(T.to_3x3(), dtype='f4').T @ axes
        z = p @ m
        delta = r @ np.abs(m)
        lower.append((z-delta).min(0))
        upper.append((z+delta).max(0))
    return np.array(lower), np.array(upper)


def _pairs(stations):
    c = np.array([T.translation for _, _, _, T in stations])
    p = np.triu(np.sum((c[:, None, :2]-c[None, :, :2])**2, axis=2) < 1.05**2, 1)
    return c[:, :2], np.asarray(np.nonzero(p)).T


# Geometry boundaries of the seed head and spent stalks end before the
# membrane grid. Turn the latter about the petiole, and a second stalk
# about its own waterline. Keep the original animated displacement field.
SPIN = {7: -67., 9: 61., 14: -96., 17: 48., 18: -47., 21: 77., 33: 170., 34: -92., 39: 119.}
PODS = {
    3: ((2407, 6402, 16, -76., 0., 0.),),
    23: ((2896, 6854, 16, -103., -.098, -.021),),
    28: ((2397, 5698, 16, 103., 0., 0.),),
    33: ((2440, 6319, 16, 21., 0., 0.), (6319, 8255, 13, -21., 0., 0.)),
    38: ((2348, 6184, 16, 0., .0022, -.0239),)}


def _swing(a, deg, pivot):
    rad = math.radians(deg)
    u, v = np.float32(math.cos(rad)), np.float32(math.sin(rad))
    a[:, :, :2] = pivot + (a[:, :, :2]-pivot) @ np.array([[u, v], [-v, u]], dtype='f4')


def _tune(o, sets):
    ix = int(o['asset'][3:])
    sl = _span(o)
    offset = sets[1:] - sets[0]
    if o['asset'] in FLAT:
        _seat(o, sets)
    if ix in SPIN:
        _swing(sets[:, sl.start:], SPIN[ix], sets[:, sl.start:sl.start+1, :2].copy())
    if ix == 33:
        rest = sets[0]
        w = np.sin(np.clip((rest[:2440, 2]-.091)/(rest[sl.start, 2]-.095), 0., 1.)*np.pi)**2
        sets[:, :2440, :2] += w[None, :, None]*np.array([-.017, -.01], dtype='f4')
    for a, b, n, deg, dx, dy in PODS.get(ix, ()):
        p = sets[0, a+n:a+2*n, :2].mean(axis=0)
        _swing(sets[:, a:b], deg, p)
        sets[:, a:b, :2] += np.array([dx, dy], dtype='f4')
    sets[1:] = sets[0] + offset


def _components(o, p):
    me = o.data
    start = o['aqua_lamina'][0]
    ii = _read(me.polygons, 'material_index', 1, 'i4')
    midx = _read(me.loop_triangles, 'polygon_index', 1, 'i4')
    film = [i for i, m in enumerate(me.materials) if m.name.endswith('_plantfilm')]
    tri = _read(me.loop_triangles, 'vertices', 3, 'i4')
    f = tri[(np.max(tri, axis=1) < start) & ~np.isin(ii[midx], film)]
    center = p[f].mean(axis=1)
    keep = p[f, 2].max(axis=1) > -.009
    f, center = f[keep], center[keep]
    cell = np.floor((center+.054)/.116).astype('i4')
    gid = cell[:, 0] + cell[:, 1]*100 + cell[:, 2]*10000
    # Tiny prickles and seed cavities inside one cell share an envelope.
    return [np.unique(f[gid == g]) for g in np.unique(gid)]


def _stem(kits, bounds, stands, E, state):
    L, U = bounds
    roots, lower, upper = [np.arange(len(L))], [L], [U]
    bins = {}
    axes = E.T.astype('f4')
    for k, v in state.items():
        groups = _components(kits[k], v[0])
        idx = np.concatenate(groups)
        starts = np.cumsum([0] + list(map(len, groups[:-1])))
        p, r = _sweep(v[:, idx])
        bins[k] = (p, r, starts)
    for i, (_, _, o, T) in enumerate(stands):
        p, r, starts = bins[o['asset']]
        m = np.array(T.to_3x3(), dtype='f4').T @ axes
        z = p @ m
        delta = r @ np.abs(m)
        lower.append(np.minimum.reduceat(z-delta, starts, axis=0))
        upper.append(np.maximum.reduceat(z+delta, starts, axis=0))
        roots.append(np.full(len(starts), i, 'i4'))
    return np.vstack(lower), np.vstack(upper), np.concatenate(roots)


def _extra(x, orig, L, U, G):
    # Neighbouring stems and heads against blades, with room for motion.
    n = len(x)
    adj = [[] for i in range(n)]
    for i, j in orig:
        adj[i].append(j)
        adj[j].append(i)
    a = np.arange(n, len(G))
    b = [adj[g] for g in G[n:]]
    a = np.repeat(a, list(map(len, b)))
    b = np.concatenate(b).astype('i4')
    lo = L[:, [0, 1, 6]].copy()
    hi = U[:, [0, 1, 6]].copy()
    rel = np.array(x[G], dtype='f4') - np.array([-748., -91.], 'f4')
    lo[:, 1:] += rel
    hi[:, 1:] += rel
    mask = np.all((lo[a] < hi[b]+.41) & (hi[a] > lo[b]-.41), axis=1)
    return np.vstack((orig, np.column_stack((a[mask], b[mask]))))


def _gapx(x, U, L, E, delta, pair, G):
    a, b = pair.T
    center = (x+delta[:, :2]) @ E[:, :2].T
    scale = 1. + delta[:, 2:]
    lower = center[G] + L*scale[G]
    upper = center[G] + U*scale[G]
    return np.minimum(upper[a]-lower[b], upper[b]-lower[a]).min(1)


def _solver(x, U, L, E, pair, G, active):
    # Choose the least disruptive translation and change in overall size.
    # A damped projection keeps the narrow channels open in dense stands.
    count = len(x)
    delta = np.zeros((count, 3))
    flat = U[:count, 0] < .133
    sig = np.column_stack((np.where(flat, .054, .044), np.where(flat, .054, .044),
                           np.where(flat, .157, .097)))
    w = sig*sig
    w[active:] = 0.
    for epoch in range(147):
        batch = _gapx(x, U, L, E, delta, pair, G)
        bad = np.flatnonzero(batch > -.00199)
        if not len(bad):
            break
        for i in bad[np.argsort(-batch[bad])]:
            g, h = pair[i]
            a, b = G[g], G[h]
            diff = E[:, :2] @ (x[a]+delta[a, :2]-x[b]-delta[b, :2])
            va, vb = 1.+delta[a, 2], 1.+delta[b, 2]
            ex = np.r_[diff+U[g]*va-L[h]*vb, -diff+U[h]*vb-L[g]*va]
            if ex.min() <= -.002:
                continue
            C = np.c_[np.r_[E[:, :2], -E[:, :2]], np.r_[U[g], -L[g]]]
            D = np.c_[-C[:, :2], np.r_[-L[h], U[h]]]
            norm = np.sum(C*C*w[a] + D*D*w[b], axis=1)
            k = np.argmin((ex+.0031)/np.sqrt(norm))
            ratio = (ex[k]+.0033)/norm[k]
            for idx, grad in ((a, C[k]), (b, D[k])):
                delta[idx] -= .501*ratio*w[idx]*grad
                length = np.linalg.norm(delta[idx, :2])
                if length > .163:
                    delta[idx, :2] *= .163/length
                delta[idx, 2] = min(.155, max(-.255, delta[idx, 2]))
    return delta


def _centres(cloud):
    M = np.asarray(cloud.matrix_world)
    return _read(cloud.data.vertices) @ M[:3, :3].T + M[:3, 3]


def _matrix(cloud, i):
    at = cloud.data.attributes
    return cloud.matrix_world @ Matrix.LocRotScale(
        cloud.data.vertices[i].co, Euler(at['rot'].data[i].vector), at['size'].data[i].vector)


def _local(sc, cam, spec):
    # Re-select from actual world locations. The master and shooting window
    # have different vertex indices, names, counts and original point origins.
    kits, clouds = {}, []
    for obj in sc.objects:
        name = obj.get('asset', '')
        if obj.type != 'MESH' or not name.startswith('pad') or not name[3:].isdigit():
            continue
        if obj.get('aqua_lamina') and len(obj.data.polygons):
            kits[name] = obj
        elif obj.get('instance_count') and not obj.hide_render:
            clouds.append(obj)
    nearby = []
    for q in sorted(clouds, key=lambda o: (o['asset'], o.name)):
        p = _centres(q)
        ids = np.flatnonzero((np.linalg.norm(p-ORIGIN, axis=1) < 48.) & (np.abs(p[:, 2]-WATER) < .009))
        for i in ids:
            nearby.append((q, int(i), kits[q['asset']], _matrix(q, int(i))))
    if not nearby:
        return [], {}, 0
    bbox = {}
    for k, o in kits.items():
        pos = _read(o.data.shape_keys.key_blocks[0].data)[_span(o)]
        bbox[k] = Vector((pos.min(0)+pos.max(0))*.5)
    center = np.array([T @ bbox[o['asset']] for q, j, o, T in nearby])
    radius = np.array([float(o['aqua_size'])*1.481*max(T.to_scale()) for q, j, o, T in nearby])
    visible = np.zeros(len(nearby), bool)
    for i in np.linspace(18, 101, 8, dtype=int):
        sc.frame_set(spec['start']+int(i))
        T = np.asarray(cam.matrix_world.inverted_safe())
        p = center @ T[:3, :3].T + T[:3, 3]
        d = -p[:, 2]
        f = cam.data.lens
        visible |= ((d+radius > .018) & (d-radius < 49.) & (np.abs(p[:, 0]) < 18*d/f+radius)
                    & (np.abs(p[:, 1]) < 10.125*d/f+radius))
    if not np.any(visible):
        return [], {}, 0
    xy = np.array([T.translation[:2] for q, j, o, T in nearby])
    d = (xy[:, None, 0]-xy[visible, 0])**2 + (xy[:, None, 1]-xy[visible, 1])**2
    group = [nearby[i] for i in np.flatnonzero(d.min(1) < .87)]
    return group, {o['asset']: o for q, j, o, T in group}, int(visible.sum())


def _returns(group):
    """Turn the two west-facing spent heads away from the return wall.

    Match world metre positions so cropped and master point IDs can
    differ. Two more leaves project into the unsupported joints beneath
    the benches. Leave sufficient room for their wet rims and the stone.
    """
    shifts = {'pad21': (-764.5940, -81.9068, -.187, 0., -55.),
              'pad9': (-764.4271, -83.6570, -.109, 0., -140.),
              'pad10': (-753.5666, -89.3111, 0., -.047, 0.),
              'pad29': (-752.8762, -89.2570, 0., -.065, 0.)}
    for i, (cloud, j, obj, T) in enumerate(group):
        row = shifts.get(obj['asset'])
        if row is None:
            continue
        x, y, dx, dy, degrees = row
        if math.hypot(T.translation.x - x, T.translation.y - y) > .008:
            continue
        cloud.data.vertices[j].co += cloud.matrix_world.inverted_safe().to_3x3() @ Vector((dx, dy, 0.))
        cloud.data.attributes['rot'].data[j].vector.z += math.radians(degrees)
        group[i] = (cloud, j, obj, _matrix(cloud, j))


def _edge(group):
    """Outside the correction mask, keep nearby original plants fixed."""
    selected = {}
    points = np.array([T.translation[:2] for q, j, o, T in group])
    for q, j, o, T in group:
        selected.setdefault((q, o), []).append(j)
    fixed = []
    for (cloud, obj), indices in selected.items():
        xyz = _centres(cloud)
        candidate = np.linalg.norm(xyz - ORIGIN, axis=1) < 49.5
        candidate[indices] = False
        ii = np.flatnonzero(candidate)
        xy = xyz[ii, :2]
        d = (xy[:, None, 0] - points[None, :, 0])**2 + (xy[:, None, 1] - points[None, :, 1])**2
        for i in ii[d.min(1) < 1.27**2]:
            fixed.append((cloud, int(i), obj, _matrix(cloud, int(i))))
    return fixed


def _layout_stands(group, kits, state):
    E = _axes()

    def bounds(stands, poses):
        leaf = {k: _sweep(p[:, _span(kits[k])]) for k, p in poses.items()}
        L, U = _intervals(leaf, stands, E)
        return _stem(kits, (L, U), stands, E, poses)

    fixed = _edge(group)
    active = len(group)
    L, U, G = bounds(group, state)
    if fixed:
        keys = {o['asset'] for q, j, o, T in fixed}
        raw = {key: _base(kits[key]) for key in keys}
        low, high, id2 = bounds(fixed, raw)
        m = len(fixed)

        def combine(a, b):
            return np.concatenate((a[:active], b[:m], a[active:], b[m:]))
        L, U, G = combine(L, low), combine(U, high), combine(G, id2+active)
        del raw
    x, pair = _pairs(group + fixed)
    pair = pair[pair[:, 0] < active]
    n = len(pair)
    pair = _extra(x, pair, L, U, G)
    before = _gapx(x, U, L, E, np.zeros((len(x), 3)), pair, G)
    delta = _solver(x, U, L, E, pair, G, active)[:active]
    all_changes = np.zeros((len(x), 3))
    all_changes[:active] = delta
    after = _gapx(x, U, L, E, all_changes, pair, G)
    distances = np.linalg.norm(delta[:, :2], axis=1)
    print('LOTUSBAY146 leaf and petiole envelope tests', len(pair), 'fixed', len(fixed),
          'before', int((before[:n] > 0).sum()), int((before[n:] > 0).sum()),
          'after', int((after[:n] > 0).sum()), int((after[n:] > 0).sum()),
          'relaxed', int((distances > .0001).sum()), 'peak mm', round(distances.max()*1.e3, 2), flush=True)
    return delta


def _holly(sc):
    # At the end of the backward move just two clipped hollies cross the
    # bottom of the lens. Keep their trunks, ground contacts and parallax.
    count = 0
    for ob in sc.objects:
        if ob.get('asset') != 'shrub' or not ob.get('instance_count'):
            continue
        p = _centres(ob)
        for x, y, scale in [(-762.735, -106.269, .915), (-761.936, -106.251, .889)]:
            for j in np.flatnonzero(np.linalg.norm(p-(x, y, .038), axis=1) < .015):
                ob.data.attributes['size'].data[int(j)].vector.z *= scale
                count += 1
                ob.data.update()
    return count


def _lookup(col, kit, points, moved):
    """A local point attribute lookup shared by all instances of one plant.

    There are no copied faces, no baked pose and no animation handlers.
    Position is a material coordinate. The additional vector is the
    difference from the source resting point, constant across wind keys.
    """
    name = 'K08 · 荷叶静止坐标 · ' + kit['asset']
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', np.ascontiguousarray(points, dtype='f4').ravel())
    if moved:
        _vector(mesh, SHIFT, points - _read(kit.data.shape_keys.key_blocks[0].data))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.hide_render = True
    obj.hide_set(True)
    obj['bay_lookup'] = kit['asset']
    return obj


def _factory(tree):
    def node(name, x, y):
        n = tree.nodes.new('GeometryNode' + name if not name.startswith(('Function', 'NodeGroup')) else name)
        n.location = (x, y)
        return n
    return node, tree.links.new


def _botanical(kit, rest, moved, patches):
    """Evaluate the existing wind keys first, then bend the local stands."""
    tree = bpy.data.node_groups.new('临漪榭 · 秋荷 · ' + kit['asset'], 'GeometryNodeTree')
    tree['bay_prototype'] = kit['asset']
    for mode in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=mode, socket_type='NodeSocketGeometry')
    node, bind = _factory(tree)

    def info(ob, x, y):
        entry = node('ObjectInfo', x, y)
        entry.transform_space = 'ORIGINAL'
        entry.inputs['As Instance'].default_value = False
        entry.inputs['Object'].default_value = ob
        return entry.outputs['Geometry']
    source = info(kit, -645, 623)
    datum = info(rest, -1090, 275)
    idx = node('InputIndex', -1081, 1)

    def sample(field, x, y):
        sample = node('SampleIndex', x, y)
        sample.data_type = 'FLOAT_VECTOR'
        sample.domain = 'POINT'
        bind(datum, sample.inputs['Geometry'])
        bind(idx.outputs[0], sample.inputs['Index'])
        bind(field, sample.inputs['Value'])
        return sample.outputs['Value']

    if moved:
        shift = node('InputNamedAttribute', -854, -61)
        shift.data_type = 'FLOAT_VECTOR'
        shift.inputs['Name'].default_value = SHIFT
        pose = node('SetPosition', -283, 623)
        bind(source, pose.inputs['Geometry'])
        bind(sample(shift.outputs['Attribute'], -595, 128), pose.inputs['Offset'])
        source = pose.outputs['Geometry']
    coord = node('StoreNamedAttribute', -32, 623)
    coord.data_type = 'FLOAT_VECTOR'
    coord.domain = 'POINT'
    coord.inputs['Name'].default_value = REST
    bind(source, coord.inputs['Geometry'])
    field = node('InputPosition', -834, -294)
    bind(sample(field.outputs[0], -284, 127), coord.inputs['Value'])
    source = coord.outputs['Geometry']

    # Select the slot actually on this mesh. D01 can already have a
    # named close-up finish on two meshes in the full campus assembly.
    x = 233
    for mat in kit.data.materials:
        key = mat.name.partition('.')[0]
        if key not in patches:
            continue
        where = node('MaterialSelection', x, 379)
        where.inputs['Material'].default_value = mat
        paint = node('SetMaterial', x + 185, 623)
        paint.inputs['Material'].default_value = patches[key]
        bind(source, paint.inputs['Geometry'])
        bind(where.outputs['Selection'], paint.inputs['Selection'])
        source = paint.outputs['Geometry']
        x += 359
    out = node('NodeGroupOutput', x + 7, 623)
    bind(source, out.inputs[0])
    return tree


def _isolate(cloud, branch, rows):
    """Split the scatter by a POINT attribute without realising the field.

    Preserve the global detail switch and the standard viewport proxy.
    Point order and all non-selected coordinates remain exactly as stored.
    """
    mesh = cloud.data
    active = np.zeros(len(mesh.vertices), dtype=bool)
    to_local = cloud.matrix_world.inverted_safe().to_3x3()
    size = mesh.attributes['size']
    for j, (dx, dy, ds) in rows:
        active[j] = True
        if dx or dy or ds:
            mesh.vertices[j].co += to_local @ Vector((dx, dy, 0.))
            size.data[j].vector *= 1. + ds
    mesh.attributes.new(BAY, 'BOOLEAN', 'POINT').data.foreach_set('value', active)
    mesh.update()
    mod = next(m for m in cloud.modifiers if m.type == 'NODES')
    tree = mod.node_group.copy()
    tree.name = '临漪榭 · 分区 · ' + cloud['asset']
    mod.node_group = tree
    node, bind = _factory(tree)
    orig = next(n for n in tree.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints')
    view = next(n for n in tree.nodes if n.bl_idname == 'GeometryNodeIsViewport')
    old = orig.inputs['Selection']
    select = old.links[0].from_socket if old.is_linked else None
    targets = [edge.to_socket for edge in orig.outputs['Instances'].links]
    mask = node('InputNamedAttribute', -244, 874)
    mask.data_type = 'BOOLEAN'
    mask.inputs['Name'].default_value = BAY
    mask = mask.outputs['Attribute']
    other = node('FunctionNodeBooleanMath', -19, 935)
    other.operation = 'NOT'
    bind(mask, other.inputs[0])

    def use(value, y):
        if select is None:
            return value
        both = node('FunctionNodeBooleanMath', 266, y)
        both.operation = 'AND'
        bind(select, both.inputs[0])
        bind(value, both.inputs[1])
        return both.outputs[0]

    bind(use(other.outputs[0], 942), old)
    alternate = node('InstanceOnPoints', 840, 454)
    bind(use(mask, 701), alternate.inputs['Selection'])
    for port in ('Points', 'Rotation', 'Scale'):
        bind(orig.inputs[port].links[0].from_socket, alternate.inputs[port])
    local = node('Group', 277, -311)
    local.node_tree = branch
    switch = node('Switch', 582, -152)
    switch.input_type = 'GEOMETRY'
    switch.name = 'Linyi viewport proxy'
    bind(view.outputs[0], switch.inputs['Switch'])
    bind(local.outputs[0], switch.inputs['False'])
    bind(orig.inputs['Instance'].links[0].from_socket, switch.inputs['True'])
    bind(switch.outputs['Output'], alternate.inputs['Instance'])
    combine = node('JoinGeometry', 1122, 426)
    bind(orig.outputs['Instances'], combine.inputs[0])
    bind(alternate.outputs['Instances'], combine.inputs[0])
    for port in targets:
        port.node.location = (1369, 401)
        bind(combine.outputs[0], port)


class Leaf(Petiole):
    def autumn(self, part):
        """Hold the pigmentation on the bending sheet and petiole.

        The blades already carry veins, abrasion and brittle hole margins.
        Older, lit upright leaves are much more amber than those lying
        on the water, as in refs/research/aqua_hall/26.jpg.
        """
        m, b = self.math, self.band
        links = self.mat.node_tree.links
        original = list(links)
        rest = self.channel(REST)
        world = self.N('VectorTransform', 0, 0, 'Planting pocket • resting pose')
        world.vector_type = 'POINT'
        world.convert_from = 'OBJECT'
        world.convert_to = 'WORLD'
        self.C(world, 0, rest)
        for edge in original:
            node = edge.from_node
            if node.type == 'TEX_COORD' and edge.from_socket.name == 'Object':
                links.new(rest, edge.to_socket)
            elif (node.type == 'NEW_GEOMETRY' and edge.from_socket.name == 'Position'
                  and edge.to_node.type == 'TEX_NOISE'):
                links.new(world.outputs[0], edge.to_socket)
        z = self.split(rest)[2]
        wet = b(z, .0028, .051, 1., 0.)
        if part in ('live', 'turn', 'dry'):
            dry = part == 'dry'
            upright = b(z, .063, .391)
            age = self.noise(world.outputs[0], .856, 3, 'The sheltered line along the bank', .497)
            silk = self.noise(rest, 17.4, 3, 'Parchment between the flutes', .737)
            fringe = self.channel('Oxidation')
            thin = self.mat.node_tree.nodes['Thin epidermis']
            # Existing transmission already falls over each radial vein.
            # Add a smaller leaf-scale effect and keep the ridges darker.
            base = self.upstream(thin, 0)
            gaps = m('MULTIPLY', b(silk, .24, .68, .393, 1.), b(self.split(fringe)[0], .22, .817, 1., .18))
            gold = m('MULTIPLY', upright, b(age, .238, .673, .108, .986))
            hue = {'live': (1.286, 1.008, .837), 'turn': (1.358, 1.046, .754),
                   'dry': (1.17, .994, .897)}[part]
            self.dye(hue, gold, 'Amber tissue above the low green pads')
            self.dye((.729, .892, .967), wet)
            self.dye(b(silk, .27, .709, .829, 1.134), b(upright, 0., 1., .42, .812))
            if part == 'turn':
                lit = m('MULTIPLY', gold, gaps)
                self.cm = self.mix(self.cm, 'e0b446', m('MULTIPLY', lit, .226))
            trans = m('MULTIPLY_ADD', gaps, .322 if dry else .263, 1.)
            trans = m('MULTIPLY', trans, b(wet, .01, .926, 1., .674))
            self.C(thin, 0, m('MINIMUM', m('MULTIPLY', base, trans), .438 if dry else .741))
            light = self.mat.node_tree.nodes['Leaf transmission']
            ochre = (1.48, 1.238, .964) if dry else (1.759, 1.492, .879)
            self.C(light, 0, self.mix(self.upstream(light, 0), self.mult(self.cm, ochre), .68))
            self.r = self.mix(self.r, b(silk, .309, .692, .213, .397), m('MULTIPLY', wet, .652))
            self.C(self.bs, 'Coat Weight', b(wet, 0., 1., .049 if dry else .139, .376))
            self.C(self.bs, 'Coat Roughness', b(wet, 0., 1., .419, .146))
        elif part == 'rib':
            self.dye((.948, .912, .867))
            self.dye((.816, .906, .923), wet)
        else:
            p = self.vec('MULTIPLY', rest, (133., 161., 7.1))
            fibre = self.noise(p, 1., 2.5, 'Fluted sun-dried petioles', .32)
            self.dye(b(fibre, .279, .726, .717, 1.267))
            self.dye((.529, .646, .674), wet)
            self.r = self.mix(self.r, .193, m('MULTIPLY', wet, .712))
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        _layout(self.mat.node_tree)


def _finishes(kits):
    result = {}
    for obj in kits.values():
        for slot in obj.data.materials:
            key = slot.name.partition('.')[0]
            part = key.rpartition('_')[-1]
            if key in result or part not in ('live', 'turn', 'dry', 'petal', 'rib'):
                continue
            src = bpy.data.materials.get(key) or slot
            if not src.node_tree or not any(n.type == 'BSDF_PRINCIPLED' for n in src.node_tree.nodes):
                continue
            mat = src.copy()
            mat.name = key + '.Linyi146'
            Leaf(mat, 'K08', Matrix.Identity(4)).autumn(part)
            result[key] = mat
    return result


class Stone(Surface):
    def edge(self):
        """Water-darkened vertical returns under the raised terrace."""
        b, m = self.band, self.math
        z = self.split(self.p)[2]
        normal = self.p.node.outputs['True Normal']
        side = b(m('ABSOLUTE', self.split(normal)[2]), .096, .356, 1., 0.)
        edge = m('MULTIPLY', side, b(z, .136, .256, 1., 0.))
        rise = self.noise(self.p, 4.82, 3.1, 'Capillary front above the pool', .68)
        flow = self.noise(self.vec('MULTIPLY', self.p, (14.7, 14.7, 1.8)),
                          1., 3.1, 'Rain over the dressed edge', .338)
        salts = self.noise(self.p, 32.84, 2.7, 'Pores and pale lime inclusions', .233)
        high = m('MULTIPLY_ADD', rise, -.128, m('MULTIPLY_ADD', flow, -.113, z))
        damp = m('MULTIPLY', edge, b(high, WATER-.095, WATER+.211, 1., 0.))
        wet = m('MULTIPLY', edge, b(z, WATER+.008, WATER+.061, 1., 0.))
        self.dye((.491, .523, .476), damp)
        self.dye((.682, .696, .612), m('MULTIPLY', edge, b(flow, .483, .723)))
        self.dye(b(salts, .273, .716, .684, 1.186), edge)
        growth = m('MULTIPLY', damp, b(rise, .327, .682, 0., .389))
        self.cm = self.mix(self.cm, '464629', m('MULTIPLY', growth, b(salts, .238, .66)))
        self.r = self.mix(self.r, b(flow, .233, .716, .189, .298), wet)
        self.bump(m('MULTIPLY', edge, salts), .267, .0045, 'Spalled stone below the bench')
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        self.C(self.bs, 'Normal', self.nor)
        _layout(self.mat.node_tree)


def _stone(sc):
    applied = {}
    for name in (TERRACE, PAVILION):
        obj = sc.objects[name]
        for i, slot in enumerate(list(obj.data.materials)):
            if slot.name not in ('granite', 'limestone', 'joint', 'concrete'):
                continue
            if not any(n.type == 'BSDF_PRINCIPLED' for n in slot.node_tree.nodes):
                continue
            if slot not in applied:
                new = slot.copy()
                new.name = slot.name + '.Linyi146'
                Stone(new, 'K08', Matrix.Identity(4)).edge()
                applied[slot] = new
            obj.data.materials[i] = applied[slot]
    return len(applied)



# All small elements use a local coordinate frame to keep sub-millimetre
# water films well above floating-point noise in the large campus model.
BASE = Vector((-749., -91., 0.))
UP = Vector((0., 0., 1.))


def _link(col, detail, name, stone=False):
    if not detail.f:
        return None
    label = 'K08 · ' + name
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(detail.v, [], detail.f)
    for material in detail.materials:
        mesh.materials.append(bpy.data.materials[material])
    mesh.polygons.foreach_set('material_index', np.asarray(detail.p, dtype='i4'))
    mesh.polygons.foreach_set('use_smooth', np.asarray(detail.sm, dtype=bool))
    mesh.update()
    if stone:
        # The campus granite also has a scan in Metric UV coordinates.
        loops = _read(mesh.loops, 'vertex_index', 1, 'i4')
        normal = _read(mesh.polygons, 'normal')
        u = np.column_stack((-normal[:, 1], normal[:, 0], np.zeros(len(normal))))
        u[np.abs(normal[:, 2]) > .9995] = (1., 0., 0.)
        u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1.e-9)
        count = _read(mesh.polygons, 'loop_total', 1, 'i4')
        basis = np.repeat(np.stack((u, np.cross(normal, u)), axis=1), count, axis=0)
        uv = np.einsum('ijk,ik->ij', basis, _read(mesh.vertices)[loops])
        mesh.uv_layers.new(name='Metric UV').uv.foreach_set('vector', np.ascontiguousarray(uv, 'f4').ravel())
    ob = bpy.data.objects.new(label, mesh)
    col.objects.link(ob)
    ob.location = BASE
    ob['bay_detail'] = name
    return ob


def _quay(sc, col):
    """The 17 existing narrow joints under the concrete brow extended
    36 cm down in open air. Fit a dressed course between their real ends.
    Step back to the shoreline geometry below it, then follow the side
    returns under the pavilion. Do not cover the promenade or seat tops.
    See the interrupted low coping and two tones in aqua_hall/24.jpg.
    """
    from film_river_bank146 import Geometry, WET, _stitch, _fallen
    from random import Random
    rng = Random(295477)
    U = rng.uniform
    wall, line, litter = Geometry(), Geometry(), Geometry()
    owner = sc.objects[TERRACE]
    stone = next(m.name for m in owner.data.materials if m.name.startswith('granite.Linyi146'))
    joints = []
    for face in owner.data.polygons:
        if len(face.vertices) != 4 or face.normal.y > -.999:
            continue
        pts = [owner.data.vertices[i].co for i in face.vertices]
        if (abs(min(p.z for p in pts) + .4485) > .0004 or
            abs(max(p.z for p in pts) - .0805) > .0004 or
            abs(max(p.x for p in pts) - min(p.x for p in pts) - .013) > .0005):
            continue
        point = (owner.matrix_world @ (sum(pts, Vector()) / 4)) - BASE
        point.z = 0.
        joints.append(point)
    joints.sort(key=lambda p: p.x)
    if len(joints) != 17:
        raise ValueError('Unexpected cladding below the Linyi bench terrace')

    def block(a, b, low, high, backing, lip, gap):
        run = (b - a).normalized()
        out = run.cross(UP)
        x0, x1 = gap, (b - a).length - gap
        z0, z1 = low + U(.0003, .0028), high - U(.0003, .0026)
        radius = U(.0043, .0093)
        chips = [U(.006, .027) for _ in range(8)]

        def ring(inset, y):
            left, right = x0 + inset, x1 - inset
            bottom, top = z0 + inset, z1 - inset
            outline = [(left, bottom + chips[0]), (left, top - chips[1]),
                       (left + chips[2], top), (right - chips[3], top),
                       (right, top - chips[4]), (right, bottom + chips[5]),
                       (right - chips[6], bottom), (left + chips[7], bottom)]
            return [a + run*x + out*y + UP*z for x, z in outline]
        _stitch(wall, (ring(0., backing), ring(0., lip-radius), ring(radius, lip)), stone)
        if not low < WATER < high:
            return
        # The film returns into the water with no vertical face. Only
        # the wetted blocks have a capillary rise, never the upper ones.
        count = max(6, round((x1 - x0) * 41))
        prev = None
        for j in range(count + 1):
            t = x0 + radius + .001 + (x1 - x0 - 2.*radius - .002) * j/count
            p = a + run*t + out*lip + UP*WATER
            height = .793 + .174*math.sin(33.*p.x - 18.*p.y) + .131*math.sin(t*41.2)
            row = line.pts(p + out*w + UP*(h*height) for w, h in
                           ((-.003, .00286), (.0007, .00174), (.00441, .00049), (.0121, -.0005)))
            if prev is not None:
                for i in range(3):
                    line.face((prev+i, prev+i+1, row+i+1, row+i), WET, True)
            prev = row
        # A few narrow, curled willow leaves are trapped against the
        # stone toe where there is shelter, especially at the returns.
        if rng.random() > .387 or (b-a).length < .32:
            return
        t = U(.084, max(.086, x1-.269))
        for j in range(rng.randint(2, 4)):
            if t > x1-.078:
                break
            origin = a + run*t + out*(lip + U(.044, .072)) + UP*WATER
            yaw = math.atan2(run.y, run.x) + rng.choice((0., math.pi)) + U(-.51, .51)
            _fallen(litter, origin, yaw, U(.041, .066), rng, fan=False, wet=True)
            t += U(.078, .123)

    for left, right in zip(joints, joints[1:]):
        block(left, right, -.4475, -.0847, -.168, U(.0042, .0109), .00635)
    # World-space wall returns in the shoreline polygon are common to
    # the two assemblies even though its polygon indices are different.
    segments = (
        ((-764.16, -89.14), (-746.10, -88.94), (-.824, -.451)),
        ((-746.10, -88.94), (-746.10, -86.4), (-.825, -.547, -.239, .045)),
        ((-746.10, -86.4), (-737.40, -86.3), (-.825, -.547, -.239, .045)),
        ((-737.40, -86.3), (-737.40, -88.84), (-.825, -.547, -.239, .045)),
        ((-737.40, -88.84), (-730.79, -88.7654), (-.825, -.547, -.239, .045)))
    for start, end, levels in segments:
        a = Vector((*start, 0.)) - BASE
        b = Vector((*end, 0.)) - BASE
        length = (b-a).length
        for low, high in zip(levels, levels[1:]):
            count = max(2, round(length/U(.889, 1.129)))
            weights = np.asarray([U(.676, 1.311) for j in range(count)])
            breaks = np.r_[0., weights.cumsum()/weights.sum()]
            # Break the run at the real internal wall corners.
            span = [a.lerp(b, .03/length + t*(1.-.06/length)) for t in breaks]
            for left, right in zip(span, span[1:]):
                block(left, right, low, high, -.006, U(.009, .022), .0048)
    _link(col, wall, '临水条石', True)
    _link(col, line, '池水贴岸')
    _link(col, litter, '石脚柳叶')
    return wall.count, litter.count, len(line.f)


def _rims(col, group, kits, shapes):
    """Curved fragments of meniscus on actual submerged perimeter edges.

    Keep the moving horizontal trace of each wind key. A cut-out or a
    lobe that the wind can lift clear of the water has no film attached.
    """
    from film_river_bank146 import Geometry, WET
    count = 0
    for name in sorted(FLAT & kits.keys()):
        kit = kits[name]
        n = kit['aqua_lamina'][1]
        sl = _span(kit)
        ids = np.arange(sl.stop-n, sl.stop, dtype='i4')
        states = shapes[name][:, ids]
        low = states[0, :, 2] + np.abs(states[1:, :, 2]-states[:1, :, 2]).sum(0) < .00011
        edges = _read(kit.data.edges, 'vertices', 2, 'i4')
        rim = edges[(edges.min(1) >= ids[0]) & (edges.max(1) <= ids[-1])] - ids[0]
        side = np.zeros(n, dtype=bool)
        side[rim[(rim[:, 1]-rim[:, 0]) % n == 1, 0]] = True
        side[rim[(rim[:, 0]-rim[:, 1]) % n == 1, 1]] = True
        side &= low & np.roll(low, -1)
        if not np.any(side):
            continue
        # Consecutive samples share one row of the water film.
        used = np.flatnonzero(side | np.roll(side, 1))
        order = np.full(n, -1, 'i4')
        order[used] = np.arange(len(used))
        p = states[0, used, :2].astype('f8')
        out = p - shapes[name][0, sl.start, :2]
        out /= np.maximum(np.linalg.norm(out, axis=1)[:, None], .0001)
        q = np.zeros((len(used), 4, 3))
        q[:, :, :2] = p[:, None, :] + out[:, None, :]*np.array([-.0013, .00138, .0049, .0097])[None, :, None]
        damp = np.where(side[used] & side[(used-1) % n], 1., .19)
        q[:, :, 2] = np.outer(damp, [-.0004, .00133, .00051, -.00052])
        deformation = np.zeros((2, len(used), 4, 3))
        deformation[:, :, :, :2] = states[1:, used, None, :2] - states[0, used, None, :2]
        film = Geometry()
        keys = [[], []]
        for ob, index, obj, _ in group:
            if obj != kit:
                continue
            T = _matrix(ob, index)
            A = np.asarray(T.to_3x3()).T
            pts = q.reshape(-1, 3) @ A + np.array(T.translation - BASE)
            first = film.pts(pts)
            for r in range(2):
                keys[r].append(deformation[r].reshape(-1, 3) @ A)
            for i in np.flatnonzero(side):
                a, b = order[i]*4, order[(i+1) % n]*4
                for j in range(3):
                    corners = [a+j, a+j+1, b+j+1, b+j]
                    cross = (pts[corners[1], 0]-pts[corners[0], 0]) * (pts[corners[3], 1]-pts[corners[0], 1])
                    cross -= (pts[corners[1], 1]-pts[corners[0], 1]) * (pts[corners[3], 0]-pts[corners[0], 0])
                    if abs(cross) < 1.e-8:
                        continue
                    if cross < 0.:
                        corners.reverse()
                    film.face(tuple(first+int(v) for v in corners), WET, True)
        ob = _link(col, film, '浮荷润边 · ' + name)
        if not ob:
            continue
        count += len(film.f)
        ob.shape_key_add(name='Rest', from_mix=False)
        pos = np.asarray(film.v)
        original = kit.data.shape_keys
        for k, vectors in zip(original.key_blocks[1:], keys):
            target = ob.shape_key_add(name=k.name, from_mix=False)
            target.slider_min, target.slider_max = k.slider_min, k.slider_max
            target.data.foreach_set('co', np.ascontiguousarray(pos + np.vstack(vectors), 'f4').ravel())
            driver = target.driver_add('value').driver
            driver.type = 'AVERAGE'
            var = driver.variables.new()
            var.type = 'SINGLE_PROP'
            var.targets[0].id_type = 'KEY'
            var.targets[0].id = original
            var.targets[0].data_path = k.path_from_id('value')
        ob['film_parent'] = name
    return count


def add(sc, cam, spec):
    if spec['key'] != 'K08' or sc.get('lotusbay146'):
        return
    initial, sub = sc.frame_current, sc.frame_subframe
    try:
        group, kits, seen = _local(sc, cam, spec)
        if not group:
            raise ValueError('No lotus points within the photographed Linyi inlet')
        state = {k: _base(o) for k, o in kits.items()}
        _returns(group)
        for k, points in state.items():
            _tune(kits[k], points)
        delta = _layout_stands(group, kits, state)
        col = bpy.data.collections.new('K08 · 临漪榭 · 荷形点位')
        sc.collection.children.link(col)
        patches = _finishes(kits)
        branches = {}
        for k, kit in kits.items():
            moved = k in FLAT or int(k[3:]) in SPIN or int(k[3:]) in PODS
            rest = _lookup(col, kit, state[k][0], moved)
            branches[k] = _botanical(kit, rest, moved, patches)
        rows = {}
        for entry, correction in zip(group, delta):
            q, j, o, T = entry
            rows.setdefault(q, []).append((j, correction))
        for q, selected in rows.items():
            _isolate(q, branches[q['asset']], selected)
        holly = _holly(sc)
        stone = _stone(sc)
        details = bpy.data.collections.new('K08 · 临漪榭 · 滨水细部')
        sc.collection.children.link(details)
        quay = _quay(sc, details)
        film = _rims(details, group, kits, state)
        print('LOTUSBAY146 masonry, leaves, contact faces', quay, 'moving film', film, flush=True)
        sc['lotusbay146'] = True
        print('LOTUSBAY146', seen, 'visible,', len(group), 'with neighbours,', len(branches),
              'regional branches,', len(patches), 'plant finishes,', stone,
              'stone finishes,', holly, 'holly trims', flush=True)
    finally:
        sc.frame_set(initial, subframe=sub)
