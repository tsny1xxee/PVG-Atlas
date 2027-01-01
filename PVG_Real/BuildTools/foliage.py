"""Irregular crowns with smooth clump normals, light-facing tips and branching trunks."""
from geometry import *
def crown(mesh,idx,height,radius,colour):
    r=random.Random(300000+idx)
    rnd=r.random
    def blob(o,x,y,z,k,n=7):
        phases=[(-pi*.491,.16),(-.45,.89),(.255,1.),(.95,.67),(pi*.48,.12)]
        pts=[];normals=[];cols=[];ti=[]
        for j,(theta,amount) in enumerate(phases):
            for i in range(n):
                a=tau*i/n+j*.42
                b=amount*r.uniform(.79,1.25)
                dn=np.array([cos(a)*b,sin(a)*b,sin(theta)])
                pos=o+dn*np.array((x,y,z))+np.array([0.,0.,r.uniform(-.127,.127)])
                pts.append(pos)
                normal=norm2(dn+[.05,.06,.196])
                normals.append(normal)
                t=max(.23,.34+pos[2]/height*.52+normal[2]*.237)*k
                cols.append(tint(colour,t*r.uniform(.91,1.23)))
                if j==0:continue
                p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
                ti.extend([(p,q,q+n),(p,q+n,p+n)])
        for a in range(2,n):
            p=(len(phases)-1)*n
            ti.extend([(0,a,a-1),(p,p+a-1,p+a)])
        mesh.explicit(pts,normals,None,cols,ti)
    for j in range(5):
        phi=tau*(j*.38196+.16*idx)
        l=np.array([cos(phi),sin(phi),0.])
        root=np.array([0.,0.,height*(.295+.038*j)])
        mid=root+l*radius*.39+[0.,0.,height*.098]
        tip=mid+l*radius*.278+[0.,0.,height*r.uniform(.094,.208)]
        mesh.tube(root,mid,.075,'63533d',5,.056,False)
        mesh.tube(mid,tip,.057,'655848',4,.028,False)
    # Existing inner canopy carries volume at distance. Soft, short branches break its silhouette.
    for j in range(15):
        a=j*2.3993
        y=(j+.6)/15.
        d=radius*r.uniform(.57,1.11)*sqrt(max(.18,1.-(1.54*y-.47)**2))
        o=np.array([cos(a)*d,sin(a)*d,height*(.46+.47*y)])
        w=radius*r.uniform(.34,.56)
        blob(o,w,r.uniform(.83,1.26)*w,r.uniform(.105,.177)*height,r.uniform(1.,1.46),6)
    for j in range(33):
        h=r.uniform(.45,.99)
        a=tau*rnd()
        d=radius*(1.0+.27*rnd())*(1.-.31*max(0,(h-.69)*3))
        p=np.array([cos(a)*d,sin(a)*d,height*h])
        for k in range(2):
            v=a+k*1.6
            q=np.array([cos(v),sin(v),.25])*r.uniform(.19,.42)
            m=np.array([-sin(v),cos(v),.48])*r.uniform(.19,.34)
            c=tint(colour,r.uniform(.91,1.39))
            mesh.quad(p-q,p+m,p+q,p-m,c)
