"""Offline passenger handoff. Select explicit inputs, check ZIP CRCs and original bytes."""
import argparse, hashlib, json, os, shutil, zipfile
from pathlib import Path
import archive

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Walk'
WIN=OUT/'Windows'
PLUS=False
EDITION=""
QA=ROOT/'Survey'/'Inside'
DOCS=('使用说明.txt','空间依据.md','核验记录.md','漫游指南.html')
PROOFS=('Amenities Audit Barriers BoardingAlignment Fixtures Index Links Overhang PeopleQA Routes Seats '
        'Sounds StaticInstances Timetable WalkQA WalkSurface lightfield signage GuideBrowser GuideImages Film Evidence').split()
TITLES={'win':('PVG_Walk_Win64','PVG_Walk'),'edit':('PVG_Walk_Source','PVG_Real')}
def sha(f):
    with f.open('rb') as t:return hashlib.file_digest(t,'sha256').hexdigest()
def docs(extended):
    folder=OUT if (OUT/DOCS[0]).is_file() else ROOT
    for k in (*DOCS,*(['工程说明.md','场地资料.md'] if extended else [])):yield folder/k,Path(k)
    for img in sorted((folder/'画面').glob('*.png')):yield img,img.relative_to(folder)
def runtime():
    evidence=json.loads((QA/((EDITION+'Evidence.json') if EDITION else 'PlusEvidence.json' if PLUS else 'Evidence.json')).read_bytes())
    build=evidence['build']
    assert 'BUILD SUCCESSFUL' in (ROOT/'Survey'/build['log']).read_text('utf-8-sig')
    for rel, digest in build['sha256'].items():
        assert sha(WIN/rel)==digest,rel
    for f,dst in docs(False):
        g=WIN/dst;g.parent.mkdir(parents=True,exist_ok=True)
        if not g.exists() or sha(f)!=sha(g):shutil.copyfile(f,g)
    for f in sorted(WIN.rglob('*')):
        name=f.relative_to(WIN)
        if not f.is_file() or 'Saved' in name.parts or name.suffix in ('.log','.pdb','.dmp','.bak'):continue
        if len(name.parts)==1 and f.name.startswith('Manifest_'):continue
        yield f,name
def source():
    if EDITION in ('WalkMetro','WalkBoard'):
        # The editor can retain old iterations of station and train meshes after a bake.
        # Only the geometry for the current model belongs in this project.
        active={item['name'].casefold() for item in json.loads((ROOT/'Model/Interior.json').read_bytes())['meshes']}
        assert len(active)>1000
        for f in sorted((ROOT/'Model/BeforeShafts').rglob('*')):
            if f.is_file() and f.suffix in ('.pvg','.json'):yield f,f.relative_to(ROOT)
    if EDITION=='WalkBoard':
        # Use the same manifest that was checked by both editors. Keep generated
        # source meshes, but leave unreferenced trial UE imports out of the ZIP.
        from validation import manifest,fingerprint
        used=manifest()
        assert fingerprint(used)==json.loads((ROOT/'Survey/ue_reopen.json').read_bytes())['digest']
        active={k.casefold() for k in used}
        assert all((ROOT/'PVGAtlas/Content/Atlas/Geometry'/(k+'.uasset')).is_file() for k in used)
        f=ROOT/'BuildTools/board_guide_check.cjs'
        yield f,f.relative_to(ROOT)
    for f,rel in archive.source():
        if EDITION in ('WalkMetro','WalkBoard') and rel.as_posix().casefold().startswith(
                'pvgatlas/content/atlas/geometry/' if EDITION=='WalkBoard' else 'pvgatlas/content/atlas/geometry/inside/'):
            if rel.suffix=='.uasset' and Path(*rel.parts[4:]).with_suffix('').as_posix().casefold() not in active:continue
        if rel.suffix in ('.md','.txt') and len(rel.parts)==1:continue
        if rel.parts[0]=='Survey' and rel.stem.startswith('archive_'):continue
        yield f,rel
    for path,pattern in [('BuildTools/inside','*.py'),('BuildTools','archive.py'),('BuildTools','walk_guide.html'),
                         ('PVGAtlas/Content/PassengerData','*'),('Model','PVG_Way*.png'),
                         ('Model','PVG_Indirect.png'),('Data/Passenger','*.json'),
                         ('Data/Passenger','*.glb'),('Data/Passenger','S_*.wav'),('Data/Passenger/Audio','*.wav')]:
        for f in sorted((ROOT/path).glob(pattern)):
            if f.is_file():yield f,f.relative_to(ROOT)
    for name in PROOFS:
        f=QA/(name+'.json');yield f,f.relative_to(ROOT)
    if EDITION:
        for name in ('GroundSamples.bin',):
            f=QA/name;yield f,f.relative_to(ROOT)
    yield from docs(True)
