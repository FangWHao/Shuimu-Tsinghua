"""City traffic in a single curve bank. Clock, lane id and travel (metres)
remain editable fields. No handler, driver, cache server or Python plug-in needed."""
import bpy
import numpy as np
from collections import defaultdict
def make(sc,link,meta,assets):
    paths=meta['props'].get('city_lanes')
    if not paths:return
    layer='08 周边环境 / 海淀远景 / 城市交通 / 干道车流'
    bank=bpy.data.curves.new("海淀 • 分向车道",'CURVE')
    bank.dimensions='3D';bank.resolution_u=1
    samples=[]
    for row in paths:
        coords=np.asarray(row,dtype='f4')
        s=bank.splines.new('POLY')
        s.points.add(len(row)-1)
        arr=np.ones((len(row),4),dtype='f4');arr[:,:3]=coords
        s.points.foreach_set('co',arr.ravel())
        samples.append((np.r_[0.,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))],coords))
    source=link("车流路径 • %d 条分向车道"%len(paths),'99 原型库 / 城市交通',bank)
    source['unit']='m';source['type']='Visual context, not a traffic simulation'
    by_type=defaultdict(list)
    for key,lane,length,start,ms,s in meta['props']['motorway_flow']:
        by_type[key].append((lane,length,start,ms,s))
    sc['Metropolitan lanes']=len(paths);sc['Metropolitan moving vehicles']=sum(map(len,by_type.values()))
    for key,acts in by_type.items():
        mesh=bpy.data.meshes.new('流量 • '+key)
        data=np.asarray(acts,dtype='f4')
        p=np.empty((len(acts),3),dtype='f4')
        for i,(k,length,start,*_) in enumerate(acts):
            D,coords=samples[k]
            j=np.clip(D.searchsorted(start),1,len(D)-1)
            p[i]=coords[j-1]+(coords[j]-coords[j-1])*((start-D[j-1])/max(.00001,D[j]-D[j-1]))
        mesh.vertices.add(len(p));mesh.vertices.foreach_set('co',p.ravel())
        for j,nm in enumerate(['lane','distance','start','speed','scale']):
            attr=mesh.attributes.new(nm,'FLOAT' if j else 'INT','POINT')
            attr.data.foreach_set('value',np.ascontiguousarray(data[:,j],dtype='f4' if j else 'i4'))
        mesh.update()
        ob=link(assets[key].name+" • 行驶 × "+str(len(acts)),layer,mesh)
        ob['moving']=len(acts);ob['units']='metres, m/s'
        g=bpy.data.node_groups.new('Flow • '+key,'GeometryNodeTree')
        for io in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
        def n(t,x,y):
            a=g.nodes.new(t);a.location=(x,y)
            return a
        connect=g.links.new
        def attr(nm,x,y):
            a=n('GeometryNodeInputNamedAttribute',x,y);a.data_type='INT' if nm=='lane' else 'FLOAT'
            a.inputs['Name'].default_value=nm
            return a.outputs['Attribute']
        def math(op,a,b,x,y):
            nd=n('ShaderNodeMath',x,y);nd.operation=op
            for i,v in enumerate((a,b)):
                if isinstance(v,(int,float)):nd.inputs[i].default_value=v
                else:connect(v,nd.inputs[i])
            return nd.outputs[0]
        inp=n('NodeGroupInput',-335,498);out=n('NodeGroupOutput',1035,343)
        ways=n('GeometryNodeObjectInfo',-773,202);ways.inputs['Object'].default_value=source
        ways.inputs['As Instance'].default_value=False
        where=n('GeometryNodeSampleCurve',-227,75);where.mode='LENGTH';where.use_all_curves=False
        connect(ways.outputs['Geometry'],where.inputs['Curves'])
        connect(attr('lane',-499,-223),where.inputs['Curve Index'])
        time=n('GeometryNodeInputSceneTime',-1560,-334)
        meters=math('MULTIPLY',attr('speed',-1560,-119),time.outputs['Seconds'],-1338,-162)
        here=math('ADD',attr('start',-1335,-416),meters,-1128,-212)
        station=math('MODULO',here,attr('distance',-1107,-429),-887,-199)
        connect(station,where.inputs['Length'])
        setpos=n('GeometryNodeSetPosition',69,465)
        connect(inp.outputs[0],setpos.inputs['Geometry']);connect(where.outputs['Position'],setpos.inputs['Position'])
        align=n('FunctionNodeAlignRotationToVector',65,48);align.axis='X'
        connect(where.outputs['Tangent'],align.inputs['Vector'])
        camera=n('GeometryNodeIsViewport',-175,-384)
        sw=n('GeometryNodeSwitch',69,-303);sw.input_type='OBJECT'
        connect(camera.outputs[0],sw.inputs['Switch']);sw.inputs['False'].default_value=assets[key];sw.inputs['True'].default_value=assets.get(key+'_proxy',assets[key])
        geo=n('GeometryNodeObjectInfo',313,-174)
        connect(sw.outputs['Output'],geo.inputs['Object']);geo.inputs['As Instance'].default_value=True
        inst=n('GeometryNodeInstanceOnPoints',739,351)
        connect(setpos.outputs['Geometry'],inst.inputs['Points'])
        connect(geo.outputs['Geometry'],inst.inputs['Instance'])
        connect(align.outputs['Rotation'],inst.inputs['Rotation'])
        connect(attr('scale',551,-106),inst.inputs['Scale'])
        connect(inst.outputs['Instances'],out.inputs[0])
        ob.modifiers.new('车道 · 匀速随线','NODES').node_group=g
