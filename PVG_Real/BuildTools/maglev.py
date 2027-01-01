"""Five-section airport express. Fitted to the mapped guideway, standing on a straight.
The outer vehicle datum is 128.8 m long, 3.7 m wide, 4.2 m high including the lower skirt."""
from geometry import *
from vehicles import smooth
ivory=mat('e7ebeb',.28,.34)
blue=mat('287a99',.32,.32)
cyan=mat('269eaf',.34,.35)
copper=mat('ee9e32',.38,.26)
silver=mat('b6c6c9',.24,.46)
tint0=mat('243c48',.13,.45,.21)
shadow=mat('354449',.49,.45)
seal=mat('313338',.4,.1)
white=mat('fff8e5',.32,.10,1.4)
red=mat('e63724',.33,.12,1.15)
def express(s):
    train=s.mesh('Transport/Maglev_train','Finish',4100)
    glass=s.mesh('Transport/Maglev_windows','Glass',3600)
    fine=s.mesh('Transport/Maglev_detail','Finish',1800)
    track=next(f.g for f in F if f.t.get('railway')=='monorail' and f.g.intersects(box(119,1753,124,2000)))
    y0=1994.55
    centre=np.array(track.interpolate(track.project(Point(121,y0))).coords[0])
    d=norm2(np.subtract(track.coords[-1],track.coords[0]))
    if d[1]<0:d*=-1
    a=-left(d);base=7.805
    def p(x,y,z):return join(centre+a*x+d*y,base+z)
    def span(y):
        t=max(0.,min(1.,(abs(y)-55.0)/9.4))
        if t<=0:return 1.85,4.20,0.
        # The tip has an ellipsoidal tangent at the leading edge.
        k=sqrt(max(.00002,1.-t**3.35))
        rx=1.85*(.84+.16*k)*k**.505
        top=4.2-(1-cos(pi*t))*1.115-(1.-k)*.565
        bot=t**1.52*(.59+.58*(1-k))
        return rx,top,bot
    def pos(y,phi,offset=0):
        rx,z,b=span(y)
        u=cos(phi);v=-sin(phi)
        return p((rx+offset)*copysign(abs(u)**.62,u),y,.5*(z+b)+(.5*(z-b)+offset)*copysign(abs(v)**.67,v))
    def panel(y,sgn,f,ofs=.012):
        rx,z,b=span(y)
        q=2*f-1
        return p(sgn*(rx*(max(0,1.-abs(q)**(2/.67))**(.62/2))+ofs),y,b+f*(z-b))
    def strip(m,sign,a0,a1,h,h2,col,ofs=.012,n=4):
        ys=np.linspace(a0,a1,n+1)
        sections=np.linspace(h,h2,max(2,1+ceil((h2-h)*25)))
        for y1,y2 in zip(ys,ys[1:]):
            for f,g in zip(sections,sections[1:]):
                m.quad(panel(y1,sign,f,ofs),panel(y2,sign,f,ofs),panel(y2,sign,g,ofs),panel(y1,sign,g,ofs),col)
    limits=[-64.4,-37.2,-12.4,12.4,37.2,64.4]
    lens=[]
    for j,(l,r) in enumerate(zip(limits,limits[1:])):
        lens.append(r-l)
        lo=l+(.053 if j>0 else 0);hi=r-(.053 if j<4 else 0)
        steps=sorted(set([lo,hi,*[y for y in [-55,55,-50,50] if lo<y<hi]]))
        if j in [0,4]:
            steps=sorted(set([*steps,*[(1 if j>0 else -1)*(55+9.4*sin(t*pi/2)) for t in np.linspace(0,1.,42)]]))
        rings=[[pos(y,i*tau/36.) for i in range(36)] for y in steps]
        smooth(train,rings,ivory)
        for ring in [rings[0],rings[-1]]:
            centre0=np.mean(ring,axis=0)
            for h,t in zip(ring,ring[1:]+ring[:1]):
                train.tri(centre0,h,t,ivory if j in [0,4] else seal)
        if j!=4:
            q=[[pos(y,i*tau/24.,-.06) for i in range(24)] for y in [r-.086,r+.086]]
            smooth(train,q,seal)
        # Continuous lateral livery bands follow the fairing as it descends at both ends.
        for side in [-1,1]:
            u0=max(lo,-55.2);u1=min(hi,55.2)
            for ba,bb,col in [(.052,.165,shadow),(.184,.30,blue),(.298,.333,cyan),(.333,.358,copper),(.87,.874,silver)]:
                for s0,s1 in zip(steps,steps[1:]):strip(train,side,s0,s1,ba,bb,col,.023,1)
            strip(train,side,u0,u1,.434,.806,mat('436675',.25,.45),.018,5)
            entries=[u0+1.,u1-1.] if j in (1,2,3) else [u1-1.] if j==0 else [u0+1.]
            for k,t in enumerate(np.linspace(u0+1.18,u1-1.18,15 if j in (1,2,3) else 11)):
                if any(abs(t-e)<1.41 for e in entries):continue
                for h1,h2,dx,col in [(.476,.737,.585,seal),(.491,.721,.531,tint0)]:
                    strip(glass,side,t-dx,t+dx,h1,h2,col,.068 if col==tint0 else .055,1)
                strip(fine,side,t-.11,t+.11,.387,.401,shadow,.052,1)
            for e in entries:
                strip(train,side,e-.641,e+.64,.321,.824,ivory,.079,1)
                for du in [-.638,0,.638]:strip(fine,side,e+du-.014,e+du+.014,.337,.83,seal,.091,1)
                for du in (-.294,.294):
                    strip(glass,side,e+du-.227,e+du+.227,.47,.74,tint0,.121,1)
                strip(fine,side,e+.81,e+.84,.35,.79,copper,.059,1)
            if j in [0,4]:
                direction=1 if j==4 else -1
                for k in range(12):
                    h=k/12.;g=(k+1)/12.
                    y=direction*(55.18+h*3.7);q=direction*(55.18+g*3.7)
                    a1=np.linspace(.436+.177*h,.804,11)
                    a2=np.linspace(.436+.177*g,.804,11)
                    for v in range(10):
                        glass.quad(panel(y,side,a1[v],.044),panel(q,side,a2[v],.044),panel(q,side,a2[v+1],.044),panel(y,side,a1[v+1],.044),tint0)
                for k in range(2):
                    t=direction*(61.+k*.43)
                    strip(fine,side,t-.174,t+.174,.474,.555,white if j==4 else red,.038,1)
            else:
                # Unit numbers and the service name are vector glyphs.
                mid=(lo+hi)*.5
                letters(fine,'磁浮列车',panel(mid,side,.886,.034),join(a*0.+d*1.4*side,0.),(0,0,.24),blue,'simhei.ttf')
                letters(fine,str(j+1),panel(mid+8,side,.383,.059),join(d*.141*side,0.),(0,0,.167),shadow)
    for sn in [-1,1]:
        # Continuous curved glazing over the nose.
        for step in range(14):
            t0,t1=step/14,(step+1)/14
            def windshield(t,u):
                y=sn*(56.18+3.96*t+.82*(1.-u*u))
                return pos(y,1.5*pi+u*(1.015-.37*t),.027)
            for i in range(18):
                u,v=(i-9)/9.,(i-8)/9.
                glass.quad(windshield(t0,u),windshield(t1,u),windshield(t1,v),windshield(t0,v),tint0)
                if i==9:fine.tube(windshield(t0,u),windshield(t1,u),.034,seal,5,caps=False)
    s.info['maglev']={'section_lengths_m':lens,'section_count':5,'length_m':128.8,'width_m':3.70,'top_z_m':base+4.2,'axis_xy':centre.tolist()}
