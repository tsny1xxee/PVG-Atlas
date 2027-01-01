"""Continuous land cover derived from OSM land parcels, mapped waterways and satellite colour.
The photo underlay remains on distant terrain. Surface offsets in this flat scene are draw order."""
from airfield import *
from shapely import STRtree
import scipy.ndimage as nd
from PIL import Image
from shapely.geometry.polygon import orient
def data(k):
    return sh.from_wkb((QA/(k+'.wkb')).read_bytes())
def surrounds(s):
    land=data('land');sea_wall=data('seawall')
    water=data('water')
    paved=data('paved')
    buildings=data('building_footprint')
    rng=random.Random(1707)
    # Avoid clipped rectangular ends on the sea wall at the limit of the model.
    shore=sea_wall.intersection(domain.buffer(400))
    rock=s.mesh('Terrain/EstuarySteps','Stone',6500)
    wateredge=s.mesh('Terrain/Shoreline','Water',0,False)
    for l in lines(shore):
        rock.polyline(l.coords,.17,6.9,mat('aaa49a',.89))
        rock.polyline(l.coords,.318,.84,mat('d1cab3'),-3.07)
        rock.polyline(l.coords,.32,.87,mat('c4bba9'),3.07)
        rock.polyline(l.coords,.063,24.,mat('787777'))
        wateredge.polyline(l.coords,-1.67,72.,mat('807b66',.35,.06))
    for i,p in enumerate(polys(water)):
        if p.area<2200:continue
        for side in [p.exterior,*p.interiors]:
            if side.length<110:continue
            # Sampled inland edges include the two retention basins outside the building.
            rock.polyline(side.coords,-.066,1.69,mat('a9a696'))
    # The modelled district is shaped by parcels, not a square cut in the far raster.
    work=land.intersection(domain)
    road_graph=json.loads((QA/'road_graph.json').read_text('utf8'))
    soft=s.mesh('Terrain/Verges','Grass',5500,False)
    hard=s.mesh('Terrain/ShoulderEdge','Stone',5500,False)
    axes=[];width=[];rings=[]
    for rec in road_graph:
        f=index[rec['id']]
        a=np.array(rec['xyh']);z=float(np.median(a[:,2]))
        if z<-.2:continue
        l=LineString(a[:,:2]);w=rec['w']
        if z<2.5:
            axes.append(l);width.append(w*.5)
        if f.h not in ['track','path','footway','cycleway','steps','pedestrian'] and z<.41:
            if not f.t.get('bridge'):
                hard.polyline(a[:,:2],-.053+rng.uniform(0,.012),w+1.53,mat('969483'))
                soft.polyline(a[:,:2],-.119+rng.uniform(0,.006),w+5.2,mat('677645',.92))
        if z>3 and f.h in ['primary','trunk','motorway','primary_link','trunk_link']:
            soft.polyline(a[:,:2],-.129+rng.uniform(0,.004),w+8.,mat('657743',.89))
    save_poly('road_margin',union(sh.buffer(axes,np.array(width)+1.8,quad_segs=2)))
    # Dated parcel classes are preferred to inference. Man-made sites receive
    # separate borders, loading surfaces and parking-edge strips.
    uses=defaultdict(list)
    for f in F:
        t=f.t
        if not f.area:continue
        group=None
        if t.get('landuse') in ('residential','industrial','commercial','retail','railway','farmyard'):
            group='Industry' if t.get('landuse') in ('industrial','commercial','farmyard','retail') else 'Urban'
        elif t.get('landuse') in ('forest','grass','orchard','meadow') or t.get('leisure') in ('park','golf_course','garden','pitch') or t.get('natural') in ('wood','heath','wetland'):
            group='Green'
        elif t.get('landuse') in ('construction','brownfield','landfill'):group='Soil'
        elif t.get('landuse') in ('farmland','greenhouse_horticulture'):group='Crop'
        if group:uses[group].append(f.area)
    recipes=[('Urban','Stone',-.154,'838477'),('Industry','Slabs',-.151,'a0998b'),('Green','Grass',-.143,'546d43'),('Soil','Mosaic',-.147,'968562'),('Crop','Mosaic',-.150,'788048')]
    for i,(k,shading,z,c) in enumerate(recipes):
        g=mclean(union(uses[k]).intersection(work),.32)
        area_breakup(s.mesh('Terrain/Parcels_'+k,shading,0,False),g,z,mat(c,.9),196,i*20+3,.096)
    # Hardstand and sidewalk masks around recorded industrial and residential exteriors.
    blocks=[f.area for f in F if f.area and f.t.get('building') and not f.a and f.area.area>170 and not f.area.intersects(box(-340,391,640,2180))]
    pad=union(sh.buffer(blocks,[min(15.,1.75+sqrt(g.area)*.107) for g in blocks],quad_segs=3,join_style=2))
    pad=mclean(pad.intersection(work).difference(water),.33)
    area_breakup(s.mesh('Terrain/ServiceCourts','Stone',0,False),pad,-.1171,mat('999991',.85),205,391,.082)
    # Exposed soil and vegetation directly adjoining the airport. Fill holes between OSM parcels
    # by sampling 10 m colour composites; classes are not interpreted as surveyed polygons.
    optical=s.mesh('Terrain/RuralPlots','Mosaic',0,False)
    soil=s.mesh('Terrain/ApronFringe','Mosaic',0,False)
    occupied=union([field,box(-826,-1292,1025,2456),paved,water,*(a for p in uses.values() for a in p)])
    region=work.intersection(Polygon([(-5090,4360),(-3920,5460),(-2240,5645),(1830,5615),(4630,1024),
                     (5770,-1830),(5330,-4110),(3540,-5760),(650,-5190),(-2880,-4430),(-4070,-2830),(-4860,1970)]))
    agri=mclean(region.difference(occupied),.5)
    sh.prepare(agri)
    pic=np.asarray(Image.open(QA/'Coast_10m.png')).astype(np.float32)/255.
    # Surface colours use neighbourhood means. No roofing is inferred from small white blobs.
    grid=nd.gaussian_filter(pic,sigma=(2.6,2.6,0))
    for x in np.arange(-5100,5780,92):
        y=-5850+rng.uniform(-25,25)
        while y<5650:
            h=rng.choice([43,68,103,112,74,158,98])
            yc=y+h*.5;xc=x+46
            b=box(x,y,x+92,y+h)
            y+=h
            if not agri.intersects(b):continue
            clip=agri.intersection(b)
            if clip.area<5:continue
            r,g,blue=grid[int((6100-yc)*.1),int((6100+xc)*.1)]
            bright=(r+g+blue)/3.
            f=rng.uniform(.955,1.051)*min(1.28,.83+.54*bright)
            if g>r*.955 and blue<g*.903 and bright<.405:
                color=mat('61713c' if g>r else '74804a',.94)
                optical.face(clip,-.174,tint(color,f))
            elif bright>.63:
                soil.face(clip,-.174,tint(mat('b3a991',.9),f))
            elif r>g*1.085:
                soil.face(clip,-.174,tint(mat('958061',.91),f))
            else:
                optical.face(clip,-.174,tint(mat('858053',.89),f))
    # Site yards with no OSM landuse tag have their perimeter and equipment modelled
    # from orthogonal features, with small concrete slabs under the buildings.
    depots=s.mesh('Districts/Plant','Finish',3600)
    trim=s.mesh('Districts/PlantDetails','Finish',1600)
    barrel=mat('e0e3db',.33,.32)
    overlay=mat('909a9e',.34,.53)
    tanks=[]
    for f in F:
        if f.t.get('man_made')!='storage_tank' or not f.area:continue
        x,y=f.c;r=sqrt(f.area.area/pi)
        height=tagnum(f.t.get('height'),min(18.,max(6.,r*.86)))
        tanks.append(dict(uid=f.uid,height=height))
        depots.pole(x,y,-.2,.52,r+1.4,'aba89a',32)
        depots.pole(x,y,.21,height,r,barrel,32)
        depots.pole(x,y,height+.21,.71,r,mat('c1c6c7',.36,.32),32,.9)
        for z in np.linspace(2.,height,5):
            depots.pole(x,y,z,.091,r+.073,overlay,32,caps=False)
        for j in range(24):
            a=j*pi/12;b=(j+1)*pi/12
            p,q=(x+r*.987*cos(a),y+r*.987*sin(a)),(x+r*.987*cos(b),y+r*.987*sin(b))
            trim.pole(*p,height+.2,1.1,.047,overlay,4,caps=False)
            trim.beam(join(p,height+1.28),join(q,height+1.28),.064,.081,overlay)
    s.info.update(land_cover_m2=round(agri.area),storage_tanks=tanks,classified_parcels={k:len(v) for k,v in uses.items()})
    print('Supplemental terrain',s.info['classified_parcels'],round(agri.area),flush=True)

def tree_trim(s):
    """Remove stray stems inside street, transit and pedestrian geometry."""
    roads=data('road_margin')
    roofs=data('building_footprint')
    water=data('water')
    tracks=union([f.g.buffer(3.4) for f in F if f.t.get('railway') and f.g.geom_type=='LineString'])
    other=union([roofs.buffer(1.3),water,roads,tracks])
    sh.prepare(other)
    before=0;after=0
    for k in list(s.places):
        if not k.startswith('Trees'):continue
        before+=len(s.places[k])
        s.places[k]=[q for q in s.places[k] if not sh.contains_xy(other,*q[:2])]
        after+=len(s.places[k])
    s.info['tree_count']=after
    print('Tree locations',before,'->',after,flush=True)
