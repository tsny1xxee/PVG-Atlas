"""PVG central transport district and air traffic towers, in the same horizontal datum."""
from terminals import *
from shapely.geometry.polygon import orient
R=random.Random(924)
paint=mat('ebe5d6',.80)
garage=mat('717579',.79)
gold=mat('efbe63',.37,.22,1.6)
indigo=mat('165777',.46,.21)
bar=mat('777f82',.3,.52)
dim=mat('303b40',.53)
red=mat('ff3c22',.28,0,10.5)
amber=mat('ffc875',.31,.03,3.6)
def terrace(w,g,h,top,basecolor=trim):
    w.Steel.extrude(g,h-.29,h,basecolor,top,base=True)
def fence(w,g,top,color=beam,wide=.14):
    for part in polys(g):
        for ring in [part.exterior,*part.interiors]:
            c=np.asarray(ring.coords)
            for z in (top+.38,top+1.03):
                for a,b in zip(c,c[1:]):
                    if np.linalg.norm(a-b)>.04:w.Ribs.beam(join(a,z),join(b,z),wide,.11,color)
            for p,d in sampleline(c,2.77):w.Fine.pole(*p,top,1.06,.064,color,4,caps=False)
def panel(w,c,d,z,L,H,col=navy,txt='',e=bright,font='arialbd.ttf'):
    d=np.array(d,float);c=np.array(c,float)
    w.Steel.box(*c,z,L,.22,H,col,atan2(d[1],d[0]))
    if txt:
        airport_word(w,join(c-left(d)*.133,z),d,L*.81,H*.64,txt,font,e)
def garage_block(s,i):
    k='P'+str(i)
    w=ext(s,'Transit/'+k)
    g=index['a6915861' if i==1 else 'w469352247'].area
    z=11.35 if i==1 else 12.05
    m=s.mesh('Transit/'+k+'/Surface','Slabs')
    edge=g.buffer(-.4,join_style=2)
    passage=sh.union_all([box(-108.,v-9.66,358.,v+9.66) for v in (1264.,1409.6,1554.)])
    void=g.buffer(-3,join_style=2).difference(passage)
    w.Steel.extrude(void,.12,z-.11,dim,slat)
    m.face(g,z,garage)
    for h in (z/3,2*z/3,z):
        deck=g.difference(passage) if 5.6<h<10.5 else g
        w.Steel.extrude(deck.buffer(.055,join_style=2),h-.83,h-.01,alloy,'767d80',True)
        w.Steel.sides(deck.buffer(.085,join_style=2),h-.79,h-.62,trim)
        w.Light.sides(deck.buffer(-.15,join_style=2),h-1.12,h-1.03,night)
    for p in polys(edge):
        for ring in (p.exterior,*p.interiors):
            for a,d in sampleline(ring.coords,7.98,1.3):
                if passage.contains(Point(a)):continue
                w.Ribs.box(*a,z*.5,.64,.69,z+.01,base)
                for h in (z/3,z*2/3,z):w.Ribs.box(*a,h-.99,1.25,1.41,.52,beam)
    w.Steel.sides(g,z-.15,z+.55,alloy)
    fence(w,edge,z,trim)
    # Footprints for pedestrian galleries, vehicle clearways, lift cores and loading zones.
    lanes=[1264.3,1409.4,1553.7]
    avoid=unary_union([box(-76,y-17.15,327,y+17.15) for y in lanes])
    x0,y0,x1,y1=g.bounds
    for xi in [x0+7.5,x1-7.5]:
        for yy in (1199,1336,1486,1609):
            if not g.contains(box(xi-5.1,yy-7.2,xi+5.1,yy+7.2)):continue
            w.Glass.box(xi,yy,z+.93,9.1,13.8,5.66,dusk)
            w.Steel.box(xi,yy,z+3.74,10.15,14.64,.41,enamel)
            for dx in (-4.48,4.48):
                for dy in (-6.71,.0,6.71):
                    w.Ribs.box(xi+dx,yy+dy,z+1.84,.48,.49,3.81,enamel)
            avoid=avoid.union(box(xi-5.64,yy-8.,xi+5.64,yy+8.))
    safe=g.buffer(-1.56).difference(avoid).buffer(-2.47)
    sh.prepare(safe)
    cars=0
    for x in np.arange(x0+5.38,x1,16.39):
        for dx in [0,5.32]:
            for y in np.arange(y0+6.4,y1-2,2.68):
                c=x+dx
                if not sh.contains_xy(safe,c,y):continue
                w.Fine.rect(c,y-1.34,z+.024,5.13,.093,paint)
                w.Fine.rect(c+2.31*(1 if dx==0 else -1),y,z+.025,.13,2.65,paint)
                if R.random()<.698:
                    s.place('Transit/DeckCar%02d'%R.randrange(9),c+R.uniform(-.17,.17),y+R.uniform(-.1,.1),z+.045,R.choice([90,-90]))
                    cars+=1
    for side in [-1,1]:
        for p in polys(g):
            xf=(x0+x1)/2
            y=y0-.45 if side==-1 else y1+.33
            if i==2 and side==-1:xf=244
            panel(w,[xf,y],[-side,0],7.25,15.,6.17,indigo,k,bright)
            panel(w,[xf+side*14.2,y],[-side,0],7.25,13.,6.17,indigo,'停车库',bright,'simhei.ttf')
    s.info[k]=dict(footprint_m2=round(g.area,1),deck_m=z,parked_cars=cars)
