"""Passenger-facing family facilities. The opaque doors bound the private areas."""
from inside.core import *

VANILLA=mat('fff5df',.36)
BLUSH=mat('efd0b9',.57)
HONEY=mat('ffc45d',.52)
YOLK=mat('fca32f',.45)
CANDY=mat('eb8d77',.61)
FOAM=mat('faecc9',.68)
PISTACHIO=mat('91c5b3',.61)
GOLDEN=mat('c77120',.53)
MILK=mat('fffef1',.62)
NUT=mat('945a38',.47)
MOSS=mat('568481',.48)
MINT=mat('e3f0eb',.49)

def soft(m,f,u,v,z,w,l,h,col,r=.093):
    bevel(m,*f.pt(u,v,z),w,l,h,min(r,.45*min(l,w)),col,f.a,base=True)
def disc(m,f,u,v,z,r,col,depth=.032):
    f.tube(m,(u,v,z),(u,v-depth,z),r,col,24)

def rainbow(m,f,u,v,z,rr=1.09):
    for i,color in enumerate((CANDY,BLUSH,HONEY,PISTACHIO)):
        radius=rr*(1.-.119*i)
        dots=[(u+radius*cos(t),v,z+radius*sin(t)) for t in np.linspace(0.,pi,25)]
        for a,b in zip(dots,dots[1:]):f.tube(m,a,b,.052*rr,color,9)
    for sg in (-1,1):
        for x,y,r in [(0,0,.189),(-.178,-.015,.131),(.147,-.018,.128)]:
            disc(m,f,u+(sg*.808+x)*rr,v-.044,z+y*rr,r*rr,MILK,.062)

def latch(d,f,w,h,cn,en,palette,idx):
    m=d.use('m','Family')
    illumination=d.use('lamp','Family')
    f.box(m,0,0,h*.5,w,.154,h,palette)
    f.box(m,0,-.091,1.12,1.31,.044,2.24,WALNUT)
    f.box(d.use('wood','Family'),0,-.124,1.114,1.236,.063,2.171,mat('eecaa2'))
    f.box(m,0,-.156,.12,1.215,.039,.186,STEEL)
    f.box(m,-.481,-.201,1.013,.133,.132,.296,CHROME)
    f.tube(m,(-.496,-.29,1.038),(-.21,-.29,1.038),.021,STEEL,10)
    f.box(m,.774,-.116,1.239,.128,.088,.241,GRAPH)
    f.box(illumination,.774,-.165,1.313,.086,.014,.022,mat('97fbc0',.25,0,1.67))
    disc(m,f,0,-.167,1.723,.192,MILK)
    f.sign(d,0,-.206,1.724,.242,.218,str(idx+1).zfill(2),style='single',bg='#fff8dc',fg='#905336',px=69,power=.73)
    f.sign(d,0,-.166,1.294,.934,.359,cn,en,bg='#9b5f36' if idx<2 else '#497d75',px=94,power=.933)

def changing(d,f,i,grand):
    m=d.use('m','Family')
    # Rounded raised edges, a recessed integral basin, an articulated tap, wipes and a pump.
    soft(m,f,0,-.069,.83,1.567,1.073,.177,VANILLA,.312)
    soft(m,f,-.234,-.117,.944,.859,.694,.083,BLUSH,.158)
    for side in (-1,1):soft(m,f,-.234+side*.392,-.138,1.006,.085,.671,.091,MILK)
    soft(m,f,-.234,.19,1.012,.729,.091,.104,MILK)
    p=f.shift(.477,-.211,a=40. if grand else 0.)
    x,y=p.xy()
    form(m,[(x,y,f.z+z,r,r) for z,r in [(.909,.12),(.966,.21),(.981,.218),(.989,.191),(.941,.131)]],WHITE,24)
    p.pole(m,0,0,.929,.011,.132,MIST,24)
    p.pole(m,0,0,.941,.008,.052,STEEL,16)
    p.pole(m,0,.253,.918,.24,.023,CHROME)
    p.tube(m,(0,.253,1.139),(0,.081,1.128),.023,CHROME)
    p.pole(m,0,.079,1.079,.067,.029,CHROME)
    f.pole(m,.571,.199,.918,.166,.041,PISTACHIO,12)
    f.pole(m,.571,.199,1.084,.037,.016,WHITE,9)
    f.box(m,.57,.172,1.121,.026,.099,.019,STEEL)
    soft(m,f,-.475,.297,1.043,.258,.173,.176,WHITE)
    soft(m,f,-.475,.297,1.132,.264,.178,.025,CANDY if i==0 else PISTACHIO)
    f.box(m,-.475,.297,1.146,.114,.018,.007,BASE)
    for u in [-.396,.396]:
        soft(m,f,u,-.34,.418,.762,.057,.616,MINT if i%2==0 else VANILLA)
        f.box(m,u,-.381,.648,.266,.054,.018,BRASS)
    CTR['Changing mats']+=1

