"""Check passenger clearances independently of the route planner and the shaft cutter.
SAT between triangles and sheared boxes along every escalator lane and between
the two platform mouths on every track. Meshes and instance transforms come
directly from the same PVGM input that UE and Blender consume.
"""
import numpy as np
from pathlib import Path
import json,struct,hashlib
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'Survey/Inside'
MODEL=ROOT/'Model'
def read(f):return json.loads(f.read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()

def crossing(tri,radius):
    # Exact separating axes: box axes, triangle plane and nine cross products.
    keep=tri[(tri.min(1)<radius).all(1)&(tri.max(1)>-radius).all(1)]
    if not len(keep):return 0
    edges=keep-np.roll(keep,1,axis=1)
    axes=np.vstack([np.cross(edges[:,0],edges[:,1])[None,:,:],
                    *[np.cross(edges[:,i],e)[None,:,:] for e in np.eye(3) for i in range(3)]])
    projection=np.einsum('ijk,hik->hij',keep,axes)
    lim=np.einsum('hij,j->hi',np.abs(axes),radius)
    reject=(projection.min(2)>lim+1.e-8)|(projection.max(2)<-lim-1.e-8)
    return int(np.count_nonzero(~reject.any(0)))

def paths():
    g=read(ROOT/'PVGAtlas/Content/PassengerData/PVG_Walk.json')
    z={f['id']:f['z'] for f in g['floors']}
    links=[p for p in g['portals'] if p['kind']=='train']
    assert len(links)==160
    for p in g['portals']:
        if p['extra'] not in ('APMI','APMD'):continue
        a=np.r_[p['p'],z[p['src']]]
        b=np.r_[p['q'],z[p['dst']]]
        lead,run=p['mid']
        name=p['src']+'-'+p['dst']+'-'+p['extra'][-1]
        assert abs(a[0]-b[0])<.001 and abs(abs(a[1]-b[1])-run-2*lead)<.076
        start=a.copy();start[1]+=np.sign(b[1]-a[1])*lead
        end=b.copy();end[1]=start[1]+np.sign(b[1]-a[1])*run
        for u,v in [(a,start),(start,end),(end,b)]:
            yield name,u,v,(.293,.35,2.01)
    for terminal in ('T1B','T2B'):
        for side in (-1,1):
            selected=[p for p in links if p['src']==terminal and p['mid'][1]==side]
            assert len(selected)==20
            stops=[]
            for k in ['p','q']:
                pos=np.array([p[k] for p in selected])
                stops.append([pos[:,0].mean()+side*.103,pos[:,1].mean()])
            a,b=np.array(stops)
            ts=np.linspace(48.46/(a[1]-b[1]),1.-48.46/(a[1]-b[1]),39)
            def center(t):
                r=max(0.,min(1.,(min(t,1.-t)-.06)/.26))
                return np.array([a[0]+(b[0]-a[0])*t*t*(3.-2.*t),a[1]+(b[1]-a[1])*t,z[terminal]-4.5*r*r*(3.-2.*r)])
            for t,u in zip(ts,ts[1:]):
                yield terminal+('W' if side<0 else 'E'),center(t),center(u),(1.73,-.179,2.706)

def mesh_data(m):
    path=MODEL/'Geometry'/(m['name']+'.pvg')
    buf=path.read_bytes()
    assert hashlib.sha256(buf).hexdigest()==m['sha256']
    sig,n,k=struct.unpack_from('<4sII',buf)
    assert sig==b'PVGM'
    pt=np.frombuffer(buf,dtype='<f4',count=14*n,offset=12).reshape(n,14)[:,:3].astype(float)
    tr=np.frombuffer(buf,dtype='<u4',count=k*3,offset=12+n*56).reshape(-1,3)
    return pt,tr

def main():
    bounds=[];names=[];centres=[];shears=[];sides=[]
    for name,a,b,(w,z0,z1) in paths():
        bounds.append([np.minimum(a,b)+[-w,0,z0],np.maximum(a,b)+[w,0,z1]])
        names.append(name)
        centres.append((a+b)*.5+[0,0,(z0+z1)*.5])
        shears.append((a-b)/(a[1]-b[1]))
        sides.append([w,abs(a[1]-b[1])*.5,(z1-z0)*.5])
    bounds=np.array(bounds)
    assert len(set(names))==20
    hits=Counter();checked=0;contacts=0
    def compare(m,xyz,tri,ids):
        nonlocal checked,contacts
        for n in ids:
            checked+=1
            v=xyz-centres[n]
            v[:,0]-=v[:,1]*shears[n][0]
            v[:,2]-=v[:,1]*shears[n][2]
            contacts+=len(tri)
            bad=crossing(v[tri],np.asarray(sides[n]))
            if bad:hits[m['name']+' '+names[n]]+=bad
    for file in sorted(MODEL.glob('*.json')):
        if file.stem.startswith('_') or file.stem=='Calibration':continue
        for m in read(file)['meshes']:
            if m['prefab']:
                if not m['placements']:continue
                radius=np.linalg.norm(np.abs(m['bbox']).max(axis=0))
                q=np.array(m['placements'])
                rad=radius*q[:,4:].max(1)
                take=(q[:,2]-rad<15.)&(q[:,2]+rad>-8.25)
                take&=(np.abs(q[:,0]+266.)<rad+23.)|(np.abs(q[:,0]-541.)<rad+23.)
                cases=[]
                for point in q[take]:
                    r=radius*max(point[4:])
                    ids=np.flatnonzero(((bounds[:,1]>point[:3]-r)&(bounds[:,0]<point[:3]+r)).all(1))
                    if len(ids):cases.append((point,ids))
                if not cases:continue
                raw,t=mesh_data(m)
                for row,ids in cases:
                    x,y,h,yaw,sx,sy,sz=row
                    c,s=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
                    xyz=raw@np.array([[c*sx,-s*sx,0],[s*sy,c*sy,0],[0,0,sz]])+[x,y,h]
                    compare(m,xyz,t,ids)
            else:
                lo,hi=m['bbox']
                ids=np.flatnonzero(((bounds[:,1]>lo)&(bounds[:,0]<hi)).all(1))
                if not len(ids):continue
                raw,t=mesh_data(m)
                compare(m,raw+m['at'],t,ids)
    out=dict(lanes=16,tracks=4,segments=len(names),tested_mesh_segments=checked,triangle_tests=contacts,
             overlaps=dict(hits),source=digest(MODEL/'Interior.json'),walk=digest(ROOT/'PVGAtlas/Content/PassengerData/PVG_Walk.json'))
    (QA/'MetroClearance.json').write_text(json.dumps(out,indent=2),'utf8')
    print('METRO_CLEARANCE',checked,'tests',contacts,'faces',len(hits),'issues',hits.most_common(20))
    assert not hits
if __name__=='__main__':main()
