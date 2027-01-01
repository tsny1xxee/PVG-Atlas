"""Pack the same PVGM faces and placements as bake.py into two-level collision BVHs.
All coordinates are metric (east, north, up). No graphics or editor APIs required.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'Model'
OUTPUT = ROOT / 'PVGAtlas/Content/PassengerData/PVG_Ground.bin'
REPORT = ROOT / 'Survey/Inside/GroundMesh.json'
# Keep this order in sync with EGround in GroundMesh.h. 0 means no contact.
KINDS = ('None Grass Soil Water R17R R17L R16R R16L R15 Taxi Apron Road Bridge '
         'T1 T2 S1 S2 T3 Building Gate Plane Vehicle Fixture Tree Transit Deck').split()
NODE = np.dtype([('lo','<3f'),('hi','<3f'),('first','<u4'),('n','<u4')])
INSTANCE = np.dtype([('xyz','<3f'),('cos','<f4'),('sin','<f4'),('scale','<3f'),('root','<u4'),('kind','<u4')])
assert NODE.itemsize == 32 and INSTANCE.itemsize == 40

def classify(m):
    """Paint, lenses, decals, type and emissive sprites must never be footholds."""
    name = m['name']
    group, part = name.split('/',1)
    leaf = part.rsplit('/',1)[-1]
    mat = m['material']
    if m['prefab'] and not m['placements']: return
    if mat in ('Beacon','Paint') or leaf in ('Light','Beacons','Type','ServiceLights'): return
    if group == 'Inside':
        # Keep real slab apertures and the underside of each floor. Once on a
        # public floor the original centre-space mask controls the passenger.
        if leaf.startswith('Deck_'): return 'Deck'
        if leaf.startswith(('Shaft_m','Escalator_m','Shuttle')) and part.split('/')[0].endswith('B'): return 'Building'
        if leaf.startswith(('Wall_', 'Shell_', 'Rails_', 'Lift_panel', 'Shops_panel')): return 'Building'
        return
    if group in ('Atmosphere','Luminaire','StandPaint'): return
    if group == 'Terrain':
        if mat == 'Water': return 'Water'
        if mat == 'Grass' or part == 'LowerYangtze': return 'Grass'
        if part == 'ApronFringe': return 'Apron'
        if part.startswith(('Estate','Landside','Seawall','ServiceCourts','ShoulderEdge')): return 'Road'
        return 'Soil'
    if group == 'Runways':
        if leaf.endswith(('_Pavement','_Shoulders')): return 'R'+leaf.split('_')[0]
        return
    if group == 'Taxiways': return 'Taxi'
    if group == 'Aprons': return 'Apron'
    if group == 'Roads':
        if part.startswith(('Bridge','Guard','TerminalSupports')): return 'Bridge'
        return 'Road'
    if group in ('T1','T2','S1','S2'):
        if part in ('Hall/Tile','Hall/Furniture'): return 'Road'
        return group
    if group == 'PhaseIV': return 'T3' if part.startswith('Terminal3') else 'Fixture'
    if group == 'Gates': return 'Gate'
    if group == 'Onboard':
        # The interior controller resolves footsteps on seats/ramps. Roof and
        # exterior collision still use the flightline body's actual triangles.
        if part.startswith('Air_'): return 'Plane'
        return
    if group == 'Trees': return 'Tree'
    if group == 'Fleet':
        if part.startswith('NPC_'): return
        return 'Plane' if part.startswith('AC_') else 'Vehicle'
    if name.startswith(('Traffic/V','Transit/DeckCar','Transport/Maglev_')): return 'Vehicle'
    if group in ('Transit','Transport'): return 'Transit'
    if group in ('ATC','Districts'): return 'Building'
    if group in ('Traffic','Fittings','ApronEquipment','Amenities'):
        if part.startswith('ID_'): return
        return 'Fixture'
    raise ValueError(f'Classify new object {name}')

def bvh(lo, hi, base, start, capacity=12):
    """Breadth-first balanced tree; partition all nodes of each depth at once.
    Padding entries sort along with real centres and are removed at the leaves.
    Every branch points to two consecutive children, every leaf to a dense span.
    """
    n = len(lo)
    count = 1 << ((n-1)//capacity).bit_length()
    span = (n+count-1)//count
    ids = np.arange(count*span, dtype=np.int32)
    # Mark any padded copy with an index >= n. Spread copies uniformly.
    keys = np.concatenate(((lo+hi)*.5, ((lo+hi)*.5)[np.linspace(0,n-1,len(ids)-n,dtype=int)]))
    width = 1
    while width < count:
        ids = ids.reshape(width,-1)
        p = keys[ids]
        axis = np.ptp(p,axis=1).argmax(axis=1)
        k = np.take_along_axis(p,axis[:,None,None],axis=2)[:,:,0]
        ids = np.take_along_axis(ids,k.argpartition(ids.shape[1]//2,axis=1),axis=1)
        width *= 2
    ids = ids.reshape(count,-1)
    sizes = np.sum(ids<n,axis=1)
    # Last centres can coincide for concentric fixtures. In this rare case,
    # repartition the already sorted indices without any sentinel leaves.
    order = ids[ids<n].ravel()
    if sizes.min()==0:
        sizes = np.diff(np.arange(count+1,dtype=np.int64)*n//count)
    cuts = np.cumsum(sizes)-sizes
    nodes = np.zeros(2*count-1,dtype=NODE)
    leaf = nodes[count-1:]
    leaf['lo'] = np.minimum.reduceat(lo[order],cuts,axis=0)
    leaf['hi'] = np.maximum.reduceat(hi[order],cuts,axis=0)
    leaf['first'] = start+cuts
    leaf['n'] = sizes
    while width>1:
        kids = nodes[width-1:2*width-1]
        width //= 2
        level = nodes[width-1:2*width-1]
        level['lo'] = np.minimum(kids['lo'][::2],kids['lo'][1::2])
        level['hi'] = np.maximum(kids['hi'][::2],kids['hi'][1::2])
        level['first'] = base+np.arange(width*2-1,width*4-1,2)
    assert len(order)==n and sizes.sum()==n and sizes.min()>0
    return nodes,order

def geometry(m, kind):
    data = (MODEL/'Geometry'/(m['name']+'.pvg')).read_bytes()
    assert hashlib.sha256(data).hexdigest() == m['sha256'],m['name']
    ident,n,f = struct.unpack_from('<4sII',data)
    assert ident==b'PVGM' and len(data)==12+56*n+12*f and f==m['triangles']
    v = np.frombuffer(data,'<f4',14*n,12).reshape(-1,14)[:,:3]
    faces = np.frombuffer(data,'<u4',3*f,12+56*n).reshape(-1,3)
    if kind == 'Tree':
        # Trunks only, the transparent crowns are not solid.
        faces = faces[:10] if '/Grove' in m['name'] else faces[:8]
    xyz = v[faces]
    cross = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    mask = np.einsum('ij,ij->i',cross,cross)>1e-13
    assert mask.any() and np.isfinite(xyz).all()
    faces = faces[mask]
    # Shared positions suffice for collision. UV seams and colours have no effect.
    pos = np.ascontiguousarray(v[faces.ravel()])
    _,idx,inv = np.unique(pos.view('V12').ravel(),return_index=True,return_inverse=True)
    return pos[idx],inv.reshape(-1,3).astype('<u4')

def placements(m,kind,root,lo,hi):
    raw = np.asarray(m['placements'] if m['prefab'] else [[*m['at'],0,1,1,1]],dtype=np.float64)
    out = np.zeros(len(raw),dtype=INSTANCE)
    out['xyz'] = raw[:,:3]
    out['cos'],out['sin'] = np.cos(np.radians(raw[:,3])),np.sin(np.radians(raw[:,3]))
    out['scale'] = raw[:,4:7]
    out['kind'],out['root'] = KINDS.index(kind),root
    assert np.all(out['scale']>0)
    # UE imports (north,east,z) and yaw is clockwise in the metric frame.
    c,s = out['cos'],out['sin']
    def transform(coords, extent=False):
        x,y,z = (out['scale']*coords).T
        a,b = (np.abs(c),np.abs(s)) if extent else (c,s)
        return np.column_stack((a*x+b*y, a*y+(b if extent else -b)*x,z))
    center = out['xyz'] + transform((hi+lo)*.5)
    extent = transform((hi-lo)*.5,True)+.004
    return out,center-extent,center+extent

def build(out,report,check=False):
    t = time.perf_counter()
    vertices,triangles,nodes,inst,low,high = [],[],[],[],[],[]
    stats = collections.defaultdict(collections.Counter)
    source = hashlib.sha256()
    vertex_count = face_count = node_count = 0
    for file in sorted(MODEL.glob('*.json')):
        if file.stem.startswith('_') or file.stem=='Calibration': continue
        before = face_count
        for m in json.loads(file.read_bytes()).get('meshes',[]):
            kind = classify(m)
            if not kind: continue
            v,f = geometry(m,kind)
            xyz = v[f]
            tree,order = bvh(xyz.min(axis=1),xyz.max(axis=1),node_count,face_count)
            batch,l,h = placements(m,kind,node_count,tree[0]['lo'],tree[0]['hi'])
            vertices.append(v)
            triangles.append(f[order]+np.uint32(vertex_count))
            nodes.append(tree)
            inst.append(batch)
            low.append(l)
            high.append(h)
            vertex_count += len(v)
            face_count += len(f)
            node_count += len(tree)
            source.update(json.dumps(m,sort_keys=True).encode())
            stats[kind].update(meshes=1,faces=len(f),instances=len(batch),placed_faces=len(batch)*len(f))
        print(file.stem,face_count-before,'faces',flush=True)
    top,order = bvh(np.concatenate(low),np.concatenate(high),node_count,0,4)
    nodes.append(top)
    instances = np.concatenate(inst)[order]
    counts = dict(vertices=vertex_count,faces=face_count,nodes=node_count+len(top),instances=len(instances),root=node_count)
    assert set(KINDS[1:])==set(stats) and len(instances)>30000
    header = struct.pack('<4s7I',b'PVGC',1,*counts.values(),len(KINDS))
    sha = hashlib.sha256()
    data_len = 0
    if not check:
        out.parent.mkdir(parents=True,exist_ok=True)
        temp = out.with_suffix('.writing')
        dest = temp.open('wb')
    try:
        for buf in (header,*vertices,*triangles,*nodes,instances):
            part = memoryview(buf).cast('B')
            sha.update(part)
            data_len += len(part)
            if not check: dest.write(part)
    finally:
        if not check: dest.close()
    assert data_len==32+vertex_count*12+face_count*12+counts['nodes']*32+len(instances)*40
    record = dict(format=1,source=source.hexdigest(),sha256=sha.hexdigest(),bytes=data_len,
                  **counts,meshes=sum(a['meshes'] for a in stats.values()),
                  placed_faces=sum(a['placed_faces'] for a in stats.values()),by_kind=dict(sorted(stats.items())))
    if check:
        with out.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==record['sha256']
        assert record==json.loads(report.read_bytes())
    else:
        temp.replace(out)
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(json.dumps(record,indent=2)+'\n','utf8')
    print('PVG_COLLISION',counts,'bytes',data_len,'sha256',record['sha256'],'seconds',round(time.perf_counter()-t,2))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='Compare against the packaged collision data without writing files')
    build(OUTPUT,REPORT,parser.parse_args().check)
