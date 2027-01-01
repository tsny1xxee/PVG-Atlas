"""PVG terminal envelopes. Published wall dimensions and the larger mapped roof bounds stay separate."""
from geometry import *
import kerbside
rng=random.Random(6502)
glaze=mat('3c6171',.185,.33,.44)
glass2=mat('355766',.172,.31,.39)
teal=mat('598392',.24,.32,.29)
dusk=mat('263d48',.285,.32,.17)
alloy=mat('d8d9d5',.36,.42)
enamel=mat('edeee9',.32,.19)
beam=mat('c5cace',.32,.47)
base=mat('929491',.76)
rubber=mat('33383a',.58,.08)
opaque=mat('77858b',.58,.36)
navy=mat('183d62',.43,.13)
bright=mat('f6f6ed',.32,.15,1.8)
night=mat('fff1ca',.3,0,1.75)
slat=mat('454e51',.52,.38)
roof1=mat('dadeda',.47,.29)
roof2=mat('dde1df',.44,.29)
roof3=mat('e2e3df',.42,.32)
trim=mat('a1adb0',.42,.4)
def shade(q):return tint(q,rng.uniform(.95,1.03))
def ell(x,lo,hi):
    return max(0,min(1,(x-lo)/(hi-lo)))
def arc(x,lo,hi):
    u=(x-lo)/(hi-lo)
    return max(0,4*u*(1-u))
def flipdir(a):
    return 1 if a>0 else -1
def distancepoint(p,d,fx=0,fy=0):
    return p+d*fx+left(d)*fy
def ext(s,key):
    class Collection:pass
    wall=Collection()
    for name,k,dist,shadow in [('Steel','Finish',0,True),('Shade','Finish',1700,True),('Rigid','Facade',0,True),('Glass','Glass',0,True),('Ribs','Finish',2100,True),('Fine','Finish',665,False),('Skin','Roof',0,True),('Beacons','Beacon',2050,False),('Light','Finish',2350,False),('Type','Finish',2100,False)]:
        setattr(wall,name,s.mesh(key+'/'+name,k,dist,shadow))
    wall.key=key
    wall.Panes=s.mesh(key+'/Panes','WalkPane',0,False) if key.startswith(('T1/','T2/','S1/','S2/')) else wall.Glass
    return wall
def band(m,p,q,z0,z1,c):
    if callable(z0):a,b=z0(*p),z0(*q)
    else:a=b=z0
    if callable(z1):u,v=z1(*p),z1(*q)
    else:u=v=z1
    if min(u-a,v-b)<.001:return
    m.quad(join(p,a),join(q,b),join(q,v),join(p,u),c)
