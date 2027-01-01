"""Public passenger transfer halls and escalator flights for the two satellite shuttles.
All stations, cars and passages share the same metric frame as the terminal floors.
The layout is a walk-through interpretation, not a survey of the real works.
"""
from inside.core import *
from inside.board import INK,YEL
from inside.counters import hanging,mounted
from inside.mobility import escalator,glassrail
from inside.people import guest,row,potted
from inside.structure import outside,civic

# Rising from B1 towards the domestic concourse (+Y), international concourse (-Y).
# Values are the centre of the lower comb, not spawn/teleport coordinates.
LOW=-8.173
SHAFTS={
    'T1':(('T13',-273.4,1479.),('T13',-273.4,1336.)),
    'T2':(('Mid',542.2,1471.),('T23',542.,1345.)),
    'S1':(('S12',-260.713,-396.),('S13',-265.213,-501.)),
    'S2':(('S22',541.413,-396.),('S23',545.913,-501.))}
COLOUR={'1':mat('1268a1',.318,.215),'2':mat('b27b28',.36,.274)}
GLOW={'1':mat('66d7ff',.36,0,2.37),'2':mat('ffcc6a',.37,0,2.13)}
T=mat('d9d7ca',.381,.157)
ALU=mat('989e9f',.234,.642)
GATE=mat('264151',.27,.292)
RECORD=[]
MARKS=[]
def mark(d,key,name,p,yaw,cat='transfer',pitch=0.):
    MARKS.append((d,key,name,*p,yaw,cat,pitch))
def finish():
    # Keep all legacy P numbers and camera slots stable.
    for d,*args in MARKS:d.mark(*args)
    file_json(BUILD/'Metro.json',dict(shafts=RECORD,publicLocations=[a[1] for a in MARKS]),True)
def other(city):return ('S' if city[0]=='T' else 'T')+city[1]
def station_shell(d):
    city=d.city;x,y=d.center
    mask=d.slabs
    for j,(upper,xx,yy) in enumerate(SHAFTS[city]):
        s=1-2*j
        # End concourses share the island slab. End walls are open to the platform.
        room=bounds(x,(y+48*s+yy+4.8*s)*.5,20.9,abs(yy-y)-48.+4.8)
        mask=mask.union(room)
        d.zone(room,('国内' if j==0 else '国际及地区')+' · 捷运站厅')
    d.slabs=mask
    d.area=mask.buffer(-.109,join_style=2)
    # Mouths of the two track tubes face south at the terminals, north at the satellites.
    q=y+(-48.436 if city[0]=='T' else 48.436)
    cut=merged([bounds(x+13.506*i,q,3.934,1.23) for i in (-1,1)])
    outside(d,mask,4.744,GRAPH,skip=cut)
    # The platform's passenger part ends at the edge of the two open train doors.
    for i in (-1,1):
        d.block(bounds(x+i*13.411,q,3.987,.614),'platform end',True)
def casing(d,f,v0,v1,z0,z1,col,trim=True,w=4.708):
    if v1<=v0:return
    m=d.use('m','Shaft')
    h=z1-z0
    if h<.1:return
    for side in (-1,1):
        f.box(m,side*w*.5,(v0+v1)*.5,(z0+z1)*.5,.17,v1-v0,h,col)
    for v in (v0,v1):
        f.box(m,0,v,(z0+z1)*.5,w+.139,.189,h,col)
    if trim:
        for z in [z0+.118,z0+min(h-.2,2.73)]:
            for side in (-1,1):f.box(m,side*w*.5,(v0+v1)*.5,z,.209,v1-v0,.124,ALU)
            for v in (v0,v1):f.box(m,0,v,z,w+.182,.22,.122,ALU)
