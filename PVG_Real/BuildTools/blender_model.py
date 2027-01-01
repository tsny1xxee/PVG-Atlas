"""Blender 4.5 LTS source scene. Same PVGM files, shared original metre frame and placement records as UE."""
from pathlib import Path
import math,struct,json,re,sys,time,hashlib
import numpy as np
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Model'
QA=ROOT/'Survey'
TARGET=OUT/'PVG_Atlas.blend'
def arguments():
    return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test='test' in arguments()
groups={}
materials={}
images={}
title={'Terminals':'01  T1 + T2   航站楼','Satellites':'02  S1 + S2   卫星厅','Airfield':'03  道面与标线','Markings':'04  机位标线','FieldDetail':'05  目视设施','Boarding':'06  登机桥','Flightline':'07  飞机与地服','Transit':'08  交通中心和塔台','Access':'09  道路和轨道','Landscape':'10  地形与周边','Works':'11  T3 在建','Lights':'12  UE 光晕定位面','Look':'00  视角与日光'}
title['Interior']='13  航站楼与卫星厅  ·  旅客空间'
def collection(key):
    if key in groups:return groups[key]
    if '/' not in key:
        c=bpy.data.collections.new(title.get(key,key))
    else:
        prefix,leaf=key.rsplit('/',1)
        c=bpy.data.collections.new(key.split('/')[0]+'  ·  '+key.split('/',1)[-1].replace('/','  /  '))
        collection(prefix).children.link(c)
    groups[key]=c
    return c
def imagefile(fn,linear=False):
    if fn not in images:
        im=bpy.data.images.load(str(OUT/(fn+'.png')),check_existing=True)
        im.colorspace_settings.name='Non-Color' if linear else 'sRGB'
        im.pack()
        im.filepath='//'+fn+'.png'
        images[fn]=im
    return images[fn]
