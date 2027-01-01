"""Keep passenger identity stable between complete and selective builds.
Redistribution is limited to actors with matching clearances, stance and role.
"""
from inside.core import *
from inside.studio import Dressed

FAMILIES=[
('Concierge',0),('Dispatch',0),('Dispatch',1),('PhoneGuest',0),('PhoneGuest',1),
('Reader',0),('Reader',1),('Photographer',1),('PhoneGuest',2),('PhoneGuest',3),
('Reader',2),('Reader',4),('Reader',3),('PhoneGuest',4),('PhoneGuest',2),
('Reader',4),('PhoneGuest',3),('PhoneGuest',1)]
SEATED=[i for i,(kind,j) in enumerate(FAMILIES) if j>=2]

def spread(config,keys,meshes):
    allmeshes=config['meshes']
    pool=[p for record in allmeshes if record['name'] in keys for p in record['placements']]
    pool.sort()
    # Shuffle the assignment rather than the world positions. Re-running
    # cast.py will neither accumulate extra people nor reshuffle the gate staff.
    random.Random(77342+sum(map(ord,keys[0]))).shuffle(pool)
    assert len(pool)>=len(keys),keys
    for j,k in enumerate(keys):
        obj=meshes[k]
        obj['placements']=sorted(pool[j::len(keys)])
        pos=next((i for i,m in enumerate(allmeshes) if m['name']==k),None)
        if pos is None:allmeshes.append(obj)
        else:allmeshes[pos]=obj

def refresh():
    inside=OUT/'Interior.json'
    config=json.loads(inside.read_bytes())
    original={m['name']:m for m in config['meshes']}
    sc=Scene('Extra')
    groups=defaultdict(list)
    for i,(kind,j) in enumerate(FAMILIES):
        nm='Inside/Kit/Variant%d_people'%i
        source='Inside/Kit/%s%d_people'%(kind,j)
        Dressed(kind,j,False,i+1).render(sc.prefab(nm,'WalkPeople',original[source]['dist']))
        groups[source].append(nm)
    sc.flush()
    original.update({m['name']:m for m in sc.output})
    for k,names in groups.items():spread(config,[k,*names],original)
    file_json(inside,config)
    fleet=OUT/'Flightline.json'
    config=json.loads(fleet.read_bytes())
    sc=Scene('Ramp')
    keys=['Fleet/NPC_GroundCrew'+k for k in ('','1','2')]
    for i,k in enumerate(keys):
        Dressed('Ramp',i).render(sc.prefab(k,'WalkPeople',126))
    sc.flush()
    spread(config,keys,{m['name']:m for m in sc.output})
    file_json(fleet,config)
    print('Added',len(FAMILIES),'identities and',len(keys),'ramp looks',flush=True)
