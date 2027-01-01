"""Collect verifiable measurements and package rendered station views."""
from collections import Counter
from pathlib import Path
import json
import re
import shutil
from plus_report import log,sha

root=Path(__file__).resolve().parents[1]
qa=root/'Survey/Inside'

def get(name):return json.loads((qa/(name+'.json')).read_bytes())

def photos(ed='WalkMetro'):
    # The guide uses actual images from the current Win64 binary.
    out=root/ed/'画面'
    out.mkdir(exist_ok=True,parents=True)
    for folder,src,dest in [('Day',1756,'s1'),('Day',1462,'hub'),('Day',1601,'porcelain'),('Day',1672,'whale'),
                            ('Day',1676,'family'),('Day',131,'belt'),('Sunset',156,'s2'),('Sunset',100,'T1黄昏'),
                            ('Night',2125,'night'),('Night',2287,'夜间站厅'),('Night',174,'夜间车厢')]:
        shutil.copyfile(root/'Renders'/(ed+folder)/('PVG_%02d.png'%src),out/(dest+'.png'))
    for a,b in [('01_Runway','跑道'),('05_Taxi','滑行道'),('06_Apron','停机坪'),('07_Road','楼前道路'),
                ('08_Grass','草地'),('15_T1Pier','T1屋顶'),('11_S1','S1屋顶'),('13_Bridge','高架'),
                ('14_Under','桥下'),('16_ApronNight','夜间机坪'),('10_T2','T2屋顶'),('12_S2','S2屋顶')]:
        shutil.copyfile(root/'Renders'/(ed+'Field')/(a+'.png'),out/(b+'.png'))
    for source, target in [('1_04_Down','扶梯下行'),('1_04b_Lower','扶梯出口'),('1_06_Platform','西线站台门'),
                           ('1_07_Doors','车门联动'),('1_09_Rail','西线行驶'),('1_10_Arrive','抵达S1'),
                           ('1_11_Up','S1上行扶梯'),('2_04_Down','东线扶梯'),('2_09_Rail','东线行驶'),
                           ('3_05_Hall','西线国际站台'),('4_06_Platform','东线站台门'),('4_05_Hall','东线国际站台')]:
        shutil.copyfile(root/'Renders'/(ed+'Ride')/(source+'.png'),out/(target+'.png'))
    for shot,target in [(100,'t1'),(101,'t2'),(174,'西线车厢'),(176,'rail'),(2286,'T1扶梯'),(2287,'T1站厅'),
                        (2288,'T1问讯'),(2289,'T1饮水'),(2290,'T1国际入口'),(2291,'T1国际站厅'),
                        (2294,'S1返程'),(2295,'S1出站'),(2296,'S1站厅'),(2298,'S1国际出站'),
                        (2300,'T2扶梯'),(2301,'T2站厅'),(2302,'T2问讯'),(2304,'T2国际入口'),
                        (2306,'S2返程'),(2307,'S2出站'),(2308,'S2站厅'),(2310,'S2国际出站')]:
        shutil.copyfile(root/'Renders'/(ed+'Stations')/('PVG_%02d.png'%shot),out/(target+'.png'))