def smallcars(s):
    for idx,col in enumerate(['f7f6ee','f1f1f0','393d40','324052','e4e4e5','adb7c2','833430','807a66','4f7c9c']):
        a=s.prefab('Transit/DeckCar%02d'%idx,'Finish',1920,True)
        from vehicles import vehicle
        vehicle(a,idx,col)
def corridor(s):
    w=ext(s,'Transit/Interchange')
    station=index['w230069192'].area
    x1,y1,x2,y2=station.bounds
    w.Steel.extrude(station,-.13,5.31,trim,'868d95')
    for x in [107.5,114.1,132.7,151.,156.59]:
        for y in np.linspace(1212,1599,21):
            if any(abs(y-y0)<9.3 for y0 in (1264.,1409.6,1554.)):continue
            w.Steel.pole(x,y,5.24,11.19,.60,alloy,10,.45,False)
    for x,width,z in [(113.7,7.43,8.53),(132.5,3.2,8.35),(152.9,6.4,6.95)]:
        for lo,hi in ((1211.,1254.6),(1273.4,1400.2),(1419.,1544.6),(1563.4,1601.)):
            w.Steel.box(x,(lo+hi)/2,z-.32,width,hi-lo,.67,base)
    for x in [x1,x2]:
        w.Glass.box(x,1406,12.8,.34,392.2,5.69,glass2)
        for y in np.linspace(y1,y2,96):
            if any(abs(y-y0)<9.3 for y0 in (1264.,1409.6,1554.)):continue
            w.Ribs.box(x,y,10.43,.55,.17,10.56,alloy)
        for z in [11.4,13.84]:
            w.Steel.box(x,1406,z,.63,392.1,.26,trim)
    w.Steel.box(132,1406,15.36,51.4,392.8,1.09,alloy)
    for y in [1214.,1599.]:
        side=-1 if y<1400 else 1
        panel(w,[132,y+side*4],[-side,0],14.66,40.,3.06,navy,'磁浮    MAGLEV     地铁    METRO',bright,'simhei.ttf')
        for i in range(20):
            x=106.4+2.55*i
            w.Ribs.box(x,y+side*3,14.8,.17,1.2,4.8,trim)
    # The two forecourts above the bus lanes stay open on their underside.
    for key in ['w469352275','w469352277']:
        p=index[key];x,y=p.c
        # Use the same apron as the adjoining three walkways, under the unchanged roof.
        w.Steel.extrude(p.area,5.238,5.581,trim,base,True)
        w.Glass.extrude(p.area.buffer(-.21,join_style=2),11.49,12.63,teal)
        for dx in (-25,-2,22):
            for dy in np.linspace(-36,36,7):w.Steel.pole(x+dx,y+dy,.07,5.441,.45,base,8,caps=False)
        for j in range(6):
            xc=x+9.25*(j-2.5)
            for k in range(10):
                i=xc-4.625+.925*k
                z=lambda u:12.55+1.18*max(0,1-((u-xc)/4.625)**2)
                l=i+.925
                w.Skin.quad((i,y-39.5,z(i)),(l,y-39.5,z(l)),(l,y+39.5,z(l)),(i,y+39.5,z(i)),roof1 if k not in [4,5] else glaze)
        for side in (-1,1):
            for j in range(6):
                u=x+9.25*(j-2.5)
                w.Steel.box(u,y+side*39.45,12.91,9.3,.32,1.21,trim)
    for j,(y,width,z) in enumerate([(1264.,29.3,19.13),(1409.6,28.7,19.9),(1554.,29.6,19.27)]):
        for xa,xb in [(-103.04,-45),(297,353.54)]:
            w.Steel.box((xa+xb)/2,y,5.41,xb-xa,15.56,.94,base)
            for sign in (-1,1):w.Glass.box((xa+xb)/2,y+sign*7.52,7.62,xb-xa,.08,3.59,teal)
            w.Steel.box((xa+xb)/2,y,9.66,xb-xa,15.84,.47,alloy)
            for xx in np.arange(xa,xb,4.08):
                for side in [-1,1]:
                    w.Ribs.box(xx,y+side*7.58,7.73,.133,.23,3.96,alloy)
        xa=-55.42;xb=305.31;L=xb-xa
        floor=13.56
        w.Steel.box((xa+xb)/2,y,floor-.78,L,width,1.56,alloy)
        for x in [-48,-4,40,74,104,156,183,214,252,297]:
            for side in (-1,1):
                w.Steel.pole(x,y+side*10.8,0,12.76,.76,beam,8,caps=False)
        for side in [-1,1]:
            yy=y+side*(width*.5-.72)
            for x0,x1 in [(xa,107.1),(225.5,xb)]:
                w.Glass.box((x0+x1)*.5,yy,(z+floor)/2,x1-x0,.23,z-floor,glaze)
                for x in np.linspace(x0,x1,int((x1-x0)/3.14)+1):
                    w.Ribs.box(x,yy+side*.2,(z+floor)/2,.18,.24,z-floor,alloy)
                for zz,col,ht in [(floor+.15,base,.28),(floor+2.8,beam,.13),(z-.34,night,.115),(z-.17,alloy,.23)]:
                    w.Steel.box((x0+x1)/2,yy+side*.21,zz,x1-x0,.3,ht,col)
        for xx,side,txt in [(xa,-1,'T1'),(xb,1,'T2')]:
            w.Glass.box(xx,y,(z+floor)/2,.16,width-1,z-floor,glaze)
            panel(w,[xx+side*.27,y],[0,side],(z+floor)/2,11,4.1,indigo,txt)
        for x0,x1 in [(xa,108),(156,xb)]:
            for i in range(18):
                a=y-width/2+width*i/18;b=a+width/18
                h=lambda u:z+2.47*max(0,1-((u-y)/(width/2))**2)
                w.Skin.quad((x0,a,h(a)),(x1,a,h(a)),(x1,b,h(b)),(x0,b,h(b)),roof3 if i not in (7,8,9,10) else teal)
                for x in (x0,x1):
                    w.Steel.quad((x,a,z-.12),(x,b,z-.12),(x,b,h(b)),(x,a,h(a)),trim)
                for x in np.linspace(x0,x1,int((x1-x0)/13)+1):w.Ribs.beam((x,a,h(a)),(x,b,h(b)),.17,.15,enamel)
            for off in [-2.7,0,2.7]:
                w.Ribs.box((x0+x1)/2,y+off,h(y+off)+.09,x1-x0,.17,.14,beam)
    # Remaining mapped concourse roofs and long rail hall.
    g=index['a6915841'].area.difference(box(-56,1247,106.97,1573)).difference(box(225,1247,307,1573))
    terrace(w,g,17.2,roof1)
    for g0 in polys(g):
        w.Glass.sides(g0,13.34,16.96,teal)
    w.Skin.box(132,1406,17.33,51.58,394,1.23,roof1)
    for dx in [-21.9,-16.,16.,21.9]:
        w.Glass.box(132+dx,1406,17.98,2.14,388.2,.24,glass2)
    for y in np.arange(1211,1601,6.95):
        w.Ribs.box(132,y,18.07,52.,.26,.25,enamel)
    # Entrances to the buried airport-link station, explicitly separated from the running lanes.
    for y in [1186.,1287.,1435.,1532.,1685.]:
        x=75.15
        w.Glass.box(x,y,2.14,8.23,21.36,4.2,glass2)
        w.Skin.box(x,y,4.42,9.27,22.31,.49,alloy)
        for dx in [-4.14,4.14]:
            for dy in [-10.,-5.,0,5.,10.]:w.Ribs.box(x+dx,y+dy,2.15,.24,.2,4.36,beam)
        panel(w,[x,y+10.92],[-1,0],3.61,7.65,1.22,navy,'机场联络线',bright,'simhei.ttf')
    s.info['connector']=dict(source='a6915841',transverse=[1264.,1409.6,1554.],station='w230069192',link='w1088983812')
