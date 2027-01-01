"""Create the local release evidence after testing the exact staged binaries."""
import hashlib, json, re, shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / 'WalkPlus'
win = out / 'Windows'
qa = root / 'Survey' / 'Inside'
shots = root / 'Renders' / 'PlusSettings'

def sha(p):
    with p.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()

def log(p, done):
    message = p.read_text('utf-8-sig',errors='replace')
    assert done in message and not re.search(r'PVG_.*? FAIL\b|PVG_WALK_STOP|Fatal error:|Failed to compile Material|\bError: ',message),p
    return message

def test(p, label):
    msg = log(p,'PVG_'+label+'_DONE failures=0')
    return re.findall(r'PVG_'+label+r' (\S+) PASS',msg)

def trips(name):
    msg = log(root/'Renders'/name/'engine.log','PVG_WALK_DONE failures=0')
    m = re.search(r'targets=(\d+) metres=([\.\d]+) captures=(\d+)',msg)
    expected=1261 if name.startswith(('WalkMetro','WalkBoard')) else 1235
    assert m and int(m[1])==32 and float(m[2])>13000 and f'PVG_PLACE_CODES tested={expected} faults=0' in msg
    assert 'PVG_WALK_STOP' not in msg
    assert 'PVG_AMBIENCE PCM=17' in msg and 'PVG_WALK_CHECK stereo-mix PASS' in msg
    return dict(targets=int(m[1]),metres=float(m[2]),captures=int(m[3]),changes=msg.count('PVG_BOARD '),
                passed=re.findall(r'PVG_WALK_CHECK (\S+) PASS',msg))

def main():
    build = 'package_WalkPlus.log'
    log(root/'Survey'/build,'BUILD SUCCESSFUL')
    files = [win/'PVGAtlas.exe',win/'PVGAtlas/Binaries/Win64/PVGAtlas.exe',*sorted((win/'PVGAtlas/Content/Paks').glob('*'))]
    assert len(files)>=7
    a = test(shots/'test.log','OPTIONS')
    b = test(shots/'restart.log','OPTIONS')
    c = test(root/'Survey/test_PlusViews.log','CHECK')
    assert len(a)>=64 and len(b)==3 and len(c)>=25
    events = re.findall(r'PVG_(?:MOTION|EXPOSURE) ([^\r\n]+)',(shots/'test.log').read_text('utf-8-sig'))
    pathlog = log(root/'Renders/PlusPath/engine.log','PVG_SEQUENCE_DONE')
    sample = re.search(r'PVG_ROUTE_CHECK ok=(\d+) failed=0 legs=(\d+) parts=(\d+) metres=(\d+)',pathlog)
    assert sample and int(sample[1])>15000
    for src,dst in [('02_Time','时间设置'),('03_Movement','操作设置'),('10_FloorPlan','楼层图'),('11_Terminals','室内观景'),
                    ('12_Viewpoints','机场外景'),('13_Airfield','全场地图'),('14_Places','旅客地点')]:
        shutil.copyfile(shots/(src+'.png'),out/'画面'/(dst+'.png'))
    checks = dict(build={'log':build,'sha256':{i.relative_to(win).as_posix():sha(i) for i in files}},
                  interactive=a,reload=b,airfield=c,measurements=events,walk=trips('PlusTravel'),follow=trips('PlusGuide'),
                  routes=dict(ok=int(sample[1]),failed=0,legs=int(sample[2]),parts=int(sample[3]),metres=int(sample[4])),
                  browser=json.loads((qa/'PlusGuideBrowser.json').read_bytes()),screens={p.name:sha(p) for p in (out/'画面').glob('*.png')})
    (qa/'PlusEvidence.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),'utf-8')
    print('Input',len(a),'restart',len(b),'airfield',len(c),'legs',checks['routes'])
    print('Walk and follow',[(checks[k]['targets'],checks[k]['metres'],checks[k]['changes']) for k in ['walk','follow']])
    print('Measured',events)

if __name__=='__main__':
    main()
