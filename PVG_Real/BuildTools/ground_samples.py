"""Independent site checks. Read original PVGM coordinates, not the collision BVH.
The game checks the queries with its runtime mesh code in -AtlasGroundTest.
"""
import collections
import json
from pathlib import Path
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT/'Model'
QA = ROOT/'Survey/Inside'
# match the public contact identities, independent of the mesh selector
SURFACES = {'T1':13,'T2':14,'S1':15,'S2':16,'PhaseIV':17,'Aprons':10,'Taxiways':9,
            'Roads':11,'Terrain':1,'Inside':25,'Transit':24}
RUNWAYS = {'17R':4,'17L':5,'16R':6,'16L':7,'15':8}

def test_surface(m):
    name = m['name']
    group = name.split('/')[0]
    if name.endswith('_Pavement') and group=='Runways': return RUNWAYS[name.split('/')[1].split('_')[0]]
    if name.startswith(('Roads/Surface_', 'Roads/TerminalCurbs')): return 11
    if name.startswith('Aprons/') and m['material']=='Slabs': return 10
    if name in ('Taxiways/Concrete','Taxiways/Asphalt_insets','Taxiways/Base_aggregate'): return 9
    if group=='Terrain' and m['material']=='Grass' and 'Horizon' not in name: return 1
    if name.endswith('/Deck_floor'): return 25
    if name.endswith(('/Skin','/Surface')) or (name.endswith('/Glass') and group in ('T1','T2','S1','S2')):
        return SURFACES[group]

def real_triangles(m):
    buf=(MODEL/'Geometry'/(m['name']+'.pvg')).read_bytes()
    _,n,k=struct.unpack_from('<4sII',buf)
    v=np.frombuffer(buf,'<f4',14*n,12).reshape(-1,14)[:,:3].astype(np.float64)
    v+=m['at']
    ids=np.frombuffer(buf,'<u4',3*k,12+56*n).reshape(-1,3)
    return v[ids]

def main():
    results=collections.Counter()
    collected=[]
    names={}
    for source in sorted(MODEL.glob('*.json')):
        if source.stem=='Calibration' or source.stem.startswith('_'):continue
        for m in json.loads(source.read_bytes())['meshes']:
            kind=test_surface(m)
            if not kind:continue
            xyz=real_triangles(m)
            normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            keep=(np.abs(normal[:,2])>.000001)&(abs(normal[:,2])>=.6*np.linalg.norm(normal,axis=1))
            pts=xyz[keep].mean(axis=1)
            if not len(pts):continue
            if 4<=kind<=8:
                a,b,c,d=xyz[0,0],xyz[0,1],xyz[0,2],xyz[1,2]
                assert np.allclose(xyz[1,:2],[a,c])
                # Three full longitudinal traversals of each pavement.
                pts=np.vstack([np.linspace(a+(b-a)*u,d+(c-d)*u,1003)[1:-1] for u in (.025,.5,.975)])
            collected.append((kind,pts))
            names[m['name']]=len(pts)
            results[kind]+=len(pts)
    assert set(results)==set(SURFACES.values())|set(RUNWAYS.values())
    # Double precision reference coordinates. Even the thinnest source
    # triangles should survive the index packing without being displaced.
    QA.mkdir(exist_ok=True,parents=True)
    with (QA/'GroundSamples.bin').open('wb') as f:
        f.write(struct.pack('<4sI',b'PVGT',len(collected)))
        for kind,pts in collected:
            f.write(struct.pack('<II',kind,len(pts)))
            f.write(pts.astype('<f8').tobytes())
    report=dict(count=sum(results.values()),by_kind=dict(sorted(results.items())),by_mesh=names)
    (QA/'GroundSamples.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print('PVG_SAMPLES',report['count'],'samples',len(names),'meshes',report['by_kind'])

if __name__=='__main__':main()