def kitchen(d,f):
    m=d.use('m','Family')
    soft(m,f,0,-.032,.82,1.808,1.084,.129,VANILLA)
    soft(m,f,-.427,-.447,.427,.878,.124,.696,MIST)
    soft(m,f,-.428,-.509,.417,.832,.05,.645,WHITE)
    f.box(m,-.423,-.541,.648,.622,.032,.039,CHROME)
    soft(m,f,.474,-.403,.44,.846,.051,.618,BLUSH)
    f.box(m,.471,-.446,.66,.317,.049,.021,NUT)
    soft(m,f,.27,-.021,1.173,.729,.498,.591,MIST)
    soft(m,f,.27,-.281,1.141,.545,.086,.374,DARK)
    f.box(m,.27,-.278,1.419,.601,.033,.071,GRAPH)
    for j,c in enumerate((CANDY,SKY,TEAL)):
        u=.103+j*.154
        disc(m,f,u,-.302,1.412,.022,c,.021)
        f.pole(m,u,-.368,1.258,.075,.029,CHROME)
    soft(m,f,.268,-.382,.931,.623,.227,.072,STEEL)
    for j in (0,1):
        u=-.57+j*.267
        f.pole(m,u,-.106,.879,.18,.107,WHITE,19,.113)
        f.pole(m,u,-.106,1.057,.034,.115,PISTACHIO if j else HONEY,20)
        f.pole(m,u,-.106,1.081,.13,.059,mat('d3e3e5'),16,.05)
        f.pole(m,u,-.106,1.19,.038,.058,WHITE,16)
        f.pole(m,u,-.106,1.228,.044,.027,BLUSH,12,.015)
    CTR['Bottle prep']+=1

