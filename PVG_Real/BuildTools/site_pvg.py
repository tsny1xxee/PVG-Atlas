"""Airport-aligned orthonormal axes in metres. No per-district scale factors."""
from pathlib import Path
from math import *
import json, os, re, collections
import numpy as np
import shapely as sh
from shapely.geometry import Point, LineString, Polygon, box, shape, mapping, MultiPolygon, MultiLineString
from shapely.ops import unary_union
import pyproj

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'Data'
QA=ROOT/'Survey'
OUT=ROOT/'Model'
os.chdir(ROOT)
X0=121.805
Y0=31.14
ROT=17.97
r=radians(ROT)
domain=box(-6450,-6750,5950,5910)
aeqd=f'+proj=aeqd +lat_0={Y0} +lon_0={X0} +datum=WGS84 +units=m +no_defs'
proj=pyproj.Transformer.from_crs('EPSG:4326',aeqd,always_xy=True)
def local(lon,lat):
    e,n=proj.transform(lon,lat)
    return e*cos(r)+n*sin(r),-e*sin(r)+n*cos(r)
def gps(x,y):
    return proj.transform(x*cos(r)-y*sin(r),x*sin(r)+y*cos(r),direction='INVERSE')
def parts(g,typ):
    if g is None or g.is_empty:return
    if g.geom_type==typ:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from parts(p,typ)
def polys(g):return parts(g,'Polygon')
def lines(g):return parts(g,'LineString')
def clean(g):
    if not g.is_valid:g=sh.make_valid(g)
    return g
def tagnum(s,d=0):
    m=re.match(r'^\s*([\-+]?\d*\.?\d+)',str(s))
    return float(m[1]) if m else d
class Feature:
    def __init__(self,uid,t,g):
        self.uid=uid; self.t=t; self.g=g
        self.a=t.get('aeroway')
        self.h=t.get('highway')
        self.name=t.get('name','')
        self.ref=t.get('ref','')
        self.c=np.array(g.centroid.coords[0])
        self.area=None
        if g.geom_type in ('Polygon','MultiPolygon'):self.area=clean(g)
        elif g.geom_type=='LineString' and g.is_closed and len(g.coords)>3 and not (self.h and t.get('area')!='yes'):
            self.area=clean(Polygon(g))
        if self.area is not None and self.area.area<.01:self.area=None
def load():
    dest=QA/'local.json'
    if not dest.is_file() or dest.stat().st_mtime<max((DATA/'PVG.geojson').stat().st_mtime, Path(__file__).stat().st_mtime):
        source=json.loads((DATA/'PVG.geojson').read_text('utf8'))['features']
        a=[shape(f['geometry']) for f in source]
        tr=sh.transform(a,local,interleaved=False)
        compact=[(f['id'],f['properties'],sh.to_wkb(g,hex=True)) for f,g in zip(source,tr) if not g.is_empty and g.intersects(domain)]
        dest.write_text(json.dumps(compact,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    else:compact=json.loads(dest.read_text('utf8'))
    return [Feature(uid,t,sh.from_wkb(g)) for uid,t,g in compact]
F=load()
aero=collections.defaultdict(list)
index={f.uid:f for f in F}
for f in F:
    if f.a:aero[f.a].append(f)
terms={f.t['name:en'][0]+f.t['name:en'][-1]:f for f in aero['terminal']}
field=aero['aerodrome'][0].area
T3=next(f for f in F if f.t.get('construction:aeroway')=='terminal')
run_specs={'17L/35R':(4000,60),'17R/35L':(3400,60),'16R/34L':(3800,60),'16L/34R':(3800,60),'15/33':(3400,45)}
class RW:
    def __init__(self,f):
        self.f=f
        self.L,self.W=run_specs[f.ref]
        self.ref=f.ref
        p0,p1=np.array(f.g.coords)[[0,-1]]
        self.mid=(p0+p1)*.5
        self.e=(p1-p0)/np.linalg.norm(p1-p0)
        if self.e[1]<0:self.e*=-1
        self.r=np.array([self.e[1],-self.e[0]])
        self.polygon=self.rect(0,0,self.W,self.L)
    def p(self,x,y):return self.mid+self.r*x+self.e*y
    def rect(self,x,y,w,h):return Polygon([self.p(x+a*w/2,y+b*h/2) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
runways=sorted((RW(f) for f in aero['runway']),key=lambda s:s.mid[0])
if __name__=='__main__':
    print('region',len(F),field.bounds,field.area,'t3',T3.area.bounds)
    print('features',[(k,len(v)) for k,v in aero.items()])
    for k in ['terminal','apron','gate','parking_position','taxiway','stopway','hangar','tower']:
        a=aero[k]
        bb=sh.total_bounds([f.g for f in a]); print(k,len(a),bb,round(sum(f.g.length for f in a),1),int(sum(f.area.area for f in a if f.area)),len([f for f in a if f.ref]))
    for t in terms:
        f=terms[t]
        print(t,f.area.area,f.area.bounds)
        print(' '.join(f'{x:.1f},{y:.1f}' for x,y in f.area.simplify(1).exterior.coords))
    for s in runways:print(s.ref,s.mid,s.e,s.L,s.W)
    print('landuse',collections.Counter(f.t.get('landuse') for f in F))
    print('water',collections.Counter(f.t.get('waterway') for f in F))
    print('natural',collections.Counter(f.t.get('natural') for f in F))
    print('taxiways',collections.Counter(f.ref for f in aero['taxiway']).most_common(50))
    for f in F:
        if f.g.intersects(box(-360,300,640,2300)) and f.area and ('building' in f.t or f.t.get('amenity')=='parking' or 'water' in f.t):
            print(f.uid,f.name,f.t.get('building'),f.t.get('building:levels'),f.t.get('height'),np.round(f.area.bounds,1))
