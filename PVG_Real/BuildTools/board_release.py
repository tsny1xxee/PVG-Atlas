"""Verify runtime boarding routes, portraits and the walk-through recording."""
from pathlib import Path
import json
import re
import shutil
from collections import Counter
import board_guide
import metro_release
from plus_report import log,sha

root=Path(__file__).resolve().parents[1]
qa=root/'Survey/Inside'
ed='WalkBoard'
def get(name):return json.loads((qa/(name+'.json')).read_bytes())
def folder(k):return root/'Renders'/(ed+k)
def photos():
    metro_release.photos(ed)
    out=root/ed/'画面'
    selection={
     'window':('Trip','08_Seated'),'登机口':5000,'检票':5001,'连廊':5003,'廊桥':5005,'舱门':5006,'乘务员':5014,'客舱':5009,
     '选座':('Air','03_cabin_map'),'靠窗':5051,'卫星厅登机':5060,'候机旅客':6003,'阅读':6082,
     '耳机':6083,'咖啡':6084,'地勤':6075,'乘务员侧面':5054,'客舱入口':5007,'靠窗座位':5015,
     '舱内过道':5010,'地勤近景':6315,'候机区':6085,'廊桥地图':('Air','07_bridge_map'),
     '夜间廊桥':('JetNight','PVG_5005'),'夜间客舱':('JetNight','PVG_5009'),
     '夜间舷窗':('JetNight','PVG_5051'),'S1登机口':5040,'C919入口':5047,'C919廊桥':5045,
     '卫星厅舱门':5067,'机内视角':5018,'候机阅读':6006,'候机听歌':6086,'旅客近景':6069}
    selection.update({board_guide.night_name(name):('JetNight','PVG_'+str(view)) for name,view in board_guide.NIGHT.items()})
    assert set(s[0] for s in board_guide.BOARD+board_guide.PEOPLE)<=set(selection)
    for k,ref in selection.items():
        group,name=('Jet','PVG_'+str(ref)) if isinstance(ref,int) else ref
        src=folder(group)/(name+'.png')
        with src.open('rb') as f:head=f.read(24)
        assert head.startswith(b'\x89PNG') and int.from_bytes(head[16:20],'big')>=1280,k
        dest=out/(k+'.png')
        if not dest.exists() or sha(src)!=sha(dest):shutil.copyfile(src,dest)
    print('Screens',len(list(out.glob('*.png'))))

def check_film(path,video,through=False):
    msg=log(path,'PVG_BOARD_FILM_DONE frames=%d faults=0'%video['frames'])
    assert 'PVG_BOARD_DONE failures=0' in msg and 'Ensure condition failed' not in msg
    samples=[(int(n),int(stage),float(b),float(t)) for n,stage,b,t in re.findall(
        r'PVG_BOARD_FILM frame=(\d+) phase=(-?\d+) lane=-?\d+ state=-?\d+ gaze=[\d.-]+ bow=([\d.-]+) turn=([\d.-]+)',msg)]
    assert [r[0] for r in samples]==list(range(0,video['frames'],10))
    phases=[-1,1,2] if through else list(range(6))
    assert list(dict.fromkeys(r[1] for r in samples))==phases
    connections={}
    if through:
        stops=re.findall(r'PVG_THROUGH frame=(\d+) arrived=(\S+) stairs=(\d+) trains=(\d+)',msg)
        assert [(s,t) for _,_,s,t in stops]==[('1','0'),('1','1'),('2','1')]
        assert 'PVG_THROUGH frame=%d seat=6A gate=H105'%video['frames'] in msg
        connections={k:int(n) for k,(n,_,_,_) in zip(('T1_B1','S1_B1','S1_H'),stops)}
        connections['H105']=int(re.search(r'PVG_THROUGH frame=(\d+) gate=H105',msg)[1])
        assert list(connections.values())==sorted(set(connections.values()))
        assert connections['H105']<video['frames']
    peak=max(samples,key=lambda s:s[2])
    assert peak[1]==1 and peak[2]>=.8 and abs(peak[3])>.1
    assert any(n<peak[0] and p==1 and b<.01 and abs(t)<.01 for n,p,b,t in samples)
    assert any(n>peak[0] and p==1 and b<.01 and abs(t)<.01 for n,p,b,t in samples)
    return dict(samples=len(samples),sample_stride=10,peak_frame=peak[0],peak_seconds=round(peak[0]/video['fps'],3),
                nod_weight=peak[2],turn=peak[3],phase_start={str(p):min(r[0] for r in samples if r[1]==p) for p in phases},connections=connections)

