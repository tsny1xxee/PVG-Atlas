"""H-shaped connected satellite concourses, including tapered piers and layered perimeter eaves."""
from terminals import *
from shapely.geometry.polygon import orient
from shapely import segmentize
PLATE=sh.union_all([terms[t].area for t in ['S1','S2']])
CUT=133.35
def elevation(x,y):
    # Eaves at the south and north ends and high point of the western core per published design article.
    west=x<CUT;u=(x+277 if west else x-556)
    v=y+451.
    r0=min(1.,abs(v)/float(486.4 if v>=0 else 491.))
    ridge=1.6 if west else .61
    far=15.35 if v>=0 else 12.40
    rise=max(0.,1.0-(abs(v)/300.)**1.45)*max(0.,1.0-(abs(u)/293.)**1.65)
    return far+(30.20-far)*(1.-r0**1.75)+ridge*rise
def roof_elevation(x,y,offset):
    # Preserve the outside tip elevations. Transition the setbacks below the
    # ridge to clear the published G123/G133 zone at the end of the 12.9 m deck.
    base=elevation(x,y)-5.65+5.65*ell(abs(y+451.),354.,485.)
    shoulder=min(1.,max(0.,(y+891.)/61.5))*min(1.,max(0.,(-y-12.)/95.))
    datum=min(18.396,elevation(x,y)-.5)
    return base+shoulder*max(0.,datum-base)+offset
def finish_band(w,g,low,high,edge):
    for p in polys(g):
        for ring in [p.exterior,*p.interiors]:
            pts=np.array(segmentize(ring,7.).coords)
            for u,v in zip(pts,pts[1:]):
                if abs(u[0]-CUT)<.01 and abs(v[0]-CUT)<.01:continue
                a,b=join(u,low(*u)),join(v,low(*v));c,d=join(v,high(*v)),join(u,high(*u))
                w.Steel.quad(a,b,c,d,edge)
def lid(w,g,fn,colour,span=25.0,down=False,glazing=False):
    x0,y0,x1,y1=g.bounds
    sh.prepare(g)
    for x in np.arange(floor(x0/span)*span,x1,span):
        for y in np.arange(floor(y0/span)*span,y1,span):
            b=box(x,y,x+span,y+span)
            if g.intersects(b):
                cut=g.intersection(b)
                if cut.area<.01:continue
                m=w.Glass if glazing else w.Steel if down else w.Skin
                m.face(cut,fn,tint(colour,rng.uniform(.982,1.018)),down)