def hotel(s):
    w=ext(s,'Transit/Hotel')
    f=index['w469352263']
    bounds=f.area
    cx,cy=131.28,1408.13
    for side in (-1,1):
        half=box(105,1290,157,1387.18) if side==-1 else box(105,1429.52,157,1529)
        g=bounds.intersection(half)
        g=max(polys(g),key=lambda g:g.area)
        g=orient(g,sign=1.0)
        # Fan-shaped wings and blue grey strip windows with white wraparound spandrels.
        w.Glass.extrude(g,17.8,38.32,glass2)
        for z in np.linspace(18.1,37.9,6):
            a=g.buffer(.42,join_style=1,quad_segs=3)
            w.Steel.extrude(a,z-.29,z+.73,alloy,enamel,True)
            if z>19:w.Light.sides(a.buffer(.031,quad_segs=1),z-.26,z-.12,night)
        for p,d in sampleline(g.exterior.coords,2.03,.8):
            c=p-left(d)*.12
            w.Ribs.box(*c,28.13,.21,.23,20.,beam,atan2(d[1],d[0]))
        terrace(w,g.buffer(.63,quad_segs=3),38.98,roof1)
        for k in [0,1,2]:
            w.Skin.box(cx,cy+side*(32.35+16*k),40.,13.-k,14.4,2.18,trim)
            for x in (cx-2.37,cx+2.37):w.Steel.box(x,cy+side*(32.35+16*k),41.37,3.39,10.52,.76,slat)
        # Swept structural white eyebrows over the curved hotel skin.
        for dx in (-1,1):
            for i in range(30):
                def pt(t):
                    return (cx+dx*(20.69-10.9*t**1.38),cy+side*(22.23+83.6*t),37.81+6.28*(sin(pi*t)**.83))
                a=pt(i/30);b=pt((i+1)/30)
                w.Steel.beam(a,b,1.23,1.24,enamel)
                if i%3==0:w.Ribs.beam((a[0]-dx*.41,a[1],35.25),a,.24,.31,alloy)
    w.Glass.box(cx,cy,26.5,4.32,45,15.7,glaze)
    w.Steel.box(cx,cy,34.75,5.2,45.5,1.18,beam)
    for z,r,h,col in [(18,10.8,15.9,trim),(33.6,12,1.47,alloy),(35.,11.7,4.16,glass2),(39,12.4,1.14,roof1),(40.,9.6,.61,alloy)]:
        (w.Glass if col==glass2 else w.Steel).pole(cx,cy,z,h,r,col,36)
    for i in range(32):
        c,sn=cos(i*pi/16),sin(i*pi/16)
        w.Ribs.pole(cx+c*11.7,cy+sn*11.7,35,4.06,.116,alloy,5,caps=False)
        w.Steel.pole(cx+c*10.85,cy+sn*10.85,19.6,14.8,.37,enamel,7,caps=False)
    for sign in [-1,1]:
        panel(w,[cx+sign*12.08,cy],[0.,sign],36.87,14.2,2.96,indigo,'大众空港宾馆',bright,'simhei.ttf')
