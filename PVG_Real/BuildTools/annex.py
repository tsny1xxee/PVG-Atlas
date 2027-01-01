"""Detail anonymous small landside buildings from their mapped outlines.
Floor heights and facade arrangement are illustrative, not an assignment of building use."""
from geometry import *
def build(s,p,ht,uid):
    parts=s.mesh('Districts/AnnexFrame','Finish',2950)
    panel=s.mesh('Districts/AnnexGlass','Glass',2700)
    fine=s.mesh('Districts/AnnexDetail','Finish',1060)
    base=s.mesh('Districts/AnnexFoot','Stone',2750)
    top=s.mesh('Districts/AnnexRoof','Roof',3300)
    pale=mat('c4c8c5',.45,.27)
    alu=mat('a9b4b9',.31,.34)
    grey=mat('65727a',.47,.17)
    cool=mat('344e61',.17,.47,.22)
    slate=mat('4b565e',.37,.48)
    smoke=mat('859398',.47,.24)
    warm=mat('efdec0',.46,.21,.61)
    base.extrude(p.buffer(.14,join_style=2),-.12,.5,grey)
    top.extrude(p.buffer(.27,join_style=2),ht-.27,ht+.16,pale,smoke,True)
    top.sides(p.buffer(.081,join_style=2),ht+.14,ht+.59,alu)
    top.polyline(p.exterior.coords,ht+.596,.38,pale)
    n=max(1,round(ht/3.94))
    z=(ht-.5)/n
    contour=list(p.simplify(.6).exterior.coords)
    is_ccw=p.exterior.is_ccw
    sides=[(np.array(a),np.array(b)) for a,b in zip(contour,contour[1:])]
    sides.sort(key=lambda ab:-np.linalg.norm(ab[1]-ab[0]))
    for i,(a,b) in enumerate(sides):
        l=np.linalg.norm(b-a)
        if l<3.:continue
        e=(b-a)/l
        out=left(e)*(-1 if is_ccw else 1)
        ang=atan2(e[1],e[0])
        count=max(2,int(l/3.15))
        span=(l-1.16)/count
        def point(d,v):return a+d*e+v*out
        def facade(m,x,depth,w,bot,h,col):
            r=point(x-w*.5,depth)
            t=point(x+w*.5,depth)
            m.quad(join(r,bot),join(t,bot),join(t,bot+h),join(r,bot+h),col)
        for j in range(count+1):
            x=.58+span*j
            parts.box(*point(x,.128),ht*.5,.21,.23,ht-.52,pale,ang,False)
            if j==count:continue
            xc=x+span*.5
            for k in range(n):
                bot=.5+k*z
                if j==count//2 and k==0 and i<2:
                    facade(panel,xc,.16,span-.2,.035,3.02,cool)
                    parts.box(*point(xc,.76),3.09,span+.28,1.68,.16,alu,ang)
                    fine.box(*point(xc,.20),1.39,.078,.08,2.75,pale,ang)
                    fine.box(*point(xc,.17),2.55,span-.22,.06,.073,pale,ang)
                    fine.box(*point(xc,.69),3.,.89,.1,.078,warm,ang)
                    continue
                if (j==0 and i%2==0) or (j==count-1 and i%2==1):
                    facade(parts,xc,.067,span-.38,bot+.36,z-.87,slate)
                    for q in np.arange(bot+.47,bot+z-.5,.24):
                        fine.box(*point(xc,.14),q,span-.34,.17,.095,alu,ang,False)
                else:
                    facade(panel,xc,.07,span-.2,bot+.61,z-1.34,cool)
                    fine.box(*point(xc,.115),bot+.61+(z-1.34)/2,.07,.071,z-1.34,alu,ang)
                    fine.box(*point(xc,.112),bot+z-1.21,span-.21,.083,.065,alu,ang)
                    parts.box(*point(xc,.15),bot+.55,span-.2,.27,.118,pale,ang)
            for j0 in range(n):
                parts.box(*point(xc,.17),.5+(j0+1)*z-.45,span,.37,.18,grey,ang)
    centre=p.representative_point()
    r=p.buffer(-.8)
    for x in (-3.8,0,3.8):
        px,py=centre.x+x,centre.y
        if not r.contains(box(px-1.36,py-2.1,px+1.36,py+2.1)):continue
        parts.box(px,py,ht+.8,2.45,3.81,1.28,alu,base=False,cap=pale)
        for y in (-.9,.9):
            parts.pole(px,py+y,ht+1.404,.15,.78,smoke,14)
            parts.disc(px,py+y,ht+1.56,.685,slate,14)
            for a in np.linspace(0,pi,5,endpoint=False):
                fine.box(px,py+y,ht+1.579,1.39,.055,.036,alu,a)
    s.info.setdefault('annex_illustrations',[]).append([uid,ht])
