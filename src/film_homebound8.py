"""Five small, sunlit birds below the last camera. Metric motion, native shape keys and shutter."""
import bpy,random
import numpy as np
from math import pi,sin,cos,atan2,sqrt,radians
from mathutils import Vector
from motion import plot,curves
from leaf_space import Frusta

def feathers(phase,gain,variant):
    # Local axes: +x to starboard, +y toward the beak, +z dorsal.
    V=[];F=[];M=[]
    def face(f,m):F.append(f);M.append(m)
    def ring(y,rx,rz,z,mat,last=None):
        first=len(V);n=12
        for j in range(n):
            a=j*pi/6
            V.append((rx*cos(a),y,z+rz*sin(a)))
        if last!=None:
            for i in range(n):
                j=(i+1)%n
                face((last+i,first+i,first+j,last+j),mat if i<6 else 0)
        else:face(tuple(range(first,first+n)),mat)
        return first
    last=None
    for y,r,z,h,m in [(-.111,.009,.006,.012,4),(-.07,.033,.003,.034,4),
                       (-.034,.0415,.004,.042,1),(.018,.043,.006,.047,1),
                       (.051,.04,.011,.042,1),(.076,.031,.024,.037,2),
                       (.096,.027,.037,.029,2),(.12,.0235,.042,.024,2),
                       (.134,.014,.043,.013,1),(.154,.001,.039,.001,4)]:
        last=ring(y,r,h,z,m,last)
    face(tuple(range(last+11,last-1,-1)),4)
    for j in range(11):
        a=(j-5)/5
        u=len(V)
        for t in (0.,.78,1.):
            for s in (-1.,1.):V.append((a*(.015+.026*t)+s*.0048,-.073-.102*t+.009*a*a,.009-.024*t+.007*a*a+.0004*j))
        face((u,u+2,u+3,u+1),1);face((u+2,u+4,u+5,u+3),4)
    # A folding elbow on recovery, forearm driving, wrist trailing.
    up=max(0.,cos(phase));down=max(0.,-cos(phase))
    roll=(.129+.862*sin(phase))*gain+.106*(1-gain)
    wrist=roll-(.459*up+.136*down)*gain
    tip=wrist-.179*cos(phase-.55)*gain
    shorten=1-.237*up*gain
    yy=-.074*up*gain
    def strip(s,i,y,offset=0.):
        # Distance measured from the wing root. Width follows successive feather ranks;
        # individual tips sweep aft and flex under air load.
        x0=min(i,.103);x1=max(0.,min(.089,i-.103));x2=max(0.,i-.192)
        q=min(i/.286,1.)
        x=.029+x0*cos(roll)+shorten*(x1*cos(wrist)+x2*cos(tip))
        z=.019+x0*sin(roll)+x1*sin(wrist)+x2*sin(tip)
        y+=yy*(q**1.37)
        z+=.012*sin(pi*q)+offset+.234*y*sin(phase-1.261)*gain
        return x*s,y,z
    for s in (-1,1):
        # Cambered, overlapping coverts, dark bars on a blue-grey wing.
        sections=[(.0,.049,-.077),(.044,.064,-.091),(.098,.078,-.08),(.142,.072,-.056),
               (.182,.065,-.034),(.212,.046,-.021),(.253,.024,-.004)]
        last=None
        for i,y0,y1 in sections:
            first=len(V)
            for j,t in enumerate((0.,.27,.49,.55,.689,.76,1.)):
                V.append(strip(s,i,y0*(1-t)+y1*t,.0068*sin(t*pi)))
                if last!=None and j:
                    pts=(last+j-1,first+j-1,first+j,last+j)
                    face(pts[::-1] if s>0 else pts,4 if j in (3,5) and i<.182 else 3 if variant else 1)
            last=first
        for j in range(15):
            t=j/14;i=.036+t*.177
            rem=.074+.034*sin(pi*t)
            end=i+.013+.1*t
            y=.013+t*.018
            first=len(V)
            for q in (0.,.72,.951,1.):
                for side in (-1,1):
                    u=i+(end-i)*q+side*.013*(1.-.691*q**8)
                    V.append(strip(s,u,y-q*rem-.019*(1.-t)+.015*(t**4),-.0023+.000134*j))
            for a in range(first,first+6,2):
                pts=(a,a+2,a+3,a+1)
                face(pts if s>0 else pts[::-1],4 if j>8 or a>first else 1)
    return V,F,M

