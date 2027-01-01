"""Phase IV representation only. A variable stage of completion is inferred from the public surface-reflectance image."""
from terminals import *
from PIL import Image
import math
R=random.Random(9252)
im=np.array(Image.open(QA/'Coast_10m.png'),float).mean(2)
yellow=mat('eda933',.53,.37)
red=mat('f2321e',.4,0,11.)
def grade(x,y):
    u=int(610+x/10);v=int(610-y/10)
    return .55*im[v,u]+.45*im[v-1:v+2,u-1:u+2].mean()
def h(x,y):
    # Transverse curvature and distinct north/south roof volumes.
    main=exp(-((y+2512)/163)**2)*exp(-((x-288)/287)**4)
    north=exp(-((y+1970)/68)**2)*exp(-((x-295)/262)**4)
    core=exp(-((y+2194)/140)**2)*exp(-((x-278)/90)**2)
    return 21.+21.*main+13.4*north+7.2*core+.89*cos((x-32)*tau/45)+.74*cos((y+2000)*tau/52)
def crane(s):
    m=s.prefab('PhaseIV/Crane','Finish',3700)
    m.box(0,0,.75,6.8,6.8,1.5,'797a79')
    m.box(0,0,58.31,4.3,4.4,2.8,yellow)
    m.box(1.86,2.1,60.58,1.93,2.21,3.,'d7d8d1')
    m.box(1.86,2.41,60.93,2.1,2.22,1.8,glaze)
    for a,b in [(-1.4,-1.4),(-1.4,1.4),(1.4,-1.4),(1.4,1.4)]:
        m.pole(a,b,1.2,56.5,.17,yellow,5,caps=False)
        for j in range(15):
            top=(-a,b) if a*b>0 else (a,-b)
            z=1.6+3.7*j
            m.beam((a,b,z),(*top,z+3.71),.128,.13,yellow)
            m.beam((a,b,z),(*top,z),.139,.135,yellow)
        m.beam((a,b,59.61),(a*.31,b*.31,73.71),.16,.17,yellow)
    for i in [-1,1]:
        m.beam((.97*i,-16,62.33),(.97*i,57.,62.33),.185,.18,yellow)
        m.tube((.43*i,0,73.46),(.94*i,47.31,62.45),.063,slat,4)
        m.tube((.43*i,0,73.46),(.94*i,-14.7,62.48),.09,slat,4)
        for y in range(-16,56,3):
            for j in (0,3):
                m.beam((.97*i,y+j,62.33),(.0,y+1.5,64.39),.126,.135,yellow)
    m.beam((0,-16,64.4),(0,56,64.4),.21,.23,yellow)
    m.box(0,-12.,61.35,3.54,6.4,2.,yellow);m.box(0,-12,60,2.7,5.,2.13,'5e615f')
    for x in [-.24,.24]:
        m.tube((x,37,62.29),(x,37,34.7),.033,slat,4)
    m.box(0,37,34.34,.67,.84,1.21,yellow)
    m.pole(0,0,73.43,.47,.32,red)
    m.pole(0,55.6,64.4,.36,.26,red)
