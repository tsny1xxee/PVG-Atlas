"""Finalize archive checks after launching a newly extracted copy of the game."""
import json
import re
from pathlib import Path
from argparse import ArgumentParser
from walk_archive import sha

root=Path(__file__).resolve().parents[1]
qa=root/'Survey/Inside'
def finalize(ed,verify,reopen=False):
    target=root/ed
    extracted=qa/verify
    binaries=extracted/('PVG_'+ed)
    edit=extracted/'PVG_Real'
    checks=[]
    for k in ('win','edit'):
        check=json.loads((qa/(ed+'_archive_'+k+'.json')).read_bytes())
        assert check['testzip']=='ok' and check['verified_after_unpack']==check['entries']-1
        assert sha(target/check['zip'])==check['sha256']
        checks.append(check)
    build=json.loads((qa/(ed+'Evidence.json')).read_bytes())
    for item,digest in build['build']['sha256'].items():
        assert sha(binaries/item)==digest
    assert sha(edit/'PVGAtlas/Content/PassengerData/PVG_Ground.bin')==build['ground_sha256']
    game=(root/'Renders'/(ed+'Unzip')/'engine.log').read_text(encoding='utf-8-sig',errors='replace')
    assert 'PVG_COMPLETE failures=0' in game and 'PVG_SURFACE samples=%d errors=0'%build['samples'] in game
    assert 'Fatal error' not in game and 'PVG_DOOR doors=24 failures=0' in game
    count=len(re.findall(r'PVG_FOOT \S+ PASS',game))
    assert count==len(build['ground'])
    result=dict(archives=checks,win64_ground=count,reference_samples=build['samples'],doors=24,
                verified_build_files=len(build['build']['sha256']),source_collision_sha256=build['ground_sha256'])
    if ed in ('WalkMetro','WalkBoard'):
        riding=(root/'Renders'/(ed+'UnzipRide')/'engine.log').read_text(encoding='utf-8-sig',errors='replace')
        assert re.search(r'PVG_METRO_DONE failures=0 .*runs=8',riding)
        assert 'PVG_METRO_LINKS cars=160 faults=0 flights=16 faults=0' in riding
        assert 'Fatal error' not in riding and 'Ensure condition failed' not in riding
        journeys=re.findall(r'PVG_METRO_JOURNEY id=(\d+) .+stairs=2 trains=1 faults=0',riding)
        assert journeys==list('12345678')
        result.update(metro_journeys=len(journeys),escalator_directions=16,train_links=160)
        assert sha(edit/'Model/Interior.json')==build['metro']['clearance']['source']
        assert sha(edit/'PVGAtlas/Content/PassengerData/PVG_Walk.json')==build['metro']['clearance']['walk']
        for name,digest in build['screens'].items():assert sha(binaries/'画面'/name)==sha(edit/'画面'/name)==digest
        result['win64_metro']=len(re.findall(r'PVG_METRO \S+ PASS',riding))
        assert result['win64_metro']==len(build['metro']['checks'])
    if ed=='WalkBoard':
        run=(root/'Renders'/(ed+'UnzipAir')/'engine.log').read_text('utf-8-sig',errors='replace')
        assert 'Fatal error' not in run and 'Ensure condition failed' not in run
        assert re.search(r'PVG_BOARD_DONE failures=0 .*runs=143',run)
        flights=re.findall(r'PVG_BOARD_RUN (\S+) .* PASS distance=',run)
        keys=re.findall(r'PVG_BOARD_KEY (\S+) PASS',run)
        assert len(set(flights))==len(flights)==143 and keys==build['boarding']['keyboard']
        assert sha(edit/'PVGAtlas/Content/PassengerData/PVG_Boarding.json')==build['boarding']['sha256']
        trips=re.findall(r'PVG_BOARD_TRANSFER (\S+) PASS .+rides=1 stairs=2',run)
        assert trips==[r['gate'] for r in build['boarding']['transfers']]
        sounds={w.name:sha(w) for w in (edit/'PVGAtlas/Content/PassengerData').glob('*.wav')}
        assert len(sounds)==17 and sounds==build['boarding']['sound']['files']
        result.update(unchanged_sound_files=len(sounds),boarding=len(flights),end_to_end=trips,keyboard=len(keys),source_boarding_sha256=build['boarding']['sha256'])
    sums=''.join(x['sha256']+'  '+x['zip']+'\n' for x in checks)
    if ed=='WalkBoard':
        for label in ('video','through'):
            film=build['boarding'][label]
            digest=sha(target/film['name'])
            assert digest==film['sha256'].lower()
            result[label+'_sha256']=digest
            sums+=digest+'  '+film['name']+'\n'
    if reopen:
        assert ed=='WalkBoard'
        for model,report in [('ue','verify.py.log'),('blender','BoardBlenderCheck.log')]:
            opened=json.loads((edit/'Survey'/(model+'_reopen.json')).read_bytes())
            live=json.loads((root/'Survey'/(model+'_reopen.json')).read_bytes())
            proof=(edit/'Survey'/report).read_text('utf-8-sig',errors='replace')
            assert ('PVG SAVED MODEL VERIFIED '+model) in proof and opened['digest'] in proof
            assert opened['pass'] and opened['digest']==build['metro']['geometry']
            assert not re.search('Traceback \\(most recent call last\\)|Fatal error|Failed to compile Material',proof)
            keys=['mesh_total','placements','triangles']+(['camera_total','vertices'] if model=='blender' else ['instances','lods'])
            assert all(opened[k]==live[k] for k in keys)
            result[model+'_reopened']={k:opened[k] for k in keys+['digest','pass']}
        asset_count=sum(1 for _ in (edit/'PVGAtlas/Content/Atlas/Geometry').rglob('*.uasset'))
        assert asset_count==opened['mesh_total']
        result['editable_meshes']=asset_count
        for file in ('使用说明.txt','核验记录.md','漫游指南.html','空间依据.md'):
            assert sha(edit/file)==sha(binaries/file)==sha(target/file)
        result['shared_documents']=4
        browser=json.loads((qa/(ed+'UnzipBrowser.json')).read_bytes())
        assert [x['width'] for x in browser]==[1440,920,390]
        for x,y in zip(browser,build['browser'],strict=True):
            assert not x['errors'] and not x['result']['lineErrors']
            assert all(x['result'][k]==y['result'][k] for k in ['counts','links','night','cabins','routeChecks'])
        result['offline_guide_widths']=[x['width'] for x in browser]
        announcements=dict(Start='pa_welcome',belt28='pa_bags',Wuzhou='pa_path',S2_G171='pa_gate',Porcelain='')
        for site,expected in announcements.items():
            path=qa/('Notice_'+site+'.log')
            assert path.stat().st_mtime>(target/'Windows/PVGAtlas/Binaries/Win64/PVGAtlas.exe').stat().st_mtime
            log=path.read_text('utf-8-sig',errors='replace')
            assert 'PVG_AMBIENCE PCM=17' in log and 'LogExit: Exiting' in log
            assert re.search(r'PVG_ENTER \d+ \S+ '+site+' ',log)
            assert re.findall(r'PVG_NOTICE (pa_\w+)',log)==([expected] if expected else [])
        result['announcement_tests']=announcements
    (target/'SHA256SUMS.txt').write_text(sums,'utf8')
    (target/'解压复测.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('edition',choices=['WalkGround','WalkMetro','WalkBoard'])
    p.add_argument('verify',help='Same directory name passed to walk_archive.py --verify')
    p.add_argument('--reopen',action='store_true',help='Check the model reports and logs generated by reopening both unpacked projects')
    args=p.parse_args()
    if not args.verify.isalnum():p.error('Invalid name')
    finalize(args.edition,args.verify,args.reopen)
