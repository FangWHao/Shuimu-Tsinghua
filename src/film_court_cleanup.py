"""Keep the old meadow's seed heads from growing through the Gongzi paths.

Only the working copy of K06 is touched. The new lawn was already planted
against the court surface. This pass addresses the older, broad tufts below
the two raised walks and preserves individual shoots at the kerbs.
"""
import time

import bpy
import bmesh
import numpy as np
from mathutils import Euler


def _array(data,field='co',n=3,dtype=np.float32):
    a=np.empty(len(data)*n,dtype=dtype)
    data.foreach_get(field,a)
    return a.reshape(-1,n)


def _paths(scene):
    """Actual upper brick faces in world coordinates, including both bends."""
    paths=[]
    for ob in scene.objects:
        if ob.type!='MESH' or not ob.name.startswith('庭院 | 甬道'):
            continue
        mesh=ob.data
        bricks={i for i,m in enumerate(mesh.materials) if m and m.name.partition('.')[0]=='court'}
        matrix=np.asarray(ob.matrix_world)
        xyz=_array(mesh.vertices)@matrix[:3,:3].T+matrix[:3,3]
        for tri in mesh.loop_triangles:
            if tri.material_index not in bricks:
                continue
            p=xyz[list(tri.vertices)]
            # The object also contains the separate south court up to
            # northing 40.4 m. The front hall walks start at 46.17 m.
            if p[:,1].min()>45. and np.ptp(p[:,2])<.001 and p[0,2]>.10:
                paths.append(p)
    if not paths:
        raise ValueError('Missing brick path tops in Gongzi Hall court')
    return np.asarray(paths)


def _inside(xyz,paths,tips=False):
    """Triangle footprint test. A tip must also reach the top of the brick."""
    inside=np.zeros(len(xyz),dtype=bool)
    x,y,z=xyz.T
    for a,b,c in paths:
        u,v=b-a,c-a
        den=u[0]*v[1]-u[1]*v[0]
        if abs(den)<1.e-9:
            continue
        dx,dy=x-a[0],y-a[1]
        s=(v[1]*dx-v[0]*dy)/den
        t=(u[0]*dy-u[1]*dx)/den
        hit=(s>=0.)&(t>=0.)&(s+t<=1.)
        if tips:
            hit&=z>=a[2]-.001
        inside|=hit
    return inside


def _sprays(master):
    """Each ribbon starts with two below-grade vertices. A tall stalk and
    its five disconnected, golden ears must be handled as a single shoot."""
    mesh=master.data
    xyz=_array(mesh.vertices)
    root=xyz[:,2]<-.01
    start=np.flatnonzero(root&~np.roll(root,1))
    lengths=np.diff(np.r_[start,len(xyz)])
    if not len(start) or start[0]!=0 or not np.isin(lengths,[3,5,23]).all():
        raise ValueError('Unexpected original meadow topology in '+master.name)
    forms=[xyz]
    if mesh.shape_keys:
        keys=mesh.shape_keys.key_blocks
        dx,dy=(_array(key.data)-xyz for key in list(keys)[1:])
        forms.extend(xyz+s*dx+t*dy for s,t in ((1,1),(-1,1),(1,-1),(-1,-1)))
    return start,lengths,forms


def _trimmed(source,remove):
    """Trim a private mesh. Preserve UV layers, original indices of the
    materials and both animated grass shape keys for all remaining blades."""
    mesh=source.copy()
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.flatnonzero(remove)],
                         context='VERTS')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    if source.shape_keys:
        assert mesh.shape_keys and len(mesh.shape_keys.key_blocks)==len(source.shape_keys.key_blocks)
        assert mesh.shape_keys.animation_data.action==source.shape_keys.animation_data.action
        for key,original in zip(mesh.shape_keys.key_blocks,source.shape_keys.key_blocks):
            assert np.allclose(_array(key.data),_array(original.data)[~remove],atol=2.e-6)
    return mesh


