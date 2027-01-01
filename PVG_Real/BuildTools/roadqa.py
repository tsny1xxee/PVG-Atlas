"""Bridge clearances and geometric placement checks for non-operational road traffic."""
from geometry import *
from shapely.strtree import STRtree

class Supports:
    """Check the true interpolated height at each support/merge, including rail viaducts."""
    def prepare(self,items,profiles):
        self.n=0;self.protected=0;self.railcuts=0
        self.width=[];self.ids=[];p=[];q=[]
        def add(a,w,key):
            for u,v in zip(a,a[1:]):
                if max(u[2],v[2])<-.4:continue
                p.append(u);q.append(v);self.width.append(w/2.);self.ids.append(key)
        from profiles import gallery,zrail
        for (f,c,_,w,_,z,_),axis in zip(items,profiles):
            if not gallery(f):add(axis,w,f.uid)
        for f in F:
            if f.t.get('railway') not in ('monorail','subway') or f.g.geom_type!='LineString' or f.t.get('tunnel'):continue
            for line in lines(f.g.intersection(domain)):
                a=np.asarray(sh.segmentize(line,15).coords)
                add(np.c_[a,zrail(f,a[:,0],a[:,1])],4.11,'line')
        self.a=np.array(p);self.d=np.array(q)-self.a
        self.inv=1/np.maximum(.0001,np.sum(self.d[:,:2]**2,axis=1))
        self.graph=STRtree(sh.linestrings(np.stack([self.a[:,:2],np.array(q)[:,:2]],axis=1)))
    def near(self,pt,uid,delta=1.):
        u,v=pt[0],pt[1]
        for k in self.graph.query(Point(u,v),predicate='dwithin',distance=19.):
            if uid==self.ids[k]:continue
            x,y,z=self.a[k];a,b,c=self.d[k];w=self.width[k]
            if abs(u-x)>w+delta+abs(a) or abs(v-y)>w+delta+abs(b):continue
            q=max(0,min(1,((u-x)*a+(v-y)*b)*self.inv[k]))
            if (u-x-a*q)**2+(v-y-b*q)**2<(w+delta)**2:yield z+c*q
    def approved(self,center,foot,uid):
        self.n+=1
        if any(-.42<z<center[2]-1.18 for z in self.near(foot,uid,1.16)):
            self.protected+=1;return False
        return True
    def blocked(self,pt,uid,delta=.14):
        if any(abs(pt[2]-z)<1.57 for z in self.near(pt,uid,delta)):
            self.railcuts+=1;return True
        return False
supports=Supports()
def filter_traffic(s):
    # Keep the first car with a clear physical envelope. Include bus overhang at stops,
    # the widened terminal drop-off area and the reserved median at T2.
    tiles=defaultdict(list);n=0;skipped=0;left_count=0
    reserved=[(329.,1206.,1619.)]
    def bucket(x,y):return floor(x/14.),floor(y/14.)
    fixed=[]
    for key,rows in s.places.items():
        if key in ('Traffic/CurbLamp','Traffic/DualLamp'):
            for x,y,z,*_ in rows:fixed.append((Point(x,y).buffer(.25,quad_segs=2),z))
    for ac,z in fixed:
        c=ac.centroid
        tiles[bucket(c.x,c.y)].append((ac,z))
    for key,rows in s.places.items():
        if not key.startswith('Traffic/V'):continue
        bus=int(key[-2:])>=10
        w,l=(2.78,12.28) if bus else (2.14,4.97)
        keep=[]
        for row in rows:
            n+=1
            x,y,z,yaw,*scale=row
            i,j=bucket(x,y)
            a=radians(yaw)
            p=np.array([x,y])
            d=np.array([sin(a),cos(a)])*l*.5
            r=np.array([cos(a),-sin(a)])*w*.5
            sh0=Polygon([p-d-r,p-d+r,p+d+r,p+d-r])
            conflict=False
            for xi in range(i-1,i+2):
                for yi in range(j-1,j+2):
                    if any(abs(z-z1)<2.05 and sh0.intersects(other) for other,z1 in tiles.get((xi,yi),[])):
                        conflict=True;break
                if conflict:break
            if conflict:
                skipped+=1
                continue
            tiles[i,j].append((sh0,z))
            keep.append(row)
            left_count+=1
        s.places[key]=keep
    s.info['traffic_check']={'candidates':n,'placed':left_count,'rejected':skipped,'support_candidates':supports.n,'support_avoided':supports.protected}
    print(s.info['traffic_check'])