def side_screen(w,p,q,top,glass=glaze,depth=1.6,post=18,apron=True,basement=4.45,bay=False):
    p=np.array(p,float);q=np.array(q,float)
    d=norm2(q-p);length=np.linalg.norm(q-p)
    if length<.04:return
    ex=-left(d)
    curb=w.key in ('T1/Hall','T2/Hall') and abs(ex[0])>.9 and ((ex[0]>0)==(w.key=='T1/Hall'))
    doorRows=kerbside.entrances(w.key[:2]) if curb else []
    count=max(1,round(length/post))
    if length<post*1.45:count=1
    ztop=top if callable(top) else lambda x,y:top
    for j in range(count):
        a=p+(q-p)*j/count;b=p+(q-p)*(j+1)/count
        t1,t2=ztop(*a),ztop(*b)
        length=np.linalg.norm(b-a)
        n=max(1,round(length/2.65))
        # A recessed shaded ground storey under the cantilevered passenger decks.
        pl=a-ex*depth;pr=b-ex*depth
        if curb:
            band(w.Panes,a,b,-.18,basement,glass)
            w.Ribs.pole(*a,0.,basement,.105,beam,8,caps=False)
            band(w.Steel,a,b,.0,.31,trim)
            band(w.Steel,a,b,3.37,3.48,trim)
        else:band(w.Rigid,pl,pr,-.18,basement,tint(base,.73))
        band(w.Steel,a,b,basement-.52,basement+.23,beam)
        w.Steel.quad(join(a,basement-.47),join(pl,basement-.47),join(pr,basement-.47),join(b,basement-.47),slat)
        if bay or apron:
            if length>=5.3:
                b0=pl+.23*(pr-pl)+ex*.06;b1=pl+.77*(pr-pl)+ex*.06
                band(w.Shade,b0,b1,.08,min(3.64,basement-.38),tint(opaque,.55))
                for delta in [0,.5,1.]:
                    w.Fine.beam(join(b0+delta*(b1-b0),.1),join(b0+delta*(b1-b0),3.64),.115,.12,alloy)
                if j%3==1:band(w.Light,b0,b1,3.45,3.64,night)
        # Curtain panels and mullions have independent geometry at the edges.
        for i in range(n):
            u=i/n;v=(i+1)/n
            x=a+(b-a)*u;y=a+(b-a)*v
            z,z2=t1+(t2-t1)*u,t1+(t2-t1)*v
            col=tint(glass,rng.uniform(.82,1.14))
            # Split the curtain at real openings. The doors are separate glazed leaves.
            zbase=basement+.21
            if curb:
                openings=[(v,5.74,10.2,7.4) for v in (1264.,1409.6,1554.)]
                floorZ=12.1 if w.key=='T1/Hall' else 13.
                openings.extend((v,floorZ-.1,floorZ+4.46,4.23) for _,v in doorRows)
                cuts=[0.,1.]
                for v,lo,hi,radius in openings:
                    for edge in [v-radius,v+radius]:
                        t=(edge-x[1])/(y[1]-x[1])
                        if 0<t<1:cuts.append(t)
                stops=sorted(cuts)
                for f0,f1 in zip(stops,stops[1:]):
                    aa=x+f0*(y-x);bb=x+f1*(y-x)
                    h=zbase
                    for v,lo,hi,rad in openings:
                        if abs(.5*(aa[1]+bb[1])-v)<rad:
                            band(w.Panes,aa,bb,h,lo,col);h=hi
                    w.Panes.quad(join(aa,h),join(bb,h),join(bb,z+f1*(z2-z)),join(aa,z+f0*(z2-z)),col)
            else:w.Panes.quad(join(x,zbase),join(y,zbase),join(y,z),join(x,z),col)
            pole=x+ex*.125
            if not curb or all(abs(pole[1]-v)>4.25 for _,v in doorRows) and all(abs(pole[1]-v)>7.42 for v in (1264.,1409.6,1554.)):
                w.Ribs.pole(*pole,basement+.23,max(.35,z-basement-.28),.083,trim,5,caps=False)
            if i%3==0 and length>3.5 and not curb:
                w.Shade.pole(*(x-ex*.36),-.05,basement+.12,.285,base,7,caps=False)
        for height in [basement+1.95,basement+3.35,basement+4.85,basement+7.18,basement+8.43,basement+10.5,basement+12.56,basement+14.5,basement+16.65,basement+19.35,basement+22.45]:
            if height>min(t1,t2)-.22:continue
            if curb and height<17.:continue
            floor=abs(height-(basement+7.18))<.1 or abs(height-(basement+12.56))<.1
            delta=.36 if floor else .043
            band(w.Steel if floor else w.Fine,a+delta*ex,b+delta*ex,height-(.88 if floor else .065),height,trim if floor else beam)
            if floor:
                w.Ribs.strip(join(a,height),join(b,height),.79,alloy)
                band(w.Light,a+.385*ex,b+.385*ex,height-.87,height-.735,night)
        if post>0 and length>5 and (not curb or all(abs(a[1]-v)>4.35 for _,v in doorRows) and all(abs(a[1]-v)>7.6 for v in (1264.,1409.6,1554.))):
            w.Steel.pole(*(a+ex*.28),-.16,min(t1,t2)-.1,.268,beam,7,caps=False)
            if apron:
                w.Shade.beam(join(a+ex*.4,basement+.7),join(a+ex*1.34,t1-.18),.25,.32,alloy)
                w.Ribs.beam(join(a+ex*.35,t1-3.1),join(a+ex*1.35,t1-.2),.166,.18,alloy)
        w.Steel.quad(join(a+ex*.08,t1-.72),join(b+ex*.08,t2-.72),join(b+ex*.08,t2+.04),join(a+ex*.08,t1+.04),opaque)