def room(d,f,w,l,h):
    m=d.use('m','Family'); lamps=d.use('lamp','Family')
    grand=w>10.;cheese=grand and f.x>500.
    u0=-w*.5+.216;u1=w*.5-.216
    # The larger suites have a second private room. There is no interior behind the doors.
    count=2 if grand else 1;cell=2.183 if grand else 2.06
    v=l-1.654
    end=u0+count*cell
    f.box(m,(u0+end)*.5,v+.657,h*.5,count*cell,1.332,h,MINT if not cheese else FOAM)
    for i in range(count):
        dual=grand and i==1
        latch(d,f.shift(u0+cell*(.5+i),v),cell-.01,min(h,2.75),
              '亲子卫生间' if dual else '哺乳室','Family Restroom' if dual else 'Nursing',
              MINT if dual else FOAM,i)
    d.block(f.shape((u0+end)*.5,v+.563,count*cell,1.821),'Privacy suite',True)
    # Warm accent ceiling, sanitary wall panels and two light strips.
    f.box(m,0,l-.231,min(h,2.83)*.5,w-.433,.042,min(h,2.83),mat('fbefd4' if cheese else 'e6eddf',.326))
    for u in np.arange(end+.037,u1,.87):
        f.box(m,u,l-.261,1.392,.008,.023,2.766,BLUSH)
    f.box(m,(u1+end)*.5,l-.331,2.622,u1-end,.228,.101,FOAM)
    f.box(lamps,(u1+end)*.5,l-.386,2.57,u1-end-.112,.083,.019,LED)
    f.rect(d.use('carpet','Family'),0,l*.5,.041,w-.429,l-.415,mat('ddc6aa' if cheese else 'e7d9cd',.78))
    f.pole(lamps,0,l*.452,h-.056,.048,1.259 if grand else .941,mat('fff2d9',.31,0,1.492),36)
    for sg in (-1,1):
        f.box(m,sg*(w*.5-.239),l*.504,.48,.051,l-.372,.877,FOAM)
        f.box(m,sg*(w*.5-.256),l*.504,.961,.098,l-.372,.081,BLUSH)
    wtop=u1-end-.155
    c=f.shift(end+.077+wtop*.5,l-.779)
    soft(m,c,0,.041,.449,wtop,.881,.799,IVORY,.156)
    soft(m,c,0,.019,.829,wtop+.037,.992,.143,VANILLA,.142)
    d.block(c.shape(0,-.019,wtop+.121,1.249,r=.125),'Feeding counter')
    n=3 if grand else 2;sw=(wtop-1.781)/n
    for i in range(n):changing(d,c.shift(-wtop*.5+(.5+i)*sw),i,grand)
    kitchen(d,c.shift(wtop*.5-.893))
    for i in range(2):
        u=end+.073+(wtop-1.785)*.5 if i==0 else u1-.966
        f.sign(d,u,l-.275,1.96,2.003 if i==0 else 1.457,.483,
               '婴幼儿护理' if not i else '备餐区','Baby Changing' if not i else 'Bottle Prep',
               bg='#ae6033' if cheese else '#477670',px=112,power=1.)
    if grand:rainbow(m,f,end+.702,l-.324,1.681,.555)
    for i in [0,1]:d.at(f,'Lounge'+str(3 if cheese else 0),u0+.656,.894+i*1.274,-90,dz=.043)
    if grand:
        p=f.shift(u1-.784,.912,a=90)
        soft(m,p,0,0,.389,.711,.738,.633,VANILLA)
        soft(m,p,0,0,.722,.665,.759,.117,PISTACHIO)
        soft(m,p,0,-.322,.903,.684,.166,.632,BLUSH)
        for sg in [-1,1]:soft(m,p,sg*.286,.036,.851,.084,.672,.189,HONEY)
        soft(m,p,0,.479,.93,.764,.273,.054,VANILLA)
        d.block(p.shape(0,.112,.819,1.049,r=.11),'High chair')
        p=f.shift(u1-.319,2.576,a=-90.)
        if not cheese:
            p.box(m,0,0,1.487,1.591,.174,1.124,IVORY)
            p.box(m,0,-.095,1.481,1.452,.049,.992,GRAPH)
            d.block(p.shape(0,-.026,1.617,.238),'Family display',True)
            p.sign(d,0,-.126,1.482,1.38,.951,'小飞机  /  出发','FLY   WITH   ME',style='poster',idx=2,px=188)
        else:
            soft(m,p,-.227,-.393,.177,1.021,.696,.291,HONEY)
            p.box(m,-.227,0,.981,1.04,.104,1.444,FOAM)
            for x in (-.58,.127):
                p.tube(m,(x,0,.761),(x,-.334,.874),.028,CHROME)
                p.tube(m,(x,-.334,.874),(x,-.335,1.281),.04,YOLK)
                p.tube(m,(x,-.335,1.281),(x,0,1.327),.029,CHROME)
            p.sign(d,-.227,-.061,1.473,.779,.268,'站立式护理台','Standing Change',bg='#a6582a',px=76)
            d.block(p.shape(-.227,-.322,1.041,.903),'Standing station')
    d.spot(*f.xy(.44,l*.525),min(2.753,h-.22),5.06,1.035,'ffeac9')
    CTR['Nursing rooms']+=1