def metrics(ed='WalkMetro'):
    msg=log(root/'Renders'/(ed+'Ride')/'engine.log','PVG_METRO_DONE failures=0')
    assert not re.search(r'Ensure condition failed|Set new viewmode: (Lit_DetailLighting|ShaderComplexity)',msg)
    # Signs on one car can use several texture sheets. Count the actual
    # movable pieces, then verify platform, carriage and door totals separately.
    groups=Counter();station_parts={}
    for m in json.loads((root/'Model/Interior.json').read_bytes())['meshes']:
        if m['prefab'] and not m.get('placements'):continue
        hit=re.match(r'^Inside/([^/]+)/APM(Gate|Door|Cab|Step)',m['name'])
        if not hit:continue
        level,part=hit.groups()
        if part=='Cab' and m['material'].startswith('Way'):part='sign'
        groups[part]+=1
        station_parts.setdefault(level,Counter())[part]+=1
    assert set(station_parts)=={'T1B','S1B','T2B','S2B'}
    for station,record in station_parts.items():
        assert (record['Gate'],record['Door'],record['Step'])==(8,8,4)
        assert record['Cab']==14 and record['sign']>=4
    moving=groups['Gate']+groups['Door']+groups['Cab']+groups['sign']
    assert f"PVG_SHUTTLE groups={moving} flights={groups['Step']} lights=5" in msg
    assert groups['Step']==16 and moving==(142 if ed=='WalkBoard' else 136)
    assert 'PVG_METRO_LINKS cars=160 faults=0 flights=16 faults=0' in msg
    assert 'runs=8 shots=96' in msg
    checks=re.findall(r'PVG_METRO (\S+) PASS',msg)
    runs=re.findall(r'PVG_METRO_JOURNEY id=(\d+) foot=([\d.]+) rail=([\d.]+) stairs=2 trains=1 faults=0',msg)
    assert len(checks)>=60 and [r[0] for r in runs]==list('12345678')
    assert all(1800<float(r[2])<1930 for r in runs)
    net=get('Routes')
    assert net['components']==1 and net['stops']==1312 and net['landings']==362
    assert not any(get('WalkQA')[k] for k in ('unreachable','overlaps','dead_links'))
    assert get('WalkSurface')['totals']['conflicts']==0
    assert not any(get(k) for k in ('Audit','Overhang','Fixtures')) and not get('StaticInstances')['floors']
    assert not get('PeopleQA')['crossings']
    assert len(get('Metro')['shafts'])==8 and len(get('Metro')['publicLocations'])==26
    assert sum(x['type']!='view' for x in get('Index'))==1261
    assert Counter(x['kind'] for x in get('Links'))==dict(train=160,stairs=78,lift=124)
    clearance=get('MetroClearance')
    assert clearance['source']==sha(root/'Model/Interior.json')
    assert clearance['walk']==sha(root/'PVGAtlas/Content/PassengerData/PVG_Walk.json')
    assert not clearance['overlaps'] and clearance['lanes']==16 and clearance['tracks']==4
    ue,blender,audit=[json.loads((qa.parent/(k+'.json')).read_bytes()) for k in ('ue_reopen','blender_reopen','audit')]
    assert ue['pass'] and blender['pass'] and ue['digest']==blender['digest']==audit['digest']
    assert ue['placements']==blender['placements'] and blender['camera_total']==161
    pairs=log(qa/'AllPairs.log','PVG_MATRIX_DONE')
    assert 'PVG_DEPARTURE_CHECK gates=257 failed=0' in pairs
    matrix={}
    for kind in ('ENTRY_CHECK','RETURN_CHECK','MATRIX_RAIL','MATRIX_DONE'):
        line=re.search(r'PVG_'+kind+r' ([^\r\n]+)',pairs)[1]
        matrix[kind]={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)(?=\s|$)',line)}
    assert all(matrix[k]['failed']==0 for k in ('ENTRY_CHECK','RETURN_CHECK','MATRIX_DONE'))
    assert matrix['RETURN_CHECK']['belts']==44 and matrix['MATRIX_RAIL']['detours']==0
    assert matrix['MATRIX_DONE']['ok']==net['stops']**2
    assert matrix['MATRIX_DONE']['goals']==matrix['MATRIX_DONE']['origins']==net['stops']
    browser=get(ed+'Browser')
    assert {c['width'] for c in browser}=={1440,920,390}
    for c in browser:
        page=c['result']
        assert not c['errors'] and page['overflow']==0
        assert len(page['widths'])==(56 if ed=='WalkBoard' else 40) and min(page['widths'])>=1280 and len(page['links'])==7
        assert [g[1] for g in page['routeChecks']]==(([10,6] if ed=='WalkBoard' else [])+[11,10,10,9])
        assert 'P2295' in c['terms']['T1S1'] and 'P2307' in c['terms']['T2S2']
    stations=log(root/'Renders'/(ed+'Stations')/'engine.log','PVG_SEQUENCE_DONE')
    assert len(re.findall(r'PVG_SHOT \d+ ',stations))==27
    docs=(root/ed/'漫游指南.html').read_text('utf8')
    for s in get('Metro')['publicLocations']:assert s in docs
    photos(ed)
    return dict(checks=checks,parts=station_parts,movable_groups=moving,car_links=160,escalators=16,shafts=8,clearance=clearance,matrix=matrix,
                journeys=[dict(id=int(n),foot=float(a),rail=float(b),stairs=2,trains=1,faults=0) for n,a,b in runs],
                geometry=ue['digest'],cameras=blender['camera_total'],placements=ue['placements'])

if __name__=='__main__':photos()