def srect(w,x0,x1,y0,y1,top,glass=glaze,voids=None,**opts):
    p=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    for j,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
        edge=LineString([a,b])
        if voids and j in voids:
            for lo,hi in voids[j]:
                edge=edge.difference(box(-4000.,lo,4000.,hi) if j%2 else box(lo,-4000.,hi,4000.))
        for part in lines(edge):
            p0,p1=part.coords[0],part.coords[-1]
            if np.dot(np.subtract(p1,p0),np.subtract(b,a))<0:p0,p1=p1,p0
            side_screen(w,p0,p1,top,glass=glass,**opts)
def shell(w,grid,col,thick=.71,soffit=opaque,detail=True):
    a=np.asarray(grid)
    for j in range(1,len(a)):
        for i in range(1,len(a[j])):
            p,q,r,s=a[j-1,i-1],a[j-1,i],a[j,i],a[j,i-1]
            w.Skin.quad(p,q,r,s,tint(col,rng.uniform(.979,1.015)))
            if detail:
                d=np.array([0,0,thick])
                w.Steel.quad(s-d,r-d,q-d,p-d,soffit)
    for edge in [a[0],a[:,-1],a[-1,::-1],a[::-1,0]]:
        for k in range(1,len(edge)):
            p,q=edge[k-1],edge[k]; v=np.array([0,0,thick])
            w.Steel.quad(p-v,q-v,q,p,alloy)
            if detail:
                w.Ribs.beam(p,q,.125,.16,enamel)
                w.Ribs.beam(p-v,q-v,.146,.18,trim)
def airport_word(w,center,tangent,wid,h,txt='上海浦东国际机场',font='simhei.ttf',col=bright):
    letters(w.Type,txt,center,(wid*tangent[0],wid*tangent[1],0),(0,0,h),col,font)
def canopy_sign(w,x,y,sgn,num,top=12.8):
    w.Steel.box(x,y,top+2.64,.35,2.6,5.12,navy)
    w.Steel.box(x,y,top+5.26,.41,2.67,.14,night)
    airport_word(w,(x+sgn*.21,y,top+3.54),(0,sgn),1.39 if num<10 else 2.02,1.97,str(num),'arialbd.ttf')
    airport_word(w,(x+sgn*.21,y,top+1.21),(0,sgn),1.76,.64,'出发')
    w.Light.box(x+sgn*.18,y,top+2,.09,2.12,.048,night)
def entrances(w,x,y,sgn,terminal_id,z):
    for door,centre in kerbside.entrances(terminal_id):
        for side in (-1.,1.):
            w.Rigid.box(x+sgn*1.99,centre+side*4.39,z+2.59,4.08,.22,5.18,trim)
            w.Panes.box(x+sgn*4,centre+side*3.25,z+2.18,.075,2.06,4.34,glass2)
        w.Steel.box(x+sgn*1.99,centre,z+4.75,4.08,8.9,.89,trim)
        w.Steel.box(x+sgn*4,centre,z+5.32,8.4,10.56,.55,enamel)
        w.Steel.box(x+sgn*4.18,centre,z+4.74,.28,8.93,.94,navy)
        airport_word(w,(x+sgn*4.36,centre,z+4.72),(0,sgn),6.18,.57,terminal_id+'   出发  DEPARTURES')
        canopy_sign(w,x+sgn*5.61,centre+6.3,sgn,door,z)
        for k in (-3,-2,2,3):
            w.Fine.pole(x+sgn*6.2,centre+1.22*k,z,1.1,.095,beam,7)
            w.Fine.pole(x+sgn*6.2,centre+1.22*k,z+.83,.12,.101,yellow,7)
    w.Steel.box(x+sgn*3.40,y,z-.39,7.3,393.,.75,'a2a39e')
    w.Steel.box(x+sgn*7.09,y,z-.012,.25,393.,.18,'d2cec2')
    for xx in [1.15,6.71]:
        for v in np.arange(y-193,y+194,15):
            if any(abs(v-v0)<8.14 for v0 in (1264.,1409.6,1554.)):continue
            w.Steel.pole(x+sgn*xx,v,-.15,z-.22,.55,base,8,caps=False)
