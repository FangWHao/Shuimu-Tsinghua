"""Native camera-aware level of detail. In the master file this is a shared GN
field for subpixel detail plus built-in Cycles culling. No frame handler is required."""
import re,bpy
def range_m(key,name,span):
    s=key.lower()
    if s.startswith('sillbars'):return 389.
    if s.startswith(('lawn_','sod_','sward','leaf_ground','dry_leaf','fallen','fleaf')):return 83.
    if s.startswith(('crack','treelitter','grain','litter','flowersprig','drip')):return 115.
    if key.startswith(('far_tree_','metro','city_','unit','basic','fac_','frame','wall','mjRoof','sjRoof','athGarden','floor','facade','mdWall','dormbay','railway')):return 0
    if any(w in s for w in ['seat','sit_','seatno','desk','book','lectern','bookcase','cafelight','benchseat','kitchen','drawchair','blackboard','classroom','chair','coffee','ribbonlight','ceilinglight','_cafe','item','table','projector','dinner','shotglass']):return 159.
    if any(w in name for w in ['课桌','讲台','灯罩','剧院座','餐桌','黑板','隔间','长桌','内桌','读者','酒瓶','文件盒','瓶装','餐盘','植物盆','台灯','圆凳','条凳','装订','架空层灯','台秤','室内','书架','教材','座椅','手提','书桌','书本','地毯','展台','荧光灯','窗帘','阅览桌','展示架']):return 198.
    if s.startswith(('use_desk','sitting','student','seated','study_','idle','person','pedestrian')):return 462.
    if s.startswith(('bike_','bicy','e_bike','scooter','park_bike')):return 775.
    if s.startswith(('garden_box','rose_','sod','lotus','garden_low','willowroot','grate','chrysan','marigold','treebed')):return 638.
    if s.startswith(('vlhousetile','qing_end','qing_juan','qing_rafter','apical','eaves','corner_tile')):return 623.
    if span>.01 and span<.251:return max(140.,span*1750.)
    if span>.01 and span<.656:return 690.
    return 0.
def native(sc,assets,instancers):
    # A 50% margin protects reflected trees and nearby shadow casters.
    sc.render.use_simplify=True
    sc.cycles.use_camera_cull=True
    sc.cycles.camera_cull_margin=.51
    sc.cycles.use_distance_cull=False
    sc['adaptive details']='Close flora, individual tiles and furniture • editable in Detail range node groups'
    groups={}
    n=0
    for key,tree in instancers.items():
        asset=assets[key]
        if asset.type!='MESH':continue
        points=asset.data.vertices
        # Original mesh bounding dimensions are available without evaluating the depsgraph.
        span=float(asset.get('unscaled_span',0.))
        reach=range_m(key,asset.name,span)
        if not reach:continue
        n+=1
        if reach not in groups:groups[reach]=selection(reach)
        if 'Detail selection' in tree.nodes:continue
        nd=tree.nodes.new('GeometryNodeGroup');nd.name='Detail selection'
        nd.node_tree=groups[reach];nd.location=(49,516)
        ins=next(a for a in tree.nodes if a.bl_idname=='GeometryNodeInstanceOnPoints')
        tree.links.new(nd.outputs[0],ins.inputs['Selection'])
    for ob in sc.objects:
        if ob.type!='MESH':continue
        if 'asset' in ob and 'instance_count' not in ob:continue
        k=ob.get('asset','')
        if k and ('tree' not in k or 'far_tree' in k):ob.cycles.use_camera_cull=True
        elif 'instance_count' in ob or 'moving' in ob:ob.cycles.use_camera_cull=True
        elif ob.get('lod',0)>=2:ob.cycles.use_camera_cull=True
    print('Camera detail',n,'assets',len(groups),'bands',flush=True)
def selection(reach):
    key='Detail range • %g m'%reach
    if key in bpy.data.node_groups:return bpy.data.node_groups[key]
    tree=bpy.data.node_groups.new(key,'GeometryNodeTree')
    tree.interface.new_socket(name='Include',in_out='OUTPUT',socket_type='NodeSocketBool')
    def n(t,x,y):
        a=tree.nodes.new(t);a.location=(x,y);return a
    c=tree.links.new
    active=n('GeometryNodeInputActiveCamera',-789,-348)
    ob=n('GeometryNodeObjectInfo',-544,-152);ob.transform_space='RELATIVE';c(active.outputs[0],ob.inputs['Object'])
    pos=n('GeometryNodeInputPosition',-523,135)
    d=n('ShaderNodeVectorMath',-247,67);d.operation='DISTANCE'
    c(pos.outputs[0],d.inputs[0]);c(ob.outputs['Location'],d.inputs[1])
    vis=n('GeometryNodeIsViewport',-182,331)
    test=n('ShaderNodeMath',6,51);test.operation='LESS_THAN';test.inputs[1].default_value=reach;test.label='Distance in metres';c(d.outputs['Value'],test.inputs[0])
    join=n('FunctionNodeBooleanMath',224,177);join.operation='OR'
    c(vis.outputs[0],join.inputs[0]);c(test.outputs[0],join.inputs[1])
    out=n('NodeGroupOutput',481,238)
    c(join.outputs[0],out.inputs[0])
    return tree
def retrofit(sc):
    assets={o.get('asset'):o for o in sc.objects if o.type=='MESH' and o.get('asset') and 'instance_count' not in o}
    ins={o['asset']:next(m.node_group for m in o.modifiers if m.type=='NODES') for o in sc.objects if 'asset' in o and 'instance_count' in o and o['asset'] in assets}
    native(sc,assets,ins)