def satellite(s,key):
    west=key=='S1';w=ext(s,key+'/Concourse')
    boundary=box(-450,-1050,CUT,100) if west else box(CUT,-1050,750,100)
    face=PLATE.buffer(-1.4,join_style=2).intersection(boundary)
    # Continuous primary glass facade under the stepped roof.
    top=lambda x,y:roof_elevation(x,y,-.82)
    for p in polys(face):
        p=orient(p,1.)
        coords=np.array(p.exterior.coords)
        for a,b in zip(coords,coords[1:]):
            if abs(a[0]-CUT)<.01 and abs(b[0]-CUT)<.01:continue
            side_screen(w,a,b,top,mat('42606b',.18,.34,.37),post=13.6,basement=4.34,apron=True)
            d=norm2(b-a);ex=-left(d)
            n=max(1,round(np.linalg.norm(b-a)/16.8))
            for j in range(n):
                u=a+(b-a)*(j/n)
                v=u+ex*1.25
                z=top(*v)
                w.Steel.tube(join(v,.05),join(v,5.0),.37,base,7,.485)
                for sign in [-1,1]:
                    v1=v+ex*3.6+sign*d*2.9
                    w.Steel.tube(join(v,4.9),join(v1,top(*v1)+.03),.27,alloy,7,.194,False)
                # Slender projecting solar shades on the glass storeys.
                for h in [8.1,12.8,17.55,21.66]:
                    u2=a+(b-a)*((j+1)/n)
                    if h>min(top(*u),top(*u2))-.95:continue
                    w.Ribs.quad(join(u,h),join(u2,h),join(u2+ex*.96,h-.16),join(u+ex*.96,h-.16),alloy)
                    w.Ribs.beam(join(u+ex*.94,h-.15),join(u2+ex*.94,h-.15),.11,.14,trim)
                    if j%2==1:w.Light.beam(join(u+ex*.94,h-.26),join(u2+ex*.94,h-.26),.09,.09,night)
        # Transfer hall sits below the domestic hall. Slab openings come from the passenger model.
        nonpublic=p.difference(box(-343,-639,-83,-246) if west else box(359,-639,624,-246))
        w.Rigid.face(nonpublic.intersection(box(-400,-812,680,-69)),4.03,base)
    # The connection has a shared datum at x=133.35. Roof steps are produced on the union 
    # before splitting, avoiding a joint across the circulation hall.
    for k,(setback,offset,thickness,colour) in enumerate([(5.5,0.,.99,roof3),(-1.15,2.15,.76,roof2),(-9.5,5.65,.64,roof3)]):
        footprint=PLATE.buffer(setback,quad_segs=4,join_style=1)
        if k>0:
            footprint=footprint.intersection(box(-500,-893 if k==1 else -740,750,0 if k==1 else -157))
            rad=11 if k==1 else 9.
            footprint=footprint.buffer(-rad,quad_segs=7).buffer(rad,quad_segs=7)
        g=footprint.intersection(boundary)
        # Open the stepped lower roofs to the lantern above the central atrium.
        from crown import outline
        sgn=1 if west else -1
        x0=-324.6 if west else 605.3
        raw=[np.array([x0,-541.2]),np.array([x0+sqrt(160**2-90**2)*sgn,-451.2]),np.array([x0,-361.2])]
        opening=outline(*raw if west else reversed(raw)).buffer(-8.05)
        g=g.difference(opening)
        if k==0:
            h=lambda x,y:roof_elevation(x,y,offset)
            low=lambda x,y:h(x,y)-thickness
        else:
            h=lambda x,y:min(elevation(x,y),roof_elevation(x,y,offset))
            low=lambda x,y:min(elevation(x,y),roof_elevation(x,y,offset-2.26 if k==1 else offset-3.7))
        lid(w,g,h,colour,22.)
        if k==0:
            lid(w,g,low,mat('81929a',.53,.35),22.,True)
            finish_band(w,g,low,h,enamel)
        else:
            split=lambda x,y:max(low(x,y),h(x,y)-thickness)
            finish_band(w,g,low,split,mat('4a7281',.22,.38,.32))
            finish_band(w,g,split,h,enamel)
        # Narrow roof drainage channels and skylight perimeter within each setback.
        contour=footprint.buffer(-1.73,quad_segs=4)
        for line in lines(contour.boundary.intersection(boundary)):
            xy=np.array(segmentize(line,6.0).coords)
            xyz=np.c_[xy,[h(*v)+.16 for v in xy]]
            w.Skin.polyline(xyz,0,.65 if k==0 else 1.0,mat('92a3a6',.46,.33))
            if k>0:
                for a,b in zip(xyz,xyz[1:]):
                    w.Ribs.beam(a,b,.13,.10,trim)
    x0=-304.5 if west else 584.9
    for a,b in [(-916,-761),(-718,-160),(-152,12)]:
        for yy in np.arange(a+3,b-4,13.1):
            if -552<yy<-350:continue
            col=mat('839fa9',.27,.28,.24)
            def current(x,y):
                off=5.65 if -740<y<-157 else 2.15 if -893<y<0 else 0
                return min(elevation(x,y),roof_elevation(x,y,off))
            if any(abs(yy-edge)<10 for edge in [-893,-740,-157,0]):continue
            for dx in [-2.7,2.7]:
                c=x0+dx
                vs=[(xx,y,current(xx,y)+.23) for xx,y in [(c-2.3,yy-4.4),(c+2.3,yy-4.4),(c+2.3,yy+4.4),(c-2.3,yy+4.4)]]
                w.Glass.quad(*vs,col)
                for ii in range(3):w.Ribs.beam(vs[ii],vs[ii+1],.15,.14,enamel)
    from crown import crown
    extra=crown(s,key,elevation,lid)
    # Return glazing along the central forecourt and the inside curves under the roof.
    ribbon=PLATE.buffer(-5.,quad_segs=6).boundary.intersection(boundary)
    for line in lines(ribbon):
        a=np.asarray(segmentize(line,4).coords)
        for p,q in zip(a,a[1:]):
            if not -720<q[1]<-180 or (q[0]<-310 or q[0]>590):continue
            w.Glass.strip(join(p,elevation(*p)-3.24),join(q,elevation(*q)-3.24),1.25,glass2)
    for v in [-940.86,35.02]:
        sign=-1 if v<0 else 1
        w.Steel.box(x0,v,8.87,19,.32,4.31,navy)
        airport_word(w,(x0,v+sign*.23,8.91),(-sign,0),8.8,3.21,key,'arialbd.ttf')
    s.info[key]={'outline':terms[key].uid,'wall_offset_m':1.4,'outer_canopy_offset_m':5.5,'mapped_area_m2':terms[key].area.area,'roof_peak_design_m':39 if west else 36.05,'crown':extra}
if __name__=='__main__':
    s=Scene('Satellites')
    for t in ['S1','S2']:satellite(s,t);s.flush()
    s.save()