yellow=mat('e4b857',.58)
def pier1(s):
    w=ext(s,'T1/Pier')
    x=-305.0;y=1412.7
    y0=y-687;y1=y+687
    z=lambda xx,yy:19.4+5.0*arc(xx,x-30.75,x+30.75)+.72*(xx-x)/30.75
    srect(w,x-18.5,x+18.5,y0,y1,lambda xx,yy:z(xx,yy)-.61,glaze,post=18,basement=4.85,voids={1:[(1215,1604)]})
    # The mapped outer canopy, about 61 by 1384 m, projects beyond the published wall dimensions.
    X=np.linspace(x-30.75,x+30.75,17);Y=np.linspace(720.7,2104.7,155)
    shell(w,[[(a,b,z(a,b)) for a in X] for b in Y],roof1,.73,mat('485d75'))
    for k,b in enumerate(Y[::2]):
        for j in range(1,len(X)):
            a,c=X[j-1],X[j]
            w.Ribs.beam((a,b,z(a,b)-.81),(c,b,z(c,b)-.81),.22,.25,beam)
        for side in [-1,1]:
            if side==1 and 1214.<b<1605.:continue
            foot=x+side*20.8
            for off in [-.5,.5]:
                w.Steel.tube((foot,b+off,.03),(foot+side*5.5,b+off,z(foot+side*5.5,b)-.54),.225,alloy,6,.36,False)
                w.Steel.tube((foot+side*2.3,b+off,8.65),(foot-side*1.9,b+off,z(foot-side*1.9,b)-1),.15,alloy,6,.175,False)
            w.Steel.box(foot,b,1.2,2,2.36,2.3,base,base=False)
        if k==len(Y[::2])-1:continue
        # Chevron rows of flush rooflights.
        for off in [-1,1]:
            for j in range(3):
                a=x+off*(3.8+j*6.1);v=b+2.8+j*3.45
                for shift in (0,4.1):
                    coords=[(a-1.4,v+shift),(a,v-1.04+shift),(a+1.4,v+shift),(a,v+1.04+shift)]
                    w.Skin.quad(*[(u,y,z(u,y)+.135) for u,y in coords],mat('7397a8',.25,.39))
    for side in [-1,1]:
        for v in ([y0-.24] if side<0 else [y1+.24]):
            w.Steel.box(x,v,15,26,.26,5.6,navy)
            airport_word(w,(x,v+(.24 if v>y else -.24),15.1),(-1 if v>y else 1,0),12,3.9,'T1','arialbd.ttf')
    # Two original 54 m links, retained at the ends of the later infill.
    for v in [1242.,1577.]:
        outer=v-27 if v<1400 else v+27
        edge=[(-286.5,outer),(-231.,outer)]
        if v>1400:edge.reverse()
        side_screen(w,*edge,17.,glass2,post=16,depth=.4)
        w.Skin.box(-252.5,v,17.27,74,55,.56,trim)
        for y in np.arange(v-21,v+26,9):
            w.Skin.box(-254,y,17.69,53.0,1.08,.34,teal)
    # T1 2012–15 extension occupies the earlier open court between the two links.
    # Lower roof and north/south edge derived from the new continuous OSM envelope.
    core=box(-286.58,1268.42,-230.78,1550.58)
    w.Steel.extrude(core,17.36,17.69,alloy,trim,True)
    w.Skin.extrude(core.buffer(.25,join_style=2),17.74,18.19,trim,roof1)
    for x in (-271.74,-255.59):
        w.Ribs.box(x,1409.5,18.38,.39,282.,.46,trim)
    for j,y in enumerate(np.linspace(1274.5,1544.5,16)):
        w.Skin.box(-263.5,y,18.37,19.12,.28,.32,alloy)
        if j in (2,3,7,8,12,13):
            w.Skin.box(-263.4,y+8.21,18.45,11.5,11.1,.49,trim)
            w.Glass.box(-263.4,y+8.21,18.77,10.9,10.54,.38,teal)
            for u in np.linspace(-268.8,-258,6):
                w.Ribs.box(u,y+8.21,18.99,.12,10.77,.14,enamel)
            w.Ribs.box(-263.4,y+8.21,18.99,11.27,.14,.14,enamel)
    # Narrow end joints where the original bridge meets the apron-facing skin.
    for y in [1213.86,1605.96]:
        w.Skin.box(-258.67,y,17.27,55.,2.8,.56,trim)
    s.info['T1_infill']=dict(formed_2015=True,limits_m=list(core.bounds),deck_m=18.19,rooflight_layout='estimated')
