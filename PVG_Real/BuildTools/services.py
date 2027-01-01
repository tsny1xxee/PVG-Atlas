"""Ground operations dressing. Apron safety envelopes and vehicle choices are illustrative."""
from standplan import *
from terminals import *
R=random.Random(97198)
line=mat('f0efdf',.82)
safety=mat('b74232',.81)
gold=mat('f8bc27',.84)
dline=mat('474340',.83)
hazard=mat('e77423',.73)
hazardlit=mat('ffac32',.41,0,2.32)
mastcol=mat('9ca8ac',.35,.65)
gridblack=mat('373c3d',.43,.53)
flood=mat('fef9df',.23,.12,12.7)
red=mat('ff3723',.31,.01,7.1)
def fixtures(s):
    m=s.prefab('ApronEquipment/LightTower','Finish',5300)
    m.pole(0,0,0,1.49,.83,base,8,.67)
    m.pole(0,0,1.39,28.94,.398,mastcol,10,.219)
    m.pole(0,0,28.47,.39,1.37,slat,14)
    m.box(0,.37,29.68,5.84,.23,.24,opaque)
    m.box(0,0,30.,3.07,1.77,.12,mastcol)
    for x in np.linspace(-2.64,2.64,7):
        m.box(x,.55,30.35,.133,.18,1.78,trim)
        for dz in [-.44,.44]:
            a=(x,.67,30.47+dz)
            b=(x,1.02,30.33+dz)
            c=(x,1.1,30.29+dz)
            m.beam(a,b,.697,.76,gridblack)
            m.beam(b,c,.595,.639,flood)
    for x in [-2.56,2.56]:
        m.pole(x,.54,31.15,.38,.132,red,6)
    m.pole(0,0,30.04,2.35,.067,trim,5)
    m.box(.61,.01,1.64,.53,.91,1.78,base)
    for k in [0,1,2]:m.pole(0,0,1.52+k*.47,.19,.411,'db9f36',8)
    m=s.prefab('ApronEquipment/Cones','Finish',450)
    m.box(0,0,.052,.412,.41,.065,'463b36')
    m.pole(0,0,.077,.58,.164,hazard,8,.036)
    m.pole(0,0,.315,.15,.117,line,8,.081)
    m=s.prefab('ApronEquipment/Chocks','Finish',440)
    for x in [-.25,.25]:
        m.box(x,0,.126,.31,.185,.209,'e6b244')
    m=s.prefab('ApronEquipment/CargoUnit','Finish',1450)
    col=mat('c5c6bf',.43,.36)
    m.box(0,0,.20,2.06,1.65,.26,slat)
    m.box(0,0,1.11,1.98,1.57,1.65,col)
    m.box(0,.808,1.08,1.75,.063,1.34,mat('6a7b87',.55))
    for sign in [-1,1]:
        m.beam((sign*.86,.856,.44),(-sign*.86,.856,1.69),.069,.07,trim)
        m.box(sign*.982,0,1.11,.084,1.66,1.73,metallic())
    m=s.prefab('ApronEquipment/ServiceCabinet','Finish',820)
    m.box(0,0,.53,1.52,1.89,.99,'c5c4be')
    m.box(0,0,1.057,1.61,1.98,.15,'bf8634')
    for x in [-.49,.49]:
        m.box(x,.962,.58,.32,.12,.62,trim)
def metallic():return mat('889396',.46,.63)
def obstacles_for(bs):
    arms=json.loads((OUT/'Boarding.json').read_text('utf8'))['metadata']['arms']
    stuff=[]
    for b in bs:
        if b.occupied:stuff.append(b.hull)
        if b.contact:
            stuff.append(LineString([b.anchor,b.pivot]).buffer(3.14))
            for arm in arms[b.ref]:
                stuff.append(LineString([arm['base'],arm['tip']]).buffer(2.06))
    return sh.union_all(stuff)
