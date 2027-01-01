import pathlib,json,unreal as u
root=pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent
parts=json.loads((root/'Model'/'Calibration.json').read_text('utf8'))['meshes']
surface=u.EditorAssetLibrary.load_asset('/Engine/BasicShapes/BasicShapeMaterial')
assert surface
def arr(v):return [v.y*.01,v.x*.01,v.z*.01]
report=[]
for m in parts:
    name=m['name']
    mesh=u.PVGImport.read_model(str(root/'Model'/'Geometry'/(name+'.pvg')),'/Game/PVG/'+name,surface)
    assert mesh,name
    a=mesh.get_bounds()
    centre=[x+y for x,y in zip(arr(a.origin),m['at'])]
    delta=arr(a.box_extent)
    measured=[[x+s*y for x,y in zip(centre,delta)] for s in [-1,1]]
    error=max(abs(a-b) for p,q in zip(measured,m['bbox']) for a,b in zip(p,q))
    count=u.PVGImport.face_count(mesh)
    report.append(dict(name=name,ue_m=measured,model_m=m['bbox'],max_error_m=error,triangles=count))
    u.log('PVG CAL '+str(report[-1]))
    assert error<.002 and count==m['triangles'],report[-1]
(root/'Survey'/'ue_units.json').write_text(json.dumps(report,indent=2),encoding='utf8')
u.log('PVG CALIBRATION PASS')
