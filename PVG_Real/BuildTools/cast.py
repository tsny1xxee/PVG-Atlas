"""Rebuild only the living characters and all their existing placement copies.
Fast art iteration. passenger.py performs a full, independent rebuild before release.
"""
from inside import kit as library
from inside.core import *
import shutil
def make():
    library.characters();S.flush()
    fresh={m['name'].split('/')[-1]:m for m in S.output if m['material'] in ('WalkPeople','WalkPace')}
    path=OUT/'Interior.json'
    config=json.loads(path.read_bytes())
    names=set();count=0
    for i,meta in enumerate(config['meshes']):
        if meta['material'] not in ('WalkPeople','WalkPace'):continue
        full=meta['name']
        k=full.split('/')[-1]
        if k.startswith('Variant'):continue
        if k.startswith('APMCab'):k=k[7:]
        source=fresh[k]
        if full!=source['name']:
            shutil.copyfile(OUT/'Geometry'/(source['name']+'.pvg'),OUT/'Geometry'/(full+'.pvg'))
        config['meshes'][i]=dict(source,name=full,placements=meta['placements'])
        names.add(k);count+=1
    for k,m in fresh.items():
        if k not in names:
            assert 'FlightCrew' in k,k
            config['meshes'].append(dict(m,placements=[]))
    file_json(path,config)
    from inside.ensemble import refresh
    refresh()
    print('Updated',len(fresh),'assemblies across',count,'meshes')
if __name__=='__main__':make()
