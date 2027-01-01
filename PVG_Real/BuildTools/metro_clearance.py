"""Cut the eight sloping public shafts through pre-existing PVGM sheets.
Clip convex polygons in site coordinates, keeping UVs and every vertex attribute.
All output is regenerated from original sources, never from successive triangle cuts.
"""
import argparse, hashlib, json, struct
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'Model'
QA=ROOT/'Survey'/'Inside'
ORIG=MODEL/'BeforeShafts'

def region(s,narrow=False):
    x,y,z=s['x'],s['y'],s['z']
    direction=s['dir']
    k=s['rise']/s['run']
    # 0 <= ax+by+cz+d describes the inside of the inclining passage.
    width=1.94 if narrow else 2.309
    ceiling=2.74 if narrow else 4.144
    lead=s['start']
    floor=.38 if narrow else -.247
    ylo=lead if narrow else .869
    yhi=s['reach']-(1.42 if narrow else .123)
    planes=[[1,0,0,width-x],[-1,0,0,width+x],
            [0,direction,0,-direction*y-ylo],[0,-direction,0,direction*y+yhi],
            [0,-k*direction,1,k*(direction*y+lead)-z-floor],
            [0,k*direction,-1,z+ceiling-k*(direction*y+lead)]]
    return np.array(planes,float)

def cut(mesh,buf,flights,narrow=False):
    magic,n,t=struct.unpack_from('<4sII',buf)
    assert magic==b'PVGM'
    xyz=np.frombuffer(buf,'<f4',n*14,12).reshape(n,14).astype(float)
    xyz[:,:3]+=mesh['at']
    tri=np.frombuffer(buf,'<u4',3*t,12+56*n).reshape(t,3)
    count=0
    events=[]
    for s in flights:
        rr=region(s,narrow)
        val=xyz[:,:3]@rr[:,:3].T+rr[:,3]
        ids=np.flatnonzero(np.all(val[tri].max(axis=1)>.00035,axis=1))
        if not len(ids):continue
        removed=[];verts=[];faces=[]
        for idx in ids:
            inside=xyz[tri[idx]]
            outside=[]
            for plane in rr:
                ds=inside[:,:3]@plane[:3]+plane[3]
                if ds.min()>=-1.e-7:continue
                if ds.max()<=1.e-7:
                    inside=[];break
                positive=[];negative=[]
                for i in range(len(inside)):
                    p,q=inside[i-1],inside[i]
                    a,b=ds[i-1],ds[i]
                    if (a<0)!=(b<0):
                        point=p+(q-p)*(a/(a-b))
                        positive.append(point);negative.append(point)
                    (positive if b>=0 else negative).append(q)
                if len(negative)>=3:outside.append(negative)
                inside=np.array(positive)
                if len(inside)<3:break
            if len(inside)<3:continue
            area=np.linalg.norm(np.cross(inside[1:-1,:3]-inside[0,:3],inside[2:,:3]-inside[0,:3]),axis=1).sum()
            if area<.000001:continue
            removed.append(idx)
            for poly in outside:
                base=len(xyz)+len(verts)
                verts.extend(poly)
                for i in range(2,len(poly)):
                    edge=np.cross(poly[i-1][:3]-poly[0][:3],poly[i][:3]-poly[0][:3])
                    if np.linalg.norm(edge)>3.e-7:faces.append([base,base+i-1,base+i])
        if not removed:continue
        count+=len(removed)
        events.append([s['city']+s['flow'],len(removed)])
        tri=np.delete(tri,removed,axis=0)
        if faces:
            xyz=np.vstack([xyz,np.array(verts)])
            tri=np.vstack([tri,np.asarray(faces,dtype='<u4')])
    if not count:return mesh,buf,[]
    keep,rev=np.unique(tri.ravel(),return_inverse=True)
    xyz=xyz[keep]
    tri=rev.reshape(-1,3)
    m=mesh.copy()
    m['bbox']=[xyz[:,:3].min(0).tolist(),xyz[:,:3].max(0).tolist()]
    xyz[:,:3]-=m['at']
    b=struct.pack('<4sII',b'PVGM',len(xyz),len(tri))+xyz.astype('<f4').tobytes()+tri.astype('<u4').tobytes()
    m.update(vertices=len(xyz),triangles=len(tri),sha256=hashlib.sha256(b).hexdigest())
    return m,b,events

def needed(m,s):
    lo,hi=m['bbox'];x=s['x'];y=s['y'];q=y+s['dir']*s['reach']
    return lo[0]<x+2.32 and hi[0]>x-2.32 and lo[1]<max(y,q) and hi[1]>min(y,q) and hi[2]>s['z']-.6 and lo[2]<s['z']+s['rise']+3.9

def make(check=False):
    paths=json.loads((QA/'Metro.json').read_bytes())['shafts']
    assert len(paths)==8
    report={};meshes=0
    for doc in sorted(MODEL.glob('*.json')):
        if doc.stem.startswith('_') or doc.stem=='Calibration':continue
        scene=json.loads(doc.read_bytes())
        touched=False
        for i,m in enumerate(scene['meshes']):
            name=m['name']
            if m['prefab']:continue
            if name.startswith('Inside/') and name.split('/')[1].endswith('B'):
                if name.split('/')[-1].startswith(('Escalator_', 'APM', 'Shaft_', 'Platform_Way')):continue
            flights=[s for s in paths if needed(m,s)]
            if not flights:continue
            file=MODEL/'Geometry'/(name+'.pvg')
            original=ORIG/(name+'.pvg')
            desc=original.with_suffix('.json')
            buf=file.read_bytes()
            assert m['sha256']==hashlib.sha256(buf).hexdigest(),name
            meshes+=1
            if desc.exists() and original.exists() and not check:
                meta=json.loads(desc.read_bytes())
                if m['sha256']==meta['result']:
                    m=meta['base'];buf=original.read_bytes()
            new,data,events=cut(m,buf,flights,check)
            if not events:continue
            print(name,events,flush=True)
            report[name]=events
            if not check:
                if doc.stem!='Interior':
                    original.parent.mkdir(parents=True,exist_ok=True)
                    original.write_bytes(buf)
                    desc.write_text(json.dumps(dict(base=m,result=new['sha256'])),'utf8')
                scene['meshes'][i]=new
                file.write_bytes(data);touched=True
        if touched:doc.write_text(json.dumps(scene,ensure_ascii=False),'utf8')
    print('PVG_CUT inspected',meshes,'meshes with crossings',len(report),flush=True)
    if check:assert not report,report
    else:(QA/'MetroOpenings.json').write_text(json.dumps(report,indent=2),'utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true')
    opts=p.parse_args()
    make(opts.check)
    if not opts.check:make(True)
