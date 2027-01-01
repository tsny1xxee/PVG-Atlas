"""Aircraft L1 portal, pressure hull, liner and walkable passenger compartments.

The airframe uses the owner's local +Y nose convention. Cabin drawings are
measured at station s from the nose, and h from its individual sill. All
render meshes, lights, placeable furniture and walk distances share this datum.
"""
from inside.core import *
from fleet import records,profiles,primitives,fromlocal
import aircraft_trim
from functools import cached_property
import itertools
import math
from dataclasses import dataclass
FOAM=mat('e7e3d8',.49,.028,.043)
WALL=mat('d7dce1',.45,.025,.03)
BAY=mat('f8f3e7',.415,.04,.045)
CLOUD=mat('edefed',.51,.04,.018)
SLATE=mat('263145',.622,.07)
SILK=mat('e4e6de',.37,.17)
FELT=mat('343e53',.945,.0,.013)
GLOW=mat('fef0c8',.21,.03,2.76)
ICE=mat('bedfff',.19,.024,2.)
GLOWBLUE=mat('77aefc',.26,.06,1.12)
SUN=mat('ffb348',.263,.14,1.42)
MOSS=mat('238b72',.527,.035,.37)
EDGE=mat('748091',.312,.438)
PLUM=mat('712a42',.61,.073)
BORDER=mat('363a45',.444,.267)
TITAN=mat('a7afba',.231,.709)
EMBER=mat('e93825',.26,.126,.814)
BROWN=mat('664637',.444,.185)
STRAP=mat('202631',.8)
def norm(a):return a/np.maximum(1.e-8,np.linalg.norm(a,axis=-1,keepdims=True))
def surface(m,grid,c,flip=False,closed=False):
    grid=np.array(grid)
    if closed:
        across=np.roll(grid,-1,axis=1)-np.roll(grid,1,axis=1)
    else:across=np.gradient(grid,axis=1)
    normals=norm(np.cross(np.gradient(grid,axis=0),across))
    r,n=grid.shape[:2]
    i=np.arange(n*(r-1))
    if not closed:i=i[i%n!=n-1]
    j=(i//n)*n+(i+1)%n
    face=np.vstack([np.c_[i,i+n,j+n],np.c_[i,j+n,j]])
    if flip:face=face[:,::-1];normals=-normals
    m.explicit(grid.reshape(-1,3),normals.reshape(-1,3),None,c,face)

class Cabin:
    def __init__(self,key):
        self.key=key
        self.type=records[key]['type']
        t=self.t=profiles[self.type]
        self.L=t['length'];self.R=t['width']*.5;self.Z=t['sill']
        self.wide=self.R>2.52
        self.first=t['door_s'][0];self.last=t['door_s'][-1]
        self.front=self.first-1.23
        self.aft=self.last+.74
        self.inset=.100 if self.wide else .086
        self.windows=[];self.rows=[]
        self.beams=[]
        self.aisles=([-1.07,1.07] if self.type=='A333' else [-.986,.986]) if self.wide else [0.]
        if self.type=='A333':self.aisles=[-1.204,1.204]
        self.layout()
    def layout(self):
        # The A330 has two outer pairs and a central group of four.
        # Other widebodies use three blocks of three, narrowbodies a single aisle.
        t=self.t
        for i,(a,b) in enumerate(zip(t['door_s'],t['door_s'][1:])):
            start=a+(2.44 if i==0 else 1.28)
            end=b-(1.945 if b==self.last else 1.151)
            pos=start
            while pos<=end+.002:
                front=(i==0 and len(self.rows)<(4 if self.wide else 2))
                if self.type=='A333':
                    xs=[-2.188,-1.71,-.672,-.224,.224,.672,1.71,2.188]
                    letters0='ACDEFGHK'
                elif self.wide:
                    xs=[-2.394,-1.94,-1.486,-.465,0.,.465,1.486,1.94,2.394]
                    letters0='ABCDEFGHK'
                else:
                    step=.465 if self.R>1.94 else .444
                    xs=[(.51+k*step)*s for s in (-1.,1.) for k in ([2,1,0] if s<0 else [0,1,2])]
                    letters0='ABCDEF'
                if front:
                    if self.wide:
                        ax=self.aisles[1];xs=[-ax-1.,-ax-.401,-.303,.303,ax+.401,ax+1.]
                        letters0='ACDGHK'
                    else:
                        xs=[-1.204,-.586,.586,1.204];letters0='ACDF'
                self.rows.append(dict(s=round(pos,4),x=[round(x,4) for x in xs],letters=letters0,
                                      n=len(self.rows)+1,premium=front))
                pos+=1.156 if front and self.wide else 1.047 if front else .824 if self.wide else .795
            # Align forward side windows with the seated passenger, including
            # the first two rows where pitch changes. Skip flanking door frames.
            window_s=[r['s']-.135 for r in self.rows if a<r['s']<b]
            self.windows+=window_s
        self.cross=[[self.first,.48]]+[[s,.461] for s in t['door_s'][1:-1]]+[[self.last,.418]]
        self.preferred=0
    def p(self,x,s,h):
        return (x,self.L*.5-s,self.Z+h)
    def position(self,b,x,s,h):
        q=self.p(x,s,h)
        return (*fromlocal(q,b['at'],b['heading']),b['at'][2]+q[2])
    def grid(self,old,rows):
        # Equal station cuts in pressure shell and liner. Keep every window and
        # the door genuinely open, with no alpha test or scene switch on the hull.
        self.wh=.203 if self.wide else .193
        self.wz0=.872;self.wz1=1.447
        self.door=self.first-.57,self.first+.57
        xs=[*self.door,*[s+d for s in self.windows for d in (-self.wh,self.wh)]]
        self.st=np.unique(np.r_[old,xs])
        def alpha(z):return np.arccos(np.clip((z-.255)/(self.R*1.035),-.997,.997))
        self.wa=alpha(self.wz1),alpha(self.wz0)
        self.da=alpha(2.075),alpha(-.051)
        aa=np.r_[np.arange(rows)*tau/rows,*self.wa,tau-np.asarray(self.wa),tau-np.asarray(self.da)]
        self.ang=np.unique(aa)
        return self.st,self.ang
    def surface(self,outer,pt,normal,circle3,side,size,col):
        self.base=side
        seq=self.st;angles=self.ang
        k=len(angles)
        s=(seq[1:]+seq[:-1])*.5
        ang=(np.r_[angles[1:],tau]+angles)*.5
        port=(s>=self.door[0])&(s<=self.door[1])
        row=np.min(np.abs(s[:,None]-self.windows),axis=1)<self.wh
        qa=np.minimum(ang,tau-ang)
        void=np.outer(row,(qa>self.wa[0])&(qa<self.wa[1]))
        void|=np.outer(port,(tau-ang>self.da[0])&(tau-ang<self.da[1]))
        def index(keep,rev=False):
            i=np.flatnonzero(keep)
            j=i//k*k+(i+1)%k
            a=np.vstack((np.c_[i,i+k,j+k],np.c_[i,j+k,j]))
            return a[:,::-1] if rev else a
        col[:]=mat('efede7',.247,.14)
        col[:,np.cos(angles)<-.65]=mat('cbd2d4',.315,.23)
        if not self.inner:return index(~void)
        # A lighter inner pressure liner with normals facing the passengers.
        inner,pane=self.inner
        si,ai=np.meshgrid(seq,angles,indexing='ij')
        pv=np.stack(circle3(si,ai,-self.inset),axis=-1)
        use=(s>self.front-.88)&(s<self.aft+1.)
        keep=~void & np.outer(use,qa<1.79)
        colors=np.tile(WALL,(*si.shape,1))
        colors[(ai>.63)&(ai<tau-.63)]=FOAM
        colors[(ai>1.36)&(ai<tau-1.36)]=mat('a5afb7',.53,.074)
        tip=np.flatnonzero(keep)
        ix=index(keep,True)
        ids,reverse0=np.unique(ix,return_inverse=True)
        inner.explicit(pv.reshape(-1,3)[ids],-normal.reshape(-1,3)[ids],None,colors.reshape(-1,6)[ids],reverse0.reshape(-1,3))
        self.apertures(inner,pane,circle3)
        return index(~void)
    def apertures(self,m,pane,circle3):
        # Molded, recessed side window: outer curved border, black rubber,
        # acrylic, deep wall reveal, soft rolled interior rim, slider grip.
        h0,h1=self.wz0,self.wz1
        for side in (-1,1):
            for s in self.windows:
                a,b=s-self.wh,s+self.wh
                az=np.unique(np.r_[self.wa,np.minimum(self.ang,tau-self.ang)[(np.minimum(self.ang,tau-self.ang)>self.wa[0]+1.e-6)&(np.minimum(self.ang,tau-self.ang)<self.wa[1]-1.e-6)]])
                az=np.unique(az.round(10))
                # Preserve every fuselage vertex and sample the long arcs evenly.
                az=np.r_[np.concatenate([np.linspace(lo,hi,max(1,round((hi-lo)*16/(az[-1]-az[0])))+1)[:-1] for lo,hi in zip(az,az[1:])]),az[-1]]
                def rectangle(offset):
                    # Trace perimeter clockwise, from upper left.
                    ss=np.r_[np.linspace(a,b,17)[:-1],np.full(len(az)-1,b),np.linspace(b,a,17)[:-1],np.full(len(az)-1,a)]
                    aa=np.r_[np.full(16,az[0]),az[:-1],np.full(16,az[-1]),az[:0:-1]]
                    return np.stack(circle3(ss,aa*side,offset),axis=1)
                outer=rectangle(0)
                ang=np.arctan2((outer[:,2]-self.Z-(h0+h1)*.5)/((h1-h0)*.5),
                               (self.L*.5-outer[:,1]-s)/self.wh)
                def ellipse(rx,rz,offset):
                    x=np.cos(ang);z=np.sin(ang)
                    e=lambda v:np.sign(v)*np.abs(v)**.79
                    station=s+rx*e(x);height=(h1+h0)*.5+rz*e(z)+self.Z
                    return np.stack(self.base(station,height,side,offset),axis=1)
                p=outer
                for rx,rz,depth,c in [(.166,.245,.004,BAY),(.145,.214,.009,EDGE),(.139,.204,.001,DARK),
                                     (.135,.199,-.019,DARK),(.135,.199,-.026,RUBBER),
                                     (.137,.202,-.032,SLATE),(.14,.206,-.035,EDGE),
                                     (.157,.231,-self.inset-.009,WALL),(.166,.245,-self.inset-.017,CLOUD),
                                     (.171,.253,-self.inset-.019,IVORY),(.178,.261,-self.inset-.018,IVORY),
                                     (.182,.266,-self.inset-.014,WALL),(.183,.268,-self.inset-.009,FOAM)]:
                    q=ellipse(rx,rz,depth)
                    surface(m,[p,q],c,side>0,True);p=q
                    if c==RUBBER:
                        for j in range(1,len(q)-1):pane.tri(q[0],q[j],q[j+1],GLAZE)
                surface(m,[p,rectangle(-self.inset)],FOAM,side>0,True)
                x,y,z=self.base(s,self.Z+1.39,side,-self.inset-.026)
                m.box(x,y,z,.024,.116,.028,WALL)
                m.box(x-side*.014,y,z-.004,.008,.079,.006,BASE)
        # Port jambs really span both sides of the original hull.
        for s in self.door:
            a=np.linspace(*self.da,30)
            P=np.stack(circle3(s+0*a,-a,.006),axis=1)
            Q=np.stack(circle3(s+0*a,-a,-self.inset-.034),axis=1)
            m.ring(P,Q,STEEL,False)
            for p,q in zip(Q,Q[1:]):m.beam(p,q,.039,.038,IVORY)
        for a in self.da:
            m.quad(*[circle3(s,-a,ofs) for s,ofs in [(self.door[0],0),(self.door[1],0),(self.door[1],-self.inset),(self.door[0],-self.inset)]],TITAN)
    def airframe(self,scene,inner):
        self.inner=inner
        name='Onboard/Air_'+self.key
        m=scene.prefab(name,'Finish',0,True)
        aircraft_trim.trim(m,records[self.key],self.t,self)
        for node,p,n,uv,col,idx in primitives(self.key):
            if node in aircraft_trim.OMIT or node=='Cabin_window_frames':continue
            if node=='Tailfin_paint':
                p=p.copy()
                # The scenic fin started inside the shell. Seat its root just above
                # the cabin ceiling and just aft of the back galley.
                ceiling=self.Z+(2.43 if self.wide else 2.051)
                # On the 737 the root has long triangular faces spanning both
                # sides of the aft bulkhead. Lift both ends of these faces.
                root=(p[:,1]>self.L*.5-self.aft-.25)|(self.type=='B738')
                p[root,2]=np.maximum(p[root,2],ceiling)
                for tri in p[idx]:m.tri(*tri,col)
            else:
                if node=='Original_fin_graphic':p=p.copy();p[:,0]+=np.sign(p[:,0])*.017
                # Wing root fairings and landing gear cannot occupy the passenger floor.
                if node in ('Wing_Port','Wing_Starboard','Wing_box','Main_oleos'):
                    p=p.copy()
                    weight=np.clip((self.R+.55-abs(p[:,0]))/.62,0,1)
                    p[:,2]-=weight*np.maximum(p[:,2]-self.Z+.055,0)
                if node.startswith('Horizontal_tail'):
                    p=p.copy()
                    free=np.clip((self.R+.12-abs(p[:,0]))/.83,0,1)
                    p[:,1]-=np.maximum(p[:,1]-(self.L*.5-self.aft-.23),0)*free
                m.explicit(p,n,uv,col,idx)
        return name
    def inside(self,m):
        R=self.R;fst=self.first;last=self.last
        A=self.front;B=self.aft
        center=(A+B)/2
        H=2.335 if self.wide else 2.012 if R>1.93 else 1.957
        def box(x,s,z,w,d,h,c):m.box(*self.p(x,s,z),w,d,h,c)
        def rail(x,z,w,h,c,a=A,b=B):box(x,(a+b)*.5,z,w,b-a,h,c)
        def beam(x,z,u,v,s,w,c):m.beam(self.p(x,s,z),self.p(u,s,v),w,w,c)
        def sign(tx,x,s,h,w,t,c=SIGN,d=1,font='arialbd.ttf'):
            letters(m,tx,self.p(x,s,h),(w*d,0,0),(0,0,t),c,font)
        def loft(path,a,b,c,cap=False):
            for (x,h),(u,v) in zip(path,path[1:]):
                m.quad(self.p(x,a,h),self.p(x,b,h),self.p(u,b,v),self.p(u,a,v),c)
            if cap:
                for s in (a,b):
                    for k in range(1,len(path)-1):m.tri(*[self.p(*[path[n][0],s,path[n][1]]) for n in (0,k,k+1)],c)
        # Carpet, panelled threshold, rear and forward galley decks.
        width=2*(R-.064)
        box(0,center,-.061,width,B-A+.06,.122,FELT)
        for x in self.aisles:
            rail(x,.002,.481,.004,mat('40526e',.83,.006,.014),fst+.61,last-.61)
            for dir in (-1,1):
                rail(x+.239*dir,.006,.016,.006,mat('92b3c6',.5,.052,.07),fst+.62,last-.62)
        for s,_ in self.cross:
            box(0,s,.006,width-.038,1.225,.012,mat('777e87',.65,.16))
            for dz in (-.602,.602):box(0,s+dz,.014,width-.055,.012,.007,STEEL)
            for sign0 in (-1,1):
                if s==fst and sign0<0:continue
                # Inwards-facing exit surrounds on all closed doors.
                est,a1,_=self.base(s,self.Z+1.22,sign0,-self.inset-.03)
                for dh in (-.513,.513):
                    a0=None
                    for h in np.linspace(.035,1.876,14):
                        p=self.base(s+dh,self.Z+h,sign0,-self.inset-.006)
                        if a0 is not None:m.beam(a0,p,.023,.017,BASE)
                        a0=p
                x=self.base(s,self.Z+1.01,sign0,-self.inset-.038)[0]
                box(x,s,1.012,.038,.344,.069,STEEL)
                box(x-.029*sign0,s+.086,1.034,.027,.183,.033,EMBER)
                x=self.base(s,self.Z+1.38,sign0,-self.inset-.027)[0]
                box(x,s,1.39,.061,.186,.229,DARK)
                box(x-.032*sign0,s,1.39,.015,.152,.195,mat('a3cfeb',.25,.16,.668))
        box(-R+.184,fst,.005,.756,1.133,.024,TITAN)
        box(-R+.013,fst,.021,.054,1.125,.009,GOLD)
        # Recessed overhead panels and indirect mood lights.
        edge=.533 if not self.wide else 1.748
        loft([(-edge,H-.123),(-edge+.123,H-.037),(-edge+.245,H),(edge-.245,H),
              (edge-.123,H-.037),(edge,H-.123)],A,B,BAY)
        for d in (-1,1):
            rail(d*(edge-.141),H-.073,.087,.035,GLOW,A,B)
            rail(d*(edge-.21),H-.043,.027,.017,GLOWBLUE,A,B)
        for s in np.arange(A+.4,B,.912):
            box(0,s,H-.004,edge*2-.496,.007,.006,STEEL)
        for i,row in enumerate(self.rows):
            if i%2:continue
            s=row['s']-.026
            for x in self.aisles:
                box(x,s,H-.017,.131,.472,.023,WALL)
                box(x,s,H-.034,.079,.413,.013,GLOW)
        # Contoured luggage bins, release handles, PSU vents, row designators.
        firstbin=.543 if not self.wide else abs(self.aisles[0])+.546
        for si in (-1,1):
            p1=firstbin
            lower=1.563 if self.wide else 1.502
            cap=H-.086
            limit=sqrt(max(.05,(R-self.inset)**2-((lower-.255)/1.035)**2))
            for ia,(a,b) in enumerate(zip(self.t['door_s'],self.t['door_s'][1:])):
                lo=a+(.913 if ia==0 else .61)
                hi=b-.658
                count=max(1,round((hi-lo)/1.54));span=(hi-lo)/count
                for j in range(count):
                    start=lo+j*span;end=start+span-.012
                    x=p1
                    cross=[(x+.053,cap+.104),(x-.012,cap-.021),(x-.014,lower+.178),
                           (x+.003,lower+.096),(x+.055,lower+.039),(x+.127,lower+.004),
                           (limit+.088,lower),(limit+.095,lower+.052)]
                    loft([(u*si,z) for u,z in cross],start,end,FOAM,True)
                    ss=(start+end)*.5
                    box(si*(x-.018),ss,lower+.207,.022,.219,.054,BORDER)
                    box(si*(x-.038),ss-.003,lower+.21,.012,.164,.029,STEEL)
                    box(si*(x+.093),ss,lower+.017,.067,span-.04,.012,EDGE)
                    if j>0:box(si*x,start,lower+.298,.024,.012,.32,BASE)
                rail(si*(x+.28),lower-.015,.191,.025,WALL,lo,hi)
                rail(si*(limit-.048),lower-.014,.046,.022,ICE,lo,hi)
                rail(si*(x+.148),lower-.003,.029,.012,GLOWBLUE,lo,hi)
            for row in self.rows:
                s=row['s']-.23;x=firstbin
                box(si*(x+.291),s,lower-.029,.155,.339,.027,EDGE)
                for j in (-1,0,1):
                    m.pole(*self.p(si*(x+.311),s+j*.097,lower-.057),.024,.025,BASE,9,.037)
                    m.pole(*self.p(si*(x+.259),s+j*.097,lower-.048),.016,.018,GLOW if j==1 else FOAM,9)
                box(si*(x-.015),s+.304,lower+.117,.018,.156,.065,SLATE)
                letters(m,str(row['n']),self.p(si*(x-.028),s+.304,lower+.117),
                       (0,-si*.044*(1+int(row['n']>9)),0),(0,0,.041),SIGN)
        if self.wide:
            for d in [-1,1]:
                loft([(0,1.772),(d*.42,1.773),(d*.51,1.875),(d*.51,H-.04),(d*.42,H+.04)],
                     fst+.817,last-.765,CLOUD,True)
                rail(d*.492,1.801,.023,.033,GLOWBLUE,fst+.815,last-.765)
                for s in np.arange(fst+1.44,last-.754,1.643):
                    box(d*.516,s,2.018,.017,.015,.35,EDGE)
                    box(d*.522,s+.574,1.91,.018,.18,.039,BASE)
        # Forward flight deck bulkhead, door panel, galley carts, ovens, placards.
        def partition(s,d):
            n=34
            ys=np.linspace(.0,H+.017,n)
            edges=np.array([self.base(s,self.Z+h,1,-.033)[0] for h in ys])
            edges=np.maximum(.21,edges)
            for j in range(n-1):
                x=edges[j];v=edges[j+1]
                m.quad(self.p(-x,s,ys[j]),self.p(x,s,ys[j]),self.p(v,s,ys[j+1]),self.p(-v,s,ys[j+1]),CLOUD)
            box(0,s+.037*d,.935,.842,.055,1.87,BORDER)
            box(0,s+.071*d,.93,.798,.037,1.832,WALL)
            box(.293*d,s+.096*d,.98,.072,.023,.179,BASE)
            box(.245*d,s+.119*d,.986,.147,.041,.036,TITAN)
            box(0,s+.093*d,1.55,.463,.012,.106,NAVY)
            sign('FLIGHT DECK' if d>0 else 'LAVATORY',0,s+.103*d,1.55,.346,.041,SIGN,d)
            box(0,s+.096*d,1.396,.102,.012,.102,RED)
            box(0,s+.104*d,1.396,.068,.004,.023,WHITE)
            for z in np.linspace(.219,.396,6):box(0,s+.091*d,z,.552,.014,.011,BASE)
            for k in (-1,1):
                x=k*(1.019 if not self.wide else 1.317)
                for j in range(2 if not self.wide else 3):
                    x0=x+(j-(.5 if not self.wide else 1.))*.311
                    box(x0,s+.204*d,.47,.304,.397,.927,STEEL)
                    box(x0,s+.404*d,.47,.268,.024,.838,EDGE)
                    box(x0,s+.422*d,.521,.239,.012,.632,SILK)
                    box(x0,s+.446*d,.794,.188,.039,.036,BASE)
                    box(x0-.111,s+.419*d,.844,.027,.027,.092,EMBER)
                    box(x0,s+.269*d,.967,.312,.539,.079,CLOUD)
                    if abs(x0)>.953 and not self.wide:continue
                    box(x0,s+.11*d,1.393,.316,.186,.735,BASE)
                    for hh in [1.134,1.375,1.61]:
                        box(x0,s+.222*d,hh,.302,.042,.22,STEEL)
                        box(x0,s+.249*d,hh,.25,.026,.125,DARK)
                        box(x0,s+.276*d,hh+.082,.233,.032,.024,SILK)
                        box(x0-.08,s+.264*d,hh,.027,.007,.019,ICE)
        partition(A,1);partition(B,-1)
        # Cabin entry divider with a softly rounded shoulder and lit destination panel.
        for si in (-1,1):
            gap=abs(self.aisles[0])+.368
            wide=self.wide
            start=gap
            end=R-.139
            x=si*(start+end)*.5
            s=fst+1.236
            limit=1.815 if wide else 1.669
            for j in range(11):
                z=limit*(j+.5)/11
                rw=abs(self.base(s,z+self.Z,1,-.108)[0])
                if rw-start<.1:continue
                box(si*(rw+start)*.5,s,z,rw-start,.144,limit/11+.001,FOAM)
            y=fst+1.126
            # Decorative woodgrain insert, aluminium edge and brass accent.
            wx=si*(gap+.335)
            box(wx,y,.887,.604,.07,1.378,mat('82634e',.395,.072))
            for k in (-1,1):box(wx+.302*k,y-.039,.887,.011,.012,1.39,BRASS)
            box(wx,y-.047,1.231,.549,.019,.374,NAVY)
            sign('欢迎登机',wx,y-.058,1.291,.363,.079,SIGN,-1,'simhei.ttf')
            sign('WELCOME ABOARD',wx,y-.058,1.168,.422,.041,ICE,-1)
            box(si*gap,s,.893,.052,.195,1.764,SILK)
            if self.wide:
                box(si*.317,s,.975,.608,.19,1.95,FOAM)
        if self.wide:
            box(0,fst+1.124,1.332,.924,.069,.579,NAVY)
            sign('PVG',0,fst+1.082,1.378,.422,.141,SIGN,-1)
            sign('SHANGHAI   /   PUDONG',0,fst+1.082,1.209,.644,.043,ICE,-1)
        for s,_ in self.cross:
            for x in self.aisles:
                z=H-(.136 if self.wide else .063)
                box(x,s,z,.426,.068,.106,BAY)
                for d in (-1,1):
                    sign('EXIT',x,s+.038*d,z,.178,.072,EMBER,d)
                    box(x-.155,s+.037*d,z,.047,.006,.047,MOSS)
                    box(x+.155,s+.037*d,z,.047,.006,.047,MOSS)
            self.beams.append([0,s,H-.215,3.34,1.05])
        for de in self.aisles:
            for s in np.arange(fst+3.12,last-1,3.753):
                self.beams.append([de,s,H-.146,4.572,1.12])
    def describe(self):
        # Aisle line centres also drive the automatic, reversible guided walk.
        return dict(type=self.type,name=self.t['label'],r=self.R,length=self.L,sill=self.Z,
                    windows=[round(x,4) for x in self.windows],aisles=self.aisles,
                    # The crown curves sharply into the sidewall at head height.
                    # Leave room for crew standing outside the transverse lane.
                    crossLimit=round(max(.569,self.aisles[-1]+.269),4),
                    cross=self.cross,rows=self.rows,lights=np.round(self.beams,4).tolist())

def plush(m,x,y,z,w,l,h,r,c,tilt=0,n=4):
    """Rounded cushion with rolled corners and a shallow crown."""
    edges=min(r,w*.49,l*.49,h*.49)
    series=[]
    for du,dd in [(-.5,.8),(-.476,.36),(-.395,.047),(.28,0),(.436,.27),(.5,.88)]:
        half=w*.5-edges*dd;length=l*.5-edges*dd
        a=min(half*.98,length*.98,edges)
        ring=[]
        for ax,ay,offset in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)):
            for t in np.linspace(offset*pi*.5,(offset+1)*pi*.5,n):
                ring.append((x+ax*(half-a)+a*cos(t),y+ay*(length-a)+a*sin(t)+du*tilt,z+du*h))
        series.append(ring)
    surface(m,series,c,flip=True,closed=True)
    for j in [0,-1]:
        a=series[j]
        for k in range(1,len(a)-1):m.tri(a[0],a[k],a[k+1],c)