def hall1(s):
    w=ext(s,'T1/Hall')
    mid=1414.;bottom=mid-201;top=mid+201
    # Main body 128 x 402, three roof arcs over public hall and road canopy.
    spans=[(-252.,-200.2,24.3,7.0,-1.1),(-191.8,-103.0,25.1,10.4,1.4),(-103.,-55.0,24.6,5.7,-1.2)]
    def ht(x,y):
        for lo,hi,z,rise,tilt in spans:
            if lo-.01<=x<=hi+.01:return z+rise*arc(x,lo,hi)+tilt*(x-lo)/(hi-lo)
        return 23.9
    srect(w,-231.,-103.,bottom,top,lambda x,y:ht(x,y)-.72,glass2,post=18,basement=5.6,apron=False,voids={3:[(1215,1604)]})
    w.Rigid.box(-238.,mid,18.27,21.,391.,2.26,'a2a5a3',base=False)
    band(w.Panes,(-231.,1604),(-231.,1215),17.65,lambda x,y:ht(x,y)-.64,glass2)
    w.Skin.box(-238.,mid,19.64,21.,391.,.5,roof1)
    w.Glass.box(-196.,mid,23.87,9.,406.,.62,teal)
    w.Skin.box(-196.,mid,23.49,9.14,406.18,.14,teal)
    for v in np.linspace(mid-203,mid+203,74):w.Ribs.box(-196.,v,24.205,9.11,.118,.141,trim)
    for ix,(lo,hi,z,rise,tilt) in enumerate(spans):
        h=lambda x:z+rise*arc(x,lo,hi)+tilt*(x-lo)/(hi-lo)
        X=np.linspace(lo,hi,21 if ix==1 else 15)
        Y=np.linspace(mid-206.3,mid+206.3,47)
        shell(w,[[(x,y,h(x)) for x in X] for y in Y],roof1,.85,mat('475f78'))
        for i,cy in enumerate(Y):
            for j in range(1,len(X)):
                x,v=X[j-1],X[j];st=.8 if ix==2 else .35
                if i%2==0:
                    w.Ribs.beam((x,cy,h(x)-.96),(v,cy,h(v)-.96),.31,.38,alloy)
                    if ix==2:
                        p1=(x,cy,h(x)-1.02);p2=(x,cy,h(x)-1.28-2.98*arc(x,lo,hi))
                        p3=(v,cy,h(v)-1.28-2.98*arc(v,lo,hi))
                        w.Ribs.tube(p1,p2,.1,enamel,5,caps=False)
                        w.Ribs.beam(p2,p3,.087,.093,slat)
                        w.Ribs.beam(p2,(v,cy,h(v)-1.07),.09,.09,alloy)
            if i%2==0 and ix==2 and all(abs(cy-v0)>8.81 for v0 in (1264.,1409.6,1554.)):
                for x in [hi-2.5]:
                    for off in [-.39,.39]:
                        w.Steel.tube((x+1.38,cy+off,0.),(x,cy+off,h(x)-1.),.235,beam,6,.38,False)
            if i==len(Y)-1:continue
            for j in range(1,len(X)-1,2):
                u=X[j];v=cy+4.23+(1 if j%4==1 else -1)*1.37
                w.Skin.quad(*[(x,y,h(x)+.18) for x,y in [(u-1.07,v-1.19),(u+1.07,v-1.19),(u+1.07,v+1.19),(u-1.07,v+1.19)]],mat('879fae',.28,.3))
        for y,side in [(Y[0],1),(Y[-1],-1)]:
            for j in range(1,len(X)):
                a,b=X[j-1],X[j]
                w.Ribs.tube((a,y,h(a)-.46),(b,y,h(b)-.46),.28,enamel,7,caps=False)
    entrances(w,-103.,mid,1,'T1',12.1)
    kerbside.decorate(s,'T1',-103.,mid,1,12.1,ht)
    for y,sign in [(bottom,1),(top,-1)]:
        w.Steel.box(-147.5,y-sign*1.83,15,82,.56,7,navy)
        airport_word(w,(-147.5,y-sign*2.16,15.27),(sign,0),71.5,4.56,'上海浦东国际机场   T1')
    w.Light.box(-55.1,mid,23.1,.22,409.,.22,night)