def material(kind):
    if kind in materials:return materials[kind]
    m=bpy.data.materials.new('PVG  ·  '+kind)
    m.use_nodes=True
    nt=m.node_tree
    nt.nodes.clear()
    def n(i,x,y,name=''):
        q=nt.nodes.new('ShaderNode'+i);q.location=(x,y)
        if name:q.label=name
        return q
    def link(a,i,b,k):nt.links.new(a.outputs[i],b.inputs[k])
    def mix(a,i,b,j,x,y,blend,f):
        v=n('MixRGB',x,y);v.blend_type=blend;v.inputs[0].default_value=f
        link(a,i,v,1);link(b,j,v,2)
        return v
    out=n('OutputMaterial',550,280)
    shader=n('BsdfPrincipled',218,300)
    link(shader,0,out,'Surface')
    col=n('VertexColor',-1210,382,'Linear diffuse · 线性顶点色')
    col.layer_name='PVG_RGB'
    prm=n('Attribute',-510,-385,'Roughness · Metal · Night')
    prm.attribute_name='PVG_Response'
    split=n('SeparateXYZ',-215,-381)
    link(prm,'Vector',split,0)
    link(split,0,shader,'Roughness')
    link(split,1,shader,'Metallic')
    e=n('Math',-10,-408,'Adjust to preview night emission')
    e.operation='MULTIPLY'
    link(split,2,e,0)
    e.inputs[1].default_value=.29 if kind=='Beacon' else .021
    link(e,0,shader,'Emission Strength');link(col,'Color',shader,'Emission Color')
    albedo=col
    if kind.startswith('Way'):
        board=n('TexImage',-565,626,'Passenger signage · 双语导视')
        board.image=imagefile('PVG_'+kind)
        board.extension='EXTEND';albedo=board
        link(board,0,shader,'Emission Color')
        e.inputs[1].default_value=.94
        m.use_backface_culling=True
    elif kind in ('WalkPane','WalkGlass','WalkDoor'):
        value=n('RGB',-535,604,'Curtain wall')
        value.outputs[0].default_value=(.26,.449,.533,1.)
        albedo=value
        shader.inputs['Alpha'].default_value=.223 if kind=='WalkPane' else .181
        shader.inputs['Coat Weight'].default_value=.563
        shader.inputs['Coat Roughness'].default_value=.119
        e.inputs[1].default_value=0.
        link(value,0,shader,'Emission Color')
    elif kind in ('WalkLamp','WalkSky'):
        e.inputs[1].default_value=1.549
    elif kind.startswith('Walk'):
        # Retain the original response attribute. Use a gentle ambient fill
        # to keep interiors readable without baking engine-specific light rigs.
        e.operation='MULTIPLY_ADD'
        e.inputs[1].default_value=.73
        e.inputs[2].default_value=.234
        if kind in ('WalkTile','WalkCarpet'):
            tex=n('TexImage',-1110,994,'Passenger floor occlusion / light sheet')
            tex.image=imagefile('PVG_Indirect',True)
            ch=n('SeparateXYZ',-791,865);link(tex,0,ch,0)
            albedo=mix(col,0,ch,0,-460,691,'MULTIPLY',.88)
            link(albedo,0,shader,'Emission Color')
        if kind in ('WalkCeiling','WalkTile','WalkCarpet','WalkOak'):
            geom=n('NewGeometry',-1577,-631)
            noise=n('TexNoise',-1136,-487,'Surface detail')
            link(geom,'Position',noise,'Vector')
            noise.inputs['Scale'].default_value=73. if kind=='WalkCarpet' else 29.3
            noise.inputs['Detail'].default_value=4.
            bump=n('Bump',-316,-163)
            bump.inputs['Strength'].default_value=.31 if kind=='WalkCarpet' else .146
            bump.inputs['Distance'].default_value=.007
            link(noise,'Fac',bump,'Height');link(bump,'Normal',shader,'Normal')
    ground=kind in ('Grass','Slabs','Dirt','Asphalt','Stone','Water','Earth','Mosaic','Runway','Road')
    if ground:
        geom=n('NewGeometry',-1760,50)
        noise=n('TexNoise',-1130,26,'World metres')
        link(geom,'Position',noise,'Vector')
        noise.inputs['Scale'].default_value={'Grass':.054,'Stone':.57,'Water':.39,'Dirt':.128}.get(kind,.337)
        noise.inputs['Detail'].default_value=5.
        v=n('ValToRGB',-900,-4)
        v.color_ramp.elements[0].color=(.39,.443,.42,1.)
        v.color_ramp.elements[1].color=(1.31,1.263,1.17,1.)
        link(noise,'Fac',v,'Fac')
        if kind in ('Earth','Mosaic'):
            # AEQD texture and surface maps use world positions, not the per-mesh origin.
            tex=n('TexImage',-890,694,'Modified Copernicus Sentinel data 2026')
            tex.image=imagefile('PVG_Estuary')
            tex.extension='CLIP'
            a=n('VectorMath',-1560,680);a.operation='MULTIPLY_ADD'
            a.inputs[1].default_value=(1/24576.,1/24576.,0.)
            a.inputs[2].default_value=(.5,.5,0.)
            link(geom,'Position',a,0);link(a,0,tex,'Vector')
            blend=mix(col,0,tex,0,-527,528,'MIX',.80)
            if kind=='Earth':link(tex,'Alpha',blend,0)
            else:blend.inputs[0].default_value=.68
            albedo=blend
        albedo=mix(albedo,0,v,0,-286,389,'MULTIPLY',.64 if kind=='Grass' else .41)
        if kind in ('Road','Slabs','Runway','Asphalt','Stone'):
            tex=n('TexImage',-1075,987,'建成区接触阴影 / AO')
            tex.image=imagefile('PVG_Surface',True)
            tex.extension='CLIP'
            coord=n('VectorMath',-1420,950);coord.operation='MULTIPLY_ADD'
            coord.inputs[1].default_value=(1/8192.,1/8192.,0.)
            coord.inputs[2].default_value=(3584/8192.,1-3968/8192.,0.)
            link(geom,'Position',coord,0);link(coord,0,tex,'Vector')
            chan=n('SeparateRGB',-724,942);link(tex,0,chan,0)
            mul=n('Math',-487,938);mul.operation='MULTIPLY_ADD'
            link(chan,'R',mul,0);mul.inputs[1].default_value=-.68;mul.inputs[2].default_value=1.
            albedo=mix(albedo,0,mul,0,-14,612,'MULTIPLY',1.)
        if kind in ['Grass','Slabs','Dirt','Road','Asphalt','Runway','Water']:
            bump=n('Bump',-480,-39)
            bump.inputs['Distance'].default_value=.048 if kind!='Water' else .2
            bump.inputs['Strength'].default_value=.22
            link(noise,'Fac',bump,'Height');link(bump,'Normal',shader,'Normal')
    if kind=='Glass':
        shader.inputs['Coat Weight'].default_value=.53
        shader.inputs['Coat Roughness'].default_value=.18
    link(albedo,0,shader,'Base Color')
    materials[kind]=m
    return m
