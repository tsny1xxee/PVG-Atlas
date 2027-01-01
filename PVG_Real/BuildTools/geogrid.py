"""Project Copernicus grid into scene space. No web-map tiles, labels or screen captures."""
from site_pvg import *
import rasterio as rio
from rasterio.warp import reproject,Resampling
from affine import Affine
import warnings
def grid(name,n,span,off=(0,0)):
    cell=span/n
    target=Affine.rotation(ROT)*Affine.translation(off[0]-span*.5,off[1]+span*.5)*Affine.scale(cell,-cell)
    data=np.zeros((3,n,n),np.uint8)
    with rio.open(DATA/'Estuary.tif') as src:
        for k in range(3):
            reproject(rio.band(src,k+1),data[k],dst_transform=target,dst_crs=aeqd,resampling=Resampling.bilinear,num_threads=3)
    print(name,'mean',np.mean(data,axis=(1,2)),'zero',np.mean(data[0]==0))
    with rio.open(name,'w',driver='PNG',width=n,height=n,count=3,dtype='uint8') as o:o.write(data)
def main():
    grid(QA/'Coast_10m.png',1220,12200)
    grid(OUT/'PVG_Estuary.png',4096,24576)
if __name__=='__main__':main()
