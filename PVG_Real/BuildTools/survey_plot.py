from site_pvg import *
from PIL import Image,ImageDraw,ImageFont
def draw_map(bb,fname,px=2000,detail=False):
    x0,y0,x1,y1=bb
    s=px/(x1-x0)
    img=Image.new('RGB',(px,int((y1-y0)*s)),(35,46,48))
    d=ImageDraw.Draw(img)
    def pt(x,y):return ((x-x0)*s,(y1-y)*s)
    def fill(g,col,outline=None):
        for p in polys(g):
            d.polygon([pt(*a) for a in p.exterior.coords],col,outline)
            for h in p.interiors:d.polygon([pt(*a) for a in h.coords],(35,46,48))
    def strip(g,col,width=1):
        for l in lines(g):d.line([pt(*a) for a in l.coords],col,max(1,round(width*s)),joint='curve')
    fill(field,'#3c5142')
    for f in F:
        if f.area and (f.t.get('natural')=='water' or 'water' in f.t):fill(f.area,'#326184')
        if f.t.get('waterway'):strip(f.g,'#326184',5)
        if f.t.get('natural')=='coastline':strip(f.g,'#8dcce1',5)
        if f.t.get('landuse')=='construction' and f.area:fill(f.area,'#776251')
    for f in aero['apron']:fill(f.area,'#9f9986','#ddbe84')
    for f in aero['taxiway']:strip(f.g,'#778082',25)
    for a in runways:fill(a.polygon,'#d0c6b0')
    for f in aero['taxiway']:strip(f.g,'#e8b96e',.8)
    for f in F:
        if f.h and f.g.geom_type=='LineString':strip(f.g,'#6f95aa' if not f.t.get('bridge') else '#bbe7fc',3 if f.h=='service' else 8)
        if f.t.get('railway'):strip(f.g,'#c96e68',1.5)
        if f.t.get('building') and f.area:fill(f.area,'#b2b3b3' if f.t.get('building')!='construction' else '#8d7861','#6e7175')
    for f in aero['terminal']:fill(f.area,'#fbf4e6','#bdaca3')
    for f in aero['parking_position']:
        if f.g.geom_type=='LineString':
            strip(f.g,'#8a5325',.5)
            if detail:
                x,y=pt(*f.g.coords[-1]); d.ellipse((x-2,y-2,x+2,y+2),'#ffd357')
                if f.ref:d.text((x+2,y),f.ref,'#f8e9c1')
        else:
            x,y=pt(*f.c);d.ellipse((x-2,y-2,x+2,y+2),'#d8ff55')
    for f in aero['gate']+aero['tower']:
        x,y=pt(*f.c); d.ellipse((x-3,y-3,x+3,y+3),'#e0795c')
        if detail:d.text((x,y),f.ref,'#811c12')
    if detail:
        for x in range(ceil(x0/100)*100,int(x1),100):
            d.text(pt(x,y1),str(x),'white')
        for y in range(ceil(y0/100)*100,int(y1),100):
            d.text(pt(x0,y),str(y),'white')
    img.save(QA/fname)
if __name__=='__main__':
    draw_map((-3650,-6500,4950,5100),'overview.png',1670)
    draw_map((-670,390,980,2230),'main.png',1630,True)
    draw_map((-660,-1100,930,170),'sat.png',1620,True)
    draw_map((-6450,-6750,5950,5910),'land.png',1250)
