"""Curved triangular roof, upper clerestory and recessed roof lights of PVG S1/S2.
The three nominal control point chords are 160,160,180 m. Radii are fitted to photographs.
Small airfoil ribs are discrete geometry so they still catch light at low sun angles."""
from terminals import *
from shapely.geometry.polygon import orient
from shapely import segmentize
def bez(a,b,c,n):
    return [(1.-f)**2*a+2.*f*(1.-f)*b+f*f*c for f in np.arange(n)/n]
def outline(a,b,c):
    pts=[];allp=[a,b,c]
    for i,p in enumerate(allp):
        before=allp[i-1];after=allp[(i+1)%3]
        start=p+.136*(before-p)
        end=p+.136*(after-p)
        nex=after+.136*(p-after)
        d=norm2(after-p)
        mid=(end+nex)*.5-left(d)*(18 if i==2 else -8.8)
        pts+=bez(start,p,end,8)
        pts+=bez(end,mid,nex,24)
    return orient(Polygon(pts),1.)
def crown(s,key,lower,skin):
    # The upper wall and the eave have separate setbacks.
    west=key=='S1'
    side=1 if west else -1
    xx=-324.6 if west else 605.3
    yy=-451.2
    depth=sqrt(160**2-90**2)
    def v(u,t):return np.array([xx+u*side,yy+t])
    control=[v(0,-90),v(depth,0),v(0,90)]
    crown=outline(*control if west else reversed(control))
    c=ext(s,key+'/Crown')
    soffit=mat('9da8ad',.49,.27)
    top=39. if west else 36.05
    def roof(x,y):
        u=(x-xx)*side
        r2=((u-41)/96.)**2+((y-yy)/94.)**2
        return top-.31-(2.6 if west else 2.15)*r2+.36*((u-41)/74.)*((y-yy)/72.)
    # The edge glides over a narrower dark-glass drum. A solid soffit closes the cantilever.
    low=lambda x,y:roof(x,y)-.98
    skin(c,crown,roof,mat('e6e7e3',.44,.30),5.5)
    skin(c,crown,low,soffit,6.6,True)
    facade=orient(crown.buffer(-7.4,quad_segs=10),1.)
    for p in [crown,facade]:
        seq=np.array(segmentize(p.exterior,2.95).coords)
        for i,(a,b) in enumerate(zip(seq,seq[1:])):
            d=norm2(b-a);ex=-left(d)
            if p==crown:
                band(c.Steel,a,b,low,roof,enamel)
                c.Ribs.beam(join(a,low(*a)),join(b,low(*b)),.22,.19,alloy)
                if i%2:
                    c.Light.beam(join(a,low(*a)-.08),join(b,low(*b)-.08),.10,.083,night)
                continue
            down=lambda x,y:lower(x,y)-.56
            band(c.Glass,a,b,down,low,glaze)
            z0,z1=down(*a),low(*a)
            if z1-z0>.2:
                c.Ribs.pole(*(a+ex*.10),z0,z1-z0,.093,alloy,6,caps=False)
                if i%2==0:
                    q=a+ex*5.46
                    c.Ribs.beam(join(a+ex*.18,z0+.48),join(q,low(*q)-.08),.22,.24,alloy)
                    c.Ribs.beam(join(a+ex*.18,z0+.61),join(b+ex*1.37,low(*b)),.16,.20,trim)
    for shrink,swatch,w in [(1.05,'bdc3c1',.42),(1.8,'a4aeaf',.2),(6.55,'b9c0c0',.4),(7.3,'cdd2d3',.24)]:
        coords=segmentize(crown.buffer(-shrink).exterior,3.35).coords
        c.Skin.polyline([join(a,roof(*a)+.095) for a in coords],0,w,mat(swatch,.43,.31))
    # Stepped roof glazing in longitudinal banks. The narrow curb around each opening
    # and the small arched cross mullions are independent of the large roof panels.
    clear=crown.buffer(-8.9)
    sh.prepare(clear)
    lights=0
    for i in range(-7,8):
        y0=i*8.5
        for j in range(14):
            x0=6.55+7.18*j
            if j==6 or (j<3 and abs(i)<2):continue
            h=1.36 if j>3 else 1.68
            if not all(sh.contains_xy(clear,*v(x0+xa,y0+yb)) for xa in (-3.55,3.55) for yb in (-h,h)):continue
            lights+=1
            def at(x,y,z):
                q=v(x0+x,y0+y)
                return join(q,roof(*q)+z)
            for a,b in [(-h,0.),(0.,h)]:
                corners=[at(x,y,.156+.122*(1-abs(y)/h)) for x,y in [(-3.47,a),(3.47,a),(3.47,b),(-3.47,b)]]
                c.Glass.quad(*(corners if west else corners[::-1]),mat('527280',.19,.31,.25))
                for k in (0,2):c.Ribs.beam(corners[k],corners[k+1],.094,.103,enamel)
                for k in (-3.47,0.,3.47):
                    c.Ribs.beam(at(k,a,.174+.122*(1-abs(a)/h)),at(k,b,.174+.122*(1-abs(b)/h)),.079,.062,alloy)
    return {'chord_dimensions_m':[160,160,180],'control_xy_m':[p.tolist() for p in control],
            'skylight_modules':lights,'height_control_m':top,'outline_estimated':True}
