"""Checks performed on the *saved* files in separate editor processes."""
from pathlib import Path
import math,json,hashlib,itertools,re
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Model'
QA=ROOT/'Survey'
expected={'17L/35R':(4000,60),'17R/35L':(3400,60),'16R/34L':(3800,60),'16L/34R':(3800,60),'15/33':(3400,45)}
def manifest():
    allmesh={}
    for f in sorted(OUT.glob('*.json')):
        if f.stem=='Calibration' or f.stem.startswith('_'):continue
        for m in json.loads(f.read_text('utf8')).get('meshes',[]):
            if m['prefab'] and not m.get('placements'):continue
            name=m['name']
            assert name not in allmesh
            allmesh[name]=m
    return allmesh
def fingerprint(man):
    return hashlib.sha256(json.dumps(man,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def views():
    src=(ROOT/'PVGAtlas'/'Source'/'PVGAtlas'/'AtlasFly.cpp').read_text('utf-8-sig')
    return [(name,[float(i) for i in a.split(',')],[float(i) for i in b.split(',')],float(fov)) for name,a,b,fov in re.findall(r'\{TEXT\("([^"]+)"\),P\(([^)]*)\),P\(([^)]*)\),([0-9.]+)\}',src)]
def runway(name,points):
    key=name.split('/')[-1].replace('_Pavement','').replace('_','/')
    pts=set(tuple(v) for v in points)
    assert len(pts)==4,(name,pts)
    vals=sorted(math.dist(a,b) for a,b in itertools.combinations(pts,2))
    lengths=vals[2:4]
    widths=vals[:2]
    l,w=expected[key]
    delta=max([abs(k-l) for k in lengths]+[abs(k-w) for k in widths]+[abs(d-math.hypot(l,w)) for d in vals[4:]])
    assert delta<.002,(key,vals)
    return key,dict(length_m=sum(lengths)/2,width_m=sum(widths)/2,corners_m=sorted(pts),max_edge_or_diagonal_error_m=delta)
def check_placement(ref,p,yaw,scale,report):
    delta=math.dist(ref[:3],p)
    ang=abs((ref[3]-yaw+180.)%360.-180.)
    sz=math.dist(ref[4:],scale)
    report['translation_err_m']=max(report.get('translation_err_m',0.),delta)
    report['orientation_err_deg']=max(report.get('orientation_err_deg',0.),ang)
    report['scale_err']=max(report.get('scale_err',0.),sz)
    assert delta<.002 and ang<.001 and sz<.0001,(ref,p,yaw,scale)
def publish(engine,report,man):
    assert set(report['runways'])==set(expected)
    report['digest']=fingerprint(man)
    report['mesh_total']=len(man)
    report['pass']=True
    (QA/(engine+'_reopen.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    return 'PVG SAVED MODEL VERIFIED '+engine+' '+str({k:v for k,v in report.items() if k not in ['runways','lod0_differences']})