def playmat(d):
    # C77 domestic mixing level. The 65 m² play area adjoins the family suite.
    f=d.frame(569.573,1233.046,90)
    w=10.406;dep=6.281
    outline=f.shape(0,0,w,dep,r=.42)
    assert d.can(outline,.137)
    d.parts='Family'
    m=d.m; lamps=d.use('lamp')
    d.reserve(outline.buffer(.19))
    d.zone(outline.buffer(.314),'C77 · 婴幼儿休憩区')
    soft(d.use('carpet'),f,0,0,.035,w,dep,.051,VANILLA,.42)
    for u,v,r,c in [(-2.973,-.606,1.74,FOAM),(1.553,.213,2.274,BLUSH),(.63,-1.922,.863,HONEY)]:
        f.pole(m,u,v,.062,.005,r,c,52)
    # Continuous soft low boundary and open passages into the public play area.
    def pad(p,span,back=False):
        soft(m,p,0,0,.303,span,.672,.528,FOAM,.193)
        soft(m,p,0,.051,.51,span-.085,.482,.189,HONEY,.157)
        if back:
            soft(m,p,0,.307,.865,span-.044,.179,.896,VANILLA)
            for j,u in enumerate(np.linspace(-span*.5+.654,span*.5-.654,int(span/1.3))):
                disc(m,p,u,.21,1.023,.153 if j%2 else .104,HONEY if j%3 else BLUSH)
        d.block(p.shape(0,.032,span,.759,r=.17),'Soft padded seat')
    pad(f.shift(0,2.748),10.163,True)
    for sg in (-1,1):
        pad(f.shift(sg*4.815,-.305,a=-90*sg),5.259)
        pad(f.shift(sg*2.936,-2.734,a=180),2.785)
    # Cheese-like modular shapes, each is a separate collision volume.
    shapes=[[(0,0),(1,0),(0,1)],[(0,0),(1,0),(.62,.62),(-.38,.62)],[(0,0),(1,0),(1,1),(0,1)]]
    def piece(u,v,shape,scale,angle,tone,thick):
        p=f.shift(u,v,a=angle)
        poly=p.polygon(Polygon(shapes[shape]),scale,scale).buffer(-.061).buffer(.061,quad_segs=5)
        m.extrude(poly,p.z+.068,p.z+thick,tone,base=True)
        c=poly.centroid
        m.pole(c.x,c.y,p.z+thick+.001,.006,.127,tint(tone,.735),16)
        for x,y in np.asarray(poly.exterior.simplify(.081).coords[1:-1])[::2]:
            px,py=.47*x+.53*c.x,.47*y+.53*c.y
            if poly.contains(Point(px,py).buffer(.052)):
                m.pole(px,py,p.z+thick+.001,.006,.047,tint(tone,.775),12)
        d.block(poly,'Soft tangram')
    for item in [(-3.745,.711,0,1.347,-6,HONEY,.479),(-2.192,1.711,0,1.331,183,YOLK,.373),
        (-2.854,-1.489,2,.686,12,HONEY,.607),(-1.787,-.201,1,.796,-13,PISTACHIO,.373),
        (1.203,1.483,0,1.102,198,YOLK,.453),(2.023,-1.578,1,1.162,24,HONEY,.41),(2.77,.411,0,1.343,-8,BLUSH,.553)]:
        piece(*item)
    for side in (-1,1):
        p=f.shift(side*4.756,2.816)
        p.pole(m,0,0,.527,2.685,.096,HONEY,16)
        for u,v,z,r,t in [(-.312,0,2.731,.437,FOAM),(.298,0,2.781,.399,FOAM),(0.,0,3.129,.532,VANILLA)]:
            disc(m,p,u,v,z,r,t,.259)
        disc(m,p,.046,-.275,3.167,.248,YOLK,.071)
    f.box(m,0,2.822,2.611,8.867,.22,1.043,VANILLA)
    f.sign(d,0,2.706,2.637,7.921,.91,'婴幼儿休憩区','TODDLER   PLAY   AREA',bg='#fff4d7',fg='#904b22',power=.911,px=148)
    f.box(lamps,0,2.743,2.092,8.824,.093,.036,LED)
    d.spot(*f.xy(),3.096,6.298,1.771,'ffecd4')
    d.mark('C77play','C77 · 婴幼儿休憩区',*f.xy(-.619,-7.637),-f.a+4.71,'care',-4.361,0,88)
    CTR['Soft play']+=1
