"""Write the two local handoff ZIPs from explicit inputs. Verify every ZIP member."""
from pathlib import Path
import hashlib, json, os, shutil, sys, zipfile, time
root=Path(__file__).resolve().parents[1]
out=root/'Delivery'
win=out/'Windows'
qa=root/'Survey'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def runtime():
    assert 'BUILD SUCCESSFUL' in (qa/'package_Delivery.log').read_text('utf-8-sig')
    for i in ['Packaged','Bootstrap']:
        text=(qa/('test_'+i+'.log')).read_text('utf-8-sig')
        assert text.count(' PASS')>=25 and 'PVG_CHECK_DONE failures=0' in text
    for doc in ['使用说明.txt','模型核验说明.md']:
        shutil.copyfile(out/doc,win/doc)
    for f in sorted(win.rglob('*')):
        if not f.is_file() or 'Saved' in f.relative_to(win).parts:continue
        yield f,f.relative_to(win)
def source():
    for k in ['PVGAtlas/Content/Airport','PVGAtlas/Content/Atlas','PVGAtlas/Source','PVGAtlas/Config','Data/Fleet']:
        for f in sorted((root/k).rglob('*')):
            if f.is_file():yield f,f.relative_to(root)
    for k in ['PVGAtlas/PVGAtlas.uproject','Data/PVG.geojson','Data/TerrainSource.json','Data/Estuary.tif','Data/shanghai-20261225.osm.pbf','Model/PVG_Atlas.blend','Model/PVG_Estuary.png','Model/PVG_Surface.png','Model/PVG_Plan.png']:
        yield root/k,Path(k)
    for name in ['PVGAtlasEditor.target','UnrealEditor-PVGAtlas.dll','UnrealEditor-PVGBuilder.dll','UnrealEditor.modules','UnrealEditor.uclasses']:
        f=root/'PVGAtlas/Binaries/Win64'/name
        yield f,f.relative_to(root)
    for d in sorted((root/'Model').glob('*.json')):
        if d.stem.startswith('_') or d.stem=='Calibration':continue
        yield d,d.relative_to(root)
        for mesh in json.loads(d.read_text('utf8'))['meshes']:
            name=mesh['name']
            f=root/'Model/Geometry'/(name+'.pvg')
            yield f,f.relative_to(root)
    for pattern in ['*.py','*.ps1','requirements.txt']:
        for p in sorted((root/'BuildTools').glob(pattern)):
            if p.name in ['archive.py','probe.py']:continue
            yield p,p.relative_to(root)
    for pattern in ['*.csv','*.wkb','*.json']:
        for f in sorted(qa.glob(pattern)):
            if f.stem in ['road_trial','local','ue_cache']:continue
            yield f,f.relative_to(root)
    for doc in ['使用说明.txt','模型核验说明.md','工程说明.md']:
        yield out/doc,Path(doc)
def make(key,stem,dirname,pairs):
    f=out/(stem+'.zip')
    tmp=out/(stem+'.writing')
    names=set();total=0
    with zipfile.ZipFile(tmp,'w',allowZip64=True) as z:
        for path,rel in pairs:
            name=dirname+'/'+rel.as_posix()
            assert path.is_file(),path
            assert '..' not in rel.parts and not rel.is_absolute()
            if name in names:continue
            names.add(name)
            total+=path.stat().st_size
            if rel.name=='DefaultEngine.ini':
                txt=path.read_text('utf-8-sig').split('[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]')[0]
                z.writestr(name,txt,compress_type=zipfile.ZIP_DEFLATED)
            else:
                z.write(path,name,compress_type=zipfile.ZIP_STORED if path.suffix in ['.blend','.ucas','.pak','.pbf','.png','.tif'] else zipfile.ZIP_DEFLATED,compresslevel=2)
    if key=='win':
        required=['PVGAtlas.exe','PVGAtlas/Binaries/Win64/PVGAtlas.exe','PVGAtlas/Content/Paks/PVGAtlas-Windows.ucas','使用说明.txt']
    else:
        required=['PVGAtlas/PVGAtlas.uproject','PVGAtlas/Content/Airport/Pudong.umap','Model/PVG_Atlas.blend','工程说明.md']
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        assert all(dirname+'/'+q in z.namelist() for q in required)
        for q in [x for x in required if x.endswith(('.exe','.blend','.umap','.ucas'))]:
            with z.open(dirname+'/'+q) as member:
                assert hashlib.file_digest(member,'sha256').hexdigest()==sha((win if key=='win' else root)/q)
    os.replace(tmp,f)
    payload=dict(zip=f.name,size=f.stat().st_size,unpacked=total,entries=len(names),sha256=sha(f),testzip='ok')
    (qa/('archive_'+key+'.json')).write_text(json.dumps(payload,indent=2),'utf8')
    print(payload,flush=True)
if __name__=='__main__':
    if 'win' in sys.argv:make('win','PVG_Atlas_Win64','PVG_Atlas',runtime())
    if 'edit' in sys.argv:make('edit','PVG_Atlas_Source','PVG_Real',source())
