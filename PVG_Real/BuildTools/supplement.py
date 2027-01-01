"""Metric corrections from published airport material and dated Sentinel ground cover.
Site model only. Inferences without a surveyed drawing remain separately identifiable."""
from geometry import *
PUBLISHED={}
def add(w,names):
    for n in names.split():
        m=re.fullmatch(r'([A-Z])(\d+)-(\d+)',n)
        if m:
            for k in range(int(m[2]),int(m[3])+1):PUBLISHED[m[1]+str(k)]=w
        else:PUBLISHED[n]=w
# Numerical width reference only: CAAC AD 2.8, Shanghai Pudong, AIRAC AMDT 01/27
# (future effective date 2027-01-20 1600 UTC vs site imagery; NOT a field survey).
for width,ids in [(23,'J M V1-6 W1 W4-7'),(25,'C D E E0 E3-8 F F1-4 G G1-6 H H1-6 P2-5 R1-6 S2 T1-6 W2 W3'),
                  (28,'C3 C4 D3 D4'),(29,'A A1-6 B C1 C2 C5 C6 D1 D2 D5 D6'),(29.5,'B3'),
                  (31.5,'B8 P1'),(33,'B5'),(33.5,'B4'),(34,'B1 B7'),(34.5,'P6'),(40,'B2'),(43.5,'J1 J2'),
                  (44,'Q1-6'),(46,'B6'),(56,'E1 E2 S1 V7 V31 V32'),(69,'V8')]:add(width,ids)
# Spatial crosswalk, reconstructed from network topology and dated AD 2 charts.
# Keep the original refs verbatim, and separate direct, inferred and partial links.
LINK={}
def link(ref,*ways):
    for wid in ways:
        k=f'w{wid}'
        assert k in index and index[k].a=='taxiway',k
        LINK[k]=ref
link('B1',89371244,325921655,325921698,326007143,326007153)
link('E0',326007233,89371270,469923698,469923715,326261785,326261764,326261759,326261778)
link('E1',479264455,326261788,469923775,326261787,469923774,862545310)
link('E2',863695740,469939069,469939072,469939070,469939068)
link('E8',1167967926,1167967929,1167967930,1167967931)
link('V3',729461591,729461590,729461565,729461562,729461563,729461564,729458386,729458388)
link('V4',729461593,729461592,729461569,729461566,729461567,729461568,729461558,729461560)
link('V5',729461589,729461588,729461581,729461578,729461579,729461580,729461570,729461572)
link('V6',729461587,729461586,729461582,729461585,729461583,729461584,729461574,729461576)
link('V7',469964500)
link('V8',729458376)
PART={'w729461595':'V3','w729461594':'V4','w729458371':'V5','w729458370':'V6'}
def alias(f):
    return LINK.get(f.uid,f.ref)
def width_for(f):
    return PUBLISHED.get(alias(f),tagnum(f.t.get('width'),23 if f.c[0]>2320 or f.c[1]<-3900 or f.ref.startswith('L') else 25))
def trace(f,w,mesh,override):
    m=alias(f)
    d=dict(uid=f.uid,ref=f.ref,model_ref=m,metres=round(f.g.length,3),width=float(w),
      basis='override' if override else 'AD2.8 crosswalk' if f.uid in LINK else 'AD2.8' if m in PUBLISHED else 'mapped' if 'width' in f.t else 'inferred',mesh=mesh)
    if f.uid in PART:
        d['south_of_y_minus1094']=PART[f.uid]
    return d
def taxi_summary(records):
    by_name={ref:[a['uid'] for a in records if a['model_ref']==ref] for ref in sorted(PUBLISHED)}
    by_basis={i:[r for r in records if r['basis']==i] for i in sorted(set(a['basis'] for a in records))}
    return dict(width_edition='AD 2.8 AIRAC AMDT 01/27, effective 2027-01-20 1600 UTC (reference only)',
        direct_ids=sorted(PUBLISHED.keys() & {a['ref'] for a in records}), spatial_correspondences=sorted(PUBLISHED.keys() - {a['ref'] for a in records}),
        by_basis={k:dict(pieces=len(a),measured_length_m=round(sum(v['metres'] for v in a),2)) for k,a in by_basis.items()},
        by_id=by_name,partitions=PART,correspondences=[a for a in records if a['uid'] in LINK],
        note='Names inferred from topology are hypotheses. V3-V6 share part of longer paths. Widths of unnamed flares and curves interpolated. No navigation use.')
# Coordinates fitted to orthorectified November imagery. The three below are not cadastral boundaries.
FILL={
 'WestCargoNorth':Polygon([(-1899,2037),(-1717,2037),(-1717,2963),(-1732,2982),(-1813,3018),(-1860,3027),(-1882,2989),(-1882,2211),(-1899,2183)]),
 'EastRemote':Polygon([(2012,-1481),(2176,-1481),(2176,-1848),(2162,-1884),(2128,-1907),(2012,-1907)]),
 'SouthwestRemote':Polygon([(-918,-2576),(-809,-2576),(-809,-2310),(-548,-2310),(-523,-2343),(-523,-2418),(-554,-2443),(-554,-2784),(-522,-2818),(-522,-2886),(-589,-2886),(-603,-2913),(-814,-2903),(-921,-2862),(-921,-2843),(-918,-2838)])
}
EXTENSION=LineString([(-1748,2147),(-1748,2959)])
# Overlay of main dark pavement stretches inferred by clipping the published material categories to the centreline network.
def asphalt():
    stretches=[]
    for f in aero['taxiway']:
        if f.ref in ('P2','P3','P4','P5','P6'):clip=box(-1270,-3000,-802,3300)
        elif f.ref=='P1':clip=box(-1270,-3000,-1001,3300)
        elif f.ref in ('R1','R2','R5','R6'):clip=box(1261,-3000,1490,3200)
        elif f.ref in ('R3','R4'):clip=box(1061,-3000,1800,3200)
        elif f.ref=='S2':clip=box(2490,-5620,3560,-1280)
        elif f.ref=='G':clip=sh.union_all([box(1350,-2300,1600,-1660),box(1350,1450,1600,1950)])
        else:continue
        gg=f.g.intersection(clip)
        if not gg.is_empty:stretches.append(gg.buffer(width_for(f)*.5,cap_style='flat'))
    return sh.union_all(stretches)
if __name__=='__main__':
    matched=[f for f in aero['taxiway'] if f.ref in PUBLISHED]
    print('Widths',len(matched),len(set(i.ref for i in matched)),round(sum(i.g.length for i in matched)),'m',sorted(set(PUBLISHED)-{i.ref for i in matched}))
