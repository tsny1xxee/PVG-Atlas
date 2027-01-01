"""Near-view trim for the owner's scenic airliners. Preserve overall dimensions, gear and local sockets."""
from geometry import *
from scipy.interpolate import PchipInterpolator
OMIT={'Pressure_shell','End_caps','Passenger_doors','Door_vision_ports','Door_handles','Authored_operator_identification','Flight_deck_wrap'}
palette={'9C':('春秋航空','SPRING AIRLINES','43862b'),'MU':('中国东方航空','CHINA EASTERN','25387e'),
'CZ':('中国南方航空','CHINA SOUTHERN','255a94'),'CA':('中国国际航空公司','AIR CHINA','243542'),
'CK':('中国货运航空','CHINA CARGO','304673'),'HO':('吉祥航空','JUNEYAO AIR','6e2343'),
'FM':('上海航空','SHANGHAI AIRLINES','9c3135'),'AF':('','AIRFRANCE','142c50')}
def trim(m,a,t,boarding=None):
    # Arc-length bias near the radome tip and continuous derivatives across the windshield.
    L=t['length'];n=t['nose'];r=t['width']*.5;rz=r*1.035;cz=t['sill']+.255;tail=t['tail']
    rows=64
    white=mat('ece8e3',.235,.185)
    line=mat('5e696e',.32,.21)
    glass=mat('1c3443',.139,.47)
    rubber=mat('19222b',.343,.15)
    xk=[0.,.004,.018,.056,.108,.23,.40,.58,.79,.917,1]
    typ=t['glazing']
    lens={'boeing':.015,'dream':.008,'airbus':.029,'mask':.025,'c919':.021}[typ]
    qf=PchipInterpolator(xk,[.009,.103,.2,.337,.435+lens,.578+lens,.744+lens,.872+lens,.972,.997,1])
    d0={'boeing':-.272,'dream':-.289,'airbus':-.21,'mask':-.265,'c919':-.253}[typ]
    qr=PchipInterpolator([0,.14,.34,.59,.8,.94,1],[1,.987,.904,.697,.407,.17,.035])
    dr=PchipInterpolator([0,.14,.34,.59,.8,.94,1],[0,.025,.112,.263,.422,.548,.6])
    def size(s):
        u=np.asarray(s,dtype=float);zf=np.clip(u/n,0,1);zt=np.clip((u-L+tail)/tail,0,1)
        return qf(zf)*qr(zt),d0*(1-zf)**1.92+dr(zt)
    def circle3(s,ang,off=0.):
        q,h=size(s)
        return ((r*q+off)*np.sin(ang),L*.5-s,cz+rz*h+(rz*q+off)*np.cos(ang))
    def side(s,z,sign=1,off=0.):
        q,h=size(s)
        k=(z-cz-rz*h)/(rz*q)
        return (sign*(r*q*np.sqrt(np.maximum(1.-k*k,.000001))+off),L*.5-s,z)
    stations=np.r_[np.linspace(0.,1.,24)**1.91*n,np.linspace(n,L-tail,17)[1:],np.linspace(L-tail,L,23)[1:]]
    if boarding:
        stations,angles=boarding.grid(stations,rows)
        rows=len(angles)
    else:angles=np.arange(rows)*tau/rows
    s,ang=np.meshgrid(stations,angles,indexing='ij')
    pt=np.stack(circle3(s,ang),axis=-1)
    q0,h0=size(s-.0001);q1,h1=size(s+.0001)
    ny=((q1-q0)+(h1-h0)*np.cos(ang))/.0002
    # Per-vertex radial normals avoid a dark seam at each ring.
    norm=np.stack([np.sin(ang)/r,ny,np.cos(ang)/rz],axis=-1)
    norm/=np.linalg.norm(norm,axis=-1)[:,:,None]
    faces=[];col=np.zeros((*s.shape,6),float);col[:]=white
    col[:,23:42,:]=mat('cbd2d4',.315,.23)
    if boarding:
        faces=boarding.surface(m,pt,norm,circle3,side,size,col)
    else:
        for i in range(len(stations)-1):
            for j in range(rows):
                p=i*rows+j;b=i*rows+(j+1)%rows
                faces.extend([(p,p+rows,b+rows),(p,b+rows,b)])
    m.explicit(pt.reshape(-1,3),norm.reshape(-1,3),None,col.reshape(-1,6),faces)
    for k in range(2,rows):
        m.tri(pt[0,0],pt[0,k-1],pt[0,k],white)
        m.tri(pt[-1,0],pt[-1,k],pt[-1,k-1],rubber)
    # Curved fitted panels use horizontal bands, keeping long outlines outside the hull.
    def panel(sign,u,z,wd,ht,r0,col,ofs):
        steps=np.unique(np.r_[np.linspace(-ht/2,ht/2,10),np.linspace(-ht/2,-ht/2+r0,6),np.linspace(ht/2-r0,ht/2,6)])
        def corners(v):
            half=wd/2-r0+sqrt(max(0.,r0**2-max(0.,abs(v)-ht/2+r0)**2))
            return (side(u+half*sign,z+v,sign,ofs),side(u-half*sign,z+v,sign,ofs))
        for v0,v1 in zip(steps,steps[1:]):
            A,B=corners(v0);C,D=corners(v1)
            m.quad(A,B,D,C,col)
    wide=L>50
    ch,en,hexcolor=palette[a['operator']]
    ink=mat(hexcolor,.33,.15)
    for sign in [-1,1]:
        for i,st in enumerate(t['door_s']):
            if boarding and sign<0 and i==0:continue
            z=t['sill']+.979
            panel(sign,st,z,.979,1.97,.203,line,.022)
            panel(sign,st,z,.929,1.90,.181,white,.036)
            panel(sign,st,z+.38,.244,.302,.079,glass,.047)
            panel(sign,st+.19,z,.207,.052,.021,rubber,.054)
            panel(sign,st+.19,z+.01,.133,.031,.013,mat('da4433'),.058)
        def glazing(u,v,off):
            st=n*(.372+.275*u+(.123-.041*u)*v)
            angle=sign*(.026+.97*u+.018*v)
            return circle3(st,angle,off)
        for lo,hi in [(0,.463),(.47,.918),(.933,1.32)]:
            if lo>.9 and typ=='c919':continue
            for off,cc,pad in [(.032,rubber,0),(.05,glass,.018)]:
                cp=np.linspace(lo+pad,hi-pad,6)
                for l0,l1 in zip(cp,cp[1:]):
                    k=np.linspace(.05 if pad else 0.,.951 if pad else 1.,5)
                    for r0,r1 in zip(k,k[1:]):
                        ps=[glazing(u,v,off) for u,v in [(l0,r0),(l1,r0),(l1,r1),(l0,r1)]]
                        m.quad(*(ps if sign>0 else ps[::-1]),cc)
        # Draw readable lettering directly on the fuselage instead of low-resolution marks.
        def legend(text,center,w,h,face):
            if not text:return
            x=labelmesh(text,face)
            pts=np.stack(side(center-sign*x[:,:,0]*w,t['sill']+(1.92 if wide else 1.52)+x[:,:,1]*h,sign,.066 if wide else .054),axis=-1)
            for tri in pts:m.tri(*tri,ink)
        if wide:
            a0=t['door_s'][0]+1.13;b0=min(t['door_s'][1]-.92,a0+12.3) if not t['cargo'] else a0+12.
        else:a0=t['door_s'][0]+1.02;b0=(t['door_s'][1]-.8 if len(t['door_s'])>2 else a0+8.2)
        width=b0-a0
        if ch:
            leg=width*.418
            legend(ch,(a0+b0)/2-sign*(width-leg)/2,leg,.813 if wide else .45,'simhei.ttf')
            legend(en,(a0+b0)/2+sign*(width*.235),width*.523,.555 if wide else .367,'arialbd.ttf')
        else:legend(en,(a0+b0)/2,width*.86,.83 if wide else .41,'arialbd.ttf')
    return pt
