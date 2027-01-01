"""Dressed passenger bodies, trained poses and single-material animated exports."""
from inside.portrait import *
from inside import wardrobe
from fleet import records,primitives
from scipy.interpolate import PchipInterpolator
THREAD=mat('e6ddcb',.65)
PEARL=mat('f4f0e3',.30,.20)
RIM=mat('c6ab72',.239,.615)
BLADE=mat('21344f',.583,.074)
LEATHER=mat('4d362d',.524,.082)
SILVER=mat('b3bcc2',.271,.743)
FLANNEL=mat('3b4959',.746)
NIGHT=mat('151d2d',.696,.061)
BURG=mat('861b32',.45,.101)
REDTAIL=mat('b82f39',.51,.043)
COLORS=['b98963','474e52','bcb297','884147','324d5c','827c70','bd8679','39564f','485273','e7cdb0','626d80','94a7a7','5a3949','a39183','654133','4d4840']
def weave(h):
    return mat(h,.697,.029)
def cylframe(d,ref):
    b=unitv(np.cross(d,np.array(ref)))
    return unitv(np.cross(b,d)),b
def patchmesh(m,grid0,col,closed=False,reverse=False):
    q=V(grid0);p=q.reshape(-1,3)
    ix=grid(*q.shape[:2],closed,reverse)
    m.explicit(p,normals(p,ix),None,col,ix)
def band(m,points,wd,c,ref=(0,1,0)):
    flat=simple_strip(V(points),wd*.5,ref)
    patchmesh(m,flat,c)
def sewn(m,p,w,c):
    p=np.array(p,dtype=float)
    d=unitv(np.gradient(p,axis=0));e0,e1=cylframe(d,[0,0,1])
    s=np.linspace(0,tau,6)[:-1]
    patchmesh(m,p[:,None,:]+w*(e0[:,None,:]*np.cos(s)[None,:,None]+e1[:,None,:]*np.sin(s)[None,:,None]),c,True,True)
