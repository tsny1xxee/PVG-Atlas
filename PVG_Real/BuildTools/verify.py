"""Reopen the saved umap in a fresh Unreal editor, including all ISM transforms."""
import unreal as u,sys,pathlib
sys.path.insert(0,str(pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent/'BuildTools'))
from validation import *
ea=u.get_editor_subsystem(u.EditorActorSubsystem)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert levels.load_level('/Game/Airport/Pudong')
world=editor.get_editor_world()
man=manifest()
def vec(v):return [v.y*.01,v.x*.01,v.z*.01]
actors={a.get_actor_label():a for a in ea.get_all_level_actors()}
assert len(set('PVG_'+n.replace('/','_') for n in man))==len(man)
report=dict(placements=0,instances=0,triangles=0,runways={},ism_components=0,materials=set(),lods={},lod0_differences={},max_bound_err_m=0.)
for seq,(name,d) in enumerate(man.items()):
    label='PVG_'+name.replace('/','_')
    a=actors[label]
    c=a.get_component_by_class(u.InstancedStaticMeshComponent if d['prefab'] else u.StaticMeshComponent)
    assert c,name
    m=c.get_editor_property('static_mesh')
    assert m.get_path_name().split('.')[0]=='/Game/Atlas/Geometry/'+name,m.get_path_name()
    mat=m.get_material(0)
    assert mat and mat.get_name().endswith(d['material']),(name,mat,d['material'])
    report['materials'].add(mat.get_name())
    n=u.PVGImport.face_count(m)
    if n!=d['triangles']:report['lod0_differences'][name]=[d['triangles'],n]
    assert 0<n<=d['triangles'],(name,n)
    report['triangles']+=n
    count=u.PVGImport.render_lod_count(m)
    assert count==(4 if d['material'] in ('WalkPeople','WalkPace') or name.startswith(('Onboard/Air_','Fleet/AC_','Fleet/GSE_','Fleet/NPC_')) else 3 if d['material']=='WalkSeatAir' or name.startswith(('Traffic/V','Transit/DeckCar','Trees/Grove')) else 1),(name,count)
    report['lods'][count]=report['lods'].get(count,0)+1
    bb=m.get_bounds()
    err=max(abs((org+sign*hw+mid)-val) for sign,v in zip([-1.,1.],d['bbox']) for org,hw,mid,val in zip(vec(bb.origin),vec(bb.box_extent),d['at'],v))
    # 123.8 km horizon represented by float32 local centimetres (0.5 cm per ULP).
    if name=='Terrain/ContinentalHorizon':
        assert err<.005,(name,err)
        report['horizon_err_m']=err
    else:
        assert err<.002,(name,err)
        report['local_mesh_err_m']=max(err,report.get('local_mesh_err_m',0.))
    report['max_bound_err_m']=max(report['max_bound_err_m'],err)
    if d['prefab']:
        assert c.get_instance_count()==len(d['placements']),name
        report['ism_components']+=1
        report['instances']+=c.get_instance_count()
        values=d['placements']
    else:values=[[*d['at'],0.,1.,1.,1.]]
    for i,ref in enumerate(values):
        tr=c.get_instance_transform(i,world_space=True) if d['prefab'] else a.get_actor_transform()
        p=vec(tr.translation)
        rot=tr.rotation.rotator()
        scale=tr.scale3d
        check_placement(ref,p,rot.yaw,(scale.y,scale.x,scale.z),report)
        assert abs(rot.pitch)+abs(rot.roll)<.001
        report['placements']+=1
    if name.startswith('Runways/') and name.endswith('_Pavement'):
        points=[vec(u.MathLibrary.transform_location(tr,pt)) for pt in u.PVGImport.corner_positions(m)]
        k,row=runway(name,points)
        report['runways'][k]=row
    if seq%100==0:u.log('PVG saved map check '+str(seq))
assert u.EditorAssetLibrary.does_asset_exist('/Game/Atlas/Display/PVG_Plan')
report['editor_eye_m']=vec(u.PVGImport.perspective_view(world,False,u.Vector(),u.Rotator()))
assert math.dist(views()[0][1],report['editor_eye_m'])<.002,report['editor_eye_m']
report['materials']=sorted(report['materials'])
u.log(publish('ue',report,man))
