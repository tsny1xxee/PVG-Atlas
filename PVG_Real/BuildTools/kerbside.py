"""Terminal sidewalks. Locations interpolated along the actual terminal frontage, not indoor navigation data."""
from geometry import *
dark=mat('282f34',.55,.29)
rim=mat('c6ced0',.25,.65)
tire=mat('25282b',.68)
sign=mat('163e68',.4,.14)
pale=mat('dce4e6',.35,.24)
txt=mat('fffff3',.34,.06,1.37)
light=mat('fff3d9',.25,.01,2.3)
base=mat('c0bbb1',.77)
def entrances(t):
    # Group numbers along each facade using the 3F diagram. T1 omits 13.
    if t=='T1':
        return list(zip([1,2,3,4,5,6,7,8,9,10,11,12,14,15],
                        [1593.,1557.,1539.,1521.,1503.,1485.,1449.,1414.,1378.,1360.,1342.,1324.,1306.,1252.]))
    return list(zip(range(20,30),[1234.,1252.,1314.,1332.,1400.,1418.,1480.,1498.,1560.,1578.]))
def median(s,kind,zt):
    west=kind=='T1'
    m=s.mesh('Roads/CurbStreetFurniture','Finish',1400)
    marking=s.mesh('Roads/Zebra','Paint',1200)
    arrow=mat('ede8da',.73)
    through=-1 if west else 1
    xmin,xmax=(-95.64,-69.4) if west else (322.33,346.22)
    k=341.17 if not west else -86.59
    for x in ([-95.42,-92.07,-88.6,-85.1,-81.42,-77.55,-73.61,-69.71] if west else [322.68,326.63,330.73,334.61,338.87,342.56,346.23]):
        if x in [-95.42,-69.71,322.68,346.23]:
            marking.rect(x,1414.,zt+.038,.155,392.,arrow)
        else:
            for y0 in np.arange(1220.,1604.,10.5):
                if any(abs(cy-y0)<5.1 for _,cy in entrances(kind)):continue
                marking.rect(x,y0,zt+.039,.135,4.15,arrow)
    for num,y in entrances(kind):
        for offset in range(-4,5):marking.rect((xmin+xmax)*.5,y+offset*.555,zt+.047,xmax-xmin,.294,arrow)
        for x in ([-89.,-77.13] if west else [328.1,335.4]):
            cy=y-through*8.
            marking.rect(x,cy,zt+.048,.202,3.4,arrow)
            marking.tri((x-.68,cy+through*1.21,zt+.049),(x+.68,cy+through*1.21,zt+.049),(x,cy+through*3.05,zt+.049),arrow)
    for (n,a),(_,b) in zip(entrances(kind),entrances(kind)[1:]):
        start,end=sorted([a,b])
        if not west:
            m.box(k,(a+b)*.5,zt+.04,1.92,end-start-8.,.24,'a09c91')
            for side in [-1,1]:
                for i in range(9):
                    m.box(k+.937*side,start+5.86+i*(end-start-8.)/9.,zt+.149,.094,(end-start-8.)/9.,.119,mat('eba93e') if i%2 else tire)
        for pos in ([.27,.54,.82] if not west else ([.31,.67] if end-start>23 else [.50])):
            if (n+round(pos*10))%6==2:continue
            x=-93.95 if west else 344.61
            y=start+pos*(end-start)
            # vehicles offset clear of pillars and the crosswalk stripes
            idx=(n*11+round(pos*31))%10
            s.place('Traffic/V%02d'%idx,x,y,zt+.006,180. if west else 0.)
def carts(s):
    m=s.prefab('Amenities/BaggageCart','Finish',255,True)
    for i in [-1,1]:
        m.beam((i*.214,-.432,.207),(i*.214,.374,.218),.05,.055,rim)
        m.beam((i*.206,-.477,.993),(i*.206,-.189,.223),.043,.043,rim)
        m.tube((i*.206,-.475,.99),(i*.206,-.253,.99),.023,rim,6)
        for y in [-.32,.31]:
            m.tube((i*.204,y,.138),(i*.204,y,.204),.035,rim,5)
            m.tube((i*.181,y,.081),(i*.22,y,.081),.081,tire,9)
        for y in np.linspace(-.36,.39,8):
            m.beam((-.204,y,.226),(.204,y,.226),.023,.026,rim)
    m.tube((-.229,-.48,1.018),(.229,-.48,1.018),.034,dark,7)
    m.box(0,-.33,.80,.41,.238,.203,sign)
    for i in range(5):m.box((i-2)*.078,-.459,.807,.008,.017,.162,rim)
    m.box(0,-.296,.537,.383,.038,.242,pale)
    m.box(0,-.324,.56,.302,.03,.083,sign)