def base_body():
    src=DATA/'Passenger/G05C_Concierge.glb'
    records.setdefault('G05C_Concierge',dict(file='../Passenger/'+src.name,sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
    src=list(primitives('G05C_Concierge'))
    sc=max(v[:,2].max() for name,v,*_ in src if name=='Torso')/1.463
    body={}
    for nm,v,n,uv,rgb,ix in wardrobe.fit(src):
        if nm in body:
            a,b,_,i=body[nm]
            body[nm]=(np.vstack((a,v/sc)),np.vstack((b,n)),rgb,np.vstack((i,ix+len(a))))
        else:body[nm]=(v.copy()/sc,n.copy(),rgb,ix)
    return body
base_body=lru_cache(None)(base_body)
class Dressed(Portrait):
    def __init__(self,kind,j,moving=False,look=0):
        super().__init__(kind,j,moving,look)
        self.body=base_body()
        self.coat=weave(COLORS[(self.id*7+self.number*4+2)%len(COLORS)])
        self.pants=weave(['363439','374354','303f55','47423e','3f3937','243341'][self.id%6])
        self.bag=moving and kind=='PhoneGuest' and j>=3
        self.casual=self.id%4
        self.coatcolor=self.coat
        if self.staff:
            self.coat=mat(('142c4d','242a46','1e3847')[int(kind=='Dispatch')+int(self.crew and j>0)],.567,.084)
            self.pants=mat('1c2438',.612,.042)
        self.ramp=(kind=='Ramp')
        if self.ramp:
            self.coat=mat('23324a',.631,.06);self.pants=mat('283341',.694)
            self.casual=3
        self.torso=workmesh('suit')
        self.live=[];self.pivot=1.488
        self.wt=.962 if self.female else 1.036
        self.deep=self.rng.uniform(.94,1.097)
        if self.look and not self.staff:
            self.wt*=self.rng.uniform(.933,1.067)
            self.casual=(self.id//11+look*3)%4
        self.walks=moving
    def upper(self):
        # Vary the cross-section around the chest, shoulders and waist.
        # The collar closes high at the back with a dropped neckline in front.
        m=self.torso
        z0=.946 if self.staff or self.casual==1 else .958
        f=self.female
        profile=np.array([[z0-.035,.197,.129,.005],[z0,.195,.126,.005],
            [1.029,.173 if f else .185,.113,.006],[1.104,.148 if f else .173,.095 if f else .114,.005],
            [1.167,.149 if f else .172,.104 if f else .116,.002],
            [1.246,.169 if f else .183,.116,.006],
            [1.309,.174 if f else .191,.119 if f else .128,.007],
            [1.364,.18 if f else .202,.11 if f else .123,-.003],
            [1.407,.195 if f else .211,.098 if f else .112,-.009],
            [1.425,.181 if f else .195,.091,-.006],
            [1.45,.126,.081,-.003],[1.474,.079,.068,-.001]])
        contour=PchipInterpolator(profile[:,0],profile[:,1:])
        def outline(theta,z):
            theta,z=np.broadcast_arrays(theta,z)
            a=contour(z)
            rx=a[...,0]*self.wt;ry=a[...,1]*self.deep;y0=a[...,2]
            s=np.sin(theta);c=np.cos(theta)
            waist=smooth((1.229-z)/.209)*(.15+.83*smooth((z-z0+.04)/.069))
            fold=.0036*waist*np.sin(z*121.+s*5.47)*np.sin(4*theta+1.)
            fold+=.0022*np.sin(12.*theta+z*10.3)*(.33+.61*np.cos(10.*z)**2)
            fold+=.0021*np.sin(16.*theta+.81*np.sin(z*25.))*(.24+.733*np.exp(-((z-1.247)/.1)**2))
            # A brushed satin finish along the uneven silhouette.
            x=(rx+fold)*s
            bust=.018*np.exp(-((np.abs(x)-.074)/.056)**2-((z-1.292)/.073)**2)*int(f)*clamp(c)
            y=(ry+fold)*c+y0+bust
            h=z-.014*s*s*smooth((z-1.385)/.053)-.019*smooth((z-1.428)/.049)*clamp(c)
            return np.stack([x,y,h],axis=-1)
        t=np.arange(36)*tau/36
        z=np.r_[z0-.033,z0-.029,np.linspace(z0-.021,1.474,34)]
        q=outline(t[None,:],z[:,None])
        patchmesh(m,q,self.coat,True)
        for a in (q[0],q[-1]):
            mid=a.mean(0)
            for i in range(len(t)):m.tri(mid,a[i-1],a[i],self.coat)
        def pos(x,z,depth=.004):
            theta=np.arcsin(np.clip(x/(contour(z)[...,0]*self.wt),-.996,.996))
            p=outline(theta,z)
            p[...,1]+=depth
            return p
        def panel(rows,c,delta=.007):
            p0=[]
            for z,x1,x2 in rows:
                p0.append(pos(np.linspace(x1,x2,7),z,delta))
            patchmesh(m,p0,c)
        if self.ramp:
            hi=mat('c7de2c' if self.number!=1 else 'ff682b',.643,.012,.12)
            tape=mat('d6dfdf',.414,.213,.166)
            # Shaped mesh vest over the navy shirt, including the back.
            def vest(z1,z2,c,gap):
                t2=np.arange(40)*tau/40.
                q=outline(t2[None,:],np.linspace(z1,z2,max(3,int(65*(z2-z1))))[:,None])
                q[:,:,:2]*=gap
                patchmesh(m,q,c,True)
            vest(.945,1.31,hi,1.054)
            for z in (1.012,1.122):vest(z,z+.041,tape,1.079)
            for sign in (-1,1):
                panel([(1.454,.078*sign,.112*sign),(1.414,.057*sign,.17*sign),
                       (1.361,.035*sign,.164*sign),(1.315,.014*sign,.165*sign),(1.292,.004*sign,.171*sign)],hi,.012)
                panel([(1.449,.087*sign,.113*sign),(1.398,.089*sign,.127*sign),
                       (1.33,.092*sign,.132*sign),(1.27,.088*sign,.129*sign),
                       (1.181,.079*sign,.117*sign),(1.143,.079*sign,.117*sign)],tape,.018)
                shoulder=np.array([pos(.099*sign,z,.017) for z in [1.445,1.41,1.358,1.291,1.245,1.166]])
                shoulder[:,1]*=-1.;shoulder[:,1]-=.021
                band(m,shoulder,.048,tape)
                m.beam(shoulder[0],pos(.096*sign,1.444,.017),.048,.021,hi)
            sewn(m,[pos(0,z,.014) for z in np.linspace(.951,1.299,19)],.0045,BLADE)
            mx=pos(.102,1.291,.029)
            m.box(*mx,.082,.009,.053,BLADE,-.22)
            m.box(*(mx+[0,.005,.0]),.072,.003,.044,PEARL,-.22)
            m.box(*(mx+[-.021,.011,0]),.018,.003,.029,FLANNEL)
            for jj in range(3):m.box(*(mx+[0.,.009,.009-jj*.009]),.028,.002,.0034,BLADE)
            # Shoulder radio with an aerial, grille and two knobs.
            radio=pos(-.093,1.324,.032)
            m.box(*radio,.069,.042,.114,NIGHT,.19)
            m.tube(radio+[-.02,0,.044],radio+[-.02,-.022,.168],.004,NIGHT,8)
            for j in range(5):m.box(*(radio+[0,.022,.026-.008*j]),.045,.004,.002,FLANNEL,.19)
            for k in (-.006,.015):m.tube(radio+[k,0,.052],radio+[k,0,.067],.006,REDTAIL if k>0 else FLANNEL,8)
        elif self.staff or self.casual in (0,2):
            collar=PEARL if self.staff else weave(['c3b39b','ecd9c8','b5bbc1'][self.id%3])
            shirt=mat('ede6da',.651) if self.staff else collar
            # Inset shirt, doubled lapels with rolled edge, and collar points.
            panel([(1.461,-.084,.084),(1.417,-.082,.082),(1.372,-.079,.079),(1.318,-.06,.06),
                  (1.24,-.032,.032),(1.192,-.003,.003)],shirt,.01)
            for sign in (-1,1):
                def patch0(rows,c,depth):
                    panel([(z,sign*x1,sign*x2) for z,x1,x2 in rows],c,depth)
                patch0([(1.458,.061,.086),(1.433,.048,.113),(1.386,.043,.137),
                        (1.358,.039,.098),(1.347,.032,.125),(1.299,.019,.087),
                        (1.238,.0,.042),(1.198,-.013,.013)],tint(self.coat,1.551),.015)
                patch0([(1.455,.026,.064),(1.436,.012,.073),(1.391,.031,.061),(1.357,.052,.055)],collar,.019)
                sewn(m,[pos(a*sign,z,.018) for z,a in [(1.436,.061),(1.386,.047),(1.357,.04),
                         (1.312,.026),(1.26,.014),(1.19,.004)]],.00119,tint(self.coat,2.4))
                sewn(m,[pos(x*sign,z,.005) for x,z in [(.044,1.145),(.071,1.073),(.113,1.036)]],.00138,tint(self.coat,.55))
                panel0=[pos(x*sign,z,.005) for x,z in [(.055,1.087),(.133,1.086)]]
                band(m,panel0,.012,tint(self.coat,1.226))
            if self.staff:
                self.insignia(pos,panel)
            for k in range(3):
                mid=pos(-.011,1.178-k*.081,.008)
                m.tube(mid,mid+[0,.005,0],.0079,BRASS if self.staff else LEATHER,10,.0074)
            sewn(m,[pos(-.023,z,.005) for z in np.linspace(z0,1.186,15)],.0019,tint(self.coat,.661))
        else:
            detail=tint(self.coat,.743)
            u,v=np.meshgrid(t,np.linspace(z0-.029,z0+.014,5))
            bottom=outline(u,v);bottom[:,:,:2]*=1.017
            patchmesh(m,bottom,detail,True)
            if self.casual==1:
                for x in [-.004,.004]:
                    sewn(m,[pos(x,z,.006) for z in np.linspace(z0,1.445,21)],.0023,BASE)
                m.box(*pos(.0,1.378,.012),.009,.006,.033,TITAN0)
                for sign in (-1,1):
                    sewn(m,[pos(x*sign,z,.009) for x,z in [(.052,1.422),(.069,1.371),(.062,1.268)]],.0022,THREAD)
                form(m,[(0,-.049,1.36,.151,.091),(0,-.046,1.434,.142,.111),
                        (0,-.065,1.492,.104,.094),(0,-.057,1.509,.087,.066)],detail,24)
            else:
                # Small stitched pocket on a crew-neck knit.
                panel([(1.317,.048,.131),(1.262,.049,.123),(1.225,.075,.103)],tint(self.coat,.96),.006)
                sewn(m,[pos(.05,1.319,.008),pos(.131,1.319,.008)],.0023,detail)
        form(m,[(0,.002,1.427,.087,.076),(0,0,1.469,.077,.07),
                (0,0,1.482,.068,.063),(0,0,1.484,.061,.058)],PEARL if self.staff else tint(self.coat,.861),28)
        self.arms()
    def insignia(self,pos,panel):
        m=self.torso
        # Fitted crimson silk scarf with two bias-cut tails and satin braid.
        if self.female:
            fabric=BURG if self.crew else mat('126677',.432,.064)
            form(m,[(0,.001,1.437,.092,.088),(0,.003,1.458,.087,.084),(0,.002,1.467,.083,.079),
                    (0,-.004,1.48,.075,.073),(0,-.004,1.487,.062,.061),(0,-.002,1.487,.051,.055)],fabric,44)
            for zz in (1.451,1.462,1.469):
                a0=np.linspace(-1.28,1.28,25)
                sewn(m,np.c_[.082*np.sin(a0),.084*np.cos(a0),zz+.0041*np.sin(2.7*a0)],.00144,tint(fabric,1.331))
            for j in (0,1):
                q=bez((-.022,.095,1.453),(.008,.137,1.392),(.033,.157,1.361),(.006,.171,1.301),11) if j==0 else bez(
                    (-.024,.103,1.457),(-.047,.143,1.423),(-.053,.154,1.383),(-.091,.156,1.339),11)
                v=np.linspace(0.,1.,11)
                width=.021+v*.016
                rows=simple_strip(q,width)
                center=q.copy();center[:,1]+=.007*np.sin(v*pi)
                patchmesh(m,np.stack([rows[:,0],center,rows[:,1]],axis=1),fabric if j else tint(fabric,1.336))
                for l in (0,1):
                    sewn(m,rows[:,l],.00144,PEARL)
                    sewn(m,rows[:,l]*.82+center*.18+[0,.002,0],.00106,RIM)
            form(m,[(-.021,.098,1.422,.014,.014),(-.021,.103,1.447,.029,.023),(-.025,.098,1.466,.025,.019),
                    (-.022,.098,1.48,.013,.013)],tint(fabric,1.12),16,True)
        else:
            panel([(1.445,-.021,.021),(1.41,-.013,.013),(1.35,-.024,.024),(1.249,-.021,.021),(1.205,.003,.009)],BURG,.018)
        # Wings, number strip and a discreet pin on the opposite lapel.
        mx=pos(.091,1.321,.034)
        m.box(*mx,.067,.006,.015,RIM,-.109)
        m.box(*(mx+[0.,.0037,0.]),.058,.002,.011,BLADE,-.109)
        for j in range(7):
            m.box(*(mx+[-.024+.006*j,.007-j*.00054,.0]),.0034,.0012,.0038,PEARL)
        P=mx+[0,.001,.029]
        for sign in (-1,1):
            for j in range(3):
                a=P+V([.003*sign,0,.003*j]);b=P+V([(.025+j*.005)*sign,.001,.004*j+.006])
                m.beam(a,b,.0025,.0021,RIM)
        m.tube(P,P+[0,.004,0],.0061,RIM,11)
    def arms(self):
        m=self.torso
        # Elbow guides and grip sockets are authored in the body frame.
        folded=self.crew or self.relax and not self.sitting and self.look==4
        reader=self.kind=='Reader' and not self.relax
        device=self.kind in ('PhoneGuest','Concierge','Dispatch') and not self.relax
        photo=self.kind=='Photographer' and not self.relax
        read=reader and (not self.moving or self.number==0)
        if device or read:
            self.turn=3.1 if not self.staff else -5.4
        for sign in [-1,1]:
            side=sign
            shoulder=V([sign*(.168 if self.female else .187),-.003,1.371])
            elbow=V([sign*.213,.04,1.127])
            wrist=V([sign*.216,.064,.926])
            point=V([-.08*sign,.16,-1.])
            moving=self.moving and not self.bag
            if self.sitting:
                elbow=V([sign*.186,.05,1.14]);wrist=V([sign*.141,.211,1.045]);point=V([-.25*sign,1.,-.151])
            if self.coffee and sign>0:
                elbow=V([.206,.068,1.127])
                wrist=V([.134,.219,1.192])
            elif self.relax and self.sitting:
                elbow=V([sign*.19,.046,1.119]);wrist=V([sign*.121,.229,1.005])
                point=V([-.297*sign,.912,-.27])
            elif self.ramp:
                elbow=V([sign*.247,.019,1.111])
                wrist=V([sign*.236,.197,.978])
                point=V([-.21*sign,.427,-.83])
                if self.number==1 and sign>0:
                    elbow=V([.242,.069,1.123]);wrist=V([.123,.234,1.205]);point=V([-.688,-.316,.721])
            elif folded:
                elbow=V([sign*.20,.055,1.133])
                wrist=V([sign*.086,.181+.011*sign,1.04+.018*sign])
                point=V([-sign,.031,-.353])
            elif read or self.kind in ('Concierge','Dispatch'):
                elbow=V([sign*.215,.051,1.133])
                wrist=V([sign*.153,.241,1.186])
                point=V([-.34*sign,.461,.918])
            elif device and (sign==1 or (not self.moving and self.number%2==0)):
                elbow=V([sign*.201,.032,1.16])
                wrist=V([.023+sign*.072,.222,1.208+.017*sign])
                point=V([-.416*sign,.438,.893])
            elif photo:
                elbow=V([sign*.213,.064,1.098])
                wrist=V([sign*.128,.218,1.092])
                point=V([-.76*sign,.416,.47])
            elif self.bag and sign<0:
                elbow=V([-.238,.016,1.15]);wrist=V([-.317,-.02,1.007]);point=V([-.202,-.144,-1.])
            # A relaxed sleeve has a rounded shoulder and a compressed inner bend.
            top=shoulder
            start=top+[0.,0.,.047]
            upper=unitv(elbow-top);lower=unitv(wrist-elbow)
            radius=.967 if self.female else 1.032
            specs=[(-.181,.022),(-.143,.046),(-.091,.062),(.012,.071),(.18,.071),(.381,.065),
                   (.62,.059),(.78,.055),(.876,.06),(.935,.056),(1.,.059),
                   (1.069,.056),(1.135,.059),(1.231,.055),(1.307,.05),(1.411,.05),
                   (1.621,.045),(1.79,.042),(1.87,.042),(1.889,.044),(1.97,.043),(2.,.044)]
            rows=[];light=[]
            for j,(u,rv) in enumerate(specs):
                s0=top+(elbow-top)*u if u<1. else elbow+(wrist-elbow)*(u-1)
                s0[0]-=sign*.032*smooth((.148-u)/.324)
                s0[2]+=.006*smooth((.193-u)/.323)
                # Smooth the elbow and vary the sleeve length between garments.
                mid=1.-smooth(abs(u-1.)/.239)
                s0+=mid*(lower-upper)*.009
                axis=unitv(upper+(lower-upper)*smooth((u-.67)/.615))
                u0,v0=cylframe(axis,[1.,0.,0.])
                th=np.arange(18)*tau/18.
                wave=np.exp(-((u-1.07)/.359)**2)
                wrinkle=.023*np.sin(4.*th+j*.517)+.025*np.cos(6.*th-j*.314)+.049*wave*np.sin(3.*th+j*1.69)
                off=radius*rv*(1.+wrinkle)
                q=s0[None,:]+np.outer(off*np.cos(th),u0)+np.outer(off*np.sin(th)*1.145,v0)
                q+=np.outer(.0072*wave*np.sin(2*th+j*.93),axis)
                rows.append(q)
            sleeve=workmesh('sleeve')
            patchmesh(sleeve,rows,self.coat,True,True)
            for i in (0,-1):
                center=rows[i].mean(0)
                for jj in range(18):sleeve.tri(center,rows[i][jj-1],rows[i][jj],self.coat)
            patchmesh(sleeve,np.array([*rows[-4:-2]])*1.001,tint(self.coat,.593),True,True)
            if self.staff:
                patchmesh(sleeve,np.array([rows[-2],rows[-1]+lower*.008]),PEARL,True,True)
                if self.crew:patchmesh(sleeve,np.array([rows[-4],rows[-3]])*1.002,RIM,True,True)
                else:
                    for j in range(3):sleeve.tube(wrist-lower*(.027+.021*j)+[sign*.043,0,0],wrist-lower*(.027+.021*j)+[sign*.046,0,0],.0047,RIM,8)
            free=bool(self.moving and not read and not photo and not (reader and sign>0) and not (device and sign>0) and not (self.bag and sign<0))
            self.meshpart(sleeve,9,sign if free else 0)
            if self.coffee and sign>0:self.grip(sign,wrist,'cup')
            elif folded:self.grip(sign,wrist,'fold')
            elif read or self.kind in ('Concierge','Dispatch'):self.grip(sign,wrist,'book')
            elif device and (sign==1 or (not self.moving and self.number%2==0)):self.grip(sign,wrist,'phone')
            elif photo:self.grip(sign,wrist,'camera')
            elif self.ramp and sign<0:self.grip(sign,wrist,'wand')
            elif self.ramp and self.number==1:self.grip(sign,wrist,'radio')
            elif self.bag and sign<0:self.grip(sign,wrist,'case')
            elif reader and sign>0:self.grip(sign,wrist,'bookside')
            else:self.grip(sign,wrist,'lap' if self.sitting else 'loose',free)
        if self.coffee:
            paper=mat('f5ead8',.533);sleeve=mat('915335' if self.look!=9 else '176252',.716)
            def cup(z,h,a,b,c):m.tube((.077,.274,z),(.077,.274,z+h),a,c,24,b)
            cup(1.156,.128,.031,.0435,paper)
            cup(1.179,.063,.0345,.041,sleeve)
            cup(1.281,.009,.046,.046,NIGHT)
            cup(1.289,.009,.044,.04,NIGHT)
            m.box(.078,.241,1.299,.014,.007,.004,BASE)
        elif self.ramp:
            # The marshalling baton sits across the palm and points down.
            base=V([-.237,.167,.916]);end=V([-.172,.321,.858])
            m.tube(base,end,.017,NIGHT,11)
            m.tube(end,end+[.01,.021,-.009],.023,PEARL,11)
            m.tube(end+[.009,.02,-.008],end+[.091,.213,-.08],.021,mat('ff5422',.41,.072,.91),14,.019)
            m.tube(end+[.091,.213,-.08],end+[.094,.221,-.084],.019,REDTAIL,14)
        elif read or self.kind in ('Dispatch','Concierge'):
            book=reader
            # Open book or agent's hand terminal, held between both articulated hands.
            case=mat('824136',.637) if book else BLADE
            for s in ([-1.,1.] if book else [0.]):
                x=s*.062
                m.box(x,.302,1.267,.123 if book else .252,.025,.18,case,-s*.11)
                m.box(x,.285,1.267,.117 if book else .231,.016,.161,THREAD if book else mat('487495',.323,.13,.179),-s*.11)
                if book:
                    for j in range(9):m.box(x,.273,1.319-j*.014,.09,.002,.0014,BASE,-s*.11)
                    if s>0:
                        m.box(x,.322,1.294,.077,.006,.041,PEARL)
                        m.box(x,.326,1.294,.052,.004,.004,REDTAIL)
                else:m.box(.1,.317,1.33,.022,.009,.012,BLACK0)
        elif device:
            x=.023
            # Layered display, case, lens and side keys.
            m.box(x,.277,1.287,.079,.014,.151,mat('252734',.271,.68))
            m.box(x,.268,1.287,.071,.006,.138,mat('4b97bb',.174,.12,.29))
            for j in range(3):m.tube((x+.019,.283,1.343-j*.013),(x+.019,.287,1.343-j*.013),.0054,BLACK0,9)
            m.box(x-.04,.277,1.312,.004,.006,.026,SILVER)
        elif photo:
            m.box(.0,.242,1.149,.174,.081,.111,BLACK0)
            m.box(.027,.237,1.217,.056,.054,.031,LEATHER)
            for i in [-1,1]:
                sewn(m,[(.075*i,.055,1.452),(.103*i,.144,1.345),(.083*i,.211,1.191)],.0086,LEATHER)
            m.tube((0,.278,1.146),(0,.359,1.146),.044,BASE,18)
            m.tube((0,.349,1.146),(0,.362,1.146),.042,BLACK0,19)
            m.tube((0,.361,1.146),(0,.365,1.146),.034,mat('24465b',.127,.62),19)
        elif reader:
            m.box(.216,.101,.896,.034,.138,.209,LEATHER)
        if self.bag:
            m.tube((-.384,-.054,.926),(-.286,-.054,.926),.0125,BLACK0,10)
            for x in (-.384,-.286):m.tube((x,-.054,.926),(x,-.054,.555),.009,SILVER,7)
    def grip(self,sign,wrist,mode,free=False):
        """The palm and all five tapered digits fit the local prop surface."""
        hand=workmesh('hand')
        palm=self.skin;knuckle=tint(palm,.953)
        nail=mat('d5a18c' if self.female else 'bd876f',.443,.023)
        def sweep(points,ref,width,thickness,colour,detail=False):
            points=V(points);r=len(points);tan=unitv(np.gradient(points,axis=0))
            a,b=cylframe(tan,ref)
            ang=np.arange(10)*tau/10.
            q=points[:,None,:]+np.outer(width,np.cos(ang))[:,:,None]*a[:,None,:]+np.outer(thickness,np.sin(ang))[:,:,None]*b[:,None,:]
            patchmesh(hand,q,colour,True,True)
            for j in (0,r-1):
                for i in range(10):hand.tri(points[j],q[j,i-1],q[j,i],colour)
            if detail:
                y=b[-2] if b[-2,1]>0 else -b[-2]
                mid=points[-3]+y*(thickness[-3]-.00046)
                coords=mid+np.outer(np.cos(ang)*.00403,a[-2])+np.outer(np.sin(ang)*.00484,tan[-2])
                for k in range(len(coords)):hand.tri(mid+.00088*y,coords[k-1],coords[k],nail)
        def finger(points,width,tip=True,thick=1.):
            list0=np.array([1.024,.993,1.035,.933,.979,.881,.869,.821,.722,.339])*width
            ps=bez(*points,10)
            ref=(0,0,1.) if abs(unitv(ps[-1]-ps[0])[2])<.876 else (1.,0.,.022)
            sweep(ps,ref,list0*.936,list0*thick,knuckle,tip)
        if mode in ('lap','loose','wand','radio','case','bookside'):
            # Palm coordinates. The thumb points forward on a relaxed
            # hanging hand and towards the midline when resting on a thigh.
            lap=mode=='lap';held=mode in ('case','wand','bookside','radio')
            forward=unitv(V([-.265*sign,.948,-.241] if lap else
                  [-.12,-.298,-1.] if mode=='case' else [.194,.327,-.878] if mode=='wand' else
                  [-.669,-.442,.721] if mode=='radio' else [-.068*sign,.218,-.963]))
            ref=([-.98*sign,-.23,-.084] if lap else [1.,-.08,.097] if mode=='case' else
                [.27,1.,-.348] if mode=='wand' else [.183,.03,.96] if mode=='radio' else
                [0.,1.,.083])
            side,normal=cylframe(forward,ref)
            natural=V([0.,0.,-1.] if lap else [0.,-1.,0.] if mode=='radio' else [0.,1.,0.] if mode=='case' else [-sign,0.,0.])
            if normal@natural<0.:normal=-normal
            def at(s,h,d):
                return wrist+side*s+forward*h+normal*d
            handscale=.929 if self.female else 1.
            sweep([at(0.,-.019,.0),at(0.,-.004,0.),at(.0,.013,.0),at(.002,.029,.001),
                at(.004,.048,.004),at(.003,.068,.005),at(.0,.08,.006),at(-.001,.091,.007)],
                side,np.array([.019,.022,.027,.034,.038,.039,.036,.031])*handscale,
                [.017,.019,.018,.018,.016,.014,.013,.011],palm)
            for i in range(4):
                length=[.072,.078,.071,.054][i]*handscale
                x=(1.5-i)*.0172*handscale
                h=.077+.004*sin(i*1.71)
                fold=(.49+.045*i) if held else (.26+.024*i) if not lap else (.146+.014*i)
                f=.62 if held else .944
                k=1.118 if lap else .961
                finger([at(x,h,.005),at(x*k,h+length*.373,.009),
                    at(x*k,h+length*(.74 if not held else .711),.007+fold*length*.667),
                    at(x*k,h+length*f,.006+fold*length*1.39)],.00895*handscale-i*.00031,False)
            finger([at(.018,.017,.004),at(.036,.029,.016),at(.047,.052,.029),
                    at(.034 if held else .045,.082,.046 if held else .03)],.0119*handscale,False)
        elif mode=='cup':
            mid=V([.125,.274,1.208])
            sweep(bez(wrist+[.004,-.016,-.009],wrist,mid+[.014,-.017,0.],mid,8),[0.,0.,1.],
                  [.022,.025,.029,.033,.036,.036,.033,.027],
                  [.022,.023,.022,.018,.016,.013,.012,.01],palm)
            for i in range(4):
                start=mid+[(1.5-i)*.0014,-.005,.024-i*.0156]
                finger([start,start+[.004,.028,.004],start+[-.018,.056,.002],start+[-.053+i*.002,.052-i*.001,-.002]],.0084-.00031*i)
            a=wrist+[-.009,-.001,.012]
            finger([a,a+[-.014,.011,.009],a+[-.029,.021,.036],a+[-.072,.007,.032]],.011)
        elif mode=='fold':
            center=wrist+[sign*-.057,sign*.005,-.012]
            outer=center+[-sign*.039,0.,-.014]
            sweep(bez(wrist+[sign*.019,-.008,.009],wrist,center,outer,8),[0.,0.,1.],
                  [.023,.026,.029,.034,.036,.036,.033,.027],
                  [.024,.023,.022,.019,.015,.014,.012,.009],palm)
            for i in range(4):
                start=outer+[sign*.013,0.,.022-i*.0149]
                length=[.064,.071,.066,.052][i]
                end=start+[-sign*length,-.009,-.016+i*.0019]
                finger([start,start+[-sign*.021,.007,-.004],end+[sign*.012,.006,-.006],end],.00827-i*.00035)
            thumb=center+[sign*.018,0.,.016]
            finger([thumb,thumb+[-sign*.024,.008,.024],thumb+[-sign*.041,.008,.027],thumb+[-sign*.064,.005,.016]],.0109)
        elif mode=='camera':
            mid=V([.091*sign,.266,1.143])
            sweep(bez(wrist+.009*sign,wrist,mid+[sign*.027,-.009,.0],mid,8),[0.,0.,1.],
                [.023,.025,.028,.034,.038,.035,.031,.029],
                [.019,.024,.024,.023,.018,.019,.018,.013],palm)
            for i in range(4):
                a=mid+[.006*sign,-.016,.027-.015*i]
                b=a+[-sign*.045,.054,-.009]
                finger([a,a+[sign*.009,.023,.0],b+[sign*.021,.002,.003],b],.00829-i*.00032)
            thumb=wrist+[-sign*.008,.016,.018]
            finger([thumb,mid+[-sign*.021,-.045,.02],mid+[-sign*.019,-.043,.034],mid+[-sign*.058,-.042,.037]],.011)
        else:
            phone=mode=='phone'
            cx=.023 if phone else 0.
            edge=.0395 if phone else .125
            front=.284 if phone else .321
            # Separate the two grips vertically so fingers never compete
            # for the same patch on the back of a narrow device.
            top=(1.318 if sign>0 else 1.248) if phone else 1.279+.013*sign
            mx=cx+sign*(edge+.0139)
            last=V([mx,front-.021,top-.023])
            ctr=wrist*.38+last*.62+[sign*.018,-.001,0.]
            w0=wrist+(.009*sign,-.017,-.009)
            sweep(bez(w0,wrist,ctr,last,8),[1.,0.,.196],
                  [.019,.024,.024,.022,.019,.017,.016,.011],
                  [.021,.023,.025,.027,.027,.026,.023,.014],palm)
            for i in range(4):
                z=top-i*.01537
                a=V([mx+sign*(.005 if i<3 else .002),front-.025,z])
                l=[.047,.056,.047,.035][i] if phone else [.048,.055,.053,.033][i]
                b=V([cx+sign*(edge-l),front+.009,z+(.005 if i==0 else -.005)])
                mid=last+[sign*.006,-.006,(1.5-i)*.014]
                finger([mid,a+[sign*.003,.029,.003],b+[sign*.031,.004,.003],b],.00834-.000327*i)
            a=wrist+[-sign*.007,.009,.009]
            end=V([cx+sign*(edge-.029),front-(.026 if phone else .058),top+.001])
            finger([a,a+[-.022*sign,.007,.003],end+[sign*.014,-.011,.019],end],.0111,False)
        self.meshpart(hand,7,sign if free else 0)
    def emit(self,p,n,c,idx,tag,arm=0):
        p=np.asarray(p).copy()
        n=np.asarray(n).copy()
        uv=np.zeros((len(p),2))
        uv[:,0]=tag+(.159 if tag in (8,9) and not self.staff and not self.ramp else 0.)
        uv[:,1]=float(arm)*smooth((1.378-p[:,2])/.364)
        leg=tag==0
        if leg:
            if self.moving:
                uv[:,0]=np.sign(p[:,0])*np.clip((.896-p[:,2])/.176,0.,1.)
                uv[:,1]=np.clip(.888-p[:,2],.0,.88)
            if self.sitting:
                # Bend the trousers continuously around the knee and hip; keep
                # the foot flat under the seat ahead. Preserve donor seams.
                x,y,z=p.T.copy()
                u=smooth((z-.347)/.186);v=smooth((z-.808)/.148)
                p[:,1]=(1-u)*(.481+y)+u*((.89-z)*(.98-.09*v)+v*y)
                p[:,2]=(1-u)*z+u*(.479+.113*(z-.55)+y*(1-v)+v*(z-.886))
                p[z>.88,2]=z[z>.88]-.379
                p[z>.90,1]=y[z>.90]
                p[:,0]*=.916
                p[:,0]+=np.sign(x)*(.013+.013*(self.id%3))*(1.-smooth((z-.19)/.57))
                p[:,1]+=(1.-smooth((z-.285)/.48))*(.061*sin(5.1*self.id))*(.25+np.sign(x)*.75)
                n=normals(p,idx)
            else:
                # Weight on one supporting leg, with relaxed ankle and hip.
                f=smooth((.871-p[:,2])/.721)
                s=np.sign(p[:,0])
                p[:,0]*=1.-(.308 if self.crew else .221 if self.moving else .111)*f
                p[:,1]+=f*s*(.034 if self.crew else .006 if self.moving else .058)
        if isinstance(c,tuple):c=np.tile(c,(len(p),1))
        self.live.append((p,n,uv,c,idx))
    def meshpart(self,m,tag,arm=0):
        m.pack()
        for p,i in m.out:self.emit(p[:,:3],p[:,3:6],p[:,8:],i,tag,arm)
    def render(self,target):
        self.face()
        self.upper()
        self.meshpart(self.torso,8)
        # Restoring the existing trousers keeps the library's readable ankle folds.
        for k in ['Foot_L','Foot_R','Tailored_trousers','Waist']:
            p,n,c,idx=self.body[k]
            p=p.copy()
            if k=='Waist':continue
            if k=='Tailored_trousers':
                t=smooth((p[:,2]-.806)/.191)
                p[:,0]*=1.-.17*t
                p[:,1]*=1.-.30*t
                p[:,2]-=.052*t
            if k.startswith('Foot'):
                col=mat('221d21',.32,.135) if self.staff else mat('433332' if self.number%2==0 else 'c9c2b6',.58,.054)
                p[:,0]*=.914
                if self.female:p[:,1]*=.874
                color=np.tile(col,(len(p),1))
                sole=p[:,2]<.036
                color[sole]=mat('312c2a' if self.staff else 'c7c3bc',.67)
            else:
                color=np.tile(self.pants,(len(p),1))
                color[:,:3]*=(.92+.062*np.sin(p[:,2]*77.+p[:,1]*11)+.055*np.cos(p[:,0]*55.+p[:,2]*12))[:,None]
            self.emit(p,n,color,idx,0)
        emission=self.stature*self.pivot
        if self.sitting:emission=(self.pivot-.379)*self.seated_scale
        # Individual head turns, tilts and gaze pitches are applied after the
        # new eyes and brows have been fitted; blend the rotation into the neck.
        a,b,c=map(radians,(self.turn,self.dip,self.tilt))
        rot=np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])
        rot=rot@np.array([[1.,0.,0.],[0.,cos(b),sin(b)],[0.,-sin(b),cos(b)]])
        rot=rot@np.array([[cos(c),0,-sin(c)],[0,1.,0.],[sin(c),0,cos(c)]])
        piv=np.array([0.,0.,self.pivot])
        def merge(items):
            off=0;points=[];faces=[]
            for p,n,uv,clr,ix in items:
                points.append(np.column_stack((p,n,uv,clr)))
                faces.append(ix+off);off+=len(p)
            return np.vstack(points),np.vstack(faces)
        pts,ix=merge(self.part)
        w=smooth((pts[:,2]-1.458)/.074)[:,None]
        pts[:,:3]+=((pts[:,:3]-piv)@(rot-np.eye(3)))*w
        pts[:,3:6]=unitv(pts[:,3:6]+pts[:,3:6]@(rot-np.eye(3))*w)
        pts[:,13]=emission
        self.live.append((pts[:,:3],pts[:,3:6],pts[:,6:8],pts[:,8:],ix))
        data,faces=merge(self.live)
        p=data[:,:3]
        if self.sitting:
            upper=data[:,6]>1.45
            p[upper,2]-=.379
            p[:,1]-=.104
            p[:,0]*=.964
            p[:,2]*=self.seated_scale
        else:
            p[:,2]*=self.stature
            if not self.moving:
                p[:,0]+=.013*smooth((p[:,2]-.144)/1.1)*(-1 if self.id%2 else 1)
        # Slightly dropped shoulder, torso twist and weight transfer.
        w=smooth((p[:,2]-(.47 if self.sitting else .866))/.566)
        a=w*radians((1 if self.id%2 else -1)*(3.7 if self.staff else 6.816))
        px=p[:,0].copy();py=p[:,1].copy()
        p[:,0]=px*np.cos(a)-py*np.sin(a)
        p[:,1]=px*np.sin(a)+py*np.cos(a)
        p[:,2]+=w*px*(.062 if self.id%2 else -.053)
        target.explicit(p,data[:,3:6],data[:,6:8],data[:,8:],faces)
        if self.bag:
            key='G05R2_CabinSpinner';src=DATA/'Passenger'/(key+'.glb')
            records[key]=dict(file='../Passenger/'+key+'.glb',sha256=hashlib.sha256(src.read_bytes()).hexdigest())
            for nm,xyz,n,uv,c,tri in primitives(key):
                rot=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
                pt=xyz@rot+np.array([-.355,-.068,.004])
                uv=np.zeros((len(pt),2));uv[:,1]=-1.
                if nm in ('Outer_shell','Shell_flutes'):c=mat(['c78457','314666','a44f51','73897c'][self.number-3],.349,.19)
                target.explicit(pt,n@rot,uv,c,tri)
        return len(faces)
TITAN0=mat('a2b2c0',.351,.544)
BLACK0=mat('181d24',.314,.269)
if __name__=='__main__':
    for name,j,motion in [('FlightCrew',0,False),('FlightCrew',1,False),('Reader',0,False),('PhoneGuest',3,False),('PhoneGuest',5,True)]:
        m=workmesh()
        actor=Dressed(name,j,motion)
        count=actor.render(m)
        print(name,j,actor.style,count,np.round(m.packs[0][0][:,:3].min(0),4),np.round(m.packs[0][0][:,:3].max(0),4))
