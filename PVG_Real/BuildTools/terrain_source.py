"""Read a public Copernicus colour composite for terrain sampling only. No remote dependencies in the viewer."""
from pathlib import Path
import requests, json,sys,os
import rasterio as rio
from rasterio.windows import Window
from pyproj import Transformer
from urllib.parse import urlsplit
os.chdir(Path(__file__).resolve().parents[1])
j=json.load(open('Data/planetary.json'))['features'][1]
url=j['assets']['visual']['href']
assert url.startswith('https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/51/R/UQ/')
def get():
    r=requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign',params={'href':url},timeout=26)
    if r.status_code!=200:raise RuntimeError('public STAC signing service '+str(r.status_code))
    target=r.json()['href']
    assert target.split('?')[0]==url
    r=requests.get(target,headers={'Range':'bytes=0-511'},timeout=30)
    print('public data check',r.status_code,len(r.content),r.headers.get('content-range'),flush=True)
    if r.status_code!=206:raise RuntimeError('public file unavailable')
    with rio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='3',GDAL_HTTP_RETRY_DELAY='2', GDAL_HTTP_CONNECTTIMEOUT='12', GDAL_HTTP_TIMEOUT='85',CPL_VSIL_CURL_USE_HEAD='NO',GDAL_HTTP_MULTIPLEX='YES',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES'):
        with rio.open('/vsicurl/'+target) as src:
            x,y=Transformer.from_crs(4326,src.crs,always_xy=True).transform(121.805,31.14)
            row,col=src.index(x,y)
            print('grid',src.crs,src.width,src.height,src.block_shapes,'centre',row,col,flush=True)
            win=Window(col-1650,row-1650,3300,3300)
            q=src.read([1,2,3],window=win)
            if not q[:,:].any() or not q[:,1650,1650].any():raise ValueError('No coverage')
            with rio.open('Data/Estuary.tif','w',driver='GTiff',width=q.shape[2],height=q.shape[1],count=3,dtype=q.dtype,crs=src.crs,transform=src.window_transform(win),tiled=True,compress='deflate') as d:d.write(q)
            print('terrain extracted',q.shape,flush=True)
    Path('Data/TerrainSource.json').write_text(json.dumps({'id':j['id'],'source':url,'credit':'Contains modified Copernicus Sentinel data 2026. Microsoft Planetary Computer','acquired':j['properties']['datetime']},indent=1),encoding='utf8')
if __name__=='__main__':
    try:get()
    except Exception as e:
        print(type(e).__name__,str(e).split('?')[0][:290],flush=True)
        sys.exit(1)
