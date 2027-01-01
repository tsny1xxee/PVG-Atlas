"""Spatial audit of serialized PVGM geometry. No access to source mesh builders.
All tests measure internal registration and data coverage only. They are not field measurements."""
from site_pvg import *
from validation import *
from shapely.strtree import STRtree
import csv,struct,sys,time
def read(p):return json.loads(p.read_text('utf8'))
def meta(k):return read(OUT/(k+'.json'))['metadata']
man=manifest()
def csvtable(fn,rows):
    with (QA/(fn+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def data(name,check=True):
    d=man[name]
    path=OUT/'Geometry'/(name+'.pvg')
    blob=path.read_bytes()
    assert hashlib.sha256(blob).hexdigest()==d['sha256']
    sig,nv,nt=struct.unpack_from('<4sII',blob)
    assert sig==b'PVGM' and nv==d['vertices'] and nt==d['triangles']
    arr=np.frombuffer(blob,offset=12,dtype='<f4',count=nv*14).reshape(nv,14)
    ij=np.frombuffer(blob,offset=12+nv*56,dtype='<u4').reshape(-1,3)
    assert len(ij)==nt and ij.max()<nv and np.isfinite(arr).all(),name
    p=arr[:,:3].astype(np.float64)+d['at']
    return p,ij
def tris2(name):
    a,b=data(name)
    t=sh.polygons(a[b,:2])
    return t[sh.area(t)>1.e-9]
def cover(geo,names,step):
    tri=np.concatenate([tris2(k) for k in names])
    tree=STRtree(tri)
    samples=[];counters=[]
    for i,g in enumerate(geo):
        d=sh.segmentize(g,step)
        c=sh.get_coordinates(d)
        mids=(c[1:]+c[:-1])*.5 if len(c)<4 else []
        if len(mids):c=np.vstack([c,mids])
        samples.append(c);counters.extend([i]*len(c))
    xy=np.concatenate(samples)
    pts=sh.points(xy)
    hits=np.zeros(len(xy),bool)
    for j in range(0,len(xy),100000):
        ii,_=tree.query(pts[j:j+100000],predicate='intersects')
        hits[j+ii]=True
    near_dist=np.zeros(len(xy))
    if not hits.all():
        jj=tree.nearest(pts[~hits])
        near_dist[~hits]=sh.distance(pts[~hits],tri[jj])
    # Only allow for float32 centimetre vertices at tile and road endpoints.
    misses=near_dist>.002
    sample_total=np.bincount(counters,minlength=len(geo))
    dropped=np.bincount(np.array(counters)[misses],minlength=len(geo))
    worst=np.argsort(-near_dist)[:10]
    return dict(points=int(len(xy)),within_2mm=int(len(pts)-misses.sum()),step_m=step,
        max_gap_m=float(near_dist.max()),largest_gaps=[(int(counters[j]),xy[j].tolist(),float(near_dist[j])) for j in worst if misses[j]]),sample_total,dropped
def validate_source():
    t=0;v=0;inst=0;static=0
    for name,m in man.items():
        a,b=data(name)
        t+=len(b);v+=len(a)
        if m['prefab']:inst+=len(m['placements'])
        else:static+=1
    return dict(assets=len(man),vertices=v,triangles=t,static=static,linked=inst,total=static+inst,hashes=len(man))
def strip_test(ue,bl):
    result=[];geod=pyproj.Geod(ellps='WGS84')
    plan=(ROOT/'PVGAtlas'/'Source'/'PVGAtlas'/'AtlasPlan.cpp').read_text('utf-8-sig')
    control=plan.split('PavementEnds[]={')[1].split('};')[0]
    snap=np.array([[float(x) for x in s.split(',')] for s in re.findall(r'\{([^}]+)\}',control)]).reshape(-1,2,2)
    for ir,rw in enumerate(runways):
        ref=rw.ref
        src=rw.f
        name='Runways/'+ref.replace('/','_')+'_Pavement'
        pts=np.unique(data(name)[0],axis=0)
        key,measure=runway(name,pts)
        assert key==ref
        ordered=pts[np.argsort(-pts[:,1])]
        mid=ordered[:,:2].reshape(2,2,2).mean(axis=1)
        delta=np.linalg.norm(mid-snap[ir],axis=1).max()
        assert delta<.002
        o=src.g.coords
        _,_,ell=geod.inv(*gps(*o[0]),*gps(*o[-1]))
        length,width=expected[ref]
        b=bl['runways'][ref];u=ue['runways'][ref]
        delta3=max(math.dist(a,b) for a,b in zip(sorted(b['corners_m']),sorted(u['corners_m'])))
        assert delta3<.002,(ref,delta3)
        center=mid.mean(axis=0)
        result.append(dict(runway=ref,osm=src.uid,osm_axis_m=round(ell,5),osm_width_m=tagnum(src.t.get('width')),length_m=length,width_m=width,
                blender_length_m=round(b['length_m'],6),blender_width_m=round(b['width_m'],6),
                ue_length_m=round(u['length_m'],6),ue_width_m=round(u['width_m'],6),interchange_corner_max_m=round(delta3,7),
                map_snap_delta_m=round(float(delta),7),source_centre_delta_m=round(float(np.linalg.norm(center-rw.mid)),6)))
    csvtable('runway_check',result)
    return result
def aerial():
    air=meta('Airfield')
    source={f.uid:f for f in aero['taxiway']}
    tx=air['taxiways']
    assert len(source)==len(tx) and {d['uid'] for d in tx}==set(source)
    geom=[source[d['uid']].g for d in tx]
    coverage,total,misses=cover(geom,[name for name in man if name.startswith('Taxiways/Concrete')],2.0)
    basis=collections.defaultdict(list)
    for i,r in enumerate(tx):
        assert r['mesh'] in man and abs(geom[i].length-r['metres'])<.001
        r['samples']=total[i];r['outside']=misses[i]
        basis[r['basis']].append(geom[i].length)
    headers=['uid','ref','model_ref','metres','width','basis','mesh','samples','outside','south_of_y_minus1094']
    csvtable('taxiway_check',[{k:r.get(k,'') for k in headers} for r in tx])
    aprons=[]
    src={f.uid:f for f in aero['apron']}
    assert set(src)=={a['id'] for a in air['aprons']}
    for r in air['aprons']:
        g=src[r['id']].area
        tri=tris2(r['mesh'])
        made=sh.union_all(tri)
        gap=g.difference(made)
        f=1-gap.area/g.area
        aprons.append(dict(way=r['id'],osm_area_m2=round(g.area,3),tri_area_m2=round(made.area,3),lost_m2=round(gap.area,4),
                union_fraction=round(f,7),touches_airport=r['in_airport']))
    csvtable('apron_check',aprons)
    return dict(links=len(tx),length_m=round(sum(g.length for g in geom),2),widths={k:[len(a),round(sum(a),2)] for k,a in basis.items()},
        centreline=coverage,aprons=len(aprons),main_aprons=sum(r['touches_airport'] for r in aprons),least_fraction=min(q['union_fraction'] for q in aprons),
        apron_source_union_m2=round(sh.union_all([f.area for f in src.values()]).area),supplemental={k:round(d['area_m2'],1) for k,d in air['supplement_aprons'].items()},
        parking_lines=len(air['position_lines']),parking_points=len(air['position_points']),stopways=sum(len(q['stopway_extension']) for q in air['runways']))
def roads_check():
    records=meta('Access')['links']
    graph=read(QA/'road_graph.json')
    originals={f.uid:f.g.intersection(domain) for f in F if f.h and f.g.geom_type in ['LineString','MultiLineString'] and f.h not in ['platform','proposed','bus_stop','services','elevator']}
    expected={k:v for k,v in originals.items() if v.length>=.14}
    assert set(expected)=={d['id'] for d in graph} and len(graph)==len(records)
    geom=[LineString(np.array(v['xyh'])[:,:2]) for v in graph]
    grouped=collections.defaultdict(list)
    for p,l in zip(graph,geom):grouped[p['id']].append(l)
    dist={k:float(sh.hausdorff_distance(v,sh.union_all(grouped[k]))) for k,v in expected.items()}
    coverage,t,n=cover(geom,sorted({d['mesh'] for d in records}),2.)
    for i,(l,r) in enumerate(zip(geom,records)):
        assert r['id']==graph[i]['id'] and r['mesh'] in man
        r.update(samples=int(t[i]),outside=int(n[i]),map_line_delta_m=round(dist[r['id']],6),mesh_axis_m=round(l.length,4))
    csvtable('road_check',records)
    per=collections.Counter(r['category'] for r in records)
    return dict(way_count=len(originals),generated_segments=len(geom),by_type=dict(sorted(per.items())),source_width_count=sum(a['source_width'] for a in records),
          source_length_m=round(sum(l.length for l in expected.values()),3),generated_axis_m=round(sum(l.length for l in geom),3),
          max_axis_hausdorff_m=max(dist.values()),elevated=sum(r['z']>.24 for r in records),below_grade=sum(r['z']<0 for r in records),
          centreline=coverage,traffic=meta('Access')['traffic_check'],rail_links=len(meta('Access')['rail']))
def footprint():
    res={}
    for k in ['T1','T2','S1','S2']:
        t=terms[k]
        # Measure roof projection and source polygons separately; OSM building edges do not uniformly represent eaves.
        names=[n for n in man if n.startswith(k+'/') and n.endswith('/Skin')]
        groups=[tris2(n) for n in names]
        cover=sh.union_all(np.concatenate(groups),grid_size=.002)
        res[k]=dict(osm=t.uid,building_polygon_m2=round(t.area.area,2),roof_surface_projected_m2=round(cover.area,2),
          projected_over_osm_m2=round(cover.intersection(t.area).area,2),osm_fraction_under_roofs=round(cover.intersection(t.area).area/t.area.area,4),
          shape_iou=round(cover.intersection(t.area).area/cover.union(t.area).area,4),roof_bounds_m=[round(v,2) for v in cover.bounds],
          source_bounds_m=[round(v,2) for v in t.area.bounds],roof_z_m=round(max(float(data(n)[0][:,2].max()) for n in names),3))
        if k.startswith('T'):res[k].update(meta('Terminals')[k])
    return res
def projection():
    # WGS84 corner chords and 500 metre strips at each corner plus centre.
    geod=pyproj.Geod(ellps='WGS84')
    v=[]
    for x,y in [*list(domain.exterior.coords)[:4],(0,0)]:
        for a in np.arange(0,tau,.25*pi):
            _,_,d=geod.inv(*gps(x,y),*gps(x+500*cos(a),y+500*sin(a)))
            v.append(abs(d-500))
    return dict(origin=[X0,Y0],crs=aeqd,rotation_deg=ROT,bounds_m=domain.bounds,max_projection_test_500m_m=max(v))
def main():
    ue=read(QA/'ue_reopen.json');bl=read(QA/'blender_reopen.json')
    assert ue['digest']==bl['digest']==fingerprint(man)
    report=dict(digest=fingerprint(man),projection=projection())
    for name,fn in [('source',validate_source),('runways',lambda:strip_test(ue,bl)),('airfield',aerial),('roads',roads_check),('footprints',footprint)]:
        print(name,flush=True)
        report[name]=fn()
    assert report['source']['total']==ue['placements']==bl['placements']
    assert report['source']['triangles']==bl['triangles']
    assert report['source']['assets']==ue['mesh_total']==bl['mesh_total']
    report['engine']={'editor_bound_m':ue['local_mesh_err_m'],'editor_mesh_count':ue['mesh_total'],'editor_triangles':ue['triangles'],'instances':ue['instances'],
               'blender_cameras':bl['camera_total'],'blender_translation_m':bl['translation_err_m'],'editor_lods':ue['lods']}
    report['stands']=dict(count=len(meta('Flightline')['bays']),aircraft=sum(b['occupied'] for b in meta('Flightline')['bays']),
        positions=dict(collections.Counter(b['site'] for b in meta('Flightline')['bays'])),bridge_arms=sum(len(t) for t in meta('Boarding')['arms'].values()))
    (QA/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    for key in ['airfield','roads']:
        print(key,report[key]['centreline'])
    print('Min coverage',report['airfield']['least_fraction'])
    for name,d in report['footprints'].items():print(name,d['shape_iou'],d['osm_fraction_under_roofs'])
    print('Spatial check complete')
if __name__=='__main__':main()