def seatkit(scene,premium,shade):
    name='Onboard/Chair_'+str(int(premium))+'_'+str(shade)
    m=scene.prefab(name,'WalkSeatAir',61,True)
    main=mat((('243450','5a3344','213d45') if premium else ('254975','424864','265553'))[shade],.746,.016,.012)
    accent=mat(('547fa7','885463','58918c')[shade],.77,.014,.012)
    thread=mat(('96b5cc','c69a91','96c2be')[shade],.73,.042)
    shell=mat('e3dfd5' if premium else 'cad0d6',.408,.132,.012)
    trim=mat('51443d' if premium else '35404a',.489,.185)
    # Local seat yaw points forward toward the nose. The back cushion leans aft.
    w=.535 if premium else .416
    depth=.528 if premium else .465
    for sign in (-1,1):
        x=sign*(w*.36)
        m.beam((x,.025,.031),(x,-.056,.394),.043,.069,STEEL)
        m.beam((x,.163,.024),(x,.054,.38),.036,.053,BASE)
        m.box(x,.054,.024,.064,.432,.042,BASE)
        m.box(x,-.114,.338,.06,.072,.047,STEEL)
    m.box(0,.047,.368,w*.954,depth*.92,.077,trim)
    plush(m,0,.084,.445,w,depth,.12,.042,main,n=3)
    plush(m,0,-.157,.872,w,.094,.932,.037,shell,-.131,n=3)
    plush(m,0,-.098,.888,w-.024,.094,.863,.046,main,-.129,n=3)
    for sign in (-1,1):
        x=sign*(w*.5-.041)
        plush(m,x,-.069,.855,.069,.087,.656,.032,accent,-.125,n=3)
        x=sign*(w*.5-.012)
        m.beam((x,-.019,.568),(x,-.111,1.127),.006,.006,thread)
        m.box(x,.064,.543,.036,.117,.234,shell)
        plush(m,x,.077,.671,.056,.428,.059,.021,trim,n=3)
        m.box(x,.227,.653,.048,.084,.024,TITAN)
        m.box(x,.246,.666,.029,.017,.009,BASE)
        # Belt webbing and two separate buckle halves rest on the seat pad.
        m.beam((x*.88,-.019,.506),(sign*.046,.128,.511),.034,.007,STRAP)
        m.box(sign*.043,.132,.516,.052,.034,.008,TITAN,-sign*.502)
        m.box(sign*.042,.133,.522,.028,.021,.006,BASE,-sign*.502)
    plush(m,0,-.157,1.248,w-.032,.157,.239,.069,accent,-.035)
    for sign in [-1,1]:plush(m,sign*(w*.5-.068),-.107,1.246,.086,.153,.211,.042,main,-.041,n=3)
    # White antimacassar draped over both faces of the headrest.
    for a,b in [((-.243,1.183),(-.244,1.322)),((-.244,1.322),(-.193,1.369)),
                ((-.193,1.369),(-.112,1.369)),((-.112,1.369),(-.076,1.336)),((-.076,1.336),(-.065,1.19))]:
        width=w*.555
        m.quad((-width/2,*a),(width/2,*a),(width/2,*b),(-width/2,*b),BAY)
    m.box(0,-.249,1.263,w*.362,.004,.009,accent)
    m.box(0,-.066,1.228,w*.32,.011,.014,accent)
    # Seatback display, tray table latch, literature pocket and a safety card.
    def rear(z):return -.223-(z-.875)*.145
    def panel(x,h,w,d,t,c,off=0):
        m.beam((x,rear(h-t*.5)-off,h-t*.5),(x,rear(h+t*.5)-off,h+t*.5),d,w,c)
    panel(0,1.047,w-.067,.056,.236,trim,.022)
    panel(0,1.053,w-.089,.013,.19,mat('0f192a',.192,.187,.071),.056)
    panel(0,1.054,w-.107,.008,.173,mat('173d6a',.265,.164,.44),.064)
    panel(0,1.003,w-.108,.006,.012,GLOWBLUE,.067)
    panel(0,1.147,.028,.006,.006,GLOW,.067)
    letters(m,'PVG',(0,rear(1.072)-.075,1.072),(.106,0,0),(0,-.006,.046),SIGN)
    panel(0,.807,w-.065,.042,.214,shell,.013)
    panel(0,.895,.06,.017,.034,trim,.043)
    panel(0,.762,w-.128,.009,.011,BASE,.038)
    panel(0,.536,w-.067,.027,.18,main,.026)
    panel(0,.615,w-.055,.019,.023,accent,.043)
    panel(.03,.645,.169,.01,.069,FOAM,.024)
    panel(.03,.672,.154,.008,.017,RED,.037)
    return name
