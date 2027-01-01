"""Reuse the owner's original aircraft meshes in local coordinates, without any exhibition layout."""
from geometry import *
from scipy.spatial import ConvexHull
from shapely import affinity
FLEET=DATA/'Fleet'
records={a['id']:a for a in json.loads((FLEET/'manifest.json').read_text('utf8'))['assets'] if (FLEET/a['file']).exists()}
profiles=json.loads((FLEET/'airframe_parameters.json').read_text('utf8'))
def xy(yaw):
    a=radians(yaw)
    return np.array([cos(a),-sin(a)]),np.array([sin(a),cos(a)])
def fromlocal(a,origin,yaw):
    r,n=xy(yaw)
    return np.asarray(origin[:2])+r*a[0]+n*a[1]
def material(m):
    f=m['pbrMetallicRoughness']
    rgb=f['baseColorFactor'][:3]
    glow=3.72 if m.get('emissiveFactor') else (.48 if m['name']=='HiViz' else 0.)
    return tuple(rgb)+(f.get('roughnessFactor',.48),f.get('metallicFactor',.15),glow)
def as_local(pts):
    return pts[:,[0,2,1]]*np.array([1.,-1.,1.])
def primitives(key):
    info=records[key]
    data=(FLEET/info['file']).read_bytes()
    assert hashlib.sha256(data).hexdigest()==info['sha256'],key
    n=struct.unpack_from('<I',data,12)[0]
    src=json.loads(data[20:20+n])
    raw=data[28+n:]
    def array(i):
        a=src['accessors'][i];b=src['bufferViews'][a['bufferView']]
        assert not b.get('byteStride')
        L={'SCALAR':1,'VEC3':3,'VEC2':2}[a['type']]
        dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        return np.frombuffer(raw,dtype=dtype,count=L*a['count'],offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,L)
    def emit(i,origin):
        node=src['nodes'][i]
        assert not any(k in node for k in ['matrix','rotation','scale'])
        p=origin+node.get('translation',[0.,0.,0.])
        if 'mesh' in node:
            for m in src['meshes'][node['mesh']]['primitives']:
                a=m['attributes'];idx=array(m['indices']).reshape(-1,3)
                pt=as_local(array(a['POSITION'])+p)
                norm=as_local(array(a['NORMAL']))
                uv=array(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None
                yield node['name'],pt,norm,uv,material(src['materials'][m['material']]),idx
        for k in node.get('children',[]):yield from emit(k,p)
    for i in src['scenes'][src.get('scene',0)]['nodes']:yield from emit(i,np.zeros(3))
@lru_cache(None)
def shape2(key):
    # Union convex hulls of individual authored mesh pieces. Split wing/tail halves before taking hulls.
    if not key.startswith('AC_'):
        (u,v,_),(x,y,_)=records[key]['bounds_m']
        return box(u,v,x,y)
    bits=[]
    for name,p,*rest in primitives(key):
        if 'wheel' in name.lower():continue
        for side in [-1,1]:
            x=p[(p[:,0]*side>=-.005),:2]
            if len(x)<3:continue
            try:i=ConvexHull(x).vertices
            except Exception:continue
            bits.append(Polygon(x[i]))
    return sh.union_all(bits).buffer(.13,quad_segs=2).simplify(.09)
def outline(key,origin,yaw):
    r,n=xy(yaw)
    return affinity.affine_transform(shape2(key),[r[0],n[0],r[1],n[1],origin[0],origin[1]])
def import_fleet(s):
    info={}
    for k,record in records.items():
        category='aircraft' if k.startswith('AC_') else 'vehicle' if k.startswith('GSE') else 'person'
        name='Fleet/'+k
        m=s.prefab(name,'Finish',{'aircraft':0,'vehicle':1610,'person':420}[category])
        pts=[]
        import aircraft_trim
        if category=='aircraft':
            pts.append(aircraft_trim.trim(m,record,profiles[record['type']]).reshape(-1,3))
        for node,p,norm,uv,rgb,idx in primitives(k):
            if node in aircraft_trim.OMIT:continue
            if node=='Tailfin_paint':
                for tri in p[idx]:m.tri(*tri,rgb)
            else:
                if node=='Original_fin_graphic':
                    p=p.copy();p[:,0]+=np.sign(p[:,0])*.017
                m.explicit(p,norm,uv,rgb,idx)
            pts.append(p)
        pts=np.concatenate(pts)
        bounds=np.array([pts.min(0),pts.max(0)])
        mx=float(np.max(np.abs(bounds-np.array(record['bounds_m']))))
        assert mx<.025,(k,mx)
        info[k]=dict(source='Data/Fleet/'+record['file'],sha256=record['sha256'],bounds_m=bounds.round(5).tolist(),bounds_max_abs_m=mx)
    s.info['fleet']=info
def render_height(key,ground=.044):
    return ground-records[key]['bounds_m'][0][2]
if __name__=='__main__':
    s=Scene('test')
    import_fleet(s)
    for k in records:
        print(k,round(shape2(k).area),np.round(shape2(k).bounds,2))
