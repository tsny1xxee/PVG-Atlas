"""Read back the shipped passenger files. No geometry-builder code is imported.
Compare every open mesh edge to the contour used for free walking. Test the
public surfaces against saved solid footprints, including corners and isolated holes.
"""
import collections, json, struct, zlib
from pathlib import Path
import numpy as np
import shapely as sh
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/'PVGAtlas/Content/PassengerData'
QA=ROOT/'Survey/Inside'
def load():
    raw=(PATH/'PVG_Walk.json').read_bytes()
    packed=(PATH/'PVG_Routes.bin').read_bytes()
    tag,nfloor,nstop,nportal,check=struct.unpack_from('<4sIIII',packed)
    w=json.loads(raw)
    assert tag==b'PVG2' and check==zlib.crc32(raw)
    assert (nfloor,nstop,nportal)==tuple(len(w[k]) for k in ('floors','spots','portals'))
    ints=np.frombuffer(packed,dtype='<i4')
    layout=ints[5:5+nfloor]
    cells=layout.sum()
    m=ints[5+nfloor:5+nfloor+9*cells].reshape(cells,9)
    stops=ints[5+nfloor+9*cells:-2*nportal]
    gates=ints[-2*nportal:].reshape(nportal,2)
    assert len(stops)==nstop
    return w,m,layout,stops,gates
def code(points):
    mm=np.rint(points*1000.).astype(np.int64)
    assert np.abs(mm).max()<2**23
    return mm[...,0]*(2**26)+mm[...,1]
def equal_edges(a,b):
    def canonical(edges):
        u=np.minimum(edges[:,0],edges[:,1])
        v=np.maximum(edges[:,0],edges[:,1])
        j=np.lexsort((v,u))
        return np.column_stack((u[j],v[j]))
    x=canonical(a);y=canonical(b)
    if x.shape==y.shape and np.array_equal(x,y):return 0
    # An endpoint from another ring can split a straight facade into two edges
    # during triangulation. Compare the exact sets of points and integer-mm
    # lengths of the mismatches so that a missing span still fails this test.
    u=collections.Counter(map(tuple,x.tolist()));v=collections.Counter(map(tuple,y.tolist()))
    def linework(d):
        def pair(n):
            a=round(n/(2**26))
            return a,n-a*(2**26)
        return sh.MultiLineString([[pair(a),pair(b)] for a,b in d.elements()])
    first,second=linework(u-v),linework(v-u)
    assert sh.equals(first,second) and abs(first.length-second.length)<1.e-6,(first,second)
    return abs(len(x)-len(y))
def polygon(lines):
    if len(lines)==1:return sh.Polygon(np.array(lines[0]).reshape(-1,2))
    return sh.build_area(sh.MultiLineString([sh.LinearRing(np.array(z).reshape(-1,2)) for z in lines]))
def vet():
    w,m,layout,stops,ports=load()
    barriers=json.loads((QA/'Barriers.json').read_bytes())
    starts=np.r_[0,layout.cumsum()]
    routes=m[:,6:]
    points=m[:,:6].reshape(-1,3,2)*.001
    a=points[:,1]-points[:,0];b=points[:,2]-points[:,0]
    area=(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    assert np.all(area>0.)
    src=np.repeat(np.arange(len(m)),3)
    dst=routes.ravel()
    yes=dst>=0
    ns=src[yes];nd=dst[yes]
    assert np.all((routes[nd]==ns[:,None]).any(axis=1))
    floor_names=np.array([f['id'] for f in w['floors']])
    decks=np.repeat(floor_names,layout)
    assert np.array_equal(decks[ns],decks[nd])
    anchors=[(s['level'],s['p']) for s in w['spots']]+[(p[n],p[x]) for p in w['portals'] for n,x in (('src','p'),('dst','q'))]
    idx=np.r_[stops,ports.ravel()]
    assert list(decks[idx])==[k for k,t in anchors]
    assert np.all(sh.covers(sh.polygons(points[idx]),sh.points([p for k,p in anchors])))
    data=[]
    for i,f in enumerate(w['floors']):
        key=f['id']
        section=slice(starts[i],starts[i+1])
        tri=code(points[section])
        edge=np.stack((tri,np.roll(tri,-1,axis=1)),axis=2)
        open_edges=edge[routes[section]<0]
        xy=[np.array(z).reshape(-1,2) for z in f['loops']]
        rings=[code(z) for z in xy]
        expected=np.vstack([np.stack((z,np.roll(z,-1)),axis=1) for z in rings])
        expected=expected[expected[:,0]!=expected[:,1]]
        split=equal_edges(open_edges,expected)
        half=edge[routes[section]>=0]
        assert np.all(half[:,0]!=half[:,1])
        forward=half[:,0]<half[:,1]
        assert equal_edges(half[forward],half[~forward])==0
        poly=polygon(f['loops'])
        assert sh.is_valid(poly) and abs(poly.area-area[section].sum())<.001
        # A center inside a cabin fixture could be clear of its outlines while
        # still intersecting a solid. Intersect the footprint polygon itself.
        sh.prepare(poly)
        block=barriers[key]['barriers']
        solid=np.array([polygon(z) for tag,z in block],dtype=object)
        bad=np.flatnonzero(sh.intersects(poly,solid))
        assert len(bad)==0,(key,[(block[j][0],int(j)) for j in bad[:7]])
        rec=dict(layer=key,triangles=int(layout[i]),surface_m2=round(poly.area,3),
              boundaries=len(open_edges),controller_edges=len(expected),splits=split,rings=len(xy),obstacles=len(solid),conflicts=len(bad))
        data.append(rec)
        print(key,rec['boundaries'],'edges',len(solid),'barriers',len(bad),'intersections',flush=True)
    regions={}
    for name,keep in [('no_train',np.array([q['kind']!='train' for q in w['portals']])),('above',np.array([not (q['src'].endswith('B') or q['dst'].endswith('B')) for q in w['portals']])),('all',np.ones(len(ports),bool))]:
        extra=ports[keep]
        row=np.r_[ns,extra[:,0]];col=np.r_[nd,extra[:,1]]
        g=csr_matrix((np.ones(len(row),dtype=bool),(row,col)),shape=(len(m),len(m)))
        n,group=connected_components(g,connection='strong')
        if name=='all':assert n==1
        else:
            actual=collections.defaultdict(set)
            for j,k in enumerate(floor_names):
                if name=='above' and k.endswith('B'):continue
                actual[k[:2] if k.startswith('S') else 'terminals'].update(np.unique(group[starts[j]:starts[j+1]]).tolist())
            assert len(actual)==3 and all(len(v)==1 for v in actual.values())
            assert len(set.union(*actual.values()))==3
        regions[name]=int(n)
    result=dict(pass_checks=True,anchors=len(anchors),floors=data,components=regions,
             totals={k:sum(r[k] for r in data) for k in ['triangles','boundaries','controller_edges','splits','rings','obstacles','conflicts']})
    print('VERIFY',result['totals'],regions)
    (QA/'WalkSurface.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':vet()
