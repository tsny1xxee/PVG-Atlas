"""
PVG Atlas. One metre space for the Blender & Unreal exporters.
Binary vertex convention: X east (airport axes), Y north, Z up. 
UV0 is measured in metres. UV1–3 carry linear RGB, roughness, metallic and light output.
"""
from site_pvg import *
from collections import defaultdict
from functools import lru_cache
from itertools import chain
import struct, hashlib, random, gc, os
import mapbox_earcut as earcut

@lru_cache(maxsize=4000)
def mat(hexcode,rough=.64,metal=0.,glow=0.):
    if isinstance(hexcode,tuple):return hexcode
    c=hexcode.lstrip('#')
    return tuple(((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(rough,metal,glow)
def tint(col,f):
    a=mat(col)
    return tuple(x*f for x in a[:3])+a[3:]
def vadd(a,b):return a[0]+b[0],a[1]+b[1],a[2]+b[2]
def vsub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def vmul(a,k):return a[0]*k,a[1]*k,a[2]*k
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def unit(a):
    l=sqrt(a[0]**2+a[1]**2+a[2]**2)
    return vmul(a,1/max(1e-10,l))
def norm2(v):return v/max(1.e-9,np.linalg.norm(v))
def left(d):return np.array([-d[1],d[0]])
def join(p,z):return (p[0],p[1],z)
def helix(a,b,n):return np.linspace(a,b,n+1)
def tris(poly):
    for p in polys(clean(poly)):
        if p.area<.00001:continue
        rings=[np.array(b.coords)[:-1,:2] for b in [p.exterior,*p.interiors]]
        if len(rings[0])<3:continue
        try:
            xy=np.concatenate(rings)
            ends=np.cumsum([len(b) for b in rings],dtype=np.uint32)
            ti=earcut.triangulate_float64(xy,ends).reshape(-1,3)
            if len(ti):yield xy,ti
        except ValueError:
            if p.area>1:raise

def ortho(a,b):
    d=unit(vsub(b,a)); side=unit(cross((0,0,1) if abs(d[2])<.98 else (1,0,0),d))
    return side,cross(d,side)
def boxpts(o,u,v):
    p,q=vadd(o,u),vsub(o,u)
    return (vsub(q,v),vsub(p,v),vadd(p,v),vadd(q,v))

class Mesh:
    def __init__(self,scene,name,kind,dist,shadow,prefab):
        self.name=name;self.kind=kind;self.d=dist;self.shadow=shadow;self.prefab=prefab
        self.pts=[[],[]];self.cols=[[],[]];self.packs=[];self.sc=scene
    def tri(self,a,b,c,col):
        self.pts[0].extend((a,b,c)); self.cols[0].append(col)
    def quad(self,a,b,c,d,col):
        self.pts[1].extend((a,b,c,d)); self.cols[1].append(col)
    def ring(self,low,high,col,closed=True):
        for i in range(0 if closed else 1,len(low)):
            self.quad(low[i-1],low[i],high[i],high[i-1],col)
    def cuboid(self,base,top,col,basecap=True,topcol=None):
        self.ring(base,top,col)
        self.quad(*top,topcol or col)
        if basecap:self.quad(*base[::-1],col)
    def box(self,x,y,z,w,l,h,col,a=0,base=True,cap=None):
        # centred; local counter-clockwise radians
        u=(cos(a)*w/2,sin(a)*w/2,0);v=(-sin(a)*l/2,cos(a)*l/2,0)
        self.cuboid(boxpts((x,y,z-h/2),u,v),boxpts((x,y,z+h/2),u,v),col,base,cap)
    def rect(self,x,y,z,w,l,col,a=0):
        co,si=cos(a),sin(a)
        self.quad(*boxpts((x,y,z),(co*w/2,si*w/2,0),(-si*l/2,co*l/2,0)),col)
    def beam(self,a,b,w,h,col):
        side,top=ortho(a,b)
        u,v=vmul(side,w/2),vmul(top,h/2)
        self.cuboid(boxpts(a,u,v),boxpts(b,u,v),col)
    def strip(self,a,b,w,col,ofs=0):
        x,y=b[0]-a[0],b[1]-a[1]
        l=hypot(x,y)
        if l<1.e-5:return
        u=(-y/l,x/l,0)
        lo,hi=vmul(u,ofs-w/2),vmul(u,ofs+w/2)
        self.quad(vadd(a,lo),vadd(b,lo),vadd(b,hi),vadd(a,hi),col)
    def polyline(self,coords,z,w,col,ofs=0,closed=False):
        pts=np.asarray(coords)
        if len(pts)<2:return
        if pts.shape[1]==2:pts=np.c_[pts,np.full(len(pts),z)]
        else:pts=pts.copy().astype(float);pts[:,2]+=z
        pairs=rail_sides(pts,w,ofs,closed)
        if pairs is None:return
        l,h=pairs
        for i in range(1,len(l)):self.quad(l[i-1],l[i],h[i],h[i-1],col)
    def tube(self,a,b,r,col,n=8,r2=None,caps=True):
        if r2 is None:r2=r
        u,v=ortho(a,b)
        ray=[vadd(vmul(u,c),vmul(v,s)) for c,s in circle(n)]
        x=[vadd(a,vmul(t,r)) for t in ray]
        y=[vadd(b,vmul(t,r2)) for t in ray]
        self.ring(x,y,col)
        if caps:
            for k in range(2,n):
                self.tri(x[0],x[k],x[k-1],col)
                self.tri(y[0],y[k-1],y[k],col)
    def pole(self,x,y,z,h,r,col,n=8,r2=None,caps=True):
        self.tube((x,y,z),(x,y,z+h),r,col,n,r2,caps)
    def disc(self,x,y,z,r,col,n=16,ry=None):
        p=[(x+r*c,y+(ry or r)*s,z) for c,s in circle(n)]
        for k in range(2,n):self.tri(p[0],p[k-1],p[k],col)
    def face(self,g,z,col,down=False):
        for pts,t in tris(g):
            pp=[(x,y,z(x,y) if callable(z) else z) for x,y in pts]
            for i,j,k in t:
                self.tri(pp[i],pp[k] if down else pp[j],pp[j] if down else pp[k],col)
    def sides(self,g,bottom,top,col):
        for p in polys(g):
            for r in [p.exterior,*p.interiors]:
                pts=list(r.coords)[:-1]
                if (r.is_ccw) != (r==p.exterior):pts.reverse()
                self.ring([(x,y,bottom(x,y) if callable(bottom) else bottom) for x,y in pts],
                          [(x,y,top(x,y) if callable(top) else top) for x,y in pts],col)
    def extrude(self,g,b,t,col,cap=None,base=False):
        self.sides(g,b,t,col)
        self.face(g,t,cap or col)
        if base:self.face(g,b,col,True)
    def explicit(self,xyz,normals,uv,color,indices):
        xyz=np.asarray(xyz)
        if uv is None:uv=xyz[:,:2]
        if isinstance(color,(tuple,str)):color=np.tile(mat(color),(len(xyz),1))
        self.packs.append((np.column_stack((xyz,normals,uv,color)).astype('<f4'),np.asarray(indices,dtype='<u4').reshape(-1,3)))
    def pack(self):
        for j in range(2):
            if not self.pts[j]:continue
            n=3+j
            pts=np.asarray(self.pts[j],dtype=np.float64).reshape(-1,n,3)
            self.pts[j]=[]
            attrs=np.asarray([mat(c) for c in self.cols[j]],dtype=np.float32)
            self.cols[j]=[]
            crossv=np.cross(pts[:,1]-pts[:,0],pts[:,-1]-pts[:,0])
            if j==1:crossv+=np.cross(pts[:,2]-pts[:,1],pts[:,-1]-pts[:,1])
            k=np.linalg.norm(crossv,axis=1)
            norm=crossv/np.maximum(k,1.e-15)[:,None]
            axis=np.argmax(np.abs(norm),axis=1)
            uv=pts[:,:,:2].copy()
            uv[axis==0]=pts[axis==0][:,:,[1,2]]
            uv[axis==1]=pts[axis==1][:,:,[0,2]]
            idx=(np.arange(len(pts))[:,None]*n+np.array([0,1,2,0,2,3] if j else [0,1,2])).reshape(-1,3)
            self.explicit(pts.reshape(-1,3),norm.repeat(n,axis=0),uv.reshape(-1,2),attrs.repeat(n,axis=0),idx)
        if not self.packs:return
        vx=[];tri=[];offset=0
        for a,b in self.packs:
            vx.append(a);tri.append(b+offset);offset+=len(a)
        self.packs=[]
        arr=np.concatenate(vx);tt=np.concatenate(tri)
        if not np.isfinite(arr).all():raise ValueError('nonfinite '+self.name)
        pos=arr[:,:3];p=pos[tt]
        areas=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
        tt=tt[areas>1.e-7]
        if not len(tt):return
        if not self.prefab and len(tt)>105000:
            # A spatial split retains the shared metric frame.
            mask=np.argsort(p[areas>1.e-7].mean(axis=1)[:,int(np.argmax(np.ptp(pos,axis=0)))])
            for i,ids in enumerate(np.array_split(mask,ceil(len(tt)/85000))):
                ix,rev=np.unique(tt[ids].ravel(),return_inverse=True)
                self.write(arr[ix],rev.reshape(-1,3),f'_{i:02d}')
        else:self.write(arr,tt,'')
    def write(self,a,t,suffix):
        name=self.name+suffix
        path=OUT/'Geometry'/(name+'.pvg')
        path.parent.mkdir(parents=True,exist_ok=True)
        lo=a[:,:3].min(0);hi=a[:,:3].max(0)
        centre=(lo+hi)/2 if not self.prefab else np.zeros(3,dtype=float)
        centre=centre.round(2)
        a[:,:3]-=centre
        data=struct.pack('<4sII',b'PVGM',len(a),len(t))+a.astype('<f4',copy=False).tobytes()+t.astype('<u4',copy=False).tobytes()
        digest=hashlib.sha256(data).hexdigest()
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:path.write_bytes(data)
        self.sc.output.append(dict(name=name,material=self.kind,at=centre.tolist(),bbox=[lo.tolist(),hi.tolist()],dist=self.d,shadow=self.shadow,prefab=self.prefab,triangles=len(t),vertices=len(a),sha256=digest))

@lru_cache(None)
def circle(n):return [(cos(t*tau/n),sin(t*tau/n)) for t in range(n)]
def rail_sides(p,width,offset=0,closed=False):
    if len(p)<2:return None
    close=closed or np.linalg.norm(p[0,:2]-p[-1,:2])<1.e-5
    if close and np.linalg.norm(p[0,:2]-p[-1,:2])>1.e-5:p=np.vstack([p,p[0]])
    p=p[np.r_[True,np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)>.0001]]
    if len(p)<2:return None
    d=np.diff(p[:,:2],axis=0)
    normal=d[:,[1,0]]*np.array([-1.,1.])/np.linalg.norm(d,axis=1)[:,None]
    a=np.vstack([normal[-1 if close else 0],normal])
    b=np.vstack([normal,normal[0 if close else -1]])
    v=(a+b)/np.maximum(.22,1+(a*b).sum(1))[:,None]
    if p.shape[1]==3:v=np.c_[v,np.zeros(len(v))]
    return p+v*(offset-width/2),p+v*(offset+width/2)

def splitline(points,step,dash,start=0):
    pts=np.asarray(points)
    if len(pts)<2:return
    cum=np.r_[0,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
    if cum[-1]<.01:return
    u=np.arange(start,cum[-1]-.01,step)
    v=np.minimum(u+dash,cum[-1])
    a=np.column_stack([np.interp(u,cum,c) for c in pts.T])
    b=np.column_stack([np.interp(v,cum,c) for c in pts.T])
    yield from zip(a,b)
def sampleline(points,step,start=0):
    for a,b in splitline(points,step,.1,start):yield a,norm2(b-a)
class Scene:
    def __init__(self,tag):
        self.tag=tag; self.meshes={}; self.output=[]; self.places=defaultdict(list);self.info={}
    def mesh(self,name,kind='Finish',dist=0,shadow=True,prefab=False):
        assert re.match('^[a-zA-Z0-9_/]+$',name),name
        if name not in self.meshes:self.meshes[name]=Mesh(self,name,kind,dist,shadow,prefab)
        m=self.meshes[name];assert m.kind==kind and m.prefab==prefab,name
        return m
    def prefab(self,name,kind='Finish',dist=0,shadow=True):
        return self.mesh(name,kind,dist,shadow,True)
    def place(self,name,x,y,z=0,yaw=0,scale=(1.,1.,1.)):
        # yaw is positive clockwise from local north. Prefab nose points along Y.
        if isinstance(scale,(int,float)):scale=(scale,)*3
        self.places[name].append([round(float(v),5) for v in (x,y,z,yaw,*scale)])
    def flush(self):
        for name,m in list(self.meshes.items()):
            m.pack()
            del self.meshes[name]
        gc.collect()
    def save(self):
        self.flush()
        for a in self.output:
            if a['prefab']:a['placements']=self.places.get(a['name'],[])
        data=dict(group=self.tag,meshes=self.output,metadata=self.info)
        (OUT/(self.tag+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=None),encoding='utf8')
        print(self.tag,len(self.output),'assets,',sum(m['triangles'] for m in self.output),'unique triangles,',sum(len(a) for a in self.places.values()),'instances',flush=True)

# Vector lettering is emitted as geometry. It depends on local installed fonts only while building.
@lru_cache(6)
def fontwork(fname):
    from fontTools.ttLib import TTFont
    f=TTFont(str(Path(os.environ['WINDIR'])/'Fonts'/fname),fontNumber=0)
    return f,f.getGlyphSet(),f.getBestCmap()
@lru_cache(512)
def glyph(c,fname):
    from fontTools.pens.basePen import BasePen
    class Pen(BasePen):
        def __init__(self,s):super().__init__(s);self.paths=[]
        def _moveTo(self,p):self.paths.append([p])
        def _lineTo(self,p):self.paths[-1].append(p)
        def _qCurveToOne(self,p1,p2):
            p0=self.paths[-1][-1]
            for t in (.25,.5,.75,1.):self._lineTo(tuple((1-t)**2*u+2*(1-t)*t*v+t*t*w for u,v,w in zip(p0,p1,p2)))
        def _curveToOne(self,p1,p2,p3):
            p0=self.paths[-1][-1]
            for t in (.2,.4,.6,.8,1.):self._lineTo(tuple((1-t)**3*u+3*t*(1-t)**2*v+3*t*t*(1-t)*w+t**3*r for u,v,w,r in zip(p0,p1,p2,p3)))
    f,gs,cmap=fontwork(fname);name=cmap.get(ord(c),'.notdef');pn=Pen(gs)
    gs[name].draw(pn)
    shape=Polygon()
    for p in pn.paths:
        if len(p)>=3:shape=shape.symmetric_difference(clean(Polygon(p)))
    triangles=[]
    for pt,tr in tris(shape):
        for x in pt[tr]:triangles.append(x)
    return np.array(triangles).reshape((-1,3,2)),gs[name].width
@lru_cache(2200)
def labelmesh(txt,font):
    out=[];dx=0
    for ch in txt:
        a,advance=glyph(ch,font)
        if len(a):out.append(a+[dx,0])
        dx+=advance
    v=np.concatenate(out)
    lo,hi=v.min((0,1)),v.max((0,1))
    return (v-(hi+lo)/2)/np.maximum(hi-lo,.01)
def letters(mesh,txt,mid,u,v,col,font='arialbd.ttf'):
    if not txt.strip():return
    a=labelmesh(txt,font)
    p=np.asarray(mid)+a[:,:,0,None]*np.array(u)+a[:,:,1,None]*np.array(v)
    for b in p:mesh.tri(*b,col)
def axistext(mesh,txt,mid,w,h,col,angle=0,font='arialbd.ttf'):
    letters(mesh,txt,mid,(w*cos(angle),w*sin(angle),0),(-h*sin(angle),h*cos(angle),0),col,font)

if __name__=='__main__':
    s=Scene('Calibration')
    c=s.mesh('Calibration/MetricFrame')
    c.box(1,2,3,1,2,3,mat('f25c38'))
    s.mesh('Calibration/OneMetre').box(0,0,.5,1,1,1,mat('b2ded9'))
    for r0 in runways:
        m=s.mesh('Calibration/R'+r0.ref.replace('/','_'),'Slabs',0,False)
        m.face(r0.polygon,0,mat('a39489'))
    letters(s.mesh('Calibration/TestLettering'),'上海浦东 PVG',(0,0,0),(24,0,0),(0,2,0),mat('ffffff'),'simhei.ttf')
    s.save()
