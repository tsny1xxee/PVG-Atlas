"""Floor image sheets, contact irradiance and texture mapping for the separate walk decks."""
from inside.core import *
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,gaussian_filter
def allocate(scale,edge):
    # One affine chart per deck. Shelf split chosen independently of drawing order.
    pages=[]
    for key,d in FLOORS.items():
        x,y,u,v=d.slabs.union(d.area).bounds
        w=ceil((u-x)*scale)+24;h=ceil((v-y)*scale)+24
        pages.append((w,h,key,x,y))
    pages.sort(key=lambda p:(-p[1],-p[0]))
    ranges=[(0,edge,0)]
    out={}
    for w,h,key,x,y in pages:
        candidates=[]
        for x0,right,b in ranges:
            if x0+w>edge:continue
            top=max([ht for xx,u,ht in ranges if u>x0 and xx<x0+w])
            if top+h<=edge:candidates.append((top,x0))
        if not candidates:return None
        top,x0=min(candidates)
        group=[]
        for l,r,b in ranges:
            if r<=x0 or l>=x0+w:group.append((l,r,b))
            else:
                if l<x0:group.append((l,x0,b))
                if r>x0+w:group.append((x0+w,r,b))
        group.append((x0,x0+w,top+h))
        ranges=sorted(group)
        out[key]=(x0,top,w,h,x,y)
    return out
def chart(masks,d,dim,scale):
    x0,y0,w,h,xmin,ymin=dim
    mask=Image.new('L',(w,h),0)
    pen=ImageDraw.Draw(mask)
    def ring(r):
        xy=(np.asarray(r.coords)[:,:2]-(xmin,ymin))*scale+12
        return list(map(tuple,xy.tolist()))
    def draw(g,fg,bg):
        for p in polys(g):
            pen.polygon(ring(p.exterior),fill=fg)
            for b in p.interiors:pen.polygon(ring(b),fill=bg)
    draw(d.area,255,0)
    for b in d.obstacles:draw(b.area,0,255)
    a=np.asarray(mask)
    r=distance_transform_edt(a>0).astype(np.float32)/scale
    occl=.935-.474*np.exp(-r/.377)-.132*np.exp(-r/2.569)
    occl+=.053*gaussian_filter((a>0).astype(np.float32),3.02*scale)
    strength=np.zeros_like(r)
    warm=np.zeros_like(strength)
    ctr=0
    for key,x,y,z,reach,power,color in LIGHTS:
        if key!=d.id:continue
        ctr+=1
        cx=(x-xmin)*scale+12;cy=(y-ymin)*scale+12
        t=reach*scale*.91
        ix=max(0,int(cx-t));iy=max(0,int(cy-t))
        u=min(w,ceil(cx+t)+1);v=min(h,ceil(cy+t)+1)
        if ix>=u or iy>=v:continue
        dist=((np.arange(ix,u)-cx)**2+((np.arange(iy,v)-cy)**2)[:,None])/max(.2,t*t)
        k=np.maximum(0.,1.-dist)**3
        weight=min(1.1,.434+.322*power)
        strength[iy:v,ix:u]+=k*weight
        warm[iy:v,ix:u]+=k*weight*(.56+(int(color[:2],16)-int(color[4:6],16))*.009)
    illuminate=.447+np.sqrt(np.minimum(1.74,strength))*.432
    warm=(.102+warm)/(.2+strength)
    masks[y0:y0+h,x0:x0+w,0]=np.clip(occl*255,0,255)
    masks[y0:y0+h,x0:x0+w,1]=np.clip(illuminate*255,0,255)
    masks[y0:y0+h,x0:x0+w,2]=np.clip(warm*255,0,255)
def finish():
    edge=8192 if len(FLOORS)>4 else 4096
    for scale in np.arange(4.0,1.09,-.125):
        dims=allocate(scale,edge)
        if dims:break
    assert dims
    print('Contact atlas',edge,scale,flush=True)
    sheet=np.zeros((edge,edge,3),np.uint8)
    for key,v in dims.items():chart(sheet,FLOORS[key],v,scale)
    Image.fromarray(sheet).save(OUT/'PVG_Indirect.png',compress_level=3)
    file_json(BUILD/'lightfield.json',dict(pixels_per_meter=scale,edge=edge,charts=dims))
    mw=Mesh.write
    def uv(self,a,t,suffix):
        if '/Shuttle' in self.name and self.name.split('/')[1] in ('T1B','T2B'):
            from inside.rolling import bend_tube
            bend_tube(self,a)
        if self.kind in ('WalkTile','WalkCarpet'):
            arg=self.name.split('/')
            assert len(arg)>2 and arg[1] in dims
            ix,iy,w,h,x,y=dims[arg[1]]
            a[:,6:8]=((a[:,:2].astype(np.float64)-(x,y))*scale+(ix+12.5,iy+12.5))/edge
        mw(self,a,t,suffix)
    Mesh.write=uv

