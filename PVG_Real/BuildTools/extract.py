"""Extract an ODbL working set from the Shanghai OSM extract, without online tiles."""
from pathlib import Path
import collections, json, os, hashlib
import osmium as osm
import pyproj
from shapely.geometry import shape, box, mapping
from shapely import wkb, transform, make_valid
from shapely.ops import transform as project
import numpy as np
from math import degrees,atan2

base=Path(__file__).resolve().parents[1]
os.chdir(base)
src=base/'Data'/'shanghai-20261225.osm.pbf'
if src.stat().st_size<20000000: raise RuntimeError('Incomplete input')
local='+proj=aeqd +lat_0=31.14 +lon_0=121.805 +datum=WGS84 +units=m +no_defs'
proj=pyproj.Transformer.from_crs('EPSG:4326',local,always_xy=True)
keys='aeroway area:aeroway disused:aeroway construction:aeroway building building:part highway area:highway tunnel bridge landuse natural water waterway leisure railway man_made amenity barrier public_transport tourism junction industrial'.split()
def main():
    source=osm.FileProcessor(str(src)).with_locations().with_areas().with_filter(osm.filter.KeyFilter(*keys))
    print('data time',source.header.get('osmosis_replication_timestamp'),flush=True)
    region=box(121.706,31.052,121.926,31.219)
    centre=region.buffer(.003).bounds
    out=[]; buf=osm.geom.WKBFactory()
    for f in source:
        t=f.type_str()
        if t=='n':
            if not any(k in f.tags for k in ('aeroway','man_made','railway','public_transport','natural','building')):continue
            if not centre[0]<f.lon<centre[2] or not centre[1]<f.lat<centre[3]:continue
            g=wkb.loads(buf.create_point(f),hex=True)
        elif t=='w':
            if len(f.nodes)<2:continue
            a=f.nodes[0].location
            if not a.valid():continue
            if (not 121.65<a.lon<122 or not 31.00<a.lat<31.28) and len(f.nodes)<15:continue
            try:g=wkb.loads(buf.create_linestring(f),hex=True)
            except (RuntimeError,osm.InvalidLocationError):continue
        elif t=='a':
            if f.from_way():continue
            try:g=wkb.loads(buf.create_multipolygon(f),hex=True)
            except (RuntimeError,osm.InvalidLocationError):continue
        else:continue
        if not g.intersects(region):continue
        if not g.is_valid:g=make_valid(g)
        if t=='a' and g.area>0.2:continue
        if g.length>.5:g=g.intersection(region)
        tags={k:v for k,v in f.tags if k not in ['created_by','source','note'] and not (':' in k and k.split(':')[0] in ['name','official_name','alt_name'] and k not in ['name:en','name:zh'])}
        out.append(dict(type='Feature',id=t+str(f.orig_id() if t=='a' else f.id),properties=tags,geometry=mapping(g)))
    print('all',len(out))
    print('features',collections.Counter(tag for o in out for tag in keys if tag in o['properties']))
    print('aero',collections.Counter(o['properties']['aeroway'] for o in out if 'aeroway' in o['properties']))
    for o in out:
        t=o['properties']
        if t.get('aeroway','') in ('runway','terminal','aerodrome') or 'construction:aeroway' in t or (t.get('building','') in ('terminal','transportation') and 'name' in t):
            g=project(proj.transform,shape(o['geometry']))
            print(o['id'],t.get('aeroway'),t.get('ref'),t.get('width'),t.get('name',''),np.round(g.bounds,1),round(g.length,1),end=' ')
            if g.geom_type=='LineString' and not g.is_ring:
                d=np.array(g.coords[0])-np.array(g.coords[-1])
                print(round(degrees(atan2(-d[0],d[1]))%180,5),np.round(g.coords[0],1),np.round(g.coords[-1],1))
            else:print()
    data=dict(type='FeatureCollection',attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright, ODbL v1.0',source='https://download.openstreetmap.fr/extracts/asia/china/shanghai-latest.osm.pbf',sha256=hashlib.sha256(src.read_bytes()).hexdigest(),timestamp=source.header.get('osmosis_replication_timestamp'),features=out)
    (base/'Data'/'PVG.geojson').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
if __name__=='__main__':main()