def southern(s):
    # Two low hotel envelopes on the south station site. Preserve a clear undercroft for the arterial roads.
    for i in [0,1]:
        w=ext(s,'Transit/SouthHotel'+str(i+1))
        f=index['w108898381'+str(i+3)];g=f.area
        xx,yy=f.c
        lo,bo,hi,to=g.bounds
        dz=34.8 if i==1 else 32.3
        west=i==0
        shell=g.difference(box(xx-37,yy-30,xx+34,yy+29))
        cc=mat('aea69b',.46,.24) if west else mat('9e8c78',.43,.32)
        w.Steel.extrude(shell,6.92,8.1,cc,alloy,True)
        w.Glass.extrude(shell,8.08,dz,mat('38515c',.19,.39,.49))
        for xx0 in np.linspace(lo+9,hi-9,7):
            if 78<xx0<102 or 158<xx0<190:continue
            for yy0 in np.linspace(bo+6,to-6,7):
                if not sh.contains_xy(shell,xx0,yy0):continue
                w.Steel.pole(xx0,yy0,.12,7.81,.96,base,8,1.23,False)
        for z in np.linspace(8.18,dz,8):
            w.Steel.extrude(shell.buffer(.29,join_style=2),z-.29,z+.28,cc,cc,True)
        for p in polys(shell):
            for ring in [p.exterior,*p.interiors]:
                for a,d in sampleline(ring.coords,3.45):
                    w.Ribs.box(*a,(dz+8.2)/2,.54,1.32,dz-7.24,cc,atan2(d[1],d[0]))
        terrace(w,shell.buffer(.22,join_style=2),dz+.7,roof1)
        for a in [-1,1]:
            for j in range(8):
                x=xx+(j-3.5)*11.2;y=yy+a*44.
                w.Steel.box(x,y,dz+1.24,8.7,8.8,1.19,base)
                w.Ribs.box(x,y,dz+1.87,7.94,8.14,.31,slat)
            if not west:
                panel(w,[xx-17,yy+a*61.52],[-a,0],dz-2.24,24.34,4.14,mat('317c4e'),'Holiday Inn',bright)
        # Mid-building landscape courtyard.
        w.Steel.box(xx,yy,7.46,81.,72.,1.11,base,cap=mat('70875e'))
        for x in [-18.,18.]:
            w.Steel.box(xx+x,yy,8.14,4.,63.,.24,alloy)
