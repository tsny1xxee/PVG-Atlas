"""Construction primitives shared between the mesh, passenger graph and route proofs.
Local axes: +u reads left to right on the face of a sign, +v is away from its reader.
Rotation is CCW from the site x/y axes, in degrees. The importer uses clockwise yaw.
"""
from geometry import *
from shapely import affinity as af
from shapely.geometry import MultiPoint
from shapely.ops import nearest_points
import itertools
from dataclasses import dataclass

BUILD=QA/'Inside'
BUILD.mkdir(exist_ok=True)
RDATA=ROOT/'PVGAtlas'/'Content'/'PassengerData'
RDATA.mkdir(exist_ok=True)
rng=random.Random(260124)
STONE=mat('bcb6aa',.235,.07)
IVORY=mat('edeadf',.41,.08)
WHITE=mat('fafaf5',.29,.12)
MIST=mat('c7d0d3',.28,.45)
STEEL=mat('939ca4',.24,.71)
CHROME=mat('c5ced1',.175,.84)
BASE=mat('555c60',.34,.53)
DARK=mat('23272b',.505,.19)
RUBBER=mat('171a1c',.72,.03)
BLUE=mat('112962',.35,.125)
SKY=mat('0968aa',.39,.14)
TEAL=mat('27747b',.43,.06)
GOLD=mat('fbba2a',.39,.2)
BRASS=mat('cc9551',.26,.58)
OAK=mat('c7925e',.52,.03)
WALNUT=mat('80553e',.46,.06)
GLAZE=mat('92c8c9',.16,.34,.15)
LED=mat('fff2d8',.26,0,5.1)
COOL=mat('e0f4ff',.22,0,5.)
SIGN=mat('fffdfa',.38,0,1.15)
RED=mat('c53530',.35,.07)
GREEN=mat('3c9875',.37,.15)
NAVY=mat('132542',.39,.31)
PAPER=mat('dddcd3',.79,.01)
GRAPH=mat('42454a',.44,.39)
MATERIAL={'m':'Walk','floor':'WalkTile','carpet':'WalkCarpet','wood':'WalkOak','panel':'WalkCeiling','glass':'WalkGlass','lamp':'WalkLamp','line':'WalkTactile','people':'WalkPeople','roll':'WalkMove','leaf':'WalkLeaf','slider':'WalkDoor','sky':'WalkSky','water':'WalkWater','flat':'WalkFlat','runner':'WalkPace','ocean':'WalkOcean'}
LIMIT={'m':160,'floor':620,'wood':220,'glass':170,'lamp':260,'people':85,'panel':520,'line':95,'leaf':68,'roll':145,'sky':570,'flat':130,'carpet':250,'slider':140,'runner':120}
S=Scene('Interior')
ASSETS={}
FLOORS={}
LINKS=[]
LOCATIONS=[]
LIGHTS=[]
TRACKS=[]
ACTIVITY=[]
LABELS=[]
CONFLICTS=[]
MEASURE=[]
CTR=collections.Counter()
busStops=[]
GAINS={}
EYE=1.645
def vec(x,y=None):return np.array(x if y is None else [x,y],float)
def triple(x,y,z):return (float(x),float(y),float(z))
def pair(v):return [round(float(f),4) for f in v[:2]]
def bearing(d):return degrees(atan2(d[0],d[1]))
def right(a):return np.array([cos(radians(a)),sin(radians(a))])
def bounds(x,y,w,l,a=0,r=0):
    g=box(-w*.5,-l*.5,w*.5,l*.5)
    if r>0:
        k=min(w*.49,l*.49,r)
        g=g.buffer(-k,join_style=2).buffer(k,quad_segs=4)
    if a:g=af.rotate(g,a,origin=(0.,0.))
    return af.translate(g,x,y)
def trimgeo(g,eps=.0001):
    return sh.set_precision(clean(g),eps,mode='valid_output')
def merged(geoms):
    return sh.union_all([g for g in geoms if g is not None and not g.is_empty],grid_size=.0005)
def cubearray(p,d,w,h):
    u=norm2(vec(d))*w*.5;v=left(norm2(vec(d)))*h*.5
    return Polygon([p-u-v,p+u-v,p+u+v,p-u+v])
def drift(xs):return [k*(1-res)+l*res for k,l in zip(xs,xs[1:]) for res in (.0,.5)]+[xs[-1]]
def rounded(x,y,w,l,r):return bounds(x,y,w,l,0,r)
def arcpts(x,y,r,lo,hi,n):
    return [np.array([x+cos(a)*r,y+sin(a)*r]) for a in np.linspace(radians(lo),radians(hi),n+1)]
