"""Portrait meshes fitted to the project's own G05C facial topology.

Use the original authored head, ears and hand geometry. Sculpt identity in a
canonical frame before applying pose. Eyes, lid loops, hair, brows, lashes,
and all accessories are drawn as geometry and share one instanced material.
"""
from inside.core import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from fleet import primitives,records
from functools import lru_cache
V=np.array
def clamp(a):return np.clip(a,0.,1.)
def smooth(t):
    t=clamp(t);return t*t*(3.-2*t)
def unitv(p):return p/np.maximum(1.e-11,np.linalg.norm(p,axis=-1,keepdims=True))
def ramp(a,b,t):
    t=np.asarray(t)
    return np.asarray(a)+t[...,None]*(np.asarray(b)-a)
def normals(p,f):
    a,b,c=p[f].transpose(1,0,2)
    w=np.cross(b-a,c-a)
    n=np.zeros_like(p,dtype=float)
    for j in range(3):np.add.at(n,f[:,j],w)
    return unitv(n)
def grid(r,n,closed=False,reverse=False):
    a=np.arange(n*(r-1))
    if not closed:a=a[a%n!=n-1]
    b=a//n*n+(a+1)%n
    f=np.vstack((np.c_[a,a+n,b+n],np.c_[a,b+n,b]))
    return f[:,::-1] if reverse else f
def bez(a,b,c,d,n):
    t=np.linspace(0,1,n)[:,None]
    return (1.-t)**3*V(a)+3.*t*(1-t)**2*V(b)+3.*t*t*(1-t)*V(c)+t**3*V(d)
def skincol(base,c,mask,factor=1.):
    base[:,:3]+=np.asarray(mask)[:,None]*factor*(np.asarray(mat(c)[:3])-base[:,:3])
def workmesh(name='section'):
    mesh=Mesh(None,name,'',0,False,False)
    mesh.out=[]
    mesh.write=lambda p,t,s:mesh.out.append((p,t))
    return mesh
def simple_strip(p,width,side=None):
    p=np.asarray(p,dtype=float);d=unitv(np.gradient(p,axis=0))
    v=unitv(np.cross(d,V([0.,1.,0.]) if side is None else np.asarray(side)))
    w=v*np.broadcast_to(width,(len(p),))[:,None]
    return np.stack([p-w,p+w],axis=1)
def rng(a,b,value):return a+(b-a)*value