def pier2(s):
    w=ext(s,'T2/Pier')
    x=584.36;y=1395.4
    y0=y-702.;y1=y+702.
    def span(t):return 32.35+12.1*ell(abs(t-y),541,601)
    def z(u,v):
        a=abs(u-x)/span(v);k=ell(abs(v-y),537,605)
        return 26.18-6.2*a**1.82+1.18*k+1.1*cos((v-y)*tau/55)*(1-a)
    srect(w,x-20.5,x+20.5,y0,y1,lambda u,v:z(u,v)-.78,glass2,post=18,basement=5.05,voids={0:[(500,700)],2:[(500,700)],1:[(690,804.9),(1985.9,2100)],3:[(690,804.9),(1256,1562),(1985.9,2100)]})
    for side in [-1,1]:
        v=y+side*646.
        srect(w,x-32.6,x+32.6,v-55.5,v+55.5,lambda u,v:z(u,v)-.7,glass2,post=18,basement=5.05,voids={2 if side<0 else 0:[(x-20.5,x+20.5)]})
    Y=np.linspace(682.85,2107.85,243)
    shell(w,[[(a,b,z(a,b)) for a in np.linspace(x-span(b),x+span(b),19)] for b in Y],roof2,.81,mat('838e95'))
    # Flared pier tips with blue rooflight, lens-shaped roof panels along the full pier.
    for v0,v1 in [(698,836),(1954,2092)]:
        for b in np.arange(v0,v1-2,3.8):
            sw=min(8,8*max(.0,arc(b,v0-10,v1+10))**.60)
            w.Glass.quad(*[(u,v,z(u,v)+.26) for u,v in [(x-sw,b),(x+sw,b),(x+sw,b+3.54),(x-sw,b+3.54)]],teal)
    for b in np.arange(852,1937,18.1):
        for off in [-1,1]:
            for j in range(5):
                dx=(j+1)*4.3
                a=x+off*dx;u=b+off*1.12+j*1.48
                cs=[(a-2.08,u-1.88),(a+2.08,u-1.18),(a+2.08,u+.74),(a-2.08,u+.85)]
                w.Skin.quad(*[(px,py,z(px,py)+.24) for px,py in cs],mat('92afb6',.27,.31))
    for v in np.arange(y0+5,y1-2,17.97):
        for side in [-1,1]:
            if (side<0 and 1255.<v<1563.) or v<806. or v>1985.:continue
            outer=x+side*(span(v)-3.4)
            inner=x+side*(span(v)-9.)
            w.Steel.tube((inner,v,.18),(inner,v,7.3),.36,alloy,8,.48)
            for a in [-3.8,3.8]:
                w.Steel.tube((inner,v,6.9),(outer,v+a,z(outer,v+a)-.7),.45,alloy,7,.245,False)
                w.Shade.tube((outer,v+a,z(outer,v+a)-.9),(inner-side*4,v,z(inner,v)-.6),.135,trim,6,caps=False)
    for side in [-1,1]:
        v=y+side*702.
        w.Steel.box(x,v+side*.55,14.8,38,.6,6.3,navy)
        airport_word(w,(x,v+side*.92,14.9),(-side,0),14.,4.52,'T2','arialbd.ttf')
    # 306 m long and 60 m deep connector.
    for v,sign in [(1256.,1),(1562.,-1)]:
        ends=[(491.5,v),(563.86,v)]
        if sign<0:ends.reverse()
        side_screen(w,*ends,22.84,glass2,post=18,basement=4.6,depth=1.)
    w.Skin.box(558,1409,22.38,12.1,305.98,.83,trim)
    w.Skin.box(523,1409,24.74,61,307,.76,roof2)
    for v in np.arange(1260,1562,12):
        w.Skin.box(531,v,25.33,29,1.66,.62,teal)
    for v in [1271,1413,1545]:
        w.Rigid.box(558,v,21.3,27,32,3.0,'adb0ae',base=False)
        w.Skin.box(558,v,23.,28,33,.56,roof2)
    w.Rigid.box(488.5,1410,20.05,18,310,2.3,'a6a8a6',base=False)
    w.Skin.box(488.5,1410,21.5,20,311,.76,trim)
    # Survey outline steps back toward the T2 south service block. The height and windows are estimates.
    for index0,(ylo,yhi,xhi,height) in enumerate([(1134.,1256.3,563.95,14.84),(1561.73,1619.,522.23,18.03)]):
        shape=terms['T2'].area.intersection(box(491.32,ylo,xhi,yhi))
        for part in polys(shape):
            p=sh.orient_polygons(part.simplify(.09))
            w.Rigid.extrude(p,-.075,height,mat('a9b2b3',.51,.24),roof2)
            roof=p.buffer(.21,join_style=2)
            w.Skin.extrude(roof,height-.21,height+.41,trim,roof2,True)
            w.Ribs.polyline(roof.exterior.coords,height+.43,.46,trim)
            for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
                a=np.array(a);b=np.array(b)
                d=norm2(b-a);length=np.linalg.norm(b-a)
                if length<4.2:continue
                n=-left(d)
                v=a+d*.35+n*.134;t=b-d*.35+n*.134
                for z in [6.34,10.18]+([14.19] if index0 else []):
                    band(w.Glass,v,t,z,z+2.59,glass2)
                    w.Steel.beam(join(v,z),join(t,z),.58,.29,alloy)
                for u in np.linspace(.28,length-.28,1+round(length/4.56)):
                    foot=a+d*u+n*.23
                    w.Ribs.box(*foot,height/2,.23,.26,height-.32,alloy,atan2(d[1],d[0]),False)
            for x in np.arange(514.,565.,13.7):
                for y in np.arange(ylo+17.,yhi-4.,22.7):
                    if not p.contains(box(x-4,y-4,x+4,y+4)):continue
                    w.Skin.box(x,y,height+.96,6.27,6.87,1.22,trim,cap=alloy)
                    for q in range(6):
                        w.Ribs.box(x,y-2.3+q*.89,height+1.61,5.37,.57,.18,slat)
    s.info['T2_link_return']='Stepped footprint from '+terms['T2'].uid+', height and facade estimated'
