"""Validate the deployed game and collect evidence from its own QA logs."""
import argparse
import json
import re
import shutil
from pathlib import Path
from plus_report import log,sha,test,trips

root=Path(__file__).resolve().parents[1]
qa=root/'Survey/Inside'

def release(ed):
    out=root/ed
    game=out/'Windows'
    build='package_'+ed+'.log'
    log(root/'Survey'/build,'BUILD SUCCESSFUL')
    files=[game/'PVGAtlas.exe',game/'PVGAtlas/Binaries/Win64/PVGAtlas.exe',*sorted((game/'PVGAtlas/Content/Paks').glob('*'))]
    assert len(files)>=7
    def logs(name):return root/'Renders'/(ed+name)
    shots=logs('Settings')
    a=test(shots/'test.log','OPTIONS')
    b=test(shots/'restart.log','OPTIONS')
    c=test(root/'Survey'/('test_'+ed+'Views.log'),'CHECK')
    assert len(a)>=64 and len(b)==3 and len(c)>=25
    field=log(logs('Field')/'engine.log','PVG_COMPLETE failures=0')
    passed=re.findall(r'PVG_FOOT (\S+) PASS',field)
    sites=re.findall(r'PVG_SITE (\S+) tag=(\d+) z=([-\d.]+) xy_error=([\d.]+)',field)
    assert len(sites)>=23 and all(float(x[3])<.001 for x in sites)
    assert len(passed)>=60 and 'PVG_DOOR doors=24 failures=0' in field and 'viewpoints=64 failures=0' in field
    samples=json.loads((qa/'GroundSamples.json').read_bytes())
    mesh=json.loads((qa/'GroundMesh.json').read_bytes())
    assert 'PVG_SURFACE samples=%d errors=0'%samples['count'] in field
    assert mesh['sha256']==sha(root/'PVGAtlas/Content/PassengerData/PVG_Ground.bin')
    routes=log(logs('Routes')/'engine.log','PVG_SEQUENCE_DONE')
    path=re.search(r'PVG_ROUTE_CHECK ok=(\d+) failed=0 legs=(\d+) parts=(\d+) metres=(\d+)',routes)
    assert path and int(path[1])>15000
    if ed in ('WalkMetro','WalkBoard'):
        assert int(path[1])==15744
        assert 'PVG_DEPARTURE_CHECK gates=257 failed=0' in routes
        assert 'PVG_ENTRY_CHECK journeys=6142 failed=0' in routes
        assert 'PVG_RETURN_CHECK belts=44 journeys=2072 failed=0' in routes
    for src,dst in [('02_Time','时间设置'),('03_Movement','操作设置'),('10_FloorPlan','楼层图'),('11_Terminals','室内观景'),
                    ('12_Viewpoints','机场外景'),('13_Airfield','全场地图'),('14_Places','旅客地点')]:
        shutil.copyfile(shots/(src+'.png'),out/'画面'/(dst+'.png'))
    for src,dst in [('01_Runway','跑道'),('05_Taxi','滑行道'),('06_Apron','停机坪'),('07_Road','楼前道路'),
                    ('08_Grass','草地'),('15_T1Pier','T1屋顶'),('11_S1','S1屋顶'),('13_Bridge','高架'),('03_Controls','室外操作')]:
        shutil.copyfile(logs('Field')/(src+'.png'),out/'画面'/(dst+'.png'))
    if ed in ('WalkMetro','WalkBoard'):
        import metro_release
        metro=metro_release.metrics(ed)
    if ed=='WalkBoard':
        import board_release
        boarding=board_release.metrics()
    data=dict(build={'log':build,'sha256':{i.relative_to(game).as_posix():sha(i) for i in files}},
              interactive=a,reload=b,airfield=c,ground=passed,
              measurements=re.findall(r'PVG_DYNAMICS (.*)',field),site_tests=sites,
              samples=samples['count'],doors=24,ground_sha256=mesh['sha256'],walk=trips(ed+'Trip'),follow=trips(ed+'Guide'),
              routes=dict(ok=int(path[1]),failed=0,legs=int(path[2]),parts=int(path[3]),metres=int(path[4])),
              browser=json.loads((qa/(ed+'Browser.json')).read_bytes()),screens={p.name:sha(p) for p in (out/'画面').glob('*.png')})
    if ed in ('WalkMetro','WalkBoard'):data['metro']=metro
    if ed=='WalkBoard':data['boarding']=boarding
    (qa/(ed+'Evidence.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    print('Verified',ed,'inputs',len(a),'ground',len(passed),'samples',data['samples'],'walk',data['walk']['metres'],
          'auto',data['follow']['metres'],'routes',data['routes']['ok'],'shots',len(data['screens']))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('edition',choices=['WalkGround','WalkMetro','WalkBoard'])
    release(ap.parse_args().edition)
