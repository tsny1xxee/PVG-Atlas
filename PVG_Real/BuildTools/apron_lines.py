"""Detailed stand paint and equipment boxes. Local offsets are inferred markings, not a chart."""
from services import *
from airfield import piece_id
def stand(s,b):
    zone=b.site
    mark=s.mesh('StandPaint/'+zone,'Paint',3350,False)
    fine=s.mesh('StandPaint/Details_'+zone,'Paint',1080,False)
    dot=s.mesh('StandPaint/Numbers_'+zone,'Paint',1900,False)
    a=-radians(b.heading);l=b.spot
    big=b.big or b.aircraft['span']>50
    wt=34.1 if big else 19.14;length=70.3 if big else 46.72
    inset=22.4 if big else 12.76
    # Clipped red stand clearance outline and white inner line. Trim tail markings before the taxi lane.
    def stroke(coords,col,width=.17,level=.045,offset=0.,mesh=mark):
        z=level
        curve=LineString([l(x,y) for x,y in coords])
        if not paved.contains(curve):
            for seg in lines(curve.intersection(paved)):mesh.polyline(seg.coords,z,width,col,offset)
        else:mesh.polyline(curve.coords,z,width,col,offset)
    extent=length
    for u in np.arange(24.,length+2.,3.5):
        v=l(0,u)
        if not sh.contains_xy(paved,*v) or sh.contains_xy(taxi,*v):
            extent=u-3.51;break
    tail=max(length*.58,extent)
    s1=wt*.54
    rule=[(-wt,tail),(-wt,tail*.48),(-s1,tail*.253),(-s1*.43,-5.76),(s1*.43,-5.76),(s1,tail*.253),(wt,tail*.48),(wt,tail)]
    stroke(rule,safety,.24,.043)
    stroke(rule,line,.124,.044,.188)
    for side in (-1,1):
        for j in range(0,round(wt/1.81)):
            x=j*1.82+1.53
            if x+1.11>wt:break
            stroke([(x*side,tail),((x+1.06)*side,tail)],safety,.18,.043,0,fine)
    if not b.marked and b.ref.startswith('P') or b.site=='CargoWest':
        stroke([(0,-1.),(0,tail+36.8)],dline,.395,.048)
        stroke([(0,-1.),(0,tail+36.8)],gold,.231,.054)
    # Nosewheel stations. Narrower equipment lines are outlined for legibility on stained slabs.
    rail=[2.7,4.51,6.13,8.95,10.6] if big else [2.7,4.24,5.94]
    for j,y in enumerate(rail):
        for color,z,width in [(dline,.055,.3),(gold,.059,.158)]:
            mark.rect(*l(0,y),z,3.3 if j%2==0 else 2.66,width,color,a)
    if b.marked:
        t=b.ref
        x=0.;y=min(tail+4.34,length+5.24)
        if not sh.contains_xy(paved,*l(x,y)) or sh.contains_xy(taxi,*l(x,y)):x=4.45;y=1.21
        if sh.contains_xy(paved,*l(x,y)):
            d=2.24*len(t)+1.16
            mark.rect(*l(x,y),.059,d+.24,4.02,gold,a)
            mark.rect(*l(x,y),.062,d,3.78,dline,a)
            axistext(dot,t,join(l(x,y),.068),d-1.26,2.96,gold,a)
        if b.contact:
            x=6.35;y=-3.95
            mark.rect(*l(x,y),.052,5.29,2.91,dline,a)
            axistext(dot,t,join(l(x,y),.063),3.97,2.11,gold,a)
    for sign in ([1,-1] if big else [1]):
        dx=inset*sign
        dy=3.1
        ll=10.45 if big else 7.9
        w=5.91
        outline=[(dx-sign*w*.5,dy-ll/2),(dx+sign*w*.5,dy-ll/2),(dx+sign*w*.5,dy+ll/2),(dx-sign*w*.5,dy+ll/2)]
        if not paved.contains(Polygon([l(*p) for p in outline])):continue
        stroke(outline+[outline[0]],line,.168,.046)
        for k in [-1,0,1]:
            stroke([(dx+k*1.96,dy-ll/2),(dx+k*1.96,dy-ll/2+.79)],line,.138,.048,0,fine)
        if sign==-1:continue
        y=dy+ll/2+.37
        stroke([(dx-2.94,y),(dx+2.94,y),(dx+2.94,y+2.53),(dx-2.94,y+2.53),(dx-2.94,y)],safety,.133,.052)
        for k in np.arange(-2.79,2.88,.81):
            stroke([(dx+k,y),(dx+min(2.94,k+1.65),y+min(2.53,(2.94-k)*1.53))],safety,.139,.053,0,fine)
    if b.contact:
        # Buffered sweep surrounding the articulated head.
        r=8.74;v=b.pivot
        c=[v+b.out*r*cos(t)+b.right*r*sin(t) for t in np.linspace(-.45,1.56,21)]
        if paved.contains(LineString(c)):
            for p,q in splitline(c,1.35,.78):
                mark.strip(join(p,.058),join(q,.058),.178,safety)
            fine.disc(*v,.066,1.85,dline,12)
            fine.disc(*v,.067,1.68,gold,12)
        for j in range(3):
            xx=9.71+1.4*j;yy=length*.695
            fine.rect(*l(xx,yy),.047,.74,1.04,'9c9890',a)