def decorate(s,kind,x,y,sgn,z,topfn):
    m=s.mesh(kind+'/Hall/Furniture','Finish',395)
    led=s.mesh(kind+'/Hall/ServiceLights','Finish',1220)
    face=s.mesh(kind+'/Hall/Tile','Slabs',1500,False)
    west=kind=='T1'
    def X(i):return x+sgn*i
    # Tile joints, kerb and tactile strips.
    for i in range(196):
        yc=y-195.+i*2.
        for j in range(4):
            face.rect(X(.92+j*1.7),yc,z,1.687,1.989,tint(base,1.-.019*(i%2)-.018*(j%2)))
    for i in [4.786,4.855,4.924,4.993]:face.rect(X(i),y,z+.019,.047,390.,mat('d6ad51',.6))
    for n,cy in entrances(kind):
        # Door frames, safety stripes, canopy down lights, wayfinding blades.
        for u in [0,1,3,4]:
            m.box(X(4.157),cy+(u-2)*2.19,z+2.14,.095,.066,4.213,rim)
        for h,col,w in [(1.23,'dbe8f6',.062),(1.34,'4989a8',.129),(2.875,'adb9c2',.126),(4.15,'adb9c2',.113)]:
            if h>2.7:m.box(X(4.167),cy,z+h,.072,8.77,w,col)
            else:
                for sgn0 in [-1,1]:m.box(X(4.167),cy+sgn0*3.29,z+h,.072,2.13,w,col)
        for k in [-2,2]:
            m.box(X(4.195),cy+2.195*k-copysign(1.08,k),z+1.334,.037,.279,.097,pale)
        led.box(X(6.61),cy,z+4.992,.11,9.97,.108,light)
        led.box(X(6.91),cy,z+4.992,.11,9.95,.108,light)
        m.box(X(5.6),cy+(8.3 if west else 4.8),z+3.08,2.115,.229,1.79,sign)
        for f in [-1,1]:
            yy=cy+(8.3 if west else 4.8)+f*.127
            letters(m,str(n),(X(5.6),yy,z+3.24),(-f*(.81 if n<10 else 1.45),0,0),(0.,0.,.914),txt)
            letters(m,'出发',(X(5.6),yy,z+2.542),(-f*.761,0,0),(0,0,.304),txt,'simhei.ttf')
        # Suspended sign carried by the floor-mounted label.
        m.beam((X(5.6),cy+6.3,z+3.82),(X(5.6),cy+(8.31 if west else 4.81),z+3.82),.085,.15,rim)
        m.beam((X(5.6),cy+6.3,z+2.39),(X(5.6),cy+(8.31 if west else 4.81),z+2.39),.085,.119,rim)
        if n%3!=1:
            for a in range(5):
                s.place('Amenities/BaggageCart',X(1.69),cy-6.9-a*.49,z+.011,180 if west else 0)
        for u in [0,1]:
            m.pole(X(3.7+u*.608),cy-6.18,z+.018,.84,.274,rim,10,caps=True)
            m.pole(X(3.7+u*.608),cy-6.18,z+.857,.094,.281,dark,10)
            m.pole(X(3.7+u*.608),cy-6.18,z+.952,.013,.176,'11212b',10)
    # Fluorescent light troughs underneath the drive canopy.
    for i in [8.7,16.,23.]:
        for dy in np.arange(-192.,191.,8.):
            h=21.42 if west else 20.3
            for dv in [-2.6,2.6]:
                top=topfn(X(i),y+dy+dv)-.48
                m.pole(X(i),y+dy+dv,h+.1,top-h-.1,.027,rim,4,caps=False)
            led.box(X(i),y+dy,h+.076,.252,5.61,.139,dark)
            led.box(X(i),y+dy,h-.01,.176,5.57,.048,light)
    s.info[kind+'_departure_doors_est']=entrances(kind)