def model(d):
    name=d['name']
    blob=(OUT/'Geometry'/(name+'.pvg')).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==d['sha256'],name
    sig,nv,nt=struct.unpack_from('<4sII',blob)
    assert sig==b'PVGM' and nt==d['triangles'] and nv==d['vertices']
    a=np.frombuffer(blob,dtype='<f4',count=nv*14,offset=12).reshape(nv,14)
    ix=np.frombuffer(blob,dtype='<i4',count=nt*3,offset=12+nv*56)
    m=bpy.data.meshes.new(name)
    m.vertices.add(nv);m.loops.add(nt*3);m.polygons.add(nt)
    m.vertices.foreach_set('co',a[:,:3].copy().ravel())
    m.loops.foreach_set('vertex_index',ix)
    m.polygons.foreach_set('loop_start',np.arange(nt,dtype=np.int32)*3)
    m.update(calc_edges=True)
    # Material channels stay on shared vertices. World UVs stay in metres.
    uv=m.uv_layers.new(name='PVG_Metres',do_init=False)
    texture=a[ix,6:8].copy()
    if d['material'].startswith('Way') or d['material'] in ['WalkTile','WalkCarpet']:texture[:,1]=1.-texture[:,1]
    uv.data.foreach_set('uv',texture.ravel())
    color=m.color_attributes.new(name='PVG_RGB',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',np.column_stack((a[:,8:11],np.ones(nv,dtype=np.float32))).ravel())
    m.color_attributes.active_color=color
    response=m.attributes.new('PVG_Response','FLOAT_VECTOR','POINT')
    response.data.foreach_set('vector',a[:,11:14].copy().ravel())
    if name.startswith(('Fleet/','Trees/','Traffic/V','Transit/DeckCar','Transport/Maglev')) or d['material'] in ('WalkPeople','WalkPace'):
        m.polygons.foreach_set('use_smooth',np.ones(nt,dtype=bool))
        m.normals_split_custom_set_from_vertices(a[:,3:6].copy())
    m.materials.append(material(d['material']))
    m['pvg_id']=name
    m['pvg_digest']=d['sha256']
    m['pvg_origin_m']=d['at']
    m['pvg_active']=not d['prefab']
    m.update()
    return m
def placements(d,m,group):
    name=d['name']
    key=group+'/'+(name if d['prefab'] else name.rsplit('/',1)[0])
    c=collection(key)
    values=d['placements'] if d['prefab'] else [[*d['at'],0,1,1,1]]
    for i,(x,y,z,yaw,sx,sy,sz) in enumerate(values):
        o=bpy.data.objects.new(name+(('_%05d'%i) if d['prefab'] else ''),m)
        o.location=(x,y,z)
        o.rotation_euler=(0.,0.,-math.radians(yaw))
        o.scale=(sx,sy,sz)
        c.objects.link(o)
        if d['material']=='NightSky':
            o.hide_render=True
            o.hide_viewport=True
    return len(values)
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='PVG  ·  浦东国际机场'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='METERS'
    sc.unit_settings.scale_length=1.
    sc['geodetic_reference']='WGS84 AEQD 121.805 E 31.140 N. Local +Y points 17.97 degrees west of true north.'
    sc['unit']='m | UE centimetres = (Y, X, Z) x 100'
    sc['credit']='© OpenStreetMap contributors · ODbL. Contains modified Copernicus Sentinel data 2026.'
    sc['version_note']='Editable exterior and passenger interior. Artistic reconstruction. No navigation or survey use.'
    sc.render.engine='BLENDER_EEVEE_NEXT'
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    sc.render.image_settings.file_format='PNG'
    sc.render.fps=30
    sc.render.filepath='//../Renders/Blender/'
    sc.eevee.taa_render_samples=24
    world=bpy.data.worlds.new('Shanghai daylight')
    world.use_nodes=True;sc.world=world
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.384,.55,.719,1.)
    bg.inputs['Strength'].default_value=.72
    sun=bpy.data.lights.new('PVG solar light','SUN');sun.energy=3.4;sun.angle=math.radians(1.9)
    ob=bpy.data.objects.new('日光',sun)
    ob.location=(-821,1328,1365)
    ob.rotation_euler=Vector((.56,-.57,-.674)).to_track_quat('-Z','Y').to_euler()
    collection('Look').objects.link(ob)
    return sc
