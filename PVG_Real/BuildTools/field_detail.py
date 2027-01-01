"""Airfield furniture. Where a fixture has no mapped location, scatter it deterministically
beside the corresponding feature. Signs are scenery and don't implement real-world guidance."""
from airfield import *
from supplement import alias, width_for, PART
from shapely import STRtree

def shape_data(k):
    return sh.from_wkb((QA/(k+'.wkb')).read_bytes())
pavement=shape_data('paved')
lane=shape_data('taxilane')
rwy=shape_data('rwys')
apron=shape_data('hardstand')
water=shape_data('water')
built=shape_data('building_footprint')
roads=[f.g for f in F if f.h and f.g.geom_type=='LineString' and f.t.get('tunnel','no')=='no']
street_check=STRtree(roads)
for geom in (pavement,lane,rwy,apron,water,built):sh.prepare(geom)
cream=mat('eef1e8',.48,.08)
galvanized=mat('979fa0',.37,.54)
red=mat('d54c26',.59,.04)
rubber=mat('202223',.84)
back=mat('232325',.49,.19)
sign_yellow=mat('ffc83e',.40,.11,.83)
sign_red=mat('b1170d',.38,.10,1.34)
sign_white=mat('fff4d9',.42,0,1.2)
def surface(p):
    return sh.contains_xy(pavement,*p) or len(street_check.query(Point(p),predicate='dwithin',distance=6.0))>0
def socket(m,x,y,z,r):
    m.pole(x,y,z,.041,r,galvanized,12)
    m.pole(x,y,z+.04,.058,r*.67,back,10)
    m.pole(x,y,z+.098,.047,r*.55,white_light,10)
def approach(s):
    sources=[]
    for rw in runways:
        m=s.mesh('Fittings/Approach_'+rw.ref.replace('/','_'),'Finish',3200)
        for sign in [-1,1]:
            # Retain all mapped lamp centres on the outer eastern strip. For the other
            # four use repeated arrays to give the approach area a recognisable appearance.
            measured=[f for f in aero['navigationaid'] if f.t['navigationaid']=='als' and np.dot(f.c-rw.mid,rw.e)*sign>0] if rw.ref=='15/33' else []
            rows=[(f.c,round((abs((f.c-rw.mid).dot(rw.e))-rw.L/2)/30)*30) for f in measured] if measured else [(rw.p(0,sign*(rw.L/2+p)),p) for p in range(30,901,30)]
            for c,pos in rows:
                stops=[-8,-4,0,4,8] if pos in [150,300,450,600] else [0]
                for z0 in stops:
                    q=c+rw.r*z0
                    if sh.contains_xy(built,*q):continue
                    flat=surface(q) or pos<=125
                    z=.095 if flat else 1.08
                    if not flat:
                        m.pole(*q,-.24,1.21,.075,galvanized,7)
                        m.pole(*q,-.22,.27,.41,'9a9691',8)
                        m.beam(join(q-rw.r*1.25,z-.13),join(q+rw.r*1.25,z-.13),.11,.11,galvanized)
                    for t in [-1.08,-.36,.36,1.08]:
                        a=q+rw.r*t
                        if flat:socket(m,*a,z-.036,.166)
                        else:
                            f0=rw.e*sign
                            m.tube(join(a-f0*.16,z),join(a+f0*.12,z),.117,'53585b',8,.135)
                            m.tube(join(a+f0*.12,z),join(a+f0*.16,z),.115,white_light,8)
                    sources.append([*q,z])
    s.info['approach_emitters']=sources
    s.info['aid_source']=[f.uid for f in aero['navigationaid']]
    m=s.mesh('Fittings/OpticalUnits','Finish',1500)
    for f in aero['navigationaid']:
        if f.t['navigationaid']!='papi':continue
        rw=min(runways,key=lambda r:r.polygon.distance(f.g))
        side=1 if np.dot(f.c-rw.mid,rw.e)>0 else -1
        for j in range(4):
            p=f.c+(j-1.5)*rw.r*6.35
            m.box(*p,-.081,1.85,1.63,.165,'aaa69c')
            for x in [-.34,.34]:
                for y in [-.27,.27]:
                    m.pole(p[0]+x,p[1]+y,-.02,.76,.046,galvanized,6)
            m.box(*p,.76,1.12,1.04,.34,cream)
            m.box(*p,.945,1.17,1.09,.074,'d4b637')
            m.box(*(p+rw.e*side*.558),.755,1.047,.087,.219,back)
            for x in [-.31,0,.31]:
                q=p+rw.r*x+rw.e*side*.613
                m.tube(join(q,.755),join(q+rw.e*side*.015,.755),.091,red_light if j<2 else white_light,9)
