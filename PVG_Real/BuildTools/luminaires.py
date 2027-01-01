"""Light sources keep metric positions. The UE additive material supplies only the optical halo."""
from airfield import *
from fleet import xy
class Sources:
    def __init__(self):
        self.tiles=defaultdict(list)
    def add(self,p,z,col,energy,scale,dircode=0.):
        i,j=(floor((q+7500)/1800) for q in p[:2])
        self.tiles[(i,j)].append((p[0],p[1],z,*mat(col)[:3],scale,dircode,energy))
    def save(self,s):
        for (i,j),values in self.tiles.items():
            a=np.array(values)
            if len(a)==0:continue
            v=a[:,:3].repeat(4,axis=0)
            u=np.tile([(-1,-1),(1,-1),(1,1),(-1,1)],(len(a),1))
            v[:,:2]+=u*.063
            normal=np.tile((0.,0.,1.),(len(v),1))
            t=np.arange(len(a))[:,None]*4+[0,1,2,0,2,3]
            s.mesh(f'Luminaire/Field_{i}_{j}','Optic',0,False).explicit(v,normal,u,a[:,3:].repeat(4,axis=0),t)
        s.info['optics']=sum(len(q) for q in self.tiles.values())
def model(g):
    return json.loads((OUT/(g+'.json')).read_text('utf8'))
def lights(s):
    data=Sources()
    for f in runways:
        for pos,colour,rad,energy,scale,code in lamp_grid(f):
            data.add(pos,.105+rad*.68,colour,energy,scale,code)
    for x,y,z in model('FieldDetail')['metadata']['approach_emitters']:
        data.add((x,y),z+.13,white_light,4.8,1.15)
    for a in model('Airfield')['meshes']:
        if a['name'].endswith(('TaxiBlue','TaxiGreen')):
            blue=a['name'].endswith('Blue')
            for x,y,z,*_ in a['placements']:
                data.add((x,y),z+(.41 if blue else .214),'2688ff' if blue else '35ffa0',3.6 if blue else 2.44,.93 if blue else .84)
    for a in model('Flightline')['meshes']:
        if a['name'].endswith('LightTower'):
            for x,y,z,yaw,*_ in a['placements']:
                r,d=xy(yaw);p=np.array([x,y])
                for i in [-2.06,0.,2.06]:
                    data.add(p+r*i+d*1.32,30.55,'fff1d2',6.42,1.58)
                data.add(p,31.58,'ff371a',1.79,.76)
    for a in model('Access')['meshes']:
        if a['name'].endswith('Lamp'):
            for x,y,z,yaw,*_ in a['placements']:
                r,d=xy(yaw);p=np.array([x,y])
                data.add(p+r*2.61,z+9.77,'ffeac3',2.64,.94)
    for x,y,z in [(-124.3,470.7,105.04),(2491.3,-526.8,99.2)]:data.add((x,y),z,'ff3122',6.9,1.23)
    for b in model('Flightline')['metadata']['bays']:
        if b['contact']:data.add(b['pivot'],10.83,'ff5e34',1.32,.71)
    data.save(s)
    # Shadow-free night background outside the observation area. Not an opaque sky.
    sky=s.mesh('Atmosphere/NightScattering','NightSky',0,False)
    def shell(a,h):
        return 70500*cos(a)*cos(h),70500*sin(a)*cos(h),70500*sin(h)
    for j in range(48):
        a,b=j*tau/48,(j+1)*tau/48
        for i in range(-1,11):
            sky.quad(shell(a,i*pi/24),shell(a,(i+1)*pi/24),shell(b,(i+1)*pi/24),shell(b,i*pi/24),'142139')
        sky.tri(shell(a,11*pi/24),(0,0,70500.),shell(b,11*pi/24),'142139')
if __name__=='__main__':
    s=Scene('Lights');lights(s);print('light sources',s.info);s.save()
