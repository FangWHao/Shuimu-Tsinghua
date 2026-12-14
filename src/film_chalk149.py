"""Remove the second set of chalk under the tray in Teaching Six, 6A103.

Call after film_class_in9 (shot) or unify_rooms149 (filmstock master).
The nine sticks on the board are part of the shared learnboard0 model.
Only the ten loose duplicates are in this room's floor mesh. Their fixed
height in schoolkit.details did not follow the 1.168 scale of this board.
"""
from collections import Counter

import bmesh
from mathutils import Matrix


_FLOOR = '第六教学楼A区 | F1 | 教室、研讨及楼梯厅'
_ANCHOR = Matrix.Translation((147.16,17.8279,.68)) @ Matrix.Rotation(3.16895,4,'Z')
_DUPLICATES = Counter(chalk=4,chalkdust=4,pollen=2)


def add(sc,cam,spec):
    if spec.get('key')!='I07':
        return
    obj = sc.objects[_FLOOR]
    mesh = obj.data
    if mesh.get('chalk149')==10:
        return {'removed':0,'already_clean':True}

    # Use the placement of the A103 board before scaling. The loose sticks
    # were drawn in metres, independent of the board's local scale.
    to_wall = _ANCHOR.inverted() @ obj.matrix_world
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        nearby = set()
        for v in bm.verts:
            x,y,z = to_wall @ v.co
            if abs(x)<2.01 and abs(y+.317)<.042 and abs(z-1.063)<.0082:
                nearby.add(v)

        # Verify complete capped, seven-sided cylinders. Never cut a stripe
        # from plaster, the projection surface, lettering or neighbouring kit.
        selected = set()
        found = Counter()
        for seed in nearby:
            if seed in selected or not seed.link_faces:
                continue
            colour = mesh.materials[seed.link_faces[0].material_index].name
            if colour not in _DUPLICATES:
                continue
            part,stack = {seed},[seed]
            while stack:
                for edge in stack.pop().link_edges:
                    for p in edge.verts:
                        if p not in part:
                            part.add(p)
                            stack.append(p)
            faces = {f for p in part for f in p.link_faces}
            if (not part<=nearby or len(part)!=14 or
                    sorted(len(f.verts) for f in faces)!=[4]*7+[7,7] or
                    any(mesh.materials[f.material_index].name!=colour for f in faces)):
                raise RuntimeError('I07: unexpected geometry near the chalk tray')
            selected.update(part)
            found[colour] += 1

        if found!=_DUPLICATES:
            raise RuntimeError(f'I07: expected the 6A103 duplicate set, found {found}')
        bmesh.ops.delete(bm,geom=list(selected),context='VERTS')
        if (len(bm.verts)!=len(mesh.vertices)-140 or len(bm.edges)!=len(mesh.edges)-210
                or len(bm.faces)!=len(mesh.polygons)-90):
            raise RuntimeError('I07: non-chalk geometry affected')
        if mesh.users>1:
            obj.data = mesh = mesh.copy()
        bm.to_mesh(mesh)
        mesh.update()
        mesh['chalk149'] = 10
        sc['chalk149'] = 10
    finally:
        bm.free()
    print('CHALK149 6A103 · removed 10 loose duplicates, original board intact',flush=True)
    return {'removed':10,'vertices':140,'faces':90}