def shaft(d,j):
    city=d.city
    upper,x,y=SHAFTS[city][j]
    hi=FLOORS[upper]
    s=1-2*j
    f=d.frame(x,y,0 if s==1 else 180)
    rise=hi.z-d.z;run=round(rise*1.74,1);reach=run+3.
    slope=rise/run
    def line(v):return np.clip((v-1.5)*slope,0.,rise)
    def at(z):return z/slope+1.5
    m=d.use('m','Shaft')
    light=d.use('lamp','Shaft')
    tint=COLOUR[city[1]];glow=GLOW[city[1]]
    name='国际及地区' if j else '国内'
    en='International' if j else 'Domestic'
    level='2F' if upper=='Mid' or upper.endswith('2') else '3F'
    zone=('G' if j else 'H')+' 区' if city.startswith('S') else city
    dest=other(city)
    suffix=('I' if j else 'D')
    entry='APM'+city+('I' if j else '')
    cap=at(rise-4.173)
    # Ride starts and ends on the real comb plates. Each direction has its own lane.
    escalator(d,hi,x,y,f.a,level+'  '+zone+' · '+name+'候机','B1  捷运 · '+dest,
        zone+'   '+en,'Shuttle to '+dest,run=run,rails=False,hanging_sign=False,metro=suffix)
    hi.cut(f.shape(0,(cap+reach-.18)*.5,4.626,reach-.18-cap))
    for u in [-2.37,2.37]:glassrail(hi,f.xy(u,cap),f.xy(u,reach-.065),1.165)
    glassrail(hi,f.xy(-2.37,cap),f.xy(2.37,cap),1.165)
    # Guard intermediate ceilings and floors with a solid shaft surround.
    mid=[]
    for k,deck in FLOORS.items():
        if deck.z<=d.z or deck.z>=hi.z:continue
        z0=deck.z-d.z;z1=min(rise-.299,z0+deck.clear+.48)
        start=max(.65,at(z0-4.44))
        end=min(reach,at(z1+1.17))
        hole=f.shape(0,(start+end)*.5,4.773,end-start)
        if not deck.slabs.intersects(hole):continue
        deck.cut(hole)
        deck.block(hole.buffer(.16,join_style=2),'捷运扶梯围护',True)
        # At the T2 mezzanine the wall surrounds of the 2F and MF shafts overlap
        # in elevation. Stop the lower wall below the next slab, including its trim.
        top=z1
        for above in FLOORS.values():
            if deck.z<above.z<d.z+top+.16 and above.slabs.intersects(hole):
                top=above.z-d.z-.16
        casing(d,f,start,end,z0-.377,top,IVORY,w=4.78)
        mid.append(k)
    # Enclosed incline, ribbed side panels, glazed balustrades and a continuous light cove.
    base=1.5
    for side in [-1,1]:
        u=2.317*side
        for a,b in [(0.,base),(base,cap),(cap,reach-1.5),(reach-1.5,reach)]:
            za=float(line(a));zb=float(line(b))
            up0=min(rise,za+4.2);up1=min(rise,zb+4.2)
            for n,tone in [(u,T),(u+side*.108,IVORY)]:
                m.quad(f.pt(n,a,za-.72),f.pt(n,b,zb-.72),f.pt(n,b,up1+.04),f.pt(n,a,up0+.04),tone)
            for off,w,h,col in [(.447,.059,.135,ALU),(.727,.067,.089,tint)]:
                stop=min(b,at(rise-off-.02))
                if stop>a:f.line(m,(u-side*.01,a,za+off),(u-side*.01,stop,float(line(stop))+off),w,h,col)
            if a<cap:
                f.line(m,(u-side*.015,a,za+2.799),(u-side*.015,b,zb+2.799),.09,.46,tint)
                f.line(light,(u-side*.062,a,za+2.621),(u-side*.062,b,zb+2.621),.03,.041,glow)
        for v in np.arange(1.72,reach-1.53,1.619):
            z=float(line(v));h=min(4.204,rise-z)
            f.box(m,u-side*.018,v,z+h*.5,.05,.029,h,ALU)
    for a,b in [(0.,base),(base,cap)]:
        za=float(line(a))+4.181;zb=float(line(b))+4.181
        f.line(m,(0,a,za+.062),(0,b,zb+.062),4.754,.19,IVORY)
        for u in [-1.956,0.,1.956]:
            f.line(m,(u,a,za-.058),(u,b,zb-.058),.291,.143,ALU)
            f.line(light,(u,a,za-.144),(u,b,zb-.144),.131,.038,COOL if u else glow)
    for i,v in enumerate(np.arange(2.13,cap-.26,2.661)):
        z=float(line(v))
        f.box(m,0,v,z+3.974,4.557,.094,.218,MIST)
        if i%2==0:
            for side in [-1,1]:
                q=f.shift(side*2.214,v,z,side*-90)
                q.box(m,0,0,1.807,2.17,.123,.756,GATE)
                if (i//2)%2:
                    q.sign(d,0,-.075,1.812,2.065,.694,city+' — '+dest,'SHUTTLE',ico='train',px=124)
                else:
                    q.sign(d,0,-.075,1.812,2.065,.694,level+'    '+zone,'GATES',ico='air',px=120)
    # Seal the vertical edge of the opening and the lower soffit away from the sightline.
    v=cap-.014
    f.box(m,0,v,rise+.011,4.797,.163,.206,ALU)
    f.line(m,(0,1.5,-.874),(0,reach-1.5,rise-.874),4.662,.315,BASE)
    # Wayfinding is visible from both the arrival stream and the upper lift lobby.
    h=min(3.257,hi.clear-.505)
    hanging(hi,*f.xy(0,reach+.746),h,5.162,.877,name+'捷运   '+dest,'B1   Shuttle to '+dest,
        f.a+180,ico='train',arrow='down',back=(level+'   '+zone+'  '+name+'候机',en+' Gates','air','up'))
    hanging(d,*f.xy(0,-.822),3.373,5.338,.801,level+'   '+zone+'  '+name+'候机',en+' Gates',
        f.a,ico='air',arrow='up',back=(name+'捷运   '+dest,'Shuttle to '+dest,'train','up'))
    for deck,atv in [(hi,reach+1.85),(d,-1.88)]:
        at0=deck.frame(*f.xy(0,atv),f.a)
        deck.spot(*at0.p,3.465,7.992,1.42,'ebf5ff')
        for side in [-1,1]:
            for rowid in [-1,0,1]:
                for a in [-1,1]:
                    at0.box(deck.use('m','WayFloor'),1.09*side+a*.108,.264*rowid,.017,.312,.055,.012,tint if side>0 else TEAL,a*side*30.)
            at0.rect(deck.use('line','WayFloor'),1.09*side,.54 if deck==d else -.54,.012,1.745,.29,mat('d3ae55'))
    mark(hi,entry,city+' · '+name+'捷运扶梯',f.xy(1.09,reach+5.99),180.-f.a,'transfer',2.74)
    # Continue out of the satellite escalator facing the gate concourse.
    if city[0]=='S':
        gate='G' if j else 'H'
        group=('101 – 140' if j else '101 – 147') if city=='S1' else '148 – 190'
        target=city+' 卫星厅  ·  '+gate+' 区'
        mark(hi,'APM'+city+gate,target+'  '+name+'候机',f.xy(-1.09,reach+3.79),-f.a,'transfer',2.836)
        hanging(hi,*f.xy(0,reach+9.447),3.303,7.471,1.033,target,'Satellite    '+gate+group,
                f.a,ico='air',arrow='up',px=167,back=('B1   旅客捷运   '+dest,'Shuttle to '+dest,'train','down'))
        for side in (-1,1):
            q=hi.frame(*f.xy(3.88*side,reach+1.77),f.a)
            hi.at(q,'Totem0' if side<0 else 'Totem2',fit=True,gap=.37)
            potted(hi,f.xy(side*4.811,reach+1.683))
        hi.spot(*f.xy(0,reach+5.666),3.588,7.92,1.212,'eff3ff')
    else:
        hi.spot(*f.xy(0,reach+3.93),3.46,7.22,1.234,'eaf3ff')
    # A point next to the exit is also a useful short guided journey target.
    mark(d,entry+'B',city+' B1 · '+name+'站厅',f.xy(.07,-3.086),180.-f.a,'train',-.6)
    RECORD.append(dict(city=city,flow=suffix,level=upper,station=d.id,x=x,y=y,z=d.z,dir=s,rise=rise,
        run=run,steps=round(rise/.157),start=1.5,reach=reach,upper_opening=cap,through=mid))
    return f.shape(0,2.98,4.699,4.221)
def lobby(d,j):
    city=d.city
    dest=other(city)
    s=1-2*j
    _,xx,yy=SHAFTS[city][j]
    x,y=d.center
    depth=abs(yy-y)-48.436
    a=0 if s>0 else 180.
    f=d.frame(x,y+s*48.436,a)
    m=d.use('m','Gallery');lamp=d.use('lamp','Gallery')
    tone=COLOUR[city[1]]
    glow=GLOW[city[1]]
    name='国际及地区' if j else '国内'
    en='International' if j else 'Domestic'
    travel='西线' if city[1]=='1' else '东线'
    floor=depth+4.73
    for side in (-1,1):
        wall=f.shift(side*10.304,0,a=-90.*side)
        for v in np.arange(.01,floor,.906):
            wid=min(.899,floor-v)
            if wid<.04:continue
            f.box(m,side*10.304,v+.5*wid,2.064,.091,wid,4.117,T)
        f.box(m,side*10.243,floor*.5,2.743,.069,floor,.594,tone)
        f.box(lamp,side*10.2,floor*.5,2.486,.037,floor,.044,glow)
        f.box(m,side*10.206,floor*.5,.125,.144,floor,.25,ALU)
        for u in (3.173,8.791):
            f.box(m,side*u,floor*.5,4.123,.53,floor,.166,MIST)
            f.box(lamp,side*u,floor*.5,4.019,.18,floor,.042,COOL)
        for v in np.arange(4.,floor-1.5,8.6):
            q=f.shift(10.127*side,v,a=-90.*side)
            q.sign(d,0,-.05,2.76,4.212,.431,city+'  ·  '+name+'捷运    '+travel,style='single',bg=INK,px=91)
        f.rect(m,side*4.339,depth*.5,.009,.086,depth,tone)
        f.rect(m,side*4.507,depth*.5,.01,.048,depth,BRASS)
    f.box(m,0,floor-.114,2.08,20.52,.172,4.187,IVORY)
    f.box(m,0,floor-.215,2.757,20.52,.125,.684,tone)
    front=f.shift(0,-.97,a=180)
    hanging(d,*front.p,3.456,7.618,.794,travel+'   '+city+' → '+dest+'   '+name,en+'   Shuttle',
        front.a,ico='train',arrow='up',back=(city+'  出站  ·  扶梯','Exit   Escalator','air','up'))
    # A continuous route stripe with paired chevrons under every overhead sign.
    for v in np.arange(1.84,depth-1.2,5.41):
        for i in range(3):
            for k in (-1,1):f.box(m,k*.224,v+.293*i,.015,.541,.091,.01,tone,30*k)
    # Full-depth T1 and T2 waiting halls have a public information point, seats,
    # departure displays, drinking water and planted alcoves on the perimeter.
    if depth>12.:
        service=1 if (xx-x)*s<.1 else -1
        mid=min(depth*.52,8.03)
        desk=f.shift(8.15*service,mid,a=-90.*service)
        d.at(desk,'Info1')
        d.at(desk,'PhoneGuest0',-.59,.402,a=180,collide=False)
        d.at(desk,'Reader1',1.39,.294,a=180,collide=False)
        loc='APM'+city+('I' if j else '')
        mark(d,loc+'INFO',city+' 捷运问讯处 · '+name,desk.xy(0,-4.147),-desk.a,'desk',-3.2)
        d.at(desk,'Totem0',-4.69,-.834)
        d.at(desk,'Totem2',4.693,-.839)
        for u in (-4.68,4.68):d.spot(*desk.xy(u,-.678),3.452,5.676,1.231,'e1f4ff')
        face=f.shift(-9.728*service,mid,a=90.*service)
        d.at(face,'Drinking')
        face.sign(d,0,-.319,2.058,1.919,.451,'饮用水','Drinking water',bg=INK,px=94)
        mark(d,loc+'WATER',city+' 捷运饮用水 · '+name,face.xy(0,-2.49),-face.a,'care',-9.)
        for u in (-3.792,3.792):
            sub=face.shift(u,-.776)
            row(d,*sub.p,sub.a,1,prob=.82)
            potted(d,face.xy(u*.439,-.487))
        if depth>20.:
            for v in np.arange(15.1,depth-1.,4.23):
                for side in [-1,1]:
                    q=f.shift(9.107*side,v,a=-90.*side)
                    row(d,*q.p,q.a,1,prob=.617)
            m2=min(18.9,depth-4.083)
            hanging(d,*f.xy(0,m2),3.435,6.072,.713,'站台   '+city+' → '+dest,'Platform    '+en,
                 a+180,ico='train',arrow='up',back=('出站   '+city,'Exit','air','up'))
    else:
        for side in (-1,1):
            p=f.shift(8.781*side,2.14,a=-90.*side)
            d.at(p,'Totem0' if side<0 else 'Totem2',fit=True)
            potted(d,p.xy(1.96,0))
    if city[0]=='T':
        # High contrast side-on header over the actual opening, visible from the main pier.
        up=FLOORS[SHAFTS[city][j][0]]
        reach=3.+round((up.z-d.z)*1.74,1)
        lx=xx+(2.496 if city=='T1' else -2.496)
        rot=90 if city=='T1' else -90
        q=up.frame(lx,yy+s*(reach-4.11),rot)
        q.box(up.use('m','MetroSigns'),0,0,2.338,6.426,.175,.983,NAVY)
        q.sign(up,0,-.106,2.349,6.32,.898,'B1   '+name+'捷运  '+dest,'Shuttle to '+dest,
              ico='train',arrow=('right' if (city=='T1')==(s==1) else 'left'),px=143,bg=INK)
        q.sign(up,0,.106,2.349,6.32,.898,city+'   '+name+'候机',en+'   Boarding Gates',180,
               ico='air',arrow='up',px=143,bg=INK)
        for u in [-3.086,3.086]:q.pole(up.use('m','MetroSigns'),u,0,1.097,.974,.053,ALU)
def concourses(d):
    state=rng.getstate()
    apertures=[]
    for j in [0,1]:
        apertures.append(shaft(d,j))
        lobby(d,j)
    civic(d,d.slabs,4.195,(7.556,6.328),holes=apertures,lampstyle='disk',intensity=1.21)
    rng.setstate(state)

def decorate():
    """Add wayfinding after legacy counters, kiosks and walkable routes are fixed."""
    state=rng.getstate()
    for city in ['T1','T2']:
        for j,(id,x,y) in enumerate(SHAFTS[city]):
            d=FLOORS[id]
            a=180.*j
            reach=3.+round((d.z-LOW)*1.74,1)
            f=d.frame(x,y,a).shift(0,reach)
            dest=other(city)
            name='国际及地区' if j else '国内'
            eng='International' if j else 'Domestic'
            col=COLOUR[city[1]]
            glow=GLOW[city[1]]
            # Luggage and travellers turn the previously empty part of the pier into
            # an identifiable transfer point, leaving both comb plates unobstructed.
            side=(-1 if j==0 else 1) if city=='T1' else (-1 if j else 1)
            q=f.shift(side*4.66,-2.88,a=180)
            d.at(q,'Totem0',fit=True)
            potted(d,q.xy(1.225,0))
            potted(d,q.xy(-1.197,0))
            for u,v in [(5.47,1.24),(4.61,2.19),(7.04,-5.67),(6.74,-2.78)]:
                guest(d,f,u*side,v,rot=side*87,fit=True)
            # Solid, illuminated route directory. Each side has a readable face.
            z=f.shift(side*3.372,-6.087,a=-side*90)
            shape=z.shape(0,0,2.57,.49)
            if d.can(shape,.13):
                m=d.use('m','TransferBoards');l=d.use('lamp','TransferBoards')
                d.block(shape,'捷运线路图')
                z.box(m,0,0,.114,2.59,.52,.226,ALU)
                z.box(m,0,0,1.43,2.414,.302,2.761,NAVY)
                z.box(l,0,0,2.809,2.426,.327,.054,glow)
                for face in [z,z.shift(a=180)]:
                    face.sign(d,0,-.17,2.376,2.339,.703,'B1   旅客捷运','SHUTTLE',ico='train',bg=INK,px=142)
                    face.box(m,0,-.166,1.31,2.345,.04,1.416,IVORY)
                    face.sign(d,0,-.193,1.763,2.26,.319,name+'   '+eng,style='single',fg=INK,bg='#edeadf',px=77)
                    face.box(m,0,-.194,1.362,1.333,.036,.094,col)
                    for sg,label in [(-1,city),(1,dest)]:
                        face.tube(m,(sg*.674,-.197,1.362),(sg*.674,-.226,1.362),.147,col,28)
                        face.tube(m,(sg*.674,-.231,1.362),(sg*.674,-.247,1.362),.078,WHITE,28)
                        face.sign(d,sg*.674,-.209,.913,.791,.415,label,style='single',fg=INK,bg='#edeadf',px=100)
                    face.sign(d,0,-.17,.414,2.322,.273,('西线   WEST' if city=='T1' else '东线   EAST'),style='single',fg=YEL,bg=INK,px=66)
            # Landmarks facing travellers coming from the departure passage.
            if city=='T1':
                yf=1519. if not j else 1324.
                hanging(d,-242.38,yf,3.437,7.466,.97,name+'捷运   S1  卫星厅','B1  Shuttle     '+eng,90.,
                        ico='train',arrow='up' if not j else 'left',px=143,back=('值机大厅','Check-in','exit','up'))
                # A small waiting bank against the back of the circulation core.
                for v in (-13.46,-17.41):
                    p=f.shift(side*4.26,v,a=-side*90.)
                    row(d,*p.p,p.a,2,prob=.93)
                for v in (1.52,5.865,10.265,14.665,19.065):
                    p=f.shift(1.09,v)
                    for k in [-1,1]:p.box(d.use('m','WayFloor'),k*.274,0,.011,.643,.102,.011,col,30*k)
                # Show the escalator option on the existing lift landing.
                p=d.frame(-267.684,1510.072) if not j else d.frame(-267.414,1300.17)
                p.sign(d,0,-.12,4.003,5.065,.571,'捷运扶梯   Escalator',ico='train',arrow='left',px=113,bg=INK)
            elif j:
                hanging(d,533.471,1348.83,3.482,7.758,1.023,'国际捷运   S2 卫星厅','B1   International Shuttle',-90.,
                    ico='train',arrow='right',px=143,back=('国际出发','Departures','air','up'))
            else:
                hanging(d,536.84,1505.147,3.31,6.277,.816,'国内捷运   S2 卫星厅','B1   Domestic Shuttle',-90.,
                    ico='train',arrow='right',px=143,back=('国内出发','Departures','air','up'))
    rng.setstate(state)