def rail(mesh,pts,z,r,col=STEEL,n=8,caps=False):
    for a,b in zip(pts,pts[1:]):
        if np.linalg.norm(np.array(b)-a)>.002:mesh.tube(join(a,z),join(b,z),r,col,n,caps=caps)
def pathbeam(mesh,pts,z,w,h,col):
    for a,b in zip(pts,pts[1:]):mesh.beam(join(a,z),join(b,z),w,h,col)
def patch(mesh,g,z,col,sz=45,down=False):
    if g.is_empty:return
    x,y,u,v=g.bounds
    if sz<=0 or max(u-x,v-y)<=sz:mesh.face(g,z,col,down);return
    sh.prepare(g)
    for lx in np.arange(x,u,sz):
        for ly in np.arange(y,v,sz):
            b=box(lx,ly,lx+sz,ly+sz)
            if g.intersects(b):mesh.face(g.intersection(b),z,col,down)
def wallface(mesh,p,q,z,h,col):
    mesh.quad(join(p,z),join(q,z),join(q,z+h),join(p,z+h),col)
def dotpole(mesh,x,y,z,h,r,col,sides=24):
    # Smooth normals along cylindrical shaft.
    c=np.asarray(circle(sides))
    a=np.column_stack((x+c[:,0]*r,y+c[:,1]*r,np.full(sides,z)))
    pts=np.vstack([a,a+[0,0,h]])
    normal=np.c_[np.vstack([c,c]),np.zeros(2*sides)]
    i=np.arange(sides);j=(i+1)%sides
    faces=np.vstack((np.c_[i,j,j+sides],np.c_[i,j+sides,i+sides]))
    mesh.explicit(pts,normal,None,col,faces)
def form(mesh,rows,col,n=24,closed=False):
    # rows of (x,y,z,rx,ry), capped elliptical loft with profile normals.
    c=np.array(circle(n))
    rings=np.array([np.c_[x+c[:,0]*rx,y+c[:,1]*ry,np.full(n,z)] for x,y,z,rx,ry in rows])
    delta=np.gradient(rings,axis=0)
    deriv=np.roll(rings,-1,axis=1)-np.roll(rings,1,axis=1)
    ns=np.cross(deriv,delta)
    ns/=np.maximum(np.linalg.norm(ns,axis=2,keepdims=True),.0000001)
    i=np.arange(n*(len(rows)-1));j=i//n*n+(i+1)%n
    faces=np.vstack([np.c_[i,j,j+n],np.c_[i,j+n,i+n]])
    mesh.explicit(rings.reshape(-1,3),ns.reshape(-1,3),None,col,faces)
    if closed:
        for k in [0,-1]:
            x,y,z,rx,ry=rows[k]
            for i in range(n):mesh.tri((x,y,z),rings[k,i-1],rings[k,i],col)
def bevel(mesh,x,y,z,w,l,h,r,col,a=0,base=False):
    g=bounds(x,y,w,l,a,r)
    mesh.extrude(g,z-h/2,z+h/2,col,base=base)

class Parts:
    def __init__(self,id,limit=None,shadow=True):
        self.id=id
        self.limit=limit
        self.shadow=shadow
        self.items={}
        self.blocks=[]
    def use(self,kind='m'):
        if kind not in self.items:
            name='Inside/Kit/'+self.id+'_'+kind
            self.items[kind]=S.prefab(name,MATERIAL.get(kind,kind),self.limit or LIMIT.get(kind,120),self.shadow and kind not in ('lamp','glass','line','flat','slider') and not kind.startswith('Way'))
        return self.items[kind]
    @property
    def m(self):return self.use()
    def block(self,x,y,w,l,a=0,r=0):
        self.blocks.append(bounds(x,y,w,l,a,r))
    def sign(self,x,y,z,w,h,text,eng='',a=0,**options):
        from inside.board import paint
        paint(self,Frame(x,y,z,a),w,h,text,eng,**options)
    def group(self):
        return merged(self.blocks)
def kit(name,dist=None,shadow=True):
    q=Parts(name,dist,shadow)
    assert name not in ASSETS,name
    ASSETS[name]=q
    return q