def socks(s):
    m=s.prefab('Fittings/WindIndicator','Finish',2100,True)
    m.pole(0,0,-.20,.32,1.17,'b0ab9d',20)
    for j in range(9):m.pole(0,0,.1+j*.715,.718,.102-j*.004,cream if j%2 else red,8)
    for j in range(8):
        a=tau*j/8.
        m.tube((0,0,.19),(.83*cos(a),.83*sin(a),.19),.026,galvanized,5)
    m.pole(0,0,6.57,.31,.116,red_light,10)
    m.beam((0.,0,6.06),(0.,.71,6.06),.12,.097,galvanized)
    ring=None
    for i in range(26):
        t=i/25.
        r=.478-.308*t
        p=[(r*cos(a)+.38*t*t+.028*sin(20*t),.71+3.85*t+.11*t*t*sin(a),6.02+sin(a)*(r+.025*cos(6*a+22*t))-.96*t*t) for a in np.linspace(2*pi,0,17)[:-1]]
        if ring is None:
            for g,h in zip(p,p[1:]+p[:1]):m.tube(g,h,.027,galvanized,6)
            for j in range(0,16,4):m.tube((0,0,6.07),p[j],.022,galvanized,5)
        else:
            m.ring(ring,p,red if ((i-1)//5)%2==0 else cream)
        ring=p
    for u in aero['windsock']:
        s.place('Fittings/WindIndicator',*u.c,0,131)
    s.info['wind_indicator_points']=[f.uid for f in aero['windsock']]
def board(s,p,d,txt,hold=False):
    zon=piece_id(p)
    obj=s.mesh('Fittings/Location_'+zon,'Finish',1350)
    glyphs=s.mesh('Fittings/ID_'+zon,'Finish',820,False)
    r=-left(d)
    angle=atan2(r[1],r[0])
    w=max(1.31,.48*len(txt)+.45)
    obj.box(*p,.064,w+.68,.92,.21,'9c9c8d',angle)
    obj.box(*p,.78,w+.08,.285,.96,back,angle)
    for i in [-.36,.36]:obj.pole(*(p+r*w*i),.1,.34,.069,galvanized,7)
    for side in ([-1] if hold else [-1,1]):
        q=p+side*d*.16
        obj.box(*q,.78,w,.05,.888,sign_red if hold else sign_yellow,angle,False)
        if not hold:obj.box(*(q+side*d*.029),.78,w-.11,.036,.778,back,angle,False)
        letters(glyphs,txt,join(q+side*d*.062,.78),join(-side*r*(w-.392),0.),(0.,0.,.50 if hold else .498),sign_white if hold else sign_yellow)
def boards(s):
    taxi=aero['taxiway']
    tree=STRtree([f.g for f in taxi])
    edges=lane.buffer(2.05)
    avoid=union([apron.buffer(4),water.buffer(2),rwy.buffer(14),built.buffer(4)])
    for g in (avoid,edges):sh.prepare(g)
    def pose(f,v):
        a=np.array(f.g.interpolate(max(0,v-2.)).coords[0]);b=np.array(f.g.interpolate(min(v+2.,f.g.length)).coords[0])
        return np.array(f.g.interpolate(v).coords[0]),norm2(b-a)
    spots=[];drawn=[]
    def lay(p,d,label,ref,w,kind=False):
        for side in [1,-1]:
            for q in (p+left(d)*side*(w/2+dk) for dk in (5.4,9.,13.8)):
                if sh.contains_xy(avoid,*q) or sh.contains_xy(edges,*q):continue
                if len(street_check.query(Point(q),predicate='dwithin',distance=6)):continue
                if spots and np.min(np.sum((np.asarray(spots)-q)**2,axis=1))<19**2:continue
                spots.append(q)
                board(s,q,d,label,kind)
                drawn.append(dict(feature=ref,sign=label,location_xy=q.tolist(),category='holding' if kind else 'location'))
                return 1
        return 0
    for h in aero['holding_position']:
        f=taxi[tree.nearest(h.g)]
        rw=min(runways,key=lambda r:r.polygon.distance(h.g))
        p,d=pose(f,f.g.project(h.g))
        if h.g.distance(rw.polygon)>245 or h.g.distance(f.g)>24:continue
        if (p-rw.mid).dot(rw.r)*d.dot(rw.r)>0:d=-d
        lab=rw.ref.split('/')
        if d.dot(rw.r)<0:lab.reverse()
        lay(p-d*3.5,d,'-'.join(lab),h.uid,width_for(f),True)
    for f in sorted(taxi,key=lambda e:-e.g.length):
        L=f.g.length
        if L<63 or not alias(f):continue
        for u in np.linspace(.5,.5,1) if L<390 else np.linspace(86/L,1.-86/L,max(2,round(L/340))):
            p,d=pose(f,u*L)
            label=PART[f.uid] if f.uid in PART and p[1]<-1094 else alias(f)
            if len(label)>6:continue
            lay(p,d,label,f.uid,width_for(f))
    s.info['signs']=drawn
    print('Illustrative signs',len(drawn),collections.Counter(z['category'] for z in drawn))
if __name__=='__main__':
    s=Scene('FieldDetail');approach(s);socks(s);boards(s);s.save()
