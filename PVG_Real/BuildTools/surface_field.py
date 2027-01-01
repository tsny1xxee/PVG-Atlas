"""Three-channel ground response derived in metre space from the scene. No raster map baked into the linework."""
from fleet import *
from PIL import Image, ImageDraw, ImageFilter
import scipy.ndimage as nd
from shapely import affinity
side=8192
ox=3584;oy=3968
def uv(p):return int(round(ox+p[0])),int(round(oy-p[1]))
def pts(c):return [uv(p) for p in c]
def area(d,g,col):
    for p in polys(g):
        d.polygon(pts(p.exterior.coords),int(col))
        for h0 in p.interiors:d.polygon(pts(h0.coords),0)
def line(d,c,width,col):
    d.line(pts(c),int(col),max(1,int(round(width))),joint='curve')
def spot(d,c,r,col):
    x,y=uv(c);d.ellipse((x-r,y-r,x+r,y+r),col)
def blank():return Image.new('L',(side,side),0)
def dataset(name):
    return json.loads((OUT/(name+'.json')).read_text('utf8'))
def blur(im,sigma):return im.filter(ImageFilter.GaussianBlur(sigma))
def matrix(im):return np.asarray(im,dtype='uint8')
def shade():
    flight=dataset('Flightline')
    roads=dataset('Access')
    arms=dataset('Boarding')['metadata']['arms']
    bays=flight['metadata']['bays']
    mask=blank();d=ImageDraw.Draw(mask)
    g=sh.from_wkb((QA/'building_footprint.wkb').read_bytes())
    area(d,g,196)
    area(d,index['a6915841'].area,151)
    area(d,T3.area,169)
    for a in roads['metadata']['links']:
        if a['z']>2.5:
            src=index[a['id']]
            for seg in lines(src.g):line(d,seg.coords,a['width_m'],96)
    for u in roads['meshes']:
        if not u['name'].startswith('Traffic/V'):continue
        for x,y,z,yaw,*_ in u['placements']:
            r,n=xy(yaw)
            if z<1:line(d,[np.array([x,y])-n*1.8,np.array([x,y])+n*1.8],2.,118)
    for u in dataset('Landscape')['meshes']:
        for x,y,z,yaw,sx,*_ in u.get('placements',[]):spot(d,(x,y),max(1,round(1.48*sx)),98)
    for b in bays:
        if b['contact']:
            line(d,[b['anchor'],b['pivot']],6,135)
            for a in arms[b['ref']]:
                line(d,[a['base'],a['tip']],4,157)
                spot(d,a['base'],3,188)
                spot(d,a['tip'],2,166)
        if b['occupied']:
            p=b['at'];model=b['aircraft']
            hull=outline(model,p,b['heading'])
            area(d,hull,114)
            r,n=xy(b['heading']);half=records[model]['bounds_m'][1][1]
            centre=np.array(p[:2])
            line(d,[centre+n*(half-1),centre-n*(half-4)],6 if half>25 else 4,160)
            for k in (-1,1):
                q=centre+r*(7.6 if half>25 else 5.2)+n*3.9
                spot(d,q,3,162)
    for u in flight['meshes']:
        if u['name'].startswith('Fleet/GSE'):
            for x,y,z,yaw,*_ in u['placements']:
                rr,n=xy(yaw);p=np.array([x,y])
                line(d,[p-1.96*n,p+1.96*n],2.18,164)
        if u['name'].endswith('LightTower'):
            for x,y,*_ in u['placements']:spot(d,(x,y),2,141)
    print('contact',flush=True)
    red=Image.blend(blur(mask,1.16),blur(mask,8.8),.47)
    del mask,d
    # Rubber build-up follows actual paths. Finer pavement effects are evaluated per pixel by the shader.
    stain=blank();d=ImageDraw.Draw(stain)
    for t in aero['taxiway']:
        for l in lines(t.g):
            if l.length<3:continue
            line(d,l.coords,12.1,62)
            for side0 in (-3.85,3.85):
                for sec in lines(sh.offset_curve(l,side0,quad_segs=3)):line(d,sec.coords,2,134)
            line(d,l.coords,2,96)
    for f in aero['parking_position']:
        for seg in lines(f.g):line(d,seg.coords,2.49,84)
    rand=random.Random(344)
    for b in bays:
        p=np.array(b['nose']);out=np.array(b['out']);r=left(out)
        L=63 if b['wide'] else 41
        line(d,[p+out*3,p+out*L],10,75)
        for a in [-1,1]:
            q=p+r*a*(5.8 if b['wide'] else 4.18)
            line(d,[q+out*L*.42,q+out*(L+7)],2,94)
            spot(d,q+out*L*.52,3,142)
        for k in range(16):
            spot(d,p+out*rand.uniform(0,L*.8)+r*rand.gauss(0.,7.1),rand.randint(1,4),rand.randint(62,173))
    for rw in runways:
        for side0 in [-1,1]:
            for k in range(144):
                u=rand.gauss(0,4.32);start=rand.uniform(220,648);stop=start+rand.uniform(40,316)
                line(d,[rw.p(u,(rw.L/2.-j)*side0) for j in [start,stop]],rand.uniform(.68,1.5),rand.randint(103,251))
    green=Image.blend(blur(stain,1.23),blur(stain,4.4),.49)
    del stain,d
    print('lighting',flush=True)
    # Light-field spill, both for the paving and, attenuated, for objects above it.
    light=np.zeros((side,side),dtype='float32')
    def pool(p,r,val):
        x,y=uv(p)
        u=int(2.86*r)
        x0=max(0,x-u);x1=min(side,x+u+1);y0=max(0,y-u);y1=min(side,y+u+1)
        if x0>=x1 or y0>=y1:return
        iy,ix=np.ogrid[y0:y1,x0:x1]
        light[y0:y1,x0:x1]+=np.exp(((ix-x)**2+(iy-y)**2)*(-.5/(r*r)))*val
    for u in flight['meshes']:
        if u['name'].endswith('LightTower'):
            for x,y,z,yaw,*_ in u['placements']:
                r,n=xy(yaw)
                pool([x,y]+n*25.,29.,180.)
                pool([x,y]+n*14.,12.,42.)
    for b in bays:
        p=np.array(b['nose']);out=np.array(b['out']);r=left(out)
        pool(p+out*12.,22.,54. if b['contact'] else 33.)
        if b['contact']:
            pool(b['pivot'],7.7,94.)
            pool(b['anchor'],13.,129.)
            pool(p-out*6,14.7,53.)
    for u in roads['meshes']:
        if u['name'].endswith('Lamp'):
            for x,y,z,yaw,*_ in u['placements']:
                r,n=xy(yaw);pool(np.array([x,y])+r*4.7,8.6,129.)
    for p in polys(g):
        if p.area>5000:
            for point,d0 in sampleline(p.exterior.coords,32.,2.):pool(point,12.,42.)
    for y in np.arange(1210,1624,14.5):
        for x in [-96.,-78.,329.,345.]:pool((x,y),8.1,139.)
    for x in [-305.,584.4]:
        for y in np.arange(715.,2087.,36.):pool((x,y),29.,69.)
    np.minimum(light,255.,out=light)
    blue=Image.fromarray(light.astype('uint8'))
    del light
    im=Image.merge('RGB',[red,green,blue])
    im.save(OUT/'PVG_Surface.png',compress_level=2)
    print('PVG_Surface.png',im.size,im.getextrema())
if __name__=='__main__':shade()
