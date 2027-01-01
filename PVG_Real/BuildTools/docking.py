"""Metric fixed links, passenger boarding bridges and articulated cabins."""
from standplan import *
from terminals import *
from hub import panel
from collections import defaultdict
metal=mat('b3c1c7',.39,.52)
lighter=mat('e6ebe9',.38,.21)
dark=mat('3a4650',.52,.34)
joint=mat('414549',.73,.13)
amber=mat('ffba26',.41,.1,1.31)
label=mat('f9ca3c',.41,.2,1.03)
black=mat('132136',.41,.06,.011)
red=mat('ff3927',.32,.11,3.83)
blue=mat('24598b',.43,.29)
gray=mat('9ba5a7',.53,.31)
bluegrey=mat('557987',.22,.36,.31)
ground=mat('857e70',.86)
def travel(w,p,q,z0,z1,wd,ht,frame=alloy,gc=glass2,arm=False,accent=False):
    p=np.array(p);q=np.array(q)
    d=norm2(q-p);n=left(d)
    L=np.linalg.norm(q-p)
    if L<.16:return
    a=atan2(d[1],d[0])
    def pos(t,dx,dz):
        return join(p+(q-p)*t+dx*n,z0+(z1-z0)*t+dz)
    def rail(m,x,z,w,h,c):
        m.beam(pos(0,x,z),pos(1,x,z),w,h,c)
    # floor girders, insulated roof and trimmed glazing panels
    rail(w.Steel,0,-.19,wd+.14,.38,frame)
    rail(w.Steel,0,ht-.145,wd+.13,.295,frame)
    rail(w.Glass,0,ht*.49,wd-.082,ht-.35,gc)
    for sign in [-1,1]:
        x=sign*wd*.5
        rail(w.Steel,x,.31,.15,.58,frame)
        rail(w.Ribs,x,ht-.525,.137,.49,frame)
        rail(w.Light,x*1.01,.63,.141,.113,night if not accent else mat('73c0ec',.26,.14,1.47))
        if accent:rail(w.Steel,x,ht-.42,.17,.29,blue)
        count=max(1,round(L/(1.46 if arm else 2.14)))
        for j in range(count+1):
            v=j/count
            f=.092 if arm else .134
            w.Ribs.beam(pos(v,x,.46),pos(v,x,ht-.24),f,f,trim if arm else lighter)
            if not arm and j%4==0 and j<count:
                dv=min(1.,v+2/count)
                w.Ribs.beam(pos(v,x*1.03,.52),pos(dv,x*1.03,ht-.18),.115,.128,frame)
                w.Ribs.beam(pos(v,x*1.03,ht-.18),pos(dv,x*1.03,.52),.115,.128,frame)
        if arm:
            rail(w.Fine,x,.99,.079,.096,trim)
            rail(w.Fine,x,ht+.083,.096,.16,frame)
        else:
            rail(w.Ribs,x,-.48,.24,.28,slat)
            for j in range(1,int(L/8)+1):
                z=pos((j-.5)*8/L,0,ht+.04)
                w.Ribs.box(*z,.13,wd+.16,.19,frame,a)
def stair(w,p,q,z1,z2,wd=1.14,col=beam):
    p=np.asarray(p);q=np.asarray(q)
    d=norm2(q-p);n=left(d);a=atan2(d[1],d[0])
    L=np.linalg.norm(p-q)
    count=max(4,round(abs(z1-z2)/.218))
    for k in range(count):
        t=(k+.5)/count;v=p+(q-p)*t
        w.Fine.box(*v,(1-t)*z1+z2*t,L/count+.027,wd,.095,col,a)
    for side in [-1,1]:
        u=p+side*wd*n/2;v=q+side*wd*n/2
        w.Ribs.beam(join(u,z1-.11),join(v,z2-.11),.125,.264,barcolour)
        for h in [.51,.96]:w.Fine.beam(join(u,z1+h),join(v,z2+h),.06,.069,amber)
        for t in np.linspace(0,1,7):w.Fine.pole(*(u+t*(v-u)),z1+t*(z2-z1)-.05,1.03,.034,trim,4,caps=False)
