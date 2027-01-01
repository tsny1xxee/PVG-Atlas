import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validation import *
from mathutils import Vector
assert Path(bpy.data.filepath).resolve()==OUT/'PVG_Atlas.blend'
sc=bpy.context.scene
assert sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1.
images={im.name:[*im.size] for im in bpy.data.images if im.packed_file}
man=manifest()
expected_imgs={'PVG_Surface.png','PVG_Estuary.png','PVG_Indirect.png'}|{'PVG_'+m['material']+'.png' for m in man.values() if m['material'].startswith('Way')}
assert expected_imgs==set(images),(expected_imgs-set(images),set(images)-expected_imgs)
assert len(bpy.data.meshes)==len(man)
sc.view_layers[0].update()
objects={o.name:o for o in sc.objects}
report=dict(metric_units='m',packed=images,placements=0,triangles=0,vertices=0,runways={},camera_total=0)
for i,(label,eye,focus,fov) in enumerate(views()):
    obj=objects['PVG %02d  '%i+label]
    assert obj.type=='CAMERA' and math.dist(eye,obj.location)<.002
    assert abs(math.degrees(obj.data.angle_x)-fov)<.001
    err=((obj.rotation_euler.to_quaternion() @ Vector((0,0,-1)))-(Vector(focus)-Vector(eye)).normalized()).length
    report['camera_aim_err_deg']=max(report.get('camera_aim_err_deg',0),math.degrees(2*math.asin(err*.5)))
    assert err<1.e-5,(i,err)
    report['camera_total']+=1
guide=json.loads((ROOT/'PVGAtlas'/'Content'/'PassengerData'/'PVG_Walk.json').read_bytes())
alt={d['id']:d['z'] for d in guide['floors']}
for d in guide['spots']:
    if d['shot']>=1000 and d['type'] not in ('landmark','train') and not d['id'].startswith('APM'):continue
    obj=objects['Walk %04d  '%d['shot']+d['title']]
    assert obj['walk_id']==d['id'] and obj.type=='CAMERA'
    assert math.dist(obj.location,(*d['p'],alt[d['level']]+d['h']))<.002
    assert abs(math.degrees(obj.data.angle_x)-d['fov'])<.001
    report['camera_total']+=1
assert sc.camera.name.startswith('PVG 00') and len(bpy.data.cameras)==report['camera_total']
for name,d in man.items():
    m=bpy.data.meshes[name]
    nv=d['vertices']
    assert m['pvg_id']==name and m['pvg_digest']==d['sha256']
    assert len(m.polygons)==d['triangles'] and len(m.vertices)==nv
    assert len(m.uv_layers['PVG_Metres'].data)==3*len(m.polygons)
    assert all(len(m.attributes[k].data)==nv for k in ('PVG_RGB','PVG_Response'))
    assert m.materials[0].use_nodes and m.materials[0].name.endswith(' '+d['material'])
    blob=(OUT/'Geometry'/(name+'.pvg')).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==d['sha256']
    a=np.frombuffer(blob,dtype='<f4',count=nv*14,offset=12).reshape(nv,14)
    vertices=np.empty(nv*3,np.float32)
    m.vertices.foreach_get('co',vertices)
    assert np.array_equal(a[:,:3],vertices.reshape(nv,3)),name
    indices=np.empty(len(m.loops),np.int32)
    m.loops.foreach_get('vertex_index',indices)
    if d['material'].startswith('Way'):
        uv=np.empty(len(indices)*2,np.float32)
        m.uv_layers['PVG_Metres'].data.foreach_get('uv',uv)
        src=a[indices,6:8].copy();src[:,1]=1.-src[:,1]
        assert np.allclose(uv.reshape(-1,2),src,atol=1.e-6),name
    assert np.array_equal(indices,np.frombuffer(blob,dtype='<i4',offset=12+nv*56)),name
    report['vertices']+=nv
    report['triangles']+=len(m.polygons)
    values=d['placements'] if d['prefab'] else [[*d['at'],0,1,1,1]]
    for i,ref in enumerate(values):
        ob=objects[name+(('_%05d'%i) if d['prefab'] else '')]
        assert ob.data==m and ob.parent is None
        check_placement(ref,tuple(ob.location),-math.degrees(ob.rotation_euler.z),tuple(ob.scale),report)
        report['placements']+=1
        if name.endswith('_Pavement') and name.startswith('Runways/'):
            k,row=runway(name,[ob.matrix_world @ v.co for v in m.vertices])
            report['runways'][k]=row
assert sum(ob.type=='MESH' for ob in sc.objects)==report['placements']
print(publish('blender',report,man))