@dataclass
class Frame:
    x:float
    y:float
    z:float=0.
    a:float=0.
    def __post_init__(self):
        self.r=right(self.a);self.f=left(self.r);self.p=vec(self.x,self.y)
    def xy(self,u=0.,v=0.):
        return self.p+self.r*u+self.f*v
    def pt(self,u=0.,v=0.,h=0.):return join(self.xy(u,v),self.z+h)
    def shift(self,u=0.,v=0.,h=0.,a=0.):return Frame(*self.pt(u,v,h),self.a+a)
    def polygon(self,g,sx=1,sy=1):
        return af.affine_transform(g,[self.r[0]*sx,self.f[0]*sy,self.r[1]*sx,self.f[1]*sy,self.x,self.y])
    def box(self,mesh,u,v,z,w,l,h,col,angle=0,base=True,cap=None):
        mesh.box(*self.pt(u,v,z),w,l,h,col,radians(self.a+angle),base,cap)
    def rect(self,mesh,u,v,z,w,l,col):
        mesh.rect(*self.pt(u,v,z),w,l,col,radians(self.a))
    def pole(self,mesh,u,v,z,h,r,col,n=12,r2=None):
        mesh.pole(*self.pt(u,v,z),h,r,col,n,r2)
    def line(self,mesh,start,end,w,h,col):
        mesh.beam(self.pt(*start),self.pt(*end),w,h,col)
    def tube(self,mesh,start,end,r,col,n=10,r2=None):
        mesh.tube(self.pt(*start),self.pt(*end),r,col,n,r2)
    def shape(self,u,v,w,l,ang=0,r=0):
        return bounds(*self.xy(u,v),w,l,self.a+ang,r)
    def tolocal(self,p):
        d=vec(p)-self.p
        return vec(np.dot(d,self.r),np.dot(d,self.f))
    def place(self,asset,u=0,v=0,h=0,a=0,scale=1.):
        obj=ASSETS[asset]
        f=self.shift(u,v,h,a)
        sc=(scale,)*3 if isinstance(scale,(int,float)) else scale
        for m in obj.items.values():
            S.place(m.name,f.x,f.y,f.z,-f.a,sc)
        CTR[asset]+=1
        return f
    def sign(self,owner,u,v,z,w,h,text,eng='',a=0,**options):
        from inside.board import paint
        paint(owner,self.shift(u,v,z,a),w,h,text,eng,**options)
@dataclass
class Barrier:
    area:object
    tag:str
    test:bool=True