@lru_cache(None)
def canonical():
    src=DATA/'Passenger/G05C_Concierge.glb'
    records.setdefault('G05C_Concierge',dict(file='../Passenger/'+src.name,sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
    data={a[0]:a[1:] for a in primitives('G05C_Concierge')}
    scale=np.max(data['Torso'][0][:,2])/1.463
    p,n,uv,c,ix=data['Face_neck_ears']
    p=p.copy()/scale
    n=normals(p,ix)
    k=(p[:,1]>.12)&(p[:,2]>1.59)
    if n[k,1].mean()<0:ix=ix[:,::-1];n=-n
    return p,n,ix
class Front:
    def __init__(self,p,ix):
        # Piecewise-linear height from the frontmost triangle at (x, z).
        # Exclude the mouth and eyeball socket interiors from the interpolation.
        t=p[ix];t=t[t[:,:,1].max(1)>.043]
        a,b,c=t.transpose(1,0,2)
        mat=np.stack([b-a,c-a],axis=2)[:,[0,2],:]
        mask=abs(np.linalg.det(mat))>1.e-11
        self.query=cKDTree(t[mask].mean(1)[:,[0,2]])
        self.origin=a[mask];self.inv=np.linalg.inv(mat[mask]);self.sy=np.stack([b-a,c-a],axis=2)[mask,1]
    def __call__(self,x,z):
        x,z=np.broadcast_arrays(x,z)
        points=np.c_[x.ravel(),z.ravel()]
        dist,ix=self.query.query(points,k=24)
        q=points[:,None,:]-self.origin[ix][:,:,[0,2]]
        v=np.einsum('nmij,nmj->nmi',self.inv[ix],q)
        y=self.origin[ix][:,:,1]+(self.sy[ix]*v).sum(2)
        keep=(v.min(2)>=-.0001)&(v.sum(2)<1.0001)
        y[~keep]=-1.
        h=y.max(1)
        fallback=(h<.02)
        if fallback.any():h[fallback]=self.origin[ix[fallback,:5],1].max(1)
        return h.reshape(x.shape)
@lru_cache(None)
def base_front():return Front(canonical()[0],canonical()[2])
if __name__=='__main__':
    s=base_front()
    for z in [1.652,1.647,1.644,1.642,1.640,1.638,1.636,1.634,1.632,1.63,1.628,1.626,1.623]:
        print('%04d'%round(z*1000),np.round(s(np.arange(.014,.057,.003),z)*1000,1))

class Portrait:
    """Morphs operate in metres so all the detail follows the same anatomy."""
    def __init__(self,k,j,moving=False,look=0):
        self.look=look
        self.relax=look in (4,6,8,9,11,13,14,15,16,17,18)
        self.coffee=look in (6,9,14,17)
        self.listening=look in (5,8,11,14,15,16)
        self.kind=k;self.number=j
        self.crew=k=='FlightCrew';self.staff=k in ('FlightCrew','Concierge','Dispatch')
        self.moving=moving
        self.id=(1+['FlightCrew','Concierge','Dispatch','PhoneGuest','Reader','Photographer','Ramp'].index(k))*100+j*13+int(moving)*55+359*look
        self.rng=r=np.random.default_rng(self.id)
        self.sitting=not moving and not self.staff and k!='Ramp' and j>=2
        self.female=(k=='FlightCrew' or k=='Concierge' or (k=='Dispatch' and not j) or
                     (k=='PhoneGuest' and j in (0,2,3,6)) or (k=='Photographer' and j in (1,3)) or
                     (k=='Reader' and j in (1,2)))
        if look:self.female=look in (1,3,5,6,8,10,11,12,14,16,17)
        self.age=39+(13 if k=='Reader' else 0)+int(r.integers(-14,12)) if not self.staff else 26+j*4
        if look:self.age=(36,42,29,24,33,41,65,19,35,28,48,58,32,27,46,19,54,66)[look-1]
        self.Asian=self.staff or self.id%5!=0
        # Explicit differences in width, cheekbone projection, jaw, eyelids,
        # mouth and complexion. Avoid simply tinting copies of the same face.
        self.grin=(.86 if j==0 else .72) if self.crew else .54 if self.staff else r.uniform(.01,.38)
        self.cheeks=r.uniform(.95,1.043) if not self.crew else (1.014 if j==0 else .965)
        self.chin=r.uniform(.92,1.066) if self.female else r.uniform(1.018,1.159)
        self.rx=(.922 if self.female else .993)*r.uniform(.975,1.023)
        self.rz=(.899 if self.female else .933)*r.uniform(.971,1.031)
        self.nasal=r.uniform(.822,.947) if self.female else r.uniform(.96,1.102)
        self.aperture=r.uniform(.862,.951) if self.female else r.uniform(.816,.974)
        self.turn=r.uniform(-11.7,11.7)
        self.tilt=r.uniform(-3.1,3.1)
        self.dip=r.uniform(-6.8,2.1)
        if k=='PhoneGuest':self.dip=-26.8 if not moving else -14.
        if k=='Reader':self.dip=-24.7 if not moving else (-12.7 if j==0 else -1.)
        if self.crew:self.dip=.18;self.turn=-4.73 if j else 1.95;self.tilt=2.27 if j else -1.684
        if k=='Concierge':self.turn=-3.;self.dip=-3.
        self.seated_scale=.982 if self.female else 1.
        self.stature=([.973,.993][j] if self.crew else .991 if self.staff else r.uniform(.938,1.) if self.female else r.uniform(.987,1.056))
        skin=(['c98a70','d59e82','bc7b61','c68a6c','b37156','9c5e47','dfa186','ab7257','c17f63'][int(r.integers(0,9))])
        if self.staff:skin=['cb8b73','ca886d','c79274','b87857'][(j+int(k=='Dispatch')*2)%4]
        if self.kind=='Concierge':skin='ce9277'
        self.skin=mat(skin,.521,.013)
        if k=='Reader' and not moving and j>1:self.turn=0.
        color=('211819','352221','3a231c','261c1b','1a1618','462d24','72574b','161719','291b1a')[int(r.integers(0,9))]
        if self.staff:color='281c1d' if j==0 else '361f19'
        if self.age>53:color='57504e' if j%2 else '675e55'
        self.hair=mat(color,.396,.063)
        self.style=('bun' if not j else 'part') if self.crew else 'bun' if self.staff and self.female else ('bob','part','long','bun','bob')[(self.id+j*3)%5] if self.female else ('short','wave','crop','side')[self.id%4]
        self.iris=mat(('51301d','38241c','4e3728','39251e','38251c','3d301d')[self.id%6],.18,.033)
        self.brow=mat('49302b' if self.female else '3a2c25',.582)
        self.has_glasses=(not self.staff and ((k=='Reader' and j%3!=2) or (k=='Photographer' and j==0) or k=='PhoneGuest' and j==5)) or k=='Dispatch' and j==1
        if look:
            self.style=('part','side','bun','wave','long','part','side','bob','short','long','bun','part','crop','bob','crop','long','bun','short')[look-1]
            self.has_glasses=look in (1,4,5,7,10,13,17,18)
            self.grin=r.uniform(.187,.678)
            self.chin*=r.uniform(.951,1.086)
            self.nasal*=r.uniform(.91,1.062)
            self.cheeks*=r.uniform(.958,1.045)
            self.rx*=r.uniform(.957,1.057)
            self.rz*=r.uniform(.962,1.033)
            if look in (4,14,15):self.skin=mat(('824c37' if look==4 else '935441' if look==15 else 'ab6647'),.568,.014)
            if look in (6,9,10,16):self.hair=mat(('735144','483d35','955e40','2c242d')[(6,9,10,16).index(look)],.43,.09)
            if look in (6,11):self.iris=mat('466155',.19,.052)
        if self.relax:
            self.turn=r.uniform(-22.,22.)
            self.dip=r.uniform(-8.,5.)
            self.tilt=r.uniform(-6.,5.)
        if k=='Ramp':
            self.style='crop'
            self.turn=(-16.,9.,18.)[j%3];self.dip=(-4.,2.,-8.)[j%3]
        self.part=[]
    def morph(self,p):
        x,y,z=p.T;u=np.abs(x)
        a=smooth((y-.046)/.041)
        def mask(w,cz,h,cx=0.):return np.exp(-((u-cx)/w)**2-((z-cz)/h)**2)
        def soft(v):return smooth((z-v)/.046)
        # Jaw angle, mandible and chin. The mandible is blended into the neck.
        width=(self.chin-1.)*mask(.058,1.547,.047,.060)
        width+=(self.cheeks-1.)*mask(.043,1.597,.046,.055)
        width+=(self.nasal-1.)*mask(.023,1.593,.026)*a
        width-=.09*smooth((u-.082)/.025)
        cheek=mask(.028,1.604,.025,.057)
        lips=mask(.037,1.564,.015)
        smile=self.grin*mask(.019,1.565,.018,.028)
        shift=.0047*cheek+.0022*mask(.051,1.655,.036,.038)*int(not self.Asian)
        shift-=.0049*int(self.Asian)*mask(.022,1.617,.040)
        shift+=(self.nasal-.97)*.024*mask(.029,1.596,.025)
        shift+=.0014*lips*int(self.female)-.0033*smile+.00072*np.sin(150*x)*lips
        shift+=.0025*mask(.029,1.538,.021)*int(not self.female)
        if not self.female:
            # Longer chin and wider masseter, stronger glabella and supraorbital ridge.
            width+=.082*mask(.044,1.558,.034,.047)
            width+=.047*mask(.077,1.614,.041,.049)
            shift+=.0044*mask(.041,1.654,.012,.031)+.0024*mask(.017,1.626,.027)
            shift-=.0039*mask(.021,1.63,.012,.036)+.0029*lips
            shift+=.0049*mask(.03,1.54,.019)
        dy=y+a*shift
        dx=x*(1.+width)+np.sign(x)*.0022*smile*a
        neck=smooth((1.486-z)/.041)
        dx*=1.-.344*neck
        dy*=1.-.337*neck
        bottom=1.-smooth((z-1.445)/.065)
        dx*=1.-bottom*.177
        dy*=1.-bottom*.131
        dx*=1.-.05*mask(.012,1.587,.036,.091)
        dz=z+.0079*smile*a+.00198*self.grin*cheek*a
        if not self.female:
            dz-=.0091*mask(.049,1.53,.039)*a
            dz-=.0018*mask(.048,1.655,.014,.032)*a
            dz-=(z-1.562)*mask(.033,1.562,.012)*.17*a
        dz+=.00181*self.grin*mask(.023,1.562,.014)*a
        dz+=.00096*mask(.032,1.632,.022,.052)*a*int(self.Asian)
        dz-=(max(0,self.age-37)/27)*.0034*cheek*a
        rz=1.+(self.rz-1.)*soft(1.48)
        dz=1.50+(dz-1.50)*rz
        # Center of the ears is on the relaxed neck axis.
        dy=(dy-.019)*.945+.021
        dx=dx*self.rx
        return np.c_[dx,dy,dz]
    def add(self,p,idx,col,tag=2,uv=None,n=None):
        p=np.asarray(p).reshape(-1,3)
        idx=np.array(idx,dtype=np.int32).reshape(-1,3)
        q=self.morph(p)
        if n is None:n=normals(q,idx)
        if uv is None:uv=np.c_[tag+p[:,0],p[:,2]]
        if isinstance(col,tuple):col=np.tile(col,(len(p),1))
        self.part.append((q,n,uv,col,idx))
    def grid(self,q,c,tag=2,closed=False,flip=False,uv=None,n=None):
        q=np.asarray(q)
        self.add(q,grid(*q.shape[:2],closed,flip),c,tag,uv,n)
    def strip(self,p,width,col,tag=2,offset=0.,uv=None,side=None):
        q=simple_strip(p,width,side);q[:,:,1]+=offset
        ns=unitv(np.c_[p[:,0]*3,np.ones(len(q)),(p[:,2]-1.636)*2])
        self.grid(q,col,tag,flip=True,uv=uv,n=np.repeat(ns,2,axis=0))
    def face(self):
        p,n,idx=canonical()
        p=p.copy()
        x,y,z=p.T;u=abs(x)
        front=smooth((y-.059)/.043)
        def mask(x0,rx,z0,rz):
            return np.exp(-((u-x0)/rx)**2-((z-z0)/rz)**2)*front
        color=np.tile(self.skin,(len(p),1))
        underjaw=1.-smooth((z-1.47)/.079)
        ear=smooth((u-.082)/.021)
        cavity=np.clip((n[:,2]+.39)*-.48,0,.34)
        color[:,:3]*=(1.-.321*underjaw-.144*ear-.74*cavity)[:,None]
        skincol(color,'ae5949',ear,.397)
        skincol(color,'df6857' if self.female else 'b05e4e',mask(.052,.026,1.598,.026),.236)
        skincol(color,'eda386',mask(.046,.025,1.619,.012),.293)
        skincol(color,'9a5044',mask(.035,.022,1.623,.009),.284)
        skincol(color,'763e34',mask(.034,.024,1.643,.009),.394)
        skincol(color,'eb926a',mask(.009,.015,1.595,.009),.28)
        skincol(color,'d59874',mask(.011,.044,1.674,.029),.396)
        skincol(color,'502521',mask(.0119,.005,1.593,.0028),.925)
        skincol(color,'7e4940',mask(.0183,.0026,1.595,.0051),.32)
        skincol(color,'f6ae80',mask(.003,.011,1.606,.014),.36)
        skincol(color,'8a3e39',mask(.023,.0165,1.563,.011),.186)
        skincol(color,'663527',mask(.002,.017,1.55,.0045),.241)
        # Lip colour is anatomically bounded by the vermilion border and
        # cupid's bow. Keep the mouth seam and philtrum distinct.
        f=np.clip(1.-(u/.0302)**2,0.,1.)
        upper=1.562+.0094*f+.00295*np.exp(-((u-.006)/.006)**2)
        lower=1.562-.0086*f
        lip=smooth((upper-z)/.0027)*smooth((z-lower)/.0028)*front*smooth(f*3)
        skincol(color,'a52936' if self.staff and self.female else 'ad4d4c' if self.female else '984844',lip,.856)
        skincol(color,'67232a',lip*smooth((z-1.562)/.004),.22)
        skincol(color,'eb8375',lip*mask(.006,.014,1.557,.002),.507)
        skincol(color,'4a171e',mask(.001,.029,1.5621,.00151),.957)
        if not self.female:
            # Cooler stubble with a distinct border along the jaw and a short moustache.
            beard=.486 if self.id%3==1 else .316 if self.id%3==2 else .134
            if self.staff:beard*=.536
            cheekline=1.56+.061*smooth((u-.027)/.056)
            jaw=smooth((cheekline-z)/.022)*smooth((z-1.508)/.037)*smooth((y-.014)/.035)
            jaw*=1.-.96*mask(.008,.027,1.562,.014)
            moustache=mask(.011,.014,1.576,.0053)
            skincol(color,'413432' if self.age<58 else '635957',np.maximum(jaw,moustache)*beard)
            skincol(color,'a86052',lip,.347)
            color[:,4]=.013+np.maximum(jaw,moustache)*beard*.137
        if self.age>45:
            crinkle=smooth((self.age-42)/24.)
            skincol(color,'724237',mask(.037,.027,1.615,.004),.43*crinkle)
            skincol(color,'905542',mask(.032,.007,1.577,.014),.29*crinkle)
        color[:,3]=np.clip(.561-.094*mask(.028,.063,1.611,.101)-lip*.197+.071*ear,.289,.7)
        if not self.female:
            skincol(color,'4f4340',smooth((1.584-z)/.046)*smooth((z-1.508)/.029)*front*(.24+.21*int(self.age>47)))
        # Prevent the old iris sphere or dark socket from protruding under the new lids.
        ring=mask(.035,.017,1.636,.0073)
        occ=(ring>.072)&(y>.087)
        p[occ,1]-=smooth((ring[occ]-.072)/.474)*.006
        self.add(p,idx,color)
        self.eye(-1);self.eye(1)
        self.brows()
        self.hairstyle()
        self.details()
        return self
    def eye(self,sign):
        # Non-planar, almond-shaped eye with independent upper/lower eye rims,
        # limbus and tear line. UV0 stores millimetres around the iris centre.
        n=33;u=np.linspace(-1.,1.,n)
        dx=.01597*u
        x=sign*(.03542+dx)
        shape=np.maximum(0.,1.-u*u)**.711
        z=1.6359+.000763*u-.00033*abs(u)**3
        reading=not self.relax and (self.kind=='PhoneGuest' or self.kind=='Reader') and not (self.moving and self.kind=='Reader' and self.number!=0)
        lookdown=(.735 if self.moving else 1.)*float(reading)
        up=z+(.00565-.00063*u-.00264*lookdown)*shape*self.aperture
        low=z-(.00396+.0003*u+.00097*lookdown)*shape
        depth=.11276-.00322*u-.00554*u*u
        def at(zz):return depth-27.5*(zz-z)**2
        scl=[];cc=[];coords=[];ns=[]
        for a in np.linspace(0.,1.,9):
            zz=low+(up-low)*a;yy=at(zz)
            scl.append(np.c_[x,yy,zz])
            gaze=-.00382*lookdown+(.00036 if self.crew else -.00039)
            coords.extend(np.c_[4.+dx*sign+(.00077 if reading else .00028)*sign,zz-1.63624-gaze])
            ns.extend(unitv(np.c_[(dx*36.+.14)*sign,np.ones(n),46.*(zz-z)]))
            c=np.tile(self.iris,(n,1))
            # Directional shadow on the cornea is strongest below the upper lashes.
            c[:,:3]*=(.74+.366*np.sin(a*pi)-.19*a**4)
            cc.extend(c)
        self.grid(scl,np.array(cc),4,flip=sign<0,uv=V(coords),n=V(ns))
        # The inner boundary closes against the lower lid. The outside loop
        # settles into the cheek; only the soft edge follows the blink.
        for upper in [True,False]:
            offset=1 if upper else -1
            line=up if upper else low
            delta=-(up-low)*.752 if upper else (up-low)*.252
            face=base_front()
            casts=[];shade=[];texture=[]
            for j,k in enumerate([.0,.08,.185,.353,.527,.744,1.]):
                xp=x+u*sign*k*.006
                zz=line+offset*(.009 if upper else .0087)*k*(.482+.518*shape)
                target=face(xp,zz)
                y0=at(line)
                adj=np.maximum(target-.0011,y0-.006)
                yy=y0+(adj-y0)*smooth(k)+(.00023+.00018*shape)*np.sin(k*5.1+.296)
                if j==0:yy=y0+.000031
                if k>.96:yy=np.maximum(y0-.0073,target-.0016)
                casts.append(np.c_[xp,yy,zz])
                texture.extend(np.c_[3.+xp,delta*(1.-smooth(k*1.25))])
                pigment=np.tile(self.skin,(n,1))
                if upper:
                    skincol(pigment,'512623',np.ones(n),[.918,.671,.27,.134,.262,.116,.0][j])
                else:
                    skincol(pigment,'ae4f50',np.ones(n),[.454,.21,.13,.12,.07,.042,.003][j])
                if j==2 and not upper:skincol(pigment,'f8ba9e',shape,.361)
                pigment[:,3]=.314 if j<=1 else .574
                shade.extend(pigment)
            soft=V(casts).reshape(-1,3)
            ns=unitv(np.c_[soft[:,0]*5.5,np.ones(len(soft)),.09*(1 if not upper else -1)*np.ones(len(soft))])
            self.grid(casts,V(shade),3,flip=(upper and sign<0) or (not upper and sign>0),uv=V(texture),n=ns)
            edge=np.c_[x,at(line)+.00063,line+offset*.0002]
            width=shape*(.00075 if upper and self.female else .000421 if upper else .000112)
            col=mat('241516' if upper else '773e37',.61)
            self.strip(edge,width,col,3,.000007,np.repeat(np.c_[3.+x,delta],2,axis=0))
            # Tapered strokes vary in size and pitch along the lash line.
            nv=29 if upper else 14
            for j0,t in enumerate(np.linspace(-.69,.98,nv)):
                s=t+self.rng.uniform(-.023,.023)
                loc=lambda k:np.interp(s,u,k)
                b0=V([loc(x),loc(edge[:,1]),loc(edge[:,2])])
                f=loc(delta);length=(.0027 if self.female else .00204) if upper else .00119
                v=length*self.rng.uniform(.718,1.194)*(1.+.32*s)
                offset0=V([sign*v*(.61+.59*s),.85*v,offset*v*.817])
                mid=b0+offset0*[.43,.77,.21]
                pts=V([b0,mid,b0+offset0])
                self.strip(pts,np.array([.000156,.000126,.00001])*(1.16 if self.female and upper else .738),
                             col,3,.0,np.repeat(np.c_[3.+pts[:,0],np.full(3,f)],2,axis=0))
        if self.female:
            edge=np.linspace(.28,1.08,14)
            zz=np.interp(edge,u,up)+.0002+.0027*(smooth((edge-.733)/.367))
            xx=(.03542+.01597*edge)*sign
            yy=np.interp(edge,u,at(up))+.00056
            self.strip(np.c_[xx,yy,zz],.000514*(1.-smooth((edge-.697)/.383)),
                       mat('261a18',.58),3,0,np.repeat(np.c_[3.+xx,-np.interp(edge,u,up-low)*.752],2,axis=0))
    def brows(self):
        for sign in (-1,1):
            t=np.linspace(0.,1.,27)
            xx=sign*(.0149+t*.0444)
            zz=1.6557+.0031*np.sin(t*3.42)-.00241*t+.00055*sign+.00063*np.sin(t*6.12)
            if not self.female:zz-=.00173
            yy=base_front()(xx,zz)
            # Fill occasional missing projected samples by interpolating the brow ridge.
            good=(yy>.094)
            yy=np.interp(t,t[good],yy[good])+.00136
            depth=np.polyval(np.polyfit(t,yy,4),t)+.00063
            half=(.00216 if self.female else .00318)*(.891+.29*np.sin(4.14*t))*(1-t**6)*(.387+.613*smooth(t/.137))
            points=np.c_[xx,depth,zz]
            # A soft underpaint under individually swept tapered brow hairs.
            self.strip(points,half,mat('653e34' if self.female else '583830',.661),5,.0)
            for j in range(42):
                a=self.rng.uniform(.01,.94);w=np.interp(a,t,half)
                def on(b):return np.array([np.interp(b,t,p) for p in points.T])
                q=on(a)
                q[2]-=w*self.rng.uniform(.17,1.116);q[1]+=.00054
                e=on(min(.999,a+.031+a*.091))
                e[2]+=w*self.rng.uniform(.32,1.21);e[1]+=.00039
                mid=(q+e)*.5+[0,.00018,.00037]
                self.strip(V([q,mid,e]),[.00013,.000295,.000022],tint(self.brow,self.rng.uniform(.54,1.24)),5)
    def details(self):
        # Nostrils sit just inside the alar wings. Secondary lip and smile
        # contours follow the actual surface rather than intersecting the face.
        for sign in (-1,1):
            t=np.linspace(-1.,1.,13)
            x=(.0114+t*.00403)*sign
            z=1.5935+.00121*(1-t*t)+.00104*t
            y=base_front()(x,z)+.00047
            self.strip(np.c_[x,y,z],.00071*(1.-t*t)**.66,mat('653331',.736))
        lip=np.linspace(-1.,1.,39);u=abs(lip)
        x=.0287*lip;z=1.56228+.00127*(u**2)-.00058*np.cos(u*5.27)
        y=base_front()(x,z)
        y=np.maximum(.1291-.0126*(u**1.73),y)+.00023
        self.strip(np.c_[x,y,z],.000484*(1.-u**3),mat('702531',.53))
        tmp=workmesh()
        if self.female and self.staff:
            for side in [-1.,1.]:
                c=mat('e8d9c5',.197,.42)
                x=side*.087
                form(tmp,[(x,.023,1.583,.0014,.0014),(x,.023,1.586,.0047,.0049),
                           (x,.023,1.589,.0044,.0046),(x,.023,1.592,.0015,.0015)],c,9)
                tmp.tube((side*.075,.019,1.594),(x,.023,1.59),.0026,BRASS,7)
        if self.listening:
            ear=mat('222735' if self.look%2 else 'ece7de',.389,.202)
            cuff=mat('927454' if self.look%2 else '48525c',.236,.37)
            angles=np.linspace(-1.704,1.704,25)
            ps=np.c_[.105*np.sin(angles),.024+.011*np.cos(angles),1.637+.144*np.cos(angles)]
            for a,b in zip(ps[:-1],ps[1:]):tmp.beam(a,b,.027,.008,ear)
            for sign in (-1,1):
                for x,d,r,c in [(.074,.031,.045,ear),(.104,.014,.043,cuff),(.115,.009,.039,ear)]:
                    tmp.tube((sign*x,.014,1.618),(sign*(x+d),.014,1.618),r,c,21,r*.934)
                tmp.tube((sign*.104,.022,1.674),(sign*.12,.013,1.618),.0049,cuff,9)
                tmp.tube((sign*.123,.014,1.618),(sign*.126,.014,1.618),.012,cuff,15)
        if self.kind=='Ramp':
            # A sprung headset arches over the crown. Two flanges and an
            # orange hard cup sit outside the soft pad and the outer ear.
            rubber=mat('272b35',.69,.13)
            beacon=mat('ef6725',.383,.15)
            strap=mat('3e464d',.351,.32)
            t=np.linspace(-1.712,1.712,24)
            ps=np.c_[.107*np.sin(t),.007+.004*np.cos(t),1.64+.133*np.cos(t)]
            for a,b in zip(ps[:-1],ps[1:]):tmp.beam(a,b,.024,.007,rubber)
            for sign in (-1,1):
                for x,d,r,col in [(.077,.029,.041,rubber),(.101,.015,.043,strap),(.115,.011,.039,beacon),(.123,.008,.028,beacon)]:
                    tmp.tube((sign*x,.01,1.615),(sign*(x+d),.01,1.615),r,col,19,r*.93)
                tmp.tube((sign*.107,.011,1.666),(sign*.119,.011,1.613),.0068,rubber,9)
                tmp.tube((sign*.13,.01,1.617),(sign*.134,.01,1.617),.01,rubber,13)
            boom=bez((.124,.011,1.611),(.119,.074,1.576),(.093,.142,1.56),(.031,.143,1.551),11)
            for a,b in zip(boom[:-1],boom[1:]):tmp.tube(a,b,.0026,rubber,6)
            tmp.tube(boom[-1]+[-.012,0,0],boom[-1]+[.012,0,0],.008,rubber,10)
        if self.has_glasses:
            frame=mat('402f2c' if self.female else '2a2726',.296,.371)
            for sign in (-1,1):
                t=np.arange(29)*tau/28;u=np.cos(t);v=np.sin(t)
                x=(.0376+.0277*np.sign(u)*abs(u)**.833)*sign
                z=1.633+.0191*np.sign(v)*abs(v)**.736
                y=.1271-.0125*(abs(x)/.068)**1.76
                ps=np.c_[x,y,z]
                for i in range(28):tmp.tube(ps[i],ps[i+1],.00134 if v[i]>0 else .00087,frame,5,caps=False)
                tmp.tube(ps[0]+[0,0,.003],(.083*sign,.067,1.64),.00161,frame,6)
                tmp.tube((.083*sign,.067,1.64),(.091*sign,.001,1.632),.00183,frame,6)
                tmp.tube(ps[14],(0,.13,1.636),.00135,BRASS,6)
        tmp.pack()
        for p,t in tmp.out:self.add(p[:,:3],t,p[:,8:],5)
    def hairstyle(self):
        # A fitted hairline, directional locks and fine individual flyaways.
        # Angles start on the centre of the forehead and run to the nape.
        style=self.style
        female=self.female
        bands=84;layers=17
        r=self.rng
        smoothstyle=style in ('bun','part','side')
        hue=self.hair
        part= -.403 if self.id%3 else .409
        def line(phi):
            q=np.arccos(np.cos(phi))
            t=.576-.182*smooth(q/.986)-.426*smooth((q-.829)/.419)+.108*np.exp(-((q-1.61)/.186)**2)
            t-=.479*smooth((q-1.58)/.821)
            if style=='crop':t+=.097+.084*smooth(q/.813)
            if not female:t+=.203*np.exp(-((q-.844)/.314)**2)-.053*smooth(q/.44)
            if style=='bun':t+=.074*np.sin(q*4.1)*smooth(q/.5)-.041*np.exp(-(q/.224)**2)
            if style in ('bob','long'):t-=.127*smooth((q-.588)/.539)
            return t+.018*np.sin(phi*6.+.214)+.009*np.sin(phi*14.+.538)+.061*np.sin(phi*2.)
        def scalp(theta,u,lift=0.):
            theta,u,lift=np.broadcast_arrays(theta,u,lift)
            a=line(theta)+(pi*.5-line(theta))*u
            co=np.cos(a);sn=np.sin(a)
            d=np.column_stack([(co*np.sin(theta)).ravel(),(co*np.cos(theta)).ravel(),sn.ravel()])
            dist=hair_shell(d)
            front=smooth((np.cos(theta)+.32)/1.32).ravel()
            swell=.0028+.0073*np.sin(pi*u.ravel())+.0016*u.ravel()
            if style in ('wave','side','part','bob'):swell+=.0068*front*(1.-u.ravel()*.41)
            if style=='crop':swell*=.55
            if style=='bun':swell*=.819
            if style in ('long','bob'):swell+=.0045
            rise=np.asarray(lift).ravel()+swell
            root=np.array([0.,.009,1.641])
            return (root+d*(dist+rise)[:,None]).reshape(theta.shape+(3,))
        tv=np.arange(bands)*tau/bands
        vv=np.linspace(0.,1.,layers)
        t,u=np.meshgrid(tv,vv)
        q=scalp(t,u)
        q[0]=scalp(tv,0.,-.0037)
        cap=np.tile(hue,(layers*bands,1))
        cap[:,:3]*=(.761+.38*np.sin(u*pi)+.065*np.sin(19*t+u*4.)+.134*np.sin(t*37-u*5.)).reshape(-1,1)
        self.grid(q,cap,6,closed=True)
        # Hair fibres are not uniform cylinders: each lock has a curved
        # highlight, dark root, rounded cross-section and a tapered tip.
        def lock(points,w,c,thin=False,radial=None):
            N=len(points)
            t=np.linspace(0,1,N)
            dr=unitv(np.gradient(points,axis=0))
            if radial is None:radial=unitv(points-[0.,.009,1.641])
            side=unitv(np.cross(dr,radial))
            widths=w*(.342+.76*np.sin(pi*(t*.843+.118)))*(.148+.852*smooth((1-t)*3.))*(.211+.789*smooth(t*6.3))
            if thin:
                self.grid(np.stack([points-side*widths[:,None],points+side*widths[:,None]],axis=1),
                          c,6,flip=True,n=radial.repeat(2,axis=0))
            else:
                cols=[]
                for k in [-1.,0.,1.]:
                    col=np.tile(c,(N,1))
                    col[:,:3]*=((.933+.471*np.sin(t*pi))*(1.-.31*abs(k)+.093*k))[:,None]
                    cols.append(col)
                grid0=np.stack([points-side*widths[:,None],points+radial*(widths*.238)[:,None],
                                  points+side*widths[:,None]],axis=1)
                normal0=np.stack([unitv(radial-side*.411),radial,unitv(radial+side*.411)],axis=1)
                self.grid(grid0,np.stack(cols,axis=1).reshape(-1,6),6,flip=True,n=normal0.reshape(-1,3))
        for i in range(173 if smoothstyle else 145):
            phi=pi*2.*i/149-pi
            fine=i%3==1 or i>149
            v=np.linspace(0,1,8 if fine else 11)
            start=r.uniform(-.016,.023)
            if i>149:phi=r.uniform(-1.35,1.35);start=r.uniform(-.024,.003)
            length=r.uniform(.421,.926)
            if style=='crop':length*=.54
            sweep=(.384 if style in ('bun','short') else .655)
            if style in ('part','side','wave','bob','long'):
                turn=1. if phi>part else -1.
            elif style=='bun':turn=1. if phi>-.47 else -1.
            else:turn=.762+.213*np.sin(phi*2.)
            th=phi+turn*sweep*np.sin(v*pi*.63)*r.uniform(.73,1.07)+.02*np.sin(v*r.uniform(4.,10.))
            u=np.minimum(.978,start+v*length)
            extra=(.0045 if not female or style not in ('bun','part') else .0027)
            extra*=r.uniform(.55,1.617)
            pts=scalp(th,u,.0013+extra*np.sin(v*pi)-.00242*smooth((v-.817)/.183)-.0035*smooth((.155-v)/.155))
            light=r.uniform(.641,1.991) if fine else r.uniform(.714,1.488)
            if self.age>41 and r.random()<.105:light*=2.53
            lock(pts,r.uniform(.000174,.00056) if fine else r.uniform(.00178,.00469),tint(hue,light),fine)
        # Offset the roots, tapering into the temple and softening the scalp boundary.
        for i in range(86):
            a=r.uniform(-1.295,1.295)
            u=np.linspace(-.047 if i%3 else -.028,.222,6)
            un=a+u*(.834 if a>part else -.914)
            pts=scalp(un,u,np.linspace(-.00169,.0031,len(u)))
            lock(pts,r.uniform(.00016,.000427),tint(hue,r.uniform(.82,2.042)),True)
        if style in ('part','side','bob','wave','long','bun'):
            for i in range(14 if style=='bun' else 40):
                t=np.linspace(0.,1.,10)
                side=1 if i%4 else -1;f=r.uniform(0.,1.)
                start=part+.118*(f-.5);end=side*r.uniform(1.223,1.71)
                th=lin0(start,end,t**.813)
                start=r.uniform(.241,.426)
                u=.026+start*(1-t)-(.076 if style=='bun' else .138)*np.sin(t*pi)*(.55+f)
                pts=scalp(th,u,-.0001+.0121*np.sin(t*pi)*(1.-.44*f))
                lock(pts,.00431 if i%2 else .000518,tint(hue,r.uniform(.704,2.033)),i%2==0)
        if style in ('long','bob'):
            for i in range(71):
                t=np.linspace(0,1,12)
                phi=1.022+(tau-2.044)*i/70
                front=np.cos(phi)
                a=scalp(phi,.338,.007)
                b=scalp(phi,.015,.0159)
                endz=(1.481 if style=='bob' else 1.339)+r.uniform(-.021,.018)+.019*front
                d=V([.094*np.sin(phi),.104*np.cos(phi)-.022,endz])
                c=V([.108*np.sin(phi),.111*np.cos(phi)+.008,(endz+1.537)*.5])
                pts=bez(a,b,c,d,len(t))
                pts[:,0]+=.0042*np.sin(7.*t+phi*4)
                radial=np.tile([sin(phi),cos(phi),.077],(len(t),1))
                lock(pts,.00764,tint(hue,r.uniform(.687,1.47)),False,radial)
                lock(pts+radial*.0026,.000441,tint(hue,1.795),True,radial)
        if style=='bun':
            # Tied-back chignon, spiral strands and two small side locks.
            u,v=np.meshgrid(np.arange(24)*tau/24,np.linspace(-pi/2,pi/2,13))
            pt=np.stack([.062*np.cos(u)*np.cos(v),-.095+.056*np.sin(u)*np.cos(v),1.634+.053*np.sin(v)],axis=2)
            self.grid(pt,hue,6,True,True)
            for i in range(30):
                u=i*tau/30
                v=np.linspace(-1.52,1.522,9)
                p0=np.c_[.063*np.cos(u+v*.78)*np.cos(v),-.095+.058*np.sin(u+v*.78)*np.cos(v),1.634+.054*np.sin(v)]
                lock(p0,.0031,tint(hue,r.uniform(.82,1.61)))
        for sign in (-1,1):
            for i in range(6):
                a=sign*r.uniform(.972,1.176);s=scalp(a,.18,.0015)
                e=np.array([sign*.085,.044+r.uniform(-.005,.005),r.uniform(1.601,1.625)])
                pts=bez(s,(.09*sign,.067,1.682),(.093*sign,.042,1.627),e,9)
                lock(pts,.00152 if i<3 else .000307,tint(hue,.81+i*.178),i>=3)

def lin0(a,b,t):return a+(b-a)*t
@lru_cache(None)
def sample_scalp():
    p=canonical()[0]
    o=p-[0.,.009,1.641]
    use=(p[:,2]>1.561)&(np.abs(p[:,0])<.0945)&((p[:,1]<.102)|(p[:,2]>1.645))
    return cKDTree(unitv(o[use])),np.linalg.norm(o[use],axis=1)
def hair_shell(d):
    tree,dist=sample_scalp()
    q,k=tree.query(d,k=7)
    w=(.021+q)**-2.837
    return np.clip((w*dist[k]).sum(1)/w.sum(1),.087,.132)
