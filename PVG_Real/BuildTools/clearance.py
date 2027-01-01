"""Recheck the serialized fleet in plan, independent of the placement solver.
Only a model consistency test, not a regulatory or operational certification.
"""
from audit import *
from shapely import affinity

def planform(name):
    folder=QA/'Projected'
    folder.mkdir(exist_ok=True)
    path=folder/(name.split('/')[-1]+'-'+man[name]['sha256'][:20]+'.wkb')
    if path.exists():return sh.from_wkb(path.read_bytes())
    print('trace',name,flush=True)
    tri=tris2(name)
    # Merge overlapping triangles across wings, add half a millimetre to close numerical pinholes.
    result=sh.union_all(tri).buffer(.0005,quad_segs=1).simplify(.0004)
    assert result.is_valid and not result.is_empty
    path.write_bytes(sh.to_wkb(result))
    return result
def apply(g,transform):
    x,y,z,angle,sx,sy,sz=transform
    a=radians(angle)
    return affinity.affine_transform(g,[cos(a)*sx,sin(a)*sy,-sin(a)*sx,cos(a)*sy,x,y])
def overlaps(items):
    pairs=STRtree(items).query(items,predicate='intersects')
    return [(int(i),int(j)) for i,j in pairs.T if i<j]
def footprint(name):
    return sh.from_wkb((QA/(name+'.wkb')).read_bytes())
def main():
    bays=meta('Flightline')['bays']
    arms=meta('Boarding')['arms']
    rows=[b for b in bays if b['occupied']]
    placed={(b['aircraft'],*b['at']):b for b in rows}
    assert len(rows)==len(placed)
    planes=[];wheels=[];tags=[];others=[];ids=[]
    for name,d in man.items():
        if not name.startswith(('Fleet/','ApronEquipment/')):continue
        key=name.split('/')[1]
        shape=planform(name)
        if key.startswith('AC_'):
            points=data(name)[0]
            tyres=sh.multipoints(points[points[:,2]<.025,:2])
            assert len(tyres.geoms)>=6
            for tr in d['placements']:
                tag=placed.pop((key,*tr[:3]))
                assert abs(tr[3]-tag['heading'])<.00001 and tr[4:]==[1.,1.,1.]
                planes.append(apply(shape,tr));wheels.append(apply(tyres,tr));tags.append(tag)
        else:
            for j,tr in enumerate(d['placements']):
                others.append(apply(shape,tr));ids.append(key+'-'+str(j+1))
    assert not placed
    taxi=footprint('taxilane')
    pavement=footprint('paved')
    buildings=sh.union_all([footprint('building_footprint'),T3.area,*[t.area for t in terms.values()]])
    dist=np.full((len(planes),len(planes)),np.inf)
    i,j=STRtree(planes).query(planes,predicate='dwithin',distance=500.)
    k=i<j;i,j=i[k],j[k]
    dist[i,j]=dist[j,i]=sh.distance(np.take(planes,i),np.take(planes,j))
    pi,pj=np.unravel_index(np.argmin(dist),dist.shape)
    bridge=[b for b in bays if b['contact']]
    fixed=[];sleeves=[];owner=[]
    for b in bridge:
        fixed.append(LineString([b['anchor'],b['pivot']]).buffer(2.78))
        for a in arms[b['ref']]:
            sleeves.append(LineString([a['base'],a['tip']]).buffer(2.05))
            owner.append(b['ref'])
    fix=sh.union_all(fixed)
    equipment=STRtree(others);armtree=STRtree(sleeves)
    checks=[]
    for g in [pavement,taxi,buildings,fix]:sh.prepare(g)
    for i,(f,t,b) in enumerate(zip(planes,wheels,tags)):
        adj=dist[i].argmin()
        contact=armtree.query(f,predicate='intersects')
        nonassigned=[owner[j] for j in contact if owner[j]!=b['ref']]
        item_hits=equipment.query(f,predicate='intersects')
        checks.append(dict(stand=b['ref'],site=b['site'],aircraft=b['aircraft'],contact=b['contact'],
          nearest=tags[adj]['ref'] if np.isfinite(dist[i,adj]) else '',gap_m=round(float(dist[i,adj]),4) if np.isfinite(dist[i,adj]) else '',
          off_pavement_m2=round(f.difference(pavement).area,4) if not pavement.covers(f) else 0.,
          tyre_points=len(t.geoms),tyre_group_on_pavement=pavement.covers(t),
          taxiway_overlap=taxi.intersects(f),building_overlap=buildings.intersects(f),fixed_overlap=fix.intersects(f),
          adjacent_sleeves=' '.join(nonassigned),equipment_overlap=' '.join(ids[j] for j in item_hits)))
    csvtable('clearance_check',checks)
    report=dict(digest=fingerprint(man),aircraft=len(planes),feet=sum(x['tyre_points'] for x in checks),aircraft_pairs=len(overlaps(planes)),
        min_model_gap_m=round(float(dist[pi,pj]),4),closest_stands=[tags[pi]['ref'],tags[pj]['ref']],
        ground_equipment=len(others),ground_projected_pairs=[[ids[i],ids[j]] for i,j in overlaps(others)],
        approach_bridges=len(fixed),telescoping_arms=len(sleeves),wheels_off_pavement=[x['stand'] for x in checks if not x['tyre_group_on_pavement']],
        overhangs={x['stand']:x['off_pavement_m2'] for x in checks if x['off_pavement_m2']>0})
    for issue in ['taxiway_overlap','building_overlap','fixed_overlap','adjacent_sleeves','equipment_overlap']:
        report[issue]={x['stand']:x[issue] for x in checks if x[issue]}
    print(json.dumps(report,ensure_ascii=False)[:3600],flush=True)
    (QA/'clearance.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    if any(report[k] for k in ('aircraft_pairs','wheels_off_pavement','taxiway_overlap','building_overlap','fixed_overlap','adjacent_sleeves','equipment_overlap')):
        raise RuntimeError('Review overlaps in clearance_check.csv')
if __name__=='__main__':main()