def hall2(s):
    w=ext(s,'T2/Hall')
    yy=1414.
    def top(x,y):
        t=(x-305)/211
        wt=.5-.5*cos((y-1207.)*tau/46.)
        return 23.6+10.8*arc(x,305,516)+3.65*wt*(1-.45*t)+1.54*t
    srect(w,353.5,491.5,1207,1621,lambda x,y:top(x,y)-.72,mat('32596c',.18,.34,.44),post=9,basement=5.7,apron=False,voids={1:[(1256,1562)]})
    band(w.Panes,(491.5,1256),(491.5,1562),21.0,lambda x,y:top(x,y)-.64,glass2)
    X=np.linspace(305,516,33);Y=np.linspace(1205.8,1622.9,145)
    shell(w,[[(x,y,top(x,y)) for x in X] for y in Y],roof2,1.07,mat('929fa3'))
    # Repeated scalloped seams and narrow, tapered roof lights aligned to each wave.
    for i in range(9):
        cy=1207+46*i+22.95
        for j in range(1,len(X)):
            u,v=X[j-1],X[j]
            for off in (-19.7,19.7):
                w.Ribs.beam((u,cy+off,top(u,cy+off)+.04),(v,cy+off,top(v,cy+off)+.04),.17,.17,trim)
        for a,b in [(326.,403.),(418.,494.)]:
            for j in range(16):
                u=a+(b-a)*j/16.;v=a+(b-a)*(j+1)/16.
                ra=arc(u,a,b)*4.06+.14;rb=arc(v,a,b)*4.06+.14
                for k in range(4):
                    step=k/2-1;end=step+.5
                    w.Glass.quad(*[(x,y,top(x,y)+.19) for x,y in [(u,cy+step*ra),(v,cy+step*rb),(v,cy+end*rb),(u,cy+end*ra)]],mat('7996a2',.23,.26,.12))
                    w.Ribs.beam((u,cy+step*ra,top(u,cy+step*ra)+.232),(u,cy+end*ra,top(u,cy+end*ra)+.232),.19,.15,enamel)
                for k in [-1,1]:
                    w.Ribs.beam((u,cy+k*ra,top(u,cy+k*ra)+.185),(v,cy+k*rb,top(v,cy+k*rb)+.185),.17,.29,trim)
    for y in np.arange(1215,1620,18.):
        for x in [313.3,341.3,509.]:
            if x==509. and 1253<y<1566:continue
            if x<354. and any(abs(y-v0)<8.81 for v0 in (1264.,1409.6,1554.)):continue
            for d in [-1,1]:
                a=(x,y,11.55);b=(x,y,16.56);c=(x+(-2.5 if x<433 else 2.5),y+6.92*d,top(x,y+d*6.92)-1.05)
                if d==-1:
                    w.Steel.tube((x,y,.0),a,.65,base,10,.66)
                    w.Steel.tube(a,b,.57,alloy,10,.51,False)
                w.Steel.tube(b,c,.48,alloy,9,.245,False)
                w.Shade.tube((x,y,15.2),(x+1.5,y+3.4*d,top(x+1.5,y+3.4*d)-1),.23,beam,7,.24,False)
    for v in np.arange(1207,1621,9.):
        for j in range(7):
            a,b=X[j],X[j+1]
            w.Shade.beam((a,v,top(a,v)-1.02),(b,v,top(b,v)-1.02),.29,.4,enamel)
    entrances(w,353.5,yy,-1,'T2',13.)
    kerbside.decorate(s,'T2',353.5,yy,-1,13.,top)
    for y,sign in [(1207,1),(1621,-1)]:
        w.Steel.box(412,y-sign*.44,15.5,104,.54,7.4,navy)
        airport_word(w,(412,y-sign*.85,15.5),(sign,0),81.,4.82,'上海浦东国际机场   T2')
    for v in [1269,1415,1557]:
        w.Light.box(308.,v,21.2,1.09,22,.35,night)
def main():
    s=Scene('Terminals')
    kerbside.carts(s)
    for job in [pier1,hall1,pier2,hall2]:job(s);s.flush()
    s.info.update(T1={'hall':[402,128],'concourse':[1374,37],'wall':[[-231,1213,-103,1615],[-323.5,725.7,-286.5,2099.7]]},
        T2={'hall':[414,138],'concourse':[1404,41],'link':[306,60],'wall':[[353.5,1207,491.5,1621],[563.86,693.4,604.86,2097.4]]})
    s.save()
if __name__=='__main__':main()