def tower(s,element,east=False):
    w=ext(s,'ATC/Tower'+('East' if east else 'Central'))
    x,y=index[element].c
    if not east:
        for uid in ['w469352128','w469352130','w469352134']:
            g=index[uid].area
            h=13.24 if uid!='w469352128' else 8.3
            w.Glass.extrude(g,0,h,glass2,roof1)
            for z in np.arange(.33,h,4.28):w.Steel.extrude(g.buffer(.28,join_style=2),z,z+1.62,alloy,trim,True)
            terrace(w,g.buffer(.44,join_style=2),h+.16,roof1)
            if g.area>500:
                for k in range(5):
                    w.Steel.box(*[index[uid].c[0]+(k-2)*12,index[uid].c[1]],h+.88,7,9,1.67,opaque,cap=trim)
    z0=74.2 if not east else 68.4
    def tier(z,h,a,b,col,idx=32):
        obj=w.Glass if col==dusk or col==glaze else w.Steel
        obj.pole(x,y,z,h,a,col,idx,b,True)
    tier(0,4.16,9.6,8.7,trim)
    tier(4.16,6.2,8.7,6.5,enamel)
    tier(10.3,z0-10.26,6.5,5.15,alloy)
    for a in [0,pi*.5,pi,pi*1.5]:
        for off in [-.107,0,.107]:
            d=np.array([cos(a+off),sin(a+off)])
            w.Steel.beam(join([x,y]+d*6.53,10.29),join([x,y]+d*5.16,z0),.53,.25,glaze if off==0 else trim)
        for z in np.arange(14,z0-5,3.48):
            d=np.array([cos(a),sin(a)])
            p=np.array([x,y])+d*(6.55-(z-10.3)/(z0-10.3)*1.35)
            w.Glass.box(*p,z,.38,1.15,1.61,dusk,a)
    tier(z0-2.34,4.45,5.24,7.81,alloy)
    tier(z0+2.05,5.69,7.81,11.62,enamel)
    tier(z0+7.66,.92,11.74,11.74,trim)
    tier(z0+8.58,3.2,11.45,11.91,glaze,24)
    tier(z0+11.76,1.,12.49,12.49,enamel)
    tier(z0+12.7,2.08,11.64,10.69,opaque)
    tier(z0+14.77,.48,12.25,12.25,alloy)
    tier(z0+15.24,5.21,10.4,12.01,dusk,24)
    tier(z0+20.35,1.17,12.56,12.56,enamel,24)
    tier(z0+21.51,1.36,11.91,8.18,trim)
    tier(z0+22.87,2.35,5.27,4.1,alloy)
    tier(z0+25.21,2.53,3.19,1.83,glaze)
    for j in range(24):
        d=np.array([cos(tau*j/24),sin(tau*j/24)])
        for z,h,r0,r1 in [(8.58,3.18,11.48,11.96),(15.25,5.14,10.42,12.08)]:
            w.Ribs.beam(join((x,y)+d*r0,z0+z),join((x,y)+d*r1,z0+z+h),.153,.155,beam)
        w.Ribs.pole(*(np.array([x,y])+d*12.13),z0+15.14,1.11,.065,alloy,5,caps=False)
        if j%3==0:
            p=np.array([x,y])+d*9.35
            h=R.uniform(3.5,6.84)
            w.Ribs.pole(*p,z0+21.96,h,.083,slat,6,.039)
            w.Beacons.pole(*p,z0+21.96+h,.29,.16,red,7)
    for z,rad,c in [(16.26,12.14,beam),(13.44,12.47,trim),(21.08,12.6,night)]:
        p=[(x+rad*i,y+rad*j,z0+z) for i,j in circle(48)]
        for a,b in zip(p,p[1:]+p[:1]):w.Ribs.beam(a,b,.13,.137,c)
    w.Steel.pole(x,y,z0+27.63,2.77,.109,trim,7)
    w.Beacons.pole(x,y,z0+30.35,.45,.246,red,9)
    s.info[element]=dict(xy=index[element].c.tolist(),estimated_body_height=z0+27.74)
if __name__=='__main__':
    s=Scene('Transit')
    smallcars(s)
    for i in (1,2):garage_block(s,i)
    s.flush()
    corridor(s);hotel(s);southern(s);s.flush()
    tower(s,'w469352132');tower(s,'w958378356',True)
    s.save()