def service_cars(s,bs):
    fixtures(s)
    filter0=obstacles_for(bs)
    roads=sh.union_all([f.g for f in F if f.h and f.g.geom_type=='LineString' and f.g.intersects(field) and tagnum(f.t.get('layer'))>=0 and f.h!='platform']).buffer(3.03,quad_segs=2)
    for g in [filter0,roads]:sh.prepare(g)
    placed=[];towers=[]
    hashed=defaultdict(list)
    def place(key,where,yaw,coarse=False):
        if key in records:
            hit=outline(key,where,yaw)
            name='Fleet/'+key;h=render_height(key,.075)
        else:
            name='ApronEquipment/'+key;h=.068
            hit=Point(where).buffer(dict(Cones=.3,Chocks=.39,CargoUnit=1.29,ServiceCabinet=1.22,LightTower=1.18)[key],quad_segs=2)
        guard=hit.buffer(.22 if key in ['Cones','Chocks','NPC_GroundCrew'] else .57,quad_segs=2)
        if filter0.intersects(guard) or obstacles.intersects(guard) or roads.intersects(guard) or taxi.intersects(guard) or not paved.contains(guard):return False
        cell=tuple(np.floor(where/23).astype(int))
        for i in [-1,0,1]:
            for j in [-1,0,1]:
                if any(guard.intersects(t) for t in hashed[(cell[0]+i,cell[1]+j)]):return False
        if key=='LightTower':
            if any(np.linalg.norm(where-t)<55 for t in towers):return False
            if filter0.distance(hit)<3.25 or obstacles.distance(hit)<2.53:return False
            towers.append(where)
        hashed[cell].append(hit)
        s.place(name,*where,h,yaw)
        placed.append(key)
        return True
    for j,b in enumerate(bs):
        # Pole bases stay off the mapped movement surfaces and clear of all current aircraft.
        if j%2 and not b.contact:continue
        for u,v in [(23,-7),(19,-10),(30,-4),(14,-12),(-27,-7),(-18,-8),(22,-.5)]:
            if place('LightTower',b.spot(u,v),b.heading+180):break
    for b in bs:
        def car(key,x,y,yaw=0):return place(key,b.spot(x,y),b.heading+yaw)
        if b.occupied:
            wide=b.aircraft['width']>5.
            ac=b.aircraft;L=ac['length'];W=ac['span']*.5
            if R.random()<(0.66 if b.contact else .27):
                car('GSE_TowTractor',.12,-4.31)
            if R.random()<(.67 if b.contact else .21):
                car('GSE_BeltLoader',8.91 if wide else 7.01,14.1 if wide else 9.32,-87.)
            if wide and R.random()<.66:car('GSE_CateringLift',10.76,6.18,-88.)
            if b.contact or R.random()<.55:
                for dx,dy in [(W+.75,L*.58),(-W-.75,L*.58),(W*.364+1.84,L*.309),(-W*.364-1.84,L*.309),(3.94,-.17)]:car('Cones',dx,dy)
                car('Chocks',0,b.aircraft['nose']*.86-1.11)
            if (b.contact and R.random()<.70) or R.random()<.22:
                x=16.43 if wide else 13.21
                y=3.26
                if car('GSE_BagTractor',x,y):
                    for i in range(R.randint(2,4)):
                        if not car('GSE_LuggageCart',x,y+4.32+i*4.06):break
            if R.random()<.5:car('GSE_CrewVan',10.6 if wide else 9.4,-3.42,91.)
            if b.contact and R.random()<.76:
                for _ in range(R.randint(1,3)):
                    car('NPC_GroundCrew',R.uniform(3.47,9.01),R.uniform(-3.1,5.11),R.uniform(191,262))
            if b.site in ['CargoWest','WestCargoNorth','CargoEast','SouthwestRemote']:
                for i in range(5):
                    for k in range(2):
                        car('CargoUnit',-12.3-2.7*i,3.2+3*k,90.)
            if not b.contact and b.site not in ['CargoWest','WestCargoNorth','CargoEast'] and R.random()<.45:
                car('GSE_TransferBus',-12.81,4.5,182.)
        elif b.contact:
            if R.random()<.6:
                car(R.choice(['GSE_BagTractor','GSE_CrewVan','GSE_BeltLoader']),11.41,2.32,90.)
                for i in range(R.randrange(3)):car('GSE_LuggageCart',12.52,6.2+i*3.65)
            car('ServiceCabinet',-14.,-3.1)
    s.info['equipment']=dict(collections.Counter(placed))
    print('services',s.info['equipment'])