def _kerb_tips(scene,paths):
    """Keep the court layer's rooted edge blades. A few long, curved ones
    can cross a vertical brick side and reappear just above the walk.
    Ease their lean only, using the same factor on the two wind keys."""
    ob=scene.objects.get('工字厅 · 阶前秋草')
    if ob is None:
        return 0
    mesh=ob.data
    xyz=_array(mesh.vertices).reshape(-1,8,3)
    high=np.flatnonzero(xyz[:,:,2].max(1)>=paths[:,:,2].min()-.001)
    if not len(high):
        return 0
    keys=mesh.shape_keys.key_blocks
    rest=xyz[high]
    dx,dy=(_array(key.data).reshape(-1,8,3)[high]-rest for key in list(keys)[1:])
    forms=np.stack([rest+s*dx+t*dy for s,t in ((0,0),(1,1),(-1,1),(1,-1),(-1,-1))],1)
    def over(v):
        return _inside(v.reshape(-1,3),paths,True).reshape(len(v),-1).any(1)
    active=over(forms)
    if not active.any():
        return 0
    ids=high[active]
    tips=forms[active]
    root=tips[:,0,:2].mean(1)
    low,upper=np.zeros(len(ids)),np.ones(len(ids))
    for _ in range(9):
        f=(low+upper)*.5
        hits=over(root[:,None,None,:]+(tips-root[:,None,None,:])*
                  np.column_stack((f,f,np.ones(len(ids))))[:,None,None,:])
        upper[hits]=f[hits]
        low[~hits]=f[~hits]
    for k,anchor,factor in zip(ids,root,low*.96):
        for data in [mesh.vertices]+[key.data for key in keys]:
            for j in range(2,8):
                co=data[8*int(k)+j].co
                co.x=anchor[0]+(co.x-anchor[0])*factor
                co.y=anchor[1]+(co.y-anchor[1])*factor
    mesh.update()
    return len(ids)


def add(sc,cam,spec):
    if spec['key']!='K06':
        return {}
    t0=time.monotonic()
    paths=_paths(sc)
    masters={ob['asset']:ob for ob in sc.objects
             if 'asset' in ob and 'instance_count' not in ob}
    stats=dict(paths=len(paths),whole=0,partial=0,removed=0,heads=0,retained=0)
    lo,hi=paths.min((0,1)),paths.max((0,1))
    for ob in list(sc.objects):
        key=ob.get('asset','')
        if ('instance_count' not in ob or ob.hide_render or
                not key.startswith(('lawn_rough','lawn_gold'))):
            continue
        master=masters[key]
        m=ob.data
        p=_array(m.vertices)
        r=_array(m.attributes['rot'].data,'vector')
        scale=_array(m.attributes['size'].data,'vector')
        reach=scale.max(1)[:,None]*.96
        candidates=np.flatnonzero(((p[:,:2]+reach)>lo[:2]).all(1)&
                                  ((p[:,:2]-reach)<hi[:2]).all(1))
        if not len(candidates):
            continue
        start,lengths,forms=_sprays(master)
        roots=(forms[0][start]+forms[0][start+1])*.5
        replace=np.zeros(len(p),dtype=bool)
        for i in candidates:
            orient=Euler(tuple(r[i]))
            transform=scale[i,:,None]*np.asarray(orient.to_matrix()).T
            cut=_inside(roots@transform+p[i],paths)
            # Include a swaying tip that could emerge through the edge
            # of a brick even if its root is in the bed beside it.
            for xyz in forms:
                if cut.all():
                    break
                hit=_inside(xyz@transform+p[i],paths,True)
                cut|=np.logical_or.reduceat(hit,start)
            if not cut.any():
                continue
            replace[i]=True
            stats['removed']+=int(cut.sum())
            stats['heads']+=int((cut&(lengths==23)).sum())
            if cut.all():
                stats['whole']+=1
                continue
            stats['partial']+=1
            stats['retained']+=int((~cut).sum())
            data=_trimmed(master.data,np.repeat(cut,lengths))
            piece=bpy.data.objects.new('工字厅 · 甬道边草',data)
            ob.users_collection[0].objects.link(piece)
            piece.location=p[i]
            piece.rotation_euler=orient
            piece.scale=scale[i]
            piece.matrix_world=ob.matrix_world@piece.matrix_basis
        if replace.any():
            ob.data=_trimmed(m,replace)
            ob['instance_count']=len(ob.data.vertices)
    stats['eased']=_kerb_tips(sc,paths)
    stats['seconds']=round(time.monotonic()-t0,3)
    print('COURT-CLEAN',stats,flush=True)
    return stats
