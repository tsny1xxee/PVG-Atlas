"""Compile the same rounded walk contours used by the controller into a compact surface graph.
Exact shared edges, non-negative space only. No grid approximation for narrow passages.
"""
from inside.core import *
from inside.audit import drawn
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
import time,zlib
ROUTE=RDATA/'PVG_Routes.bin'

def triangulate(p,z,start,anchors):
    tris=sh.constrained_delaunay_triangles(p)
    geo=sh.get_parts(tris)
    points=sh.get_coordinates(geo).reshape(-1,4,2)[:,:3]
    # Keep integer millimetres. This prevents floating point disagreement on tiled boundaries.
    mm=np.rint(points*1000.).astype(np.int64)
    assert np.abs(points*1000.-mm).max()<.0001
    first=mm[:,1]-mm[:,0];second=mm[:,2]-mm[:,0]
    area=first[:,0]*second[:,1]-first[:,1]*second[:,0]
    assert abs(p.area-np.abs(area).sum()/2e6)<.001
    assert np.all(area!=0)
    neg=area<0
    mm[neg]=mm[neg,::-1]
    n=len(mm)
    ii=mm[:,:,0]+mm[:,:,1]*(1<<25)
    assert np.abs(mm).max()<(1<<24)
    x=ii.ravel();y=np.roll(ii,-1,axis=1).ravel()
    lo=np.minimum(x,y);hi=np.maximum(x,y)
    ids=np.lexsort((hi,lo));a=ids[:-1];b=ids[1:]
    share=(lo[a]==lo[b])&(hi[a]==hi[b])
    a=a[share];b=b[share]
    assert np.all(x[a]==y[b]) and np.all(y[a]==x[b])
    nexts=np.full(n*3,-1,np.int32)
    nexts[a]=start+b//3;nexts[b]=start+a//3
    pairs=np.hstack((a,b))
    assert len(set(pairs))==len(pairs)
    links=np.column_stack((pairs//3+start,nexts[pairs]))
    body=np.column_stack((mm.reshape(n,6),nexts.reshape(n,3))).astype('<i4')
    tree=sh.STRtree(geo)
    for node,pt in anchors:
        num=tree.query(Point(pt),predicate='covered_by')
        if not len(num):raise ValueError(('no route cell',node,pt,z))
        node[0]=int(min(num))+start
    return body,links
def make():
    t=time.perf_counter()
    raw=(RDATA/'PVG_Walk.json').read_bytes()
    data=json.loads(raw)
    slots=collections.defaultdict(list)
    def locate(d,p):
        key=[-1];slots[d].append((key,p));return key
    stops=[locate(m['level'],m['p']) for m in data['spots']]
    portals=[(locate(d['src'],d['p']),locate(d['dst'],d['q'])) for d in data['portals']]
    edges=[];counts=[];records=[];n=0
    for key,(p,z) in drawn().items():
        cells,links=triangulate(p,z,n,slots[key])
        counts.append(len(cells));n+=len(cells)
        records.append(cells);edges.append(links)
    xtra=[(q[0],r[0]) for q,r in portals]
    assert all(q[0]>=0 for q in stops)
    if xtra:edges.append(np.array(xtra,dtype=int))
    ij=np.vstack(edges)
    net=csr_matrix((np.ones(len(ij),dtype=np.uint8),(ij[:,0],ij[:,1])),shape=(n,n))
    k,ids=connected_components(net,directed=True,connection='strong')
    bound=set(int(ids[q[0]]) for q in stops)
    print('Guide net',n,'cells',len(ij),'edges',k,'components',len(bound),'with destinations',flush=True)
    assert len(bound)==1 and k==1,(k,len(bound),np.bincount(ids))
    with ROUTE.with_suffix('.tmp').open('wb') as fp:
        fp.write(struct.pack('<4sIIII',b'PVG2',len(records),len(stops),len(portals),zlib.crc32(raw)))
        fp.write(np.asarray(counts,dtype='<i4').tobytes())
        for a in records:fp.write(a.tobytes())
        fp.write(np.asarray(stops,dtype='<i4').tobytes())
        fp.write(np.asarray(xtra,dtype='<i4').tobytes())
    ROUTE.with_suffix('.tmp').replace(ROUTE)
    file_json(BUILD/'Routes.json',dict(cells=n,links=len(ij),components=int(k),stops=len(stops),landings=len(xtra),floors=counts,bytes=ROUTE.stat().st_size),True)
    print('Surface guide ready %.2fs'%(time.perf_counter()-t),flush=True)
if __name__=='__main__':make()