def data(f):
    if f.name=='DefaultEngine.ini':
        text=f.read_text('utf-8-sig').split('[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]')[0]
        return text.encode('utf8')
    if f.name=='PVGAtlasEditor.target':
        receipt=json.loads(f.read_bytes())
        # UBA deployment paths on the compile host are not needed by the editor.
        receipt['AdditionalProperties']=[q for q in receipt['AdditionalProperties'] if 'C:' not in str(q)]
        return json.dumps(receipt,ensure_ascii=False,indent=2).encode('utf8')
    return None
def make(which,verify):
    OUT.mkdir(exist_ok=True)
    stem,folder=TITLES[which]
    out=OUT/(stem+'.zip');part=out.with_suffix('.writing')
    records={};total=0
    required=(['PVGAtlas.exe','PVGAtlas/Binaries/Win64/PVGAtlas.exe','PVGAtlas/Content/Paks/PVGAtlas-Windows.ucas']
       if which=='win' else ['工程说明.md','PVGAtlas/PVGAtlas.uproject','PVGAtlas/Content/Airport/Pudong.umap',
       'PVGAtlas/Content/PassengerData/PVG_Routes.bin','PVGAtlas/Content/PassengerData/PVG_Walk.json',
       'Model/PVG_Atlas.blend','Model/Interior.json','BuildTools/inside/wardrobe.py',
       'PVGAtlas/Source/PVGAtlas/WalkFollow.cpp','Data/Passenger/S_pa_welcome.wav','Survey/Inside/Evidence.json'])
    if PLUS and which=='edit':
        required.extend(['PVGAtlas/Source/PVGAtlas/'+name for name in ('AtlasInterface.cpp','AtlasTravel.cpp','AtlasOptionsChecks.cpp','AtlasPreferences.h','AtlasPreferences.cpp','AtlasSettingsInput.cpp')])
        required.extend(['Survey/Inside/PlusEvidence.json','BuildTools/optionscheck.ps1'])
    if EDITION and which=='edit':
        required.extend(['PVGAtlas/Content/PassengerData/PVG_Ground.bin','Survey/Inside/GroundMesh.json',
                         'Survey/Inside/GroundSamples.bin','Survey/Inside/GroundSamples.json',
                         'Survey/Inside/'+EDITION+'Evidence.json','BuildTools/ground_mesh.py','BuildTools/ground_samples.py',
                         'BuildTools/groundcheck.ps1','PVGAtlas/Source/PVGAtlas/GroundMesh.cpp',
                         'PVGAtlas/Source/PVGAtlas/GroundWalk.cpp','PVGAtlas/Source/PVGAtlas/GroundChecks.cpp'])
    if EDITION in ('WalkMetro','WalkBoard'):
        if which=='edit':
            required.extend('PVGAtlas/Source/PVGAtlas/'+name for name in ('WalkMetro.cpp','WalkMetro.h','MetroChecks.cpp'))
            required.extend('BuildTools/'+name for name in ('inside/metro.py','inside/rolling.py','metro_clearance.py','metro_proof.py','metrocheck.ps1','metrofilm.ps1'))
            required.extend(['Survey/Inside/Metro.json','Survey/Inside/MetroClearance.json','Survey/Inside/MetroOpenings.json',
                             'Model/BeforeShafts/Aprons/Service_pads.pvg','Survey/Inside/'+EDITION+'Browser.json'])
        required.extend(['画面/扶梯下行.png','画面/西线车厢.png','画面/T1站厅.png','画面/S1出站.png','画面/T2站厅.png'])
    if EDITION=='WalkBoard':
        if which=='edit':
            required.extend('PVGAtlas/Source/PVGAtlas/'+name for name in ('WalkBoarding.cpp','WalkBoarding.h','BoardChecks.cpp','BoardParty.cpp','WalkPortrait.cpp','WalkCabin.cpp'))
            required.extend('BuildTools/'+name for name in ('boarding.py','jetway.py','cabin.py','people_ue.py','boarding_ue.py','boardcheck.ps1','boardfilm.ps1','board_gallery.ps1','film_chapters.py','boarding_proof.py','board_clearance.py','board_guide.py','seat_guide.py','board_guide_check.cjs','board_docs.py','board_release.py','inside/ensemble.py','inside/portrait.py','inside/studio.py','inside/airside.py'))
            required.extend(['PVGAtlas/Content/PassengerData/PVG_Boarding.json','Model/Cabins.json','Model/Jetways.json','Survey/Inside/BoardingProof.json','Survey/Inside/CabinLayout.json',
                             'Survey/Inside/BoardClearance.json','Survey/Inside/BoardSoundReference.json','Survey/Inside/BoardFilm.json','Survey/Inside/ThroughFilm.json','Survey/Inside/Readers.json',
                             'Survey/Inside/GateFootprints.json','BuildTools/validation.py','BuildTools/verify_release.py'])
        required.extend(['画面/登机口.png','画面/廊桥.png','画面/乘务员.png','画面/客舱.png','画面/选座.png'])
    required.extend(DOCS)
    pairs=runtime() if which=='win' else source()
    with zipfile.ZipFile(part,'w',allowZip64=True) as z:
        for p,rel in pairs:
            assert p.is_file() and '..' not in rel.parts and not rel.is_absolute(),str(p)
            name=rel.as_posix()
            if name in records:continue
            assert not any(k in rel.parts for k in ('Saved','Refs','AudioOriginal','Speech','__pycache__','packages'))
            assert p.suffix not in ('.log','.dat','.pdb','.bak','.dmp','.pyc')
            key=folder+'/'+name
            sanitized=data(p)
            if sanitized is not None:
                z.writestr(key,sanitized,compress_type=zipfile.ZIP_DEFLATED)
                digest=hashlib.sha256(sanitized).hexdigest()
            else:
                store=p.suffix.lower() in ('.ucas','.pak','.blend','.png','.tif','.pbf','.mp4')
                if EDITION and p.suffix.lower()=='.pak':store=False
                z.write(p,key,compress_type=zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED,compresslevel=2)
                digest=sha(p)
            total+=z.getinfo(key).file_size
            records[name]=digest
        assert all(k in records for k in required),[k for k in required if k not in records]
        assert len({k.lower() for k in records})==len(records)
        z.writestr(folder+'/SHA256SUMS.txt',''.join(v+'  '+k+'\n' for k,v in sorted(records.items())),compress_type=zipfile.ZIP_DEFLATED)
    print(stem,'written',len(records),'files',total,'bytes',flush=True)
    with zipfile.ZipFile(part) as z:
        assert z.testzip() is None
        for name in required:
            with z.open(folder+'/'+name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==records[name],name
        if verify:
            dest=QA/verify
            d=dest/folder
            assert not d.exists(),f'Please use a fresh verification folder for {d}'
            z.extractall(dest)
            for name,digest in records.items():
                assert sha(d/name)==digest,name
            assert len(list(n for n in d.rglob('*') if n.is_file()))==len(records)+1
    os.replace(part,out)
    info=dict(zip=out.name,size=out.stat().st_size,unpacked=total,entries=len(records)+1,
              sha256=sha(out),testzip='ok',verified_after_unpack=len(records) if verify else 0)
    (QA/((EDITION+'_archive_' if EDITION else 'plus_archive_' if PLUS else 'archive_')+which+'.json')).write_text(json.dumps(info,indent=2),'utf8')
    print(info,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('kind',choices=['win','edit','both'])
    ap.add_argument('--verify',help='optional fresh child directory of Survey/Inside')
    ap.add_argument('--plus',action='store_true',help='Build the WalkPlus edition with the settings and viewpoints modules')
    ap.add_argument('--edition',choices=('WalkGround','WalkMetro','WalkBoard'))
    args=ap.parse_args()
    if args.plus:
        PLUS=True
        OUT=ROOT/'WalkPlus'
        WIN=OUT/'Windows'
        PROOFS.append('PlusEvidence')
        TITLES={'win':('PVG_WalkPlus_Win64','PVG_WalkPlus'),'edit':('PVG_WalkPlus_Source','PVG_Real')}
    if args.edition:
        EDITION=args.edition
        PLUS=True
        OUT=ROOT/EDITION
        WIN=OUT/'Windows'
        PROOFS.extend(('PlusEvidence','GroundMesh','GroundSamples',EDITION+'Evidence'))
        if EDITION in ('WalkMetro','WalkBoard'):
            PROOFS.extend(('Metro','MetroClearance','MetroOpenings','WalkMetroBrowser'))
        if EDITION=='WalkBoard':
            PROOFS.remove('WalkMetroBrowser')
            PROOFS.extend(('BoardingProof','BoardSoundReference','BoardClearance','GateFootprints','CabinLayout','Readers','WalkBoardBrowser','BoardFilm','ThroughFilm'))
        TITLES={'win':('PVG_'+EDITION+'_Win64','PVG_'+EDITION),'edit':('PVG_'+EDITION+'_Source','PVG_Real')}
    if args.verify and (not args.verify.isalnum() or len(args.verify)>18):ap.error('Expected a short directory name')
    for kind in (['win','edit'] if args.kind=='both' else [args.kind]):make(kind,args.verify)