def service_roads(s):
    # Delineate service alleys along airside facades where plane parking lines leave a clear setback.
    router=s.mesh('StandPaint/ServiceRoutes','Paint',3800,False)
    pavement=s.mesh('StandPaint/ServiceLanes','Asphalt',0,False)
    axis=[
        [(-335.14,737.),(-335.14,2093.)],[(-274.64,739.),(-274.64,1088.)],[(-274.64,1681.),(-274.64,2074.)],
        [(627.64,712.),(627.64,2092.)],[(540.31,718.),(540.31,809.),(548.84,868.),(548.84,1124.)],
        [(548.84,1659.),(548.84,1930.),(540.31,1987.),(540.31,2080.)],
        [(-340.84,-920.),(-340.84,13.04) ],[(621.61,-920.),(621.61,12.8)],
        [(-270.1,17.),(-269.8,-215.),(-263.3,-250.),(-241.6,-309.),(-209.7,-347.),(-164.,-381.),(-109.,-402.),(-47.,-410.),(349.,-410.),(413.,-399.),(468.,-371.),(510.,-324.),(536.,-273.),(548.1,-205.),(548.6,14.)],
        [(-269.,-917.),(-269.,-691.),(-260.,-642.),(-240.,-595.),(-201.,-553.),(-139.,-514.),(-80.,-494.),(366.,-494.),(432.,-510.),(482.,-548.),(516.,-588.),(541.,-634.),(548.,-687.),(548.,-913.)],
        [(-1891.,-1172.),(-1891.,423.)],[(-1891.,566.),(-1891.,2962.)],
        [(894.,695.),(894.,2120.)],[(811.,2428.),(811.,3493.)]]
    extra=[];length=0.
    for p in axis:
        l=LineString(p);width=6.8
        for seg in lines(l.intersection(paved.buffer(-3.88))):
            if seg.length<5.5:continue
            extra.append(list(seg.coords))
            length+=seg.length
            pavement.polyline(seg.coords,.028,width,'898b89')
            for sign in [-1,1]:
                router.polyline(seg.coords,.038,.201,line,sign*3.13)
            for p,q in splitline(seg.coords,6.,2.68):
                router.strip(join(p,.039),join(q,.039),.17,line)
            for p,d in sampleline(seg.coords,74.,6.):
                a=atan2(d[1],d[0])
                for j in range(-4,5):
                    v=p+d*(j*.61)
                    router.rect(*v,.041,.29,5.62,line,a)
    s.info['inferred_apron_service_lanes_m']=round(length,2)
    s.info['service_lanes']=extra
if __name__=='__main__':
    s=Scene('Markings');bs=layout()
    for b in bs:stand(s,b)
    service_roads(s)
    s.info['envelopes']=len(bs)
    s.save()