def construct(s):
    w=ext(s,'PhaseIV/Terminal3')
    g=T3.area
    w.Rigid.extrude(g.buffer(-.36),.04,4.84,'838587','9e998e')
    for z in (9.21,14.54):
        slab=g.buffer(-1.18 if z<10 else -1.69,join_style=2)
        w.Steel.extrude(slab,z-.77,z,trim,'a09c94',True)
    # Four-way branching supports. Partial roof skins and remaining voids are illustrative.
    cells=covered=0
    for x in np.arange(-320,790,22.48):
        for y in np.arange(-2950,-1520,22.48):
            g0=box(x,y,x+22.48,y+22.48)
            if not g0.intersects(g):continue
            p=g.intersection(g0)
            if p.area<.1:continue
            center=p.centroid
            val=grade(center.x,center.y)
            if g.contains(Point(x,y)):
                rise=h(x,y)-3.91
                w.Steel.pole(x,y,4.45,rise-4.43,.67,enamel,7,.93,False)
                for dx,dy in [(-1,-1),(-1,1),(1,-1),(1,1)]:
                    a=x+dx*5.76;b=y+dy*5.76
                    if sh.contains_xy(g,a,b):
                        w.Ribs.tube((x,y,rise-3.2),(a,b,h(a,b)-.59),.46,enamel,5,.31,False)
            if val>207 or 182<val and R.random()<.29:
                # Tessellated in small quadrants for the crowned metal roof.
                for dx in [0,11.24]:
                    for dy in [0,11.24]:
                        p0=p.intersection(box(x+dx,y+dy,x+dx+11.24,y+dy+11.24))
                        w.Skin.face(p0,h,tint(roof1,R.uniform(.93,1.03)))
                covered+=1
            cells+=1
    for row in (False,True):
        for n,t in enumerate(np.arange(-2950 if row else -320,-1542 if row else 786,5.62)):
            line=LineString([(-320,t),(790,t)]) if row else LineString([(t,-2950),(t,-1542)])
            for geom in lines(line.intersection(g)):
                if geom.length<.26:continue
                q=np.array(geom.coords)
                for a,b in splitline(q,5.6,5.6):
                    if np.linalg.norm(a-b)<.03:continue
                    z1,z2=h(*a),h(*b)
                    c=alloy if n%4==0 else trim
                    w.Steel.beam(join(a,z1-.49),join(b,z2-.49),.29 if n%4==0 else .16,.37,c)
                    if n%4==0:
                        w.Ribs.beam(join(a,z1-2.7),join(b,z2-2.7),.22,.27,alloy)
                        avg=join((a+b)/2,(z1+z2)*.5-.54)
                        w.Ribs.beam(join(a,z1-2.68),avg,.14,.13,enamel)
                        w.Ribs.beam(join(b,z2-2.68),avg,.14,.13,enamel)
    for part in polys(g):
        for ring in [part.exterior,*part.interiors]:
            for p,d in sampleline(ring.coords,8.4,.96):
                w.Steel.pole(*p,4.26,h(*p)-4.51,.41,alloy,6,.298,False)
            for a,b in splitline(ring.coords,3.72,3.72):
                z1,z2=h(*a),h(*b)
                w.Steel.beam(join(a,z1-.64),join(b,z2-.64),.58,1.21,alloy)
                if grade(*(a+b)*.5)>231:band(w.Glass,a,b,4.89,lambda x,y:h(x,y)-1.28,glaze)
    crane(s)
    occupied=sh.from_wkb((QA/'paved.wkb').read_bytes()).union(sh.from_wkb((QA/'building_footprint.wkb').read_bytes()))
    gate=g.buffer(8)
    pos=[]
    for x,y in [(-83,-1916),(-28,-2223),(114,-2338),(153,-2134),(399,-2062),(457,-2360),(454,-2566),(-104,-2709),(679,-2189),(649,-1656),(147,-1670),(298,-1816),(326,-2684),(471,-2763)]:
        if gate.contains(Point(x,y)) or occupied.contains(Point(x,y)):continue
        s.place('PhaseIV/Crane',x,y,.08,R.randrange(0,360),(.98,.98,R.uniform(.84,1.12)))
        pos.append([x,y])
    for j in range(510):
        x=R.uniform(-286,741);y=R.uniform(-2933,-1596)
        rect=box(x-7,y-4,x+7,y+4)
        if gate.intersects(rect) or occupied.intersects(rect) or rect.distance(g)>151:continue
        if j%4==1:
            for k in (-1,1):
                w.Shade.box(x,y+k*1.41,1.35,12.1,2.47,2.62,R.choice(['758d90','8d8c7d','817264','697889']),cap=R.choice(['dfdfdf','65899c','788282']))
        else:
            w.Shade.box(x,y,.5,10.2,3.88,1.01,R.choice(['907b62','9b8d72','907360','816b52','a1a39f','625548']))
    s.info['T3']=dict(osm=T3.uid,ground_area_m2=round(g.area,2),roof_cells=cells,clad_cells=covered,
       representation='worksite, panel coverage estimated from 10 m Sentinel luminance, height and cranes illustrative',cranes=pos)
    print(s.info['T3'])
if __name__=='__main__':
    s=Scene('Works');construct(s);s.save()