barcolour=mat('657479',.38,.51)
def fixedlinks(w,bays):
    # One wall opening on shared pairs, separately directed bridges to the individual stands.
    groups=defaultdict(list)
    for b in bays:groups[b.fixed].append(b)
    for fixed,group in groups.items():
        a=group[0].anchor
        directions=[norm2(b.pivot-a) for b in group]
        d=norm2(np.mean(directions,axis=0))
        fan=len(group)>1
        sat=group[0].site.startswith('S')
        center=sat and (113<=group[0].id<=121 or 134<=group[0].id<=153 or 166<=group[0].id<=171)
        floor=5.92 if sat else 5.78
        w0=6.77 if center else 5.61 if sat else 5.31
        step=7.73 if fan else 2.54
        start=a+d*step
        travel(w,a-d*.54,start,floor,floor,w0+.64,3.72,alloy,teal)
        if fan:
            w.Steel.pole(*start,floor-.47,4.27,3.89,alloy,12)
            w.Glass.pole(*start,floor+.67,2.24,3.97,glaze,12)
            w.Steel.pole(*start,.0,floor-.26,.64,base,8,.91)
        for b in group:
            p=b.pivot
            dv=norm2(p-start);n=left(dv);angle=atan2(dv[1],dv[0])
            L=np.linalg.norm(p-start)
            r=2.21
            z=5.25 if b.site=='T1' else 5.59
            travel(w,start,p,floor,z,w0,3.58,alloy,glaze if sat else bluegrey,False,b.site=='T2')
            if center:
                tip=p-dv*2.13
                travel(w,a-dv*.42,tip,9.94,9.24,6.19,3.86,enamel,bluegrey)
                w.Steel.box(*(p-dv*3.52),9.64,5.38,6.53,6.46,trim,angle)
                w.Glass.box(*(p-dv*3.49),10.98,5.51,6.72,2.83,teal,angle)
                w.Steel.box(*(p-dv*3.49),13.15,5.77,6.92,.54,alloy,angle)
                w.Ribs.box(*(p-dv*3.49),13.69,2.83,3.47,.73,opaque,angle)
            for dd in np.arange(10.7,L-5.8,14.8):
                pt=start+dd*dv
                hh=floor-.48+(z-floor)*dd/L
                w.Steel.pole(*pt,.023,hh,.394,base,8,.481)
                w.Steel.box(*pt,hh-.41,.92,w0-.26,.79,trim,angle)
                for side in (-1,1):
                    w.Ribs.beam(join(pt,hh-2.21),join(pt+n*side*2.04,hh-.4),.21,.31,alloy)
            # Enclosed rotunda, fixed sill and rotatable turntable.
            w.Steel.pole(*p,.015,z-.37,.63,barcolour,10,.715)
            w.Steel.pole(*p,.018,.46,1.054,base,9)
            w.Steel.pole(*p,z-1.04,.56,1.18,opaque,12,2.24)
            w.Steel.pole(*p,z-.53,3.75,r,alloy,14)
            w.Glass.pole(*p,z+.59,1.88,r+.06,glass2,14)
            w.Steel.pole(*p,z+3.2,.22,2.42,enamel,14)
            w.Light.pole(*p,z+2.79,.16,2.31,night,14)
            w.Steel.box(*p,z+3.86,2.2,2.43,.83,trim,angle,cap=slat)
            # Apron-facing stand identifier, high contrast black numerals and marker beacon.
            sd=b.out;face=b.right
            c=p+sd*2.37
            panel(w,c,face,z+3.81,3.87,2.06,label,b.ref,black)
            w.Beacons.pole(*p,z+4.91,.34,.162,red,7)
            for sign in (-1,1):
                u=c+sign*face*1.28
                w.Ribs.pole(*u,z+2.35,1.41,.079,trim,5,caps=False)
            # Service stair on the sheltered side of the fixed link.
            side=1 if np.dot(n,b.right)<0 else -1
            u=p-dv*3.5+n*side*(w0/2+.7)
            v=u-dv*6.71
            w.Ribs.box(*u,z-.17,2.05,1.67,.24,alloy,angle)
            w.Ribs.pole(*u,.07,z-.28,.132,slat,5)
            stair(w,u-dv*.86,v,.01+z,.14)
            if sat and not center:
                # Rooftop cooling equipment on the longer fixed fingers.
                for j in np.arange(6.,L-6.,14.):
                    v=start+dv*j;zz=floor+(z-floor)*j/L+4.04
                    w.Ribs.box(*v,zz,2.7,2.,.89,trim,angle,cap=slat)