def formation(sc,cam,spec):
    mats=[]
    for i,c in enumerate(((.15,.151,.156),(.349,.368,.397),(.066,.096,.096),(.577,.579,.587),(.063,.067,.073))):
        m=bpy.data.materials.new('归翼 • 羽色 '+str(i));m.use_nodes=True
        b=m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value=(*c,1.);b.inputs['Roughness'].default_value=.698
        b.inputs['Sheen Weight'].default_value=.212
        mats.append(m)
    a,n=spec['start'],spec['count'];rng=random.Random(43027)
    shots=Frusta(sc,cam,a,n)
    # The flock heads SSE in a loose group, crossing below the title and above its attribution.
    axis=Vector((6.81,-13.47,0)).normalized();right=Vector((axis.y,-axis.x,0))
    positions=[];traces=[];minheight=[]
    collection=bpy.data.collections.new('日暮 • 归翼')
    sc.collection.children.link(collection)
    for j,(along,across,up) in enumerate(((.32,0.,0.),(-1.75,3.32,.82),(-4.4,4.06,.14),(-3.71,-2.01,-.96),(-7.72,-2.96,-.32))):
        offset=along*axis+across*right+Vector((0,0,up))
        x0=Vector((-47.44,423.74,230.64))+offset
        angle=rng.random()*6.28;gi=rng.uniform(-.19,.211);v=15.09+rng.uniform(-.14,.13)
        speed=rng.uniform(5.67,6.31);phase=rng.uniform(.1,6.28)
        def pose(t):
            yaw=.139*sin(.816*t-.497)+.024*sin(1.731*t+angle)
            side=.139*(cos(-.497)-cos(.816*t-.497))/.816+.024*(cos(angle)-cos(1.731*t+angle))/1.731
            d=x0+axis*(v*t*.994)+right*(v*side)+Vector((0,0,-.286*t+.211*sin(1.36*t+angle)))
            bank=atan2(v*(.1134*cos(.816*t-.497)+.04154*cos(1.731*t+angle)),9.81)
            ang=(.026+.018*cos(1.36*t+angle),bank,atan2(-axis.x,axis.y)-yaw)
            return tuple(d)+ang
        def wing(t):
            w=phase+2*pi*speed*t+.308*sin(2.42*t+angle)
            # Small stretches of coasting between asynchronous beats.
            gain=1.-.963*max(0.,min(1.,(cos(2.205*(t-1.457-gi))-.18)*2.19))
            return w,gain
        frames=np.arange(a-1,a+n+1)
        time=(frames-a-12)/24.
        path=np.array([pose(t)for t in time])
        xyz=path[1:-1,:3];positions.append(xyz);minheight.append(min(xyz[:,2]))
        uv,depth=shots.project(xyz)
        film=uv[12:]
        seen=(film.min(axis=1)>0)&(film.max(axis=1)<1)
        title=(film[:,0]>.353)&(film[:,0]<.647)&(film[:,1]>.343)&(film[:,1]<.658)&(np.arange(len(film))>=72)
        dome,dp=shots.project(np.array([(-318.56,160.17,21.3)]*n))
        distance=np.linalg.norm((uv-dome)*[1920,1080],axis=1)
        assert min(distance)>73 and not title.any() and film[seen,1].min()>.103,(distance.min(),title.sum(),film.min(0))
        traces.append(uv)
        print('DUSK8',j,int(seen.sum()),'visible',film[seen].min(0).round(3),film[seen].max(0).round(3),'title',int(title.sum()),'nearest m',round(float(min(depth)),1),flush=True)
        mesh=bpy.data.meshes.new('城市鸽 • '+str(j))
        V,F,M=feathers(.0,0.,j in (1,3))
        mesh.from_pydata(V,[],F)
        for m in mats:mesh.materials.append(m)
        for p,jj in zip(mesh.polygons,M):p.material_index=jj;p.use_smooth=True
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh);collection.objects.link(obj)
        scale=rng.uniform(.93,1.027);obj.scale=(scale,)*3
        plot(obj,frames,{(nm,jj):path[:,i+jj] for nm,i in [('location',0),('rotation_euler',3)] for jj in range(3)})
        obj.cycles.use_deform_motion=True;obj.cycles.use_motion_blur=True;obj.cycles.motion_steps=2
        obj.shape_key_add(name='Glide',from_mix=False)
        key=mesh.shape_keys
        steps=16
        for l in range(steps):
            block=obj.shape_key_add(name='Wing %02d'%l,from_mix=False)
            coords,_,_=feathers(2*pi*l/steps,1.,j in (1,3))
            block.data.foreach_set('co',np.asarray(coords,np.float32).ravel())
        times=np.arange(a-1,a+n+1,.2)
        sample=np.array([wing(t)for t in (times-a-12)/24.])
        moment=sample[:,0]*steps/(2*pi)
        labels={}
        for l,block in enumerate(list(key.key_blocks)[1:]):
            p=np.abs((moment-l+steps/2)%steps-steps/2)
            block.keyframe_insert('value',frame=a-1)
            labels[block.path_from_id('value')]=np.maximum(0.,1-p)*sample[:,1]
        active=[c for c in curves(key) if c.data_path in labels]
        assert len(active)==steps,len(active)
        for c in active:
            c.keyframe_points.add(len(times)-1)
            c.keyframe_points.foreach_set('co',np.column_stack((times,labels[c.data_path])).astype('f4').ravel())
            for k in c.keyframe_points:k.interpolation='LINEAR'
            c.update()
    def minimum(arr):
        return min(float(np.linalg.norm(x-y,axis=1).min()) for j,x in enumerate(arr) for y in arr[j+1:])
    gap=minimum(positions)
    print('FLOCK8','separation',round(gap,3),'m, minimum pixel separation',round(minimum([t*[1920,1080]for t in traces]),2),'min z',round(float(min(minheight)),1),flush=True)
    assert gap>1.122 and min(minheight)>170.
    sc.frame_set(a)
def add(sc,cam,spec):
    if spec['key']=='F01' and not sc.get('homebound8'):
        formation(sc,cam,spec);sc['homebound8']=True