def metrics():
    msg=log(folder('Air')/'engine.log','PVG_BOARD_DONE failures=0')
    assert not re.search(r'Ensure condition failed|PVG_BOARD_FAIL|Set new viewmode: (Lit_DetailLighting|ShaderComplexity)',msg)
    result=re.search(r'PVG_BOARD_DONE failures=0 frames=(\d+) runs=143 samples=(\d+)',msg)
    checks=re.findall(r'PVG_BOARD_KEY (\S+) PASS',msg)
    journeys=re.findall(r'PVG_BOARD_RUN (\S+) (.+?) PASS distance=([.\d]+) vertical=([.\d]+)',msg)
    assert result and int(result[2])>180000 and len(checks)==len(set(checks))>=30
    assert len(journeys)==len({g for g,_,_,_ in journeys})==143
    data=root/'PVGAtlas/Content/PassengerData/PVG_Boarding.json'
    layout=json.loads(data.read_bytes())
    proof=get('BoardingProof')
    assert not proof['folds'] and proof['inventory']==layout['inventory']
    active=get('BoardClearance')
    assert active['sha256']==sha(data) and active['paths']==143 and not active['overlaps']
    assert active['stands']==103 and active['segments']>=2100
    assert proof['routes_by_terminal']==dict(T1=20,T2=46,S1=40,S2=37)
    trips=re.findall(r'PVG_BOARD_TRANSFER (\S+) PASS walk=([\d.]+) train=([\d.]+) rides=1 stairs=2 steps=(\d+)',msg)
    assert [t[0] for t in trips]==['H105','H183','G119','G171']
    assert all(1800.<float(t[2])<1930. and float(t[1])>100. for t in trips)
    transfers=[dict(gate=g,walk_m=float(w),rail_m=float(d),stairs=2,trains=1,steps=int(s)) for g,w,d,s in trips]
    routes={p['key']:p for p in layout['paths']}
    timetable=get('Timetable')['gates']
    assert len(routes)==proof['paths']==143 and len(layout['cabins'])==103 and len(get('Readers'))==142
    for g,model,walk,vertical in journeys:
        r=routes[g];typ=layout['cabins'][r['stand']]['type']
        assert model==layout['types'][typ]['name']
        assert r['flight']==timetable[g][0] and r['time']==timetable[g][3]
        assert float(walk)>30. and float(vertical)>=0.
    assert routes['10']['flight']=='MU1010'
    assert routes['H107']['group']==routes['H108']['group']
    for part in ('Jet','JetNight'):
        capture=log(folder(part)/'engine.log','PVG_SEQUENCE_DONE')
        assert 'Ensure condition failed' not in capture
    for row in get(ed+'Browser'):
        assert row['result']['counts']==[1261,18,143] and not row['result']['lineErrors']
        assert 'P1547' in row['terms']['MU1010']
        assert row['result']['cabins']==dict(models=7,stand=103,places=proof['inventory']['seats'],
              free=proof['access']['total']['available'],obstructed=proof['access']['total']['obstructed'],
              reserved=proof['access']['total']['reserved'],taken=proof['inventory']['guests'])
        assert len(row['result']['night'])==len(board_guide.NIGHT) and min(row['result']['night'])>=1280
    def recording(set_name,through):
        v=get(set_name)
        assert v['sha256'].lower()==sha(root/ed/v['name']) and v['bytes']==(root/ed/v['name']).stat().st_size
        assert v['source'].lower()==sha(root/ed/'Windows/PVGAtlas/Binaries/Win64/PVGAtlas.exe')
        assert v['frames']>=(2000 if through else 900) and v['fps']==30 and v['width']==1920 and v['height']==1080
        v['greeting']=check_film(root/'Renders'/set_name/'engine.log',v,through)
        if 'chapters' in v:
            times=[c['frame'] for c in v['chapters']]
            assert times==sorted(set(times)) and times[0]==0 and times[-1]<v['frames']
            assert len(times)==(13 if through else 8)
            assert re.fullmatch(r'[0-9a-f]{64}',v['stream_sha256'])
        return v
    video=recording('BoardFilm',False)
    through=recording('ThroughFilm',True)
    sound=get('BoardSoundReference')
    assert {w.name:sha(w) for w in data.parent.glob('*.wav')}==sound['files'] and len(sound['files'])==17
    people={}
    for name in ('Interior','Cabins','Flightline'):
        assets=json.loads((root/'Model'/(name+'.json')).read_bytes())['meshes']
        actors=[m for m in assets if m['material'] in ('WalkPeople','WalkPace')]
        groups=Counter(m['material'] for m in actors)
        people[name]=dict(variants=groups,instances=sum(len(m['placements']) for m in actors))
    assert people['Flightline']['instances']==128
    photos()
    return dict(proof=proof,clearance=active,transfers=transfers,keyboard=checks,sha256=sha(data),samples=int(result[2]),
                video=video,through=through,sound=sound,people=people,passed=[dict(gate=g,type=m,metres=float(w),vertical=float(h))
                for g,m,w,h in journeys])

if __name__=='__main__':photos()
