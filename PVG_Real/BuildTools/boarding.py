"""Build physically fitted boarding bridges & airliner interiors in the live Atlas."""
import sys,shutil
from cabin import *
from inside.airside import occupied
from inside import schedule,board
from fleet import xy
def doc(path):return json.loads(path.read_bytes())
from inside.ensemble import SEATED
def copy_guests(scene):
    names=[]
    for m in doc(OUT/'Interior.json')['meshes']:
        n=m['name'].split('/')[-1]
        if not (m['name'].startswith('Inside/Kit/') and m['material']=='WalkPeople' and
                (n in ('Dispatch1_people','FlightCrew0_people','FlightCrew1_people')
                 or n in ['Variant%d_people'%j for j in SEATED]
                 or re.match('^(Photographer|Reader|PhoneGuest)[234]_people$',n))):continue
        name='Onboard/Pax_'+n.split('_')[0]
        dir0=OUT/'Geometry'
        target=dir0/(name+'.pvg')
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(dir0/(m['name']+'.pvg'),target)
        scene.output.append(dict(m,name=name,dist=27,placements=[]))
        names.append(name)
    return names
def planes():
    # Rebuild every placement from measured sockets, not from a previous edition.
    # Remote airliners and the freighter retain their closed pressure hull.
    source=doc(OUT/'Flightline.json')
    for bay in source['metadata']['bays']:
        if bay['ref'].isdigit() and int(bay['ref']) in occupied():
            current=occupied()[int(bay['ref'])]['aircraft']
            if current!=bay['aircraft']:
                assert current.split('_')[1]==bay['aircraft'].split('_')[1]
                bay.setdefault('base_aircraft',bay['aircraft'])
                bay['aircraft']=current
    for item in source['meshes']:
        if item['name'].startswith('Fleet/AC_'):
            key=item['name'].split('/')[-1]
            item['placements']=[[*b['at'],round(b['heading'],5),1.,1.,1.] for b in source['metadata']['bays']
                              if b.get('aircraft')==key and not b['contact']]
    scene=Scene('Cabins')
    models={}
    kits={(p,j):seatkit(scene,p,j) for p in [False,True] for j in range(3)}
    names=copy_guests(scene)
    people=[k for k in names if 'FlightCrew' not in k and 'Dispatch' not in k]
    cabins={};fleet={};fixed=0
    for i,(no,b) in enumerate(occupied().items()):
        key=b['aircraft'];typ=records[key]['type']
        shell='Onboard/Air_'+key;liner='Onboard/Liner_'+typ;glass='Onboard/Panes_'+typ;fit='Onboard/Trim_'+typ
        if key not in fleet:
            cab=Cabin(key)
            if typ not in models:
                inner=(scene.prefab(liner,'WalkCabin',138,True),scene.prefab(glass,'WalkGlass',140,False))
            else:inner=None
            cab.airframe(scene,inner)
            if inner:cab.inside(scene.prefab(fit,'WalkCabin',96,True))
            models.setdefault(typ,cab)
            fleet[key]=shell
        c=models[typ];yaw=b['heading'];at=b['at']
        for mesh in (shell,liner,glass,fit):scene.place(mesh,*at,yaw)
        prng=random.Random(337413+no)
        guests=[];paint=({'MU':0,'CZ':0,'HO':2,'FM':1,'9C':2,'CA':1,'AF':0})[key.split('_')[-1]]
        for row in c.rows:
            # No guest in the demonstration seat or its access row. Keep aisle seats
            # beside the three cross-aisles clear for wheelchair and crew access.
            for j,(x,letter) in enumerate(zip(row['x'],row['letters'])):
                scene.place(kits[row['premium'],paint],*c.position(b,x,row['s'],.009),yaw)
                if row['n']<=3 or row['n'] in (5,6,7,8,len(c.rows)) or j in (0,len(row['x'])-1) and row['n']%3:continue
                if prng.random()>.136 or abs(x)>c.R-.545:continue
                if j==0 or (j==len(row['x'])-1 and row['n']==4):continue
                # Sample identity separately to keep seat reservations stable
                # even if the portrait library grows.
                prng.randrange(9)
                who=random.Random(no*100000+row['n']*256+j).choice(people)
                scene.place(who,*c.position(b,x,row['s']-.125,.015),yaw+prng.uniform(-4.2,4.2),(.805,.882,.965))
                guests.append(str(row['n'])+letter)
        flight='Onboard/Pax_FlightCrew'+str(no%2)
        assert flight in names,flight
        # A staff member greets arrivals from the starboard side of the L1 door.
        x=.017 if c.wide else .942
        scene.place(flight,*c.position(b,x,c.first+.773,.016),yaw-58.,(.928,.936,.937))
        if c.wide:scene.place('Onboard/Pax_Dispatch1',*c.position(b,1.981,c.last+.348,.01),yaw-81.,(.95,.94,.93))
        cabins[b['ref']]=dict(type=typ,occupied=guests,aircraft=key,site=b['site'],nose=b['nose'],at=at,
                            yaw=yaw,entry=b['door'],sill=round(c.Z+at[2],5),attendant=[x,c.first+.773])
        fixed+=sum(len(a['x']) for a in c.rows)
    scene.info=dict(aircraft=len(cabins),seats=fixed,guests=sum(len(g['occupied']) for g in cabins.values()))
    scene.save()
    file_json(OUT/'Flightline.json',source)
    report=dict(types={t:c.describe() for t,c in models.items()},cabins=cabins,inventory=scene.info)
    file_json(BUILD/'CabinLayout.json',report)
    print('Fitted hulls',len(fleet),scene.info,flush=True)
    return report
def main():
    if '--bridges' not in sys.argv:report=planes()
    else:report=doc(BUILD/'CabinLayout.json')
    if '--air' not in sys.argv:
        from jetway import connect
        connect(report)
if __name__=='__main__':main()