def telescopic(w,b,q,tip,sill,second=False):
    p=q
    # Bridge terminates at the vertical curtain on the port sill. The wheeled support stands behind it.
    end=tip-b.right*1.91
    d=norm2(end-p);n=left(d);L=np.linalg.norm(end-p)
    assert L>5.,(b.ref,L)
    h0=5.25 if b.site=='T1' else 5.59
    ang=atan2(d[1],d[0])
    phi=atan2(b.out[1],b.out[0])
    def xyz(t):return p+d*(L*t)
    def z(t):return h0+t*(sill-h0)
    for j,(t,u) in enumerate([(.015,.486),(.471,.764),(.749,.989)]):
        travel(w,xyz(t),xyz(u),z(t)-j*.039,z(u)-j*.039,2.64+j*.15,2.82+j*.116,
                [opaque,beam,lighter][j],bluegrey if j==2 else dusk,True,False)
        for side in [-1,1]:
            w.Ribs.box(*(xyz(t)+n*side*(1.36+j*.069)),z(t)+1.36,.21,.19,3.07+j*.078,alloy,ang)
        if j==2:
            for off in (-.7,.7):
                w.Ribs.box(*(xyz(.86)+n*off),z(.86)+3.35,2.48,.99,.54,trim,ang,cap=slat)
    m=xyz(.767);zz=z(.767)
    w.Steel.box(*m,.79,1.36,3.28,.38,opaque,ang)
    for sign in (-1,1):
        a=m+sign*n*1.22
        w.Ribs.pole(*a,.86,zz-1.25,.16,metal,6)
        w.Ribs.pole(*a,.74,(zz-.96)*.54,.245,slat,7)
        for i in (-1,1):
            c=m+n*sign*1.65+d*i*.49
            w.Ribs.tube(join(c-n*.166,.455),join(c+n*.166,.455),.413,rubber,10)
            w.Fine.tube(join(c-n*.178,.455),join(c+n*.178,.455),.207,beam,8)
        w.Ribs.beam(join(a,.91),join(m+n*sign*.32,zz-.43),.083,.097,beam)
    w.Steel.pole(*end,sill-.41,3.23,1.83,alloy,14)
    w.Glass.pole(*end,sill+.62,1.56,1.85,dusk,14)
    w.Steel.pole(*end,sill+2.77,.29,1.91,lighter,14)
    w.Steel.box(*(tip-b.right*.66),sill+1.19,2.43,1.36,2.56,joint,phi)
    w.Steel.box(*(tip-b.right*.57),sill-.08,2.16,1.14,.17,metal,phi)
    for t in np.linspace(.081,1.21,7):
        a=tip-b.right*t
        w.Fine.box(*a,sill+1.25,2.49,.041,2.61,slat,phi)
    if not b.occupied:
        v=tip+b.right*.045
        w.Steel.box(*v,sill+1.18,1.94,.15,2.36,dusk,phi)
        for z0 in [.83,1.16]:
            w.Fine.box(*(v+b.right*.11),sill+z0,2.02,.06,.067,amber,phi)
    else:
        for sign in (-1,1):
            u=tip+sign*b.out*1.195-b.right*.03
            w.Fine.box(*u,sill+1.25,.13,.14,2.58,rubber,phi)
    if not second and L>=15.:
        sign=-1 if np.dot(b.out,n)>0 else 1
        u=xyz(.915)+sign*n*2.18
        w.Ribs.box(*u,sill+.11,1.59,1.81,.25,trim,ang)
        stair(w,u-d*.31,u-d*min(6.5,.49*L),sill+.22,.16,.95)
    w.Beacons.pole(*end,sill+2.97,.29,.135,amber,6)
    return dict(tip=list(tip),base=list(p),sill=round(sill,4),span=round(L,4),second=second)
def bridges(s,bays):
    all_arms={}
    for k in ('T1','T2','S1','S2'):
        group=[b for b in bays if b.site==k]
        w=ext(s,'Gates/'+k)
        fixedlinks(w,group)
        for b in group:
            tip=b.door if b.occupied else b.spot(-9.2,5.1)
            arm=telescopic(w,b,b.pivot,tip,b.sill if b.occupied else 4.15)
            all_arms[b.ref]=[arm]
            if not b.occupied or b.aircraft['width']<5. or b.id in [134,135,136,152,153,189,190]:continue
            # Twin bridges for compatible wide-body stands, from a second rotunda.
            pivot=b.pivot+b.out*6.49
            tip2=b.spot(-b.aircraft['width']/2-.04,b.aircraft['door_s'][1])
            seg=LineString([b.pivot,pivot,tip2]);envelope=seg.buffer(2.38)
            if any(other is not b and other.occupied and other.hull.intersects(envelope) for other in bays):continue
            if any(other is not b and LineString([other.anchor,other.pivot,other.door if other.occupied else other.spot(-9.2,5.1)]).distance(seg)<5 for other in group):continue
            h0=5.25 if k=='T1' else 5.59
            travel(w,b.pivot,pivot,h0,h0,3.46,3.21)
            w.Steel.pole(*pivot,.03,h0-.47,.63,barcolour,9)
            w.Steel.pole(*pivot,h0-.53,3.79,2.13,beam,12)
            w.Glass.pole(*pivot,h0+.56,1.81,2.16,glaze,12)
            all_arms[b.ref].append(telescopic(w,b,pivot,tip2,b.sill,True))
        s.flush()
    s.info['arms']=all_arms
    print('fixed entrances',len({k.fixed for k in bays if k.contact}),'arms',sum(map(len,all_arms.values())))
if __name__=='__main__':
    s=Scene('Boarding');bays=layout()
    collisions,crossings=constraints(bays)
    assert not collisions and not crossings
    bridges(s,bays);s.save()