def cameras(sc):
    src=(ROOT/'PVGAtlas'/'Source'/'PVGAtlas'/'AtlasFly.cpp').read_text('utf-8-sig')
    views=re.findall(r'\{TEXT\("([^"]+)"\),P\(([^)]*)\),P\(([^)]*)\),([0-9.]+)\}',src)
    assert len(views)>=38,len(views)
    for i,(label,a,b,fov) in enumerate(views):
        eye=Vector([float(x) for x in a.split(',')])
        target=Vector([float(x) for x in b.split(',')])
        key='PVG %02d  '%i+label
        v=bpy.data.cameras.new(key)
        cam=bpy.data.objects.new(key,v)
        v.clip_start=.12;v.clip_end=105000.
        v.display_size=.61
        dx,dy,dz=target-eye
        cam.location=eye
        cam.rotation_euler=(math.atan2(math.hypot(dx,dy),-dz),0.,math.atan2(-dx,dy))
        v.lens=18./math.tan(math.radians(float(fov))*.5)
        collection('Look/Cameras').objects.link(cam)
        if i==0:sc.camera=cam
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.shading.type='SOLID'
            v.shading.color_type='VERTEX'
            v.shading.light='STUDIO'
            v.shading.show_cavity=False
            v.shading.show_specular_highlight=False
            v.clip_start=.38;v.clip_end=86000.
            v.lens=48.
            v.overlay.show_floor=False;v.overlay.show_axis_x=False;v.overlay.show_axis_y=False
            v.overlay.show_extras=False;v.overlay.show_cursor=False
            v.overlay.show_relationship_lines=False
            v.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            v.region_3d.view_location=Vector((105.,208.,7.))
            v.region_3d.view_distance=2770.
            v.region_3d.view_perspective='PERSP'
    n=0
    data=json.loads((ROOT/'PVGAtlas'/'Content'/'PassengerData'/'PVG_Walk.json').read_bytes())
    levels={d['id']:d['z'] for d in data['floors']}
    for target in data['spots']:
        if target['shot']>=1000 and target['type'] not in ('landmark','train') and not target['id'].startswith('APM'):continue
        key='Walk %04d  '%target['shot']+target['title']
        v=bpy.data.cameras.new(key)
        cam=bpy.data.objects.new(key,v)
        v.clip_start=.045;v.clip_end=26000.;v.display_size=.29
        cam.location=(*target['p'],levels[target['level']]+target['h'])
        cam.rotation_euler=(math.radians(90.+target['pitch']),0.,math.radians(-target['yaw']))
        v.lens=18./math.tan(math.radians(target['fov'])*.5)
        cam['walk_id']=target['id']
        collection('Look/Passenger Cameras').objects.link(cam);n+=1
    sc['indoor_cameras']=n
    return len(views)+n
