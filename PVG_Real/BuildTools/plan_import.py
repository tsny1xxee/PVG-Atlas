"""Import the orthographic project map. Can also be executed separately in the editor commandlet."""
import unreal as u, pathlib,hashlib
def plan():
    root=pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent
    texfile=root/'Model'/'PVG_Plan.png'
    digest=hashlib.sha256(texfile.read_bytes()).hexdigest()
    path='/Game/Atlas/Display/PVG_Plan'
    sig=root/'Survey'/'plan.sha256'
    if sig.exists() and sig.read_text('utf8')==digest and u.EditorAssetLibrary.does_asset_exist(path):return
    task=u.AssetImportTask()
    for k,v in dict(filename=str(texfile),destination_path='/Game/Atlas/Display',
          destination_name='PVG_Plan',automated=True,replace_existing=True,save=True).items():
        task.set_editor_property(k,v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=u.EditorAssetLibrary.load_asset(path)
    assert tex is not None
    tex.set_editor_property('srgb',True)
    tex.set_editor_property('never_stream',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
    assert u.EditorAssetLibrary.save_loaded_asset(tex,only_if_is_dirty=False)
    sig.write_text(digest,'utf8')
    u.log('PVG MAP IMPORTED')
plan()