class Deck:
    def __init__(self,key,title,z,area,city,clear=4.7,kind='floor',tone=STONE):
        assert key not in FLOORS,key
        self.id=key;self.title=title;self.z=z;self.area=trimgeo(area);self.city=city;self.clear=clear
        self.kind=kind;self.tone=tone
        self.obstacles=[];self.holes=[];self.spaces=[];self.valid=[];self.avoid=[]
        self.planned=[];self.tracks=[];self.unlit=[];self.admit=[]
        self.slabs=self.area
        self.soffits=[]
        self.parts='Structure';self.mesh_names=set()
        FLOORS[key]=self
    def use(self,kind='m',group=None):
        group=group or self.parts
        name='Inside/'+self.id+'/'+group+'_'+kind
        shadow=kind not in ('glass','lamp','sky','slider','line','flat','roll') and not kind.startswith('Way')
        d=LIMIT.get(kind,175)
        if group in ('Shell','Framework','Vault','Wall','Deck','Mezz') and kind not in ('lamp','glass','line'):d=720
        self.mesh_names.add(name)
        return S.mesh(name,MATERIAL.get(kind,kind),d,shadow)
    @property
    def m(self):return self.use()
    def frame(self,x,y,a=0,dz=0):return Frame(x,y,self.z+dz,a)
    def limit(self,g,requested):
        for low,z in self.soffits:
            if requested>z and low.intersects(g):requested=z
        return requested
    def block(self,g,tag='structure',allow=False,check=False):
        if g.is_empty:return
        if check:self.inspect(g,tag)
        self.obstacles.append(Barrier(g,tag,not allow))
    def inspect(self,g,tag):
        for b in self.obstacles:
            if b.test and g.intersects(b.area) and (dv:=g.intersection(b.area).area)>.02:
                CONFLICTS.append([self.id,tag,b.tag,pair(g.centroid.coords[0]),round(dv,3)])
    def cut(self,g):
        self.holes.append(g)
        self.block(g,'Opening',True)
    def reserve(self,g):self.avoid.append(g)
    def can(self,g,gap=.15,inside=True):
        pad=g.buffer(gap,quad_segs=1) if gap else g
        if inside and not self.area.contains(pad):return False
        if not hasattr(self,'_tree') or len(self.obstacles)>self._stored+35 or len(self.avoid)!=self._na:
            self._tree=sh.STRtree([b.area for b in self.obstacles]+self.avoid)
            self._stored=len(self.obstacles);self._na=len(self.avoid)
        if len(self._tree.query(pad,predicate='intersects')):return False
        return all(not pad.intersects(b.area) for b in self.obstacles[self._stored:])
    def add(self,asset,x,y,a=0,dz=0,scale=1.,collide=True,fit=False,gap=.2,check=False):
        f=self.frame(x,y,a,dz)
        if asset in ('Totem0','Totem1'):
            east=2*int(x>115.)
            inter=int(self.id in ('T2M','S13','S23','S1M','S2M') or (y>600. and y<1431. and self.id not in ('T21','T2B') and (x<0 or x<490.)))
            if self.id in ('T23','T21') and x>510.:inter=1
            if east+inter:asset='Fids'+asset[-1]+str(east+inter)
        sc=(scale,)*3 if isinstance(scale,(int,float)) else scale
        obj=ASSETS[asset]
        if not hasattr(obj,'cached'):obj.cached=obj.group()
        if not obj.cached.is_empty:
            g=f.polygon(obj.cached,sc[0],sc[1])
            if fit and not self.can(g,gap):return None
            if collide:self.block(g,asset,check=check)
        if asset.startswith(('Bench','Lounge')) and collide:
            from inside.seating import register
            register(self,f,asset)
        return f.place(asset,scale=scale)
    def at(self,f,asset,u=0,v=0,a=0,dz=0,**options):
        return self.add(asset,*f.xy(u,v),f.a+a,f.z-self.z+dz,**options)
    def box(self,x,y,z,w,l,h,col,angle=0,kind='m',block=False,tag='case'):
        self.use(kind).box(x,y,self.z+z,w,l,h,col,radians(angle))
        if block:self.block(bounds(x,y,w,l,angle),tag)
    def sign(self,x,y,h,w,t,text,eng='',a=0,**options):
        self.frame(x,y,a).sign(self,0,0,h,w,t,text,eng,**options)
    def spot(self,x,y,h=3.85,r=8.,power=1.,rgb='fff0d5'):
        LIGHTS.append([self.id,*pair([x,y]),round(self.z+h,3),r,power,rgb])
    def mark(self,key,title,x,y,yaw=0,cat='point',pitch=0,dist=0,fov=83):
        assert key not in {a['id'] for a in LOCATIONS},key
        o=dict(id=key,title=title,level=self.id,p=pair((x,y)),yaw=float(yaw),pitch=float(pitch),type=cat,r=dist,fov=fov)
        LOCATIONS.append(o)
        return o
    def zone(self,g,title):self.spaces.append((g,title))
    def barrier(self,p,q,h=None,width=.22,col=IVORY,kind='panel',label='Wall',trim=True,check=False):
        base=self.use(kind,'Wall');h=h or self.clear+.13
        a=vec(p);b=vec(q)
        if np.linalg.norm(b-a)<.025:return
        base.beam(join(a,self.z+h/2),join(b,self.z+h/2),width,h,col)
        if trim:
            m=self.use('m','Wall')
            m.beam(join(a,self.z+.103),join(b,self.z+.103),width+.038,.206,STEEL)
            m.beam(join(a,self.z+h-.176),join(b,self.z+h-.176),width+.044,.047,BASE)
        self.block(LineString([a,b]).buffer(width/2,cap_style=2),label,True,check=check)
    def finish(self):
        if self.slabs.is_empty:return
        g=self.slabs.difference(merged(self.holes))
        patch(self.use(self.kind,'Deck'),g,self.z,self.tone,36)
        underside=self.use('panel','Deck')
        underside.sides(g,self.z-.32,self.z,MIST)
        patch(underside,g,self.z-.32,IVORY,42,True)
        for b in self.holes:
            assert b.area>0.
    def window_rail(self,p,q,z=.91):
        m=self.use('m','Wall')
        a,b=vec(p),vec(q);l=np.linalg.norm(a-b)
        m.tube(join(a,self.z+z),join(b,self.z+z),.045,STEEL,9)
        for pos in np.linspace(a,b,ceil(l/2.43)+1):m.pole(*pos,self.z,z,.038,STEEL,6)
        self.block(LineString([a,b]).buffer(.05),'handrail',True)
def link(a,p,b,q,name,other,kind='lift',duration=1.75,angle=0,angle2=None,range=2.,reverse=True,info='',mid=()):
    assert a.id!=b.id or kind=='train'
    def add(u,pt,v,qt,t,hd,hd2):
        LINKS.append(dict(src=u.id,dst=v.id,p=pair(pt),q=pair(qt),title=t,kind=kind,duration=round(duration,3),
            enter=round(hd,3),exit=round(hd2,3),r=range,extra=info,mid=list(mid)))
    h2=angle if angle2==None else angle2
    add(a,p,b,q,name,angle,h2)
    if reverse:add(b,q,a,p,other,h2+180,angle+180)
def picture(deck,id,title,eye,focus,fov=80):
    v=vec(focus[:2])-eye[:2]
    mk=deck.mark('view'+str(id),title,*eye[:2],bearing(v),'view',degrees(atan2(focus[2]-eye[2],np.linalg.norm(v))),0,fov)
    mk['h']=eye[2]
    return mk
def file_json(path,data,pretty=False):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1 if pretty else None,allow_nan=False,separators=(',',':')),'utf8')