def build():
    start=time.time()
    sc=setup()
    bpy.context.preferences.filepaths.save_version=0
    report={'geometry':0,'objects':0,'vertices':0,'triangles':0,'cameras':cameras(sc),'groups':{}}
    sample_materials=set()
    for file in sorted(OUT.glob('*.json')):
        if file.stem=='Calibration' or file.stem.startswith('_'):continue
        data=json.loads(file.read_text('utf-8'))
        if 'meshes' not in data:continue
        group=data['group'];n0=report['objects']
        for d in data['meshes']:
            if d['prefab'] and not d['placements']:continue
            if test and d['name'] not in ['Terrain/LowerYangtze','Runways/17L_35R_Pavement','Traffic/V02','Fleet/AC_A359_MU','Trees/Grove00','S1/Crown/Skin']:
                if file.stem!='Interior' or d['material'] in sample_materials:continue
                sample_materials.add(d['material'])
            mesh=model(d)
            n=placements(d,mesh,group)
            report['objects']+=n
            report['geometry']+=1
            report['vertices']+=len(mesh.vertices)
            report['triangles']+=len(mesh.polygons)
        print('PVG BLENDER',file.stem,report['geometry'],report['objects'],round(time.time()-start,1),flush=True)
        report['groups'][group]=report['objects']-n0
    title.update(Cabins='14  飞机客舱与旅客',Jetways='15  运行时登机廊桥')
    for k in sorted([k for k in groups if '/' not in k],key=lambda k:title.get(k,k)):
        if k in ('Lights','Jetways'):groups[k].hide_viewport=True;groups[k].hide_render=True
        sc.collection.children.link(groups[k])
    txt=bpy.data.texts.new('00 · 场景说明.txt')
    txt.write('''上海浦东国际机场 PVG  /  米制航站区与旅客空间
一个 Blender 单位等于一米。按数字键盘 0 看主机位，范围很大时可选中单体后按数字键盘小数点定位。
00 集合内有与 UE5 同机位的镜头。默认使用实体模式和顶点色，渲染请用 UE5 项目。顶点色 PVG_RGB 和属性 PVG_Response 存储基础色、粗糙度、金属度及发光。
重复物件共用网格，移动实例不改变其他实例。单独改形请先复制网格数据。树木、车辆等数量较多，编辑时可暂时关闭对应集合。
12 集合保存 UE5 光晕的定位面，贴图和朝向由 UE 材质控制，Blender 内默认隐藏。
13 集合为室内。T13 代表 T1 三层，Mid 汇集 T1 与 T2 的二层和五洲通道。M 是夹层，B 是地下捷运。几何和高度含推定，不能用于导航。
00 集合中的 Passenger Cameras 保存室内镜头。选择 Walk 0100 并按 Ctrl 和数字键盘 0 可进入 T1 视角。标牌在材质预览或渲染模式可见。
扶梯入口、站厅和候机区新增镜头的 walk_id 以 APM 开头。地下站台内 APMCab 为车厢，APMDoor 为列车门，APMGate 为屏蔽门，APMStep 为活动梯级。\n图集和光照纹理已内嵌。室内人物、行李和电梯为静态编辑状态。UE 工程负责行走和运行时动画。
14 集合包含有旅客登机的飞机、客舱及座位。15 集合是各条廊桥的运行构型，同机位的不同楼层入口互斥，默认隐藏。查看时单独打开对应的 Jet 和 View，序号见 PVG_Boarding.json 的 paths 数组（从 0 开始）。
© OpenStreetMap contributors, https://www.openstreetmap.org/copyright   ODbL.
Contains modified Copernicus Sentinel data 2026.
''')
    sc['asset_count']=report['geometry']
    sc['object_count']=report['objects']
    bpy.context.view_layer.update()
    report['packed_images']=[p.name for p in images.values() if p.packed_file]
    print('PVG scene ready',report,flush=True)
    if not test:
        tmp=OUT/'PVG_Atlas_work.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False,check_existing=False)
        tmp.replace(TARGET)
        report['size_bytes']=TARGET.stat().st_size
        report['seconds']=round(time.time()-start,1)
        (QA/'blender_build.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    print('PVG BLENDER COMPLETE',flush=True)
build()
