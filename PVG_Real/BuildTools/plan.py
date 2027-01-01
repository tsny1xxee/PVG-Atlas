"""Render the in-app plan from scene source coordinates. No online map provider is contacted."""
from geometry import *
from PIL import Image,ImageDraw,ImageFont
SPAN=14000
SIDE=8192
def pt(x,y):return (round((x+7000.)/SPAN*SIDE),round((6600.-y)/SPAN*SIDE))
def pen(stroke):return max(1,round(stroke*SIDE/SPAN))
def geodata(k):return sh.from_wkb((QA/(k+'.wkb')).read_bytes())
def make():
    image=Image.new('RGB',(SIDE,SIDE),'#0a202e')
    d=ImageDraw.Draw(image)
    def polygon(geom,col,hole='#152f36',outline=None):
        for p in polys(geom):
            d.polygon([pt(*t[:2]) for t in p.exterior.coords],col,outline=outline)
            for r in p.interiors:d.polygon([pt(*t[:2]) for t in r.coords],hole)
    def path(seq,col,width):
        d.line([pt(*t[:2]) for t in seq],col,width=pen(width),joint='curve')
    def rect(x0,y0,x1,y1,colour):d.rectangle((pt(x0,y1),pt(x1,y0)),fill=colour)
    coast=geodata('land').intersection(box(-7000,-7400,7000,6600))
    polygon(coast,'#172d36')
    polygon(field,'#1f3f44','#172d36')
    for f in F:
        if f.area is None:continue
        use=f.t.get('landuse','')
        if use in ['grass','forest'] or f.t.get('leisure') in ('park','golf_course'):polygon(f.area,'#1c3a3b')
        elif use in ['industrial','commercial','residential']:polygon(f.area,'#1d333e')
    for p in polys(geodata('water')):
        polygon(p,'#0b2332')
    polygon(geodata('building_footprint'),'#2b4351')
    polygon(geodata('hardstand'),'#465b66')
    lane=Image.new('L',image.size,0);mask=ImageDraw.Draw(lane)
    for a in sorted(polys(geodata('taxilane')),key=lambda a:-a.area):
        mask.polygon([pt(*xy) for xy in a.exterior.coords],255)
        for ring in a.interiors:mask.polygon([pt(*xy) for xy in ring.coords],0)
    image.paste('#577480',(0,0,SIDE,SIDE),lane)
    r=json.loads((QA/'road_graph.json').read_text('utf8'))
    for i in sorted(r,key=lambda k:k['xyh'][0][-1]):
        t=index[i['id']].h
        if t in ['footway','path','cycleway','platform','steps']:continue
        h=i['xyh'][0][-1]
        simple=t in ['service','residential','track']
        main=t in ['motorway','primary','trunk','motorway_link','primary_link','trunk_link']
        col='#ae8460' if main else '#485c66' if not simple else '#344b54'
        path(i['xyh'],col,max(3.,i['w']*1.24))
    for f in F:
        if f.t.get('railway') in ['monorail','subway','rail']:
            for l in lines(f.g):path(l.coords,'#659bab',5.)
    from supplement import EXTENSION
    path(EXTENSION.coords,'#89a69d',3.6)
    for f in aero['taxiway']:path(f.g.coords,'#89a69d',3.6)
    for f in aero['parking_position']:
        if f.g.geom_type=='LineString':path(f.g.coords,'#899e98',1.83)
    for f in runways:
        polygon(f.rect(0,0,f.W+26,f.L+9),'#102634')
        polygon(f.polygon,'#e0ede8')
        for s in [-1,1]:
            polygon(f.rect(0,s*(f.L/2-25),f.W-9,26),'#69c7b3')
    polygon(terms['S1'].area,'#55d9c0')
    polygon(terms['S2'].area,'#55d9c0')
    for t in ('T1','T2'):polygon(terms[t].area,'#6ae1cf')
    polygon(T3.area,'#a68452')
    for i in ['a6915861','w469352247','w230069192','w469352132','w958378356']:
        if i in index:polygon(index[i].area,'#618393')
    for b in json.loads((OUT/'Flightline.json').read_text('utf8'))['metadata']['bays']:
        if b['contact']:path([b['anchor'],b['pivot']],'#7cdbc7',6.4)
    for x in range(-7000,7001,1000):
        for y in range(-8000,7001,1000):
            path([(x-26,y),(x+26,y)],'#567a7f',3.2)
            path([(x,y-26),(x,y+26)],'#567a7f',3.2)
    texture=image.resize((4096,4096),Image.Resampling.LANCZOS)
    texture.save(OUT/'PVG_Plan.png')
    print('Generated orthographic plan, extent 14 km')
if __name__=='__main__':make()
